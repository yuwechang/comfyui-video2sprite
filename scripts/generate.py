"""Apply a local workflow profile, submit once, wait locally, and fetch video."""
import argparse
import copy
import json
import math
import mimetypes
from pathlib import Path
import subprocess
import time
import uuid
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


def request(base, route, payload=None, headers=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(base.rstrip('/') + route, data=data,
                  headers=headers or ({'Content-Type': 'application/json'} if data else {}))
    try:
        with urlopen(req, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f'HTTP {exc.code}: {exc.read().decode(errors="replace")[:3000]}') from exc


def upload(base, path):
    path = Path(path)
    boundary = uuid.uuid4().hex
    name = uuid.uuid4().hex + path.suffix.lower()
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\n'
            f'Content-Type: {mimetypes.guess_type(name)[0] or "application/octet-stream"}\r\n\r\n').encode()
    body += path.read_bytes() + f'\r\n--{boundary}--\r\n'.encode()
    req = Request(base.rstrip('/') + '/upload/image', data=body,
                  headers={'Content-Type': f'multipart/form-data; boundary={boundary}'})
    with urlopen(req, timeout=60) as response:
        result = json.load(response)
    return '/'.join(filter(None, [result.get('subfolder'), result['name']]))


def align_frames(seconds, rules):
    fps = rules['fps']
    minimum = max(rules['frame_min'], math.ceil(seconds * fps))
    count = rules['frame_offset'] + max(0, math.ceil(
        (minimum - rules['frame_offset']) / rules['frame_step'])) * rules['frame_step']
    if count > rules.get('frame_max', float('inf')):
        raise ValueError('Requested duration exceeds workflow frame limit')
    return count


def build_graph(profile, values, omit_second=False):
    graph = copy.deepcopy(profile['workflow'])
    if omit_second:
        mode = profile['image_2_mode']
        if not isinstance(mode, dict) or not mode.get('optional'):
            raise ValueError('This profile requires a second image')
        for target in mode['omit_inputs']:
            graph[str(target['node'])]['inputs'].pop(target['input'], None)
    for role, value in values.items():
        targets = profile['bindings'].get(role)
        if not targets:
            raise ValueError(f'No binding for {role}')
        for target in targets:
            inputs = graph[str(target['node'])]['inputs']
            if isinstance(inputs.get(target['input']), list) and target.get('mode') != 'replace_link':
                raise ValueError(f'{role}: replacing a link requires explicit profile mode')
            inputs[target['input']] = value
    # Submit only ancestors of the selected output; unrelated output nodes are not executed.
    reachable = set()
    def visit(node_id):
        if node_id in reachable:
            return
        reachable.add(node_id)
        for value in graph[node_id]['inputs'].values():
            if isinstance(value, list) and len(value) == 2 and str(value[0]) in graph:
                visit(str(value[0]))
    visit(str(profile['output_node']))
    return {key: node for key, node in graph.items() if key in reachable}


def history_result(base, prompt_id):
    item = request(base, '/history/' + prompt_id).get(prompt_id)
    if not item:
        return None
    status = item.get('status', {})
    if status.get('status_str') == 'error':
        errors = [data for kind, data in status.get('messages', [])
                  if kind in ('execution_error', 'execution_interrupted')]
        raise RuntimeError(json.dumps(errors, ensure_ascii=False)[:3000])
    return item if status.get('completed') else None


def wait_for_result(base, prompt_id, ws, timeout, state_path, state, *, fresh=False):
    import websocket
    if not math.isfinite(timeout) or timeout<=0:raise ValueError('Wait timeout must be finite and positive')
    deadline = time.monotonic() + timeout
    from comfy_timings import estimate, remember, FALLBACK_SECONDS
    key = state.get('timing_workload')
    delay = min(estimate(key), timeout / 2 if timeout < 120 else timeout - 60) if key and fresh else 0
    next_history = time.monotonic() + delay
    telemetry={'history_checks':0,'events':0,'transport':'websocket' if ws else 'history',
               'timed_out':False, 'first_history_delay_seconds': delay}
    state['wait']=telemetry
    while time.monotonic() < deadline:
        if time.monotonic() >= next_history:
            telemetry['history_checks']+=1
            try:
                result = history_result(base, prompt_id)
            except OSError as exc:
                # Retry read-only transport failures locally. Never resubmit a job.
                telemetry['last_transport_error']=str(exc)
                result=None
            except RuntimeError as exc:
                telemetry['execution_error']=str(exc);save(state_path,state)
                raise
            save(state_path,state)
            if result:
                if key:
                    remember(key, prompt_id, result)
                return result
            next_history = time.monotonic() + (FALLBACK_SECONDS if key or ws else 15)
        if ws:
            try:
                ws.settimeout(max(.001,min(next_history,deadline)-time.monotonic()))
                raw = ws.recv()
                if not raw:
                    ws.close()
                    ws = None
                    telemetry['transport']='history'
                    if not key:next_history=0
                    continue
                if not isinstance(raw, str):
                    continue
                message = json.loads(raw)
                data = message.get('data', {})
                if data.get('prompt_id') != prompt_id:
                    continue
                kind = message.get('type')
                telemetry['events']+=1
                if kind in ('execution_error', 'execution_interrupted'):
                    telemetry['execution_error']=data;save(state_path,state)
                    raise RuntimeError(json.dumps(data, ensure_ascii=False)[:3000])
                if kind == 'executing' and data.get('node') is not None:
                    state['current_node'] = data['node']
                    save(state_path, state)
                if kind == 'execution_success' or (kind == 'executing' and data.get('node') is None):
                    next_history = 0
            except websocket.WebSocketTimeoutException:
                pass
            except (websocket.WebSocketException, OSError):
                ws.close()
                ws = None
                telemetry['transport']='history'
                if not key:next_history=0
        else:
            time.sleep(max(0,min(next_history,deadline)-time.monotonic()))
    telemetry['timed_out']=True
    save(state_path,state)
    raise TimeoutError('Wait timed out; resume with the same job directory. Task was not cancelled.')


def descriptors(value):
    if isinstance(value, dict):
        if isinstance(value.get('filename'), str):
            yield value
        else:
            for child in value.values():
                yield from descriptors(child)
    elif isinstance(value, list):
        for child in value:
            yield from descriptors(child)


def download(base, history, output_node, folder):
    videos, seen = [], set()
    for item in descriptors(history.get('outputs', {}).get(str(output_node), {})):
        if Path(item['filename']).suffix.lower() not in ('.mp4', '.webm', '.mov', '.mkv', '.avi'):
            continue
        query = {key: item.get(key, default) for key, default in
                 [('filename', ''), ('subfolder', ''), ('type', 'output')]}
        signature = json.dumps(query, sort_keys=True)
        if signature in seen:
            continue
        seen.add(signature)
        target = folder / f'video-{len(videos) + 1}{Path(item["filename"]).suffix.lower()}'
        with urlopen(base.rstrip('/') + '/view?' + urlencode(query), timeout=120) as source:
            with target.open('wb') as destination:
                while chunk := source.read(1024 * 1024):
                    destination.write(chunk)
        probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                                '-show_entries', 'stream=width,height,avg_frame_rate,nb_frames:format=duration',
                                '-of', 'json', str(target)], capture_output=True, text=True, check=True)
        info = json.loads(probe.stdout)
        if not info.get('streams'):
            raise ValueError('Downloaded output has no video stream')
        videos.append({'path': str(target.resolve()), 'info': info})
    if not videos:
        raise ValueError('Selected output has no downloadable video descriptor; inspect history.json')
    return videos


def run(args):
    import websocket
    folder = Path(args.job).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    state_path = folder / 'job.json'
    ws = None
    from job_contract import file_digest
    contract = None
    extra_images=getattr(args,'extra_images',None) or []
    if extra_images and not args.image2:raise ValueError('Additional references require image and image2 in order')
    megapixels = getattr(args, 'megapixels', None)
    if args.image or args.prompt_file:
        if not args.image or not args.prompt_file:
            raise ValueError('Provide both --image and --prompt-file to verify job inputs')
        contract = dict(profile=file_digest(args.profile), image=file_digest(args.image),
                        image2=file_digest(args.image2) if args.image2 else None,
                        prompt=file_digest(args.prompt_file), width=args.width, height=args.height,
                        seconds=args.seconds, seed=args.seed)
        if megapixels is not None:contract['megapixels'] = megapixels
        if extra_images:contract['extra_images']=[file_digest(path) for path in extra_images]
    fresh = not state_path.exists()
    if not fresh:
        state = json.loads(state_path.read_text(encoding='utf-8'))
        if contract is not None and state.get('input_contract') != contract:
            raise ValueError('Video job inputs changed; use a new job directory')
        if state.get('status') == 'complete':
            valid = bool(state.get('videos'))
            for video in state.get('videos', []):
                path = Path(video['path'])
                if not path.is_file():
                    valid = False
                    break
                probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                                        '-show_entries', 'stream=width,height', '-of', 'json', str(path)],
                                       capture_output=True, text=True)
                try:
                    readable = not probe.returncode and bool(json.loads(probe.stdout).get('streams'))
                except (ValueError, TypeError):
                    readable = False
                if not readable:
                    valid = False
                    break
            if valid:
                return state
        if not state.get('prompt_id'):
            raise ValueError('Prior submission has no confirmed ID; inspect queue before retrying')
        base = state['url']
    else:
        profile = json.loads(Path(args.profile).read_text(encoding='utf-8'))
        base = profile['url']
        rules = profile['generation']
        if not args.image or not args.prompt_file:
            raise ValueError('A new job requires --image and --prompt-file')
        frames = align_frames(args.seconds, rules)
        values = {
            'positive_prompt': Path(args.prompt_file).read_text(encoding='utf-8'),
            'length': frames if rules['length_unit'] == 'frames' else frames / rules['fps'],
            'seed': args.seed,
        }
        if 'megapixels' in profile['bindings']:
            from PIL import Image
            with Image.open(args.image) as image:
                source_mp = image.width * image.height / 1_000_000
            ceiling = megapixels if megapixels is not None else rules['default_megapixels']
            if not math.isfinite(ceiling) or ceiling < 0.1:
                raise ValueError('Video megapixels must be at least 0.1')
            values['megapixels'] = max(0.1, math.floor(min(source_mp, ceiling) * 10 + 0.5) / 10)
        else:
            if megapixels is not None:
                raise ValueError('This workflow does not have a megapixels binding')
            budget = rules.get('max_pixels', 1_000_000)
            ratio = min(1, math.sqrt(budget / (args.width * args.height)))
            for dimension in ('width', 'height'):
                multiple = rules[dimension + '_multiple']
                value = math.ceil(getattr(args, dimension) * ratio / multiple) * multiple
                if not rules.get(dimension + '_min', 1) <= value <= rules.get(dimension + '_max', float('inf')):
                    raise ValueError(f'{dimension} outside profile limits')
                values[dimension] = value
        if 'fps' in profile['bindings']:
            values['fps'] = rules['fps']
        values['image_1'] = upload(base, args.image)
        if args.image2:
            values['image_2'] = upload(base, args.image2)
        for number,path in enumerate(extra_images,3):
            role='image_'+str(number)
            if role not in profile['bindings']:raise ValueError('Missing binding for '+role)
            values[role]=upload(base,path)
        for role in profile['bindings']:
            if role.startswith('image_') and role[6:].isdigit() and int(role[6:])>=3 and role not in values:
                raise ValueError('Provide all bound reference images: '+role)
        graph = build_graph(profile, values, omit_second=not args.image2)
        save(folder / 'submitted-workflow.json', graph)
        client_id = uuid.uuid4().hex
        ws_url = ('wss' if base.startswith('https:') else 'ws') + base[base.index(':'):] + '/ws?' + urlencode({'clientId': client_id})
        try:
            ws = websocket.create_connection(ws_url, timeout=10)
        except (websocket.WebSocketException, OSError):
            ws = None
        state = {'url': base, 'client_id': client_id, 'status': 'submitting',
                 'output_node': str(profile['output_node']), 'input_contract': contract, 'megapixels': values.get('megapixels'),
                 'frames': frames, 'fps': rules['fps'], 'seed': args.seed}
        from comfy_timings import workload
        from PIL import Image
        with Image.open(args.image) as source:
            input_size = source.size
        state['timing_workload'] = workload('video', base, args.profile, input_size,
                                            values.get('megapixels'), values.get('width'),
                                            values.get('height'), frames, rules['fps'],
                                            bool(args.image2), len(extra_images))
        save(state_path, state)
        # Never automatically repeat POST /prompt: a lost response may still mean acceptance.
        result = request(base, '/prompt', {'prompt': graph, 'client_id': client_id})
        if result.get('node_errors') or not result.get('prompt_id'):
            raise ValueError(json.dumps(result, ensure_ascii=False)[:3000])
        state.update({'prompt_id': result['prompt_id'], 'status': 'waiting'})
        save(state_path, state)
    try:
        result = wait_for_result(base, state['prompt_id'], ws, args.timeout, state_path, state, fresh=fresh)
        save(folder / 'history.json', result)
        videos = download(base, result, state['output_node'], folder)
        stream = videos[0]['info']['streams'][0]
        state.update({'status': 'complete', 'videos': videos,
                      'width': stream['width'], 'height': stream['height']})
        save(state_path, state)
        return state
    finally:
        if ws:
            ws.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', default='.local/profile.json')
    parser.add_argument('--job', required=True)
    parser.add_argument('--image')
    parser.add_argument('--image2')
    parser.add_argument('--extra-images',nargs='*',help='Ordered reference images 3 and later; requires corresponding image_N bindings')
    parser.add_argument('--prompt-file')
    parser.add_argument('--width', type=int, default=768)
    parser.add_argument('--height', type=int, default=768)
    parser.add_argument('--megapixels', type=float)
    parser.add_argument('--seconds', type=float, default=3)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--timeout', type=float, default=3600)
    args = parser.parse_args()
    if min(args.width, args.height, args.seconds, args.timeout) <= 0:
        parser.error('dimensions, duration and timeout must be positive')
    try:
        print(json.dumps(run(args), ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({'error': str(exc), 'job': args.job}, ensure_ascii=False))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
