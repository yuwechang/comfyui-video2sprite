"""Bundle explicit production assets, source frames and final animation into a ZIP.

Manifest JSON: {"video": "source.mp4",
"animation": "result/animation.json",
"files": {"input/reference.png": "character.png", "prompts/video.txt": "prompt.txt"}}.
Relative input paths resolve from the local manifest directory. Animation paths
resolve from their report directory. JSON reports and archive inventory stay local.
Source frames are numbered from zero; the delivered TXT maps sheet cells to them.
"""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tempfile
import zipfile
from PIL import Image, ImageSequence
from spritesheet import gif_frame


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def source_file(value, base):
    path = Path(value)
    path = path if path.is_absolute() else base / path
    if not path.is_file():
        raise ValueError(f'Missing asset: {path}')
    return path.resolve()


def archive_name(value):
    if not isinstance(value, str) or not value or '\\' in value:
        raise ValueError('Archive names must be relative paths using forward slashes')
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or ':' in value or not path.name:
        raise ValueError(f'Invalid archive path: {value}')
    return path.as_posix()


def selected_indices(report):
    indices = report['sample_indices']
    if (not isinstance(indices, list) or not indices or
            any(type(index) is not int or index < 0 for index in indices) or
            indices != sorted(set(indices))):
        raise ValueError('sample_indices must contain sorted unique nonnegative frame indices')
    if report['frames'] != len(indices):
        raise ValueError('Selected frame count does not match animation report')
    return indices


def verify_animation(report, base):
    """Check delivered PNG cells, GIF pixels and timeline against accepted final frames."""
    width, height = report['cell_width'], report['cell_height']
    durations = report['frame_durations_ms']
    if len(report['final_frames']) != report['frames']:
        raise ValueError('Final frame count does not match report')
    if 'refinement' in report and ([r['source_frame_index'] for r in report['refinement']]
                                   != report['sample_indices']):
        raise ValueError('Refinement source indices do not match selected frames')
    if len(durations) != report['frames'] or sum(durations) != report['duration_ms']:
        raise ValueError('Animation timing does not match report')
    if report.get('sampling',{}).get('playback') != report.get('playback'):
        raise ValueError('Delivered playback differs from sampling sequence')
    if 'playback' in report:
        from equal_playback import validate
        validate(report['playback'],durations)
    with Image.open(source_file(report['sheet'], base)) as sheet:
        if sheet.size != (width*report['columns'], height*report['rows']):
            raise ValueError('Spritesheet dimensions do not match report')
        frames = []
        for order, path in enumerate(report['final_frames']):
            with Image.open(source_file(path, base)) as image:
                frame = image.convert('RGBA')
            if frame.size != (width, height):
                raise ValueError('Final frame dimensions do not match report')
            x, y = order % report['columns']*width, order // report['columns']*height
            if sheet.convert('RGBA').crop((x,y,x+width,y+height)).tobytes() != frame.tobytes():
                raise ValueError('Spritesheet cell differs from final frame')
            frames.append(gif_frame(frame).convert('RGBA').convert('RGBa').tobytes())
    with Image.open(source_file(report['preview'], base)) as gif:
        if gif.size != (width,height) or gif.info.get('loop') != 0:
            raise ValueError('GIF dimensions or repeat setting do not match delivery')
        actual = [(f.convert('RGBA').convert('RGBa').tobytes(), f.info.get('duration',0))
                  for f in ImageSequence.Iterator(gif)]
    if sum(d for _,d in actual) != sum(durations):
        raise ValueError('GIF timing differs from report')
    from equal_playback import presentation
    frames,durations=presentation(frames,durations,report.get('playback'))
    order = 0
    remaining = durations[0]
    for pixels, duration in actual:
        while duration > 0:
            if order >= len(frames) or pixels != frames[order]:
                raise ValueError('GIF pixels or frame order differ from final frames')
            step = min(duration, remaining)
            if step <= 0:
                raise ValueError('Animation contains invalid duration')
            duration -= step
            remaining -= step
            if remaining == 0:
                order += 1
                if order < len(durations):
                    remaining = durations[order]


def package(manifest_path, output):
    manifest_path = Path(manifest_path).resolve()
    config = read_json(manifest_path)
    base = manifest_path.parent
    video = source_file(config['video'], base)
    animation = source_file(config['animation'], base)
    report = read_json(animation)
    indices = selected_indices(report)
    required_fields = ['final_frames', 'anchor_px', 'anchor_type', 'delivery_scale']
    required_fields.append('background_profile' if report.get('image_edit_performed') is False
                           else 'refinement_prompt')
    for field in required_fields:
        if field not in report:
            raise ValueError(f'Delivery requires {field}')
    verify_animation(report, animation.parent)
    video_name = 'video/source' + video.suffix.lower()
    assets = {
        video_name: video,
        'result/spritesheet.png': source_file(report['sheet'], animation.parent),
        'result/preview.gif': source_file(report['preview'], animation.parent),
    }
    for order, path in enumerate(report['final_frames']):
        assets[f'frames/final/{order:03d}.png'] = source_file(path, animation.parent)
    selection_lines = ['影格表 PNG 選幀對照', '來源影格從 0 編號，對應 frames/all/frame_000000.png。',
                       '影格表從左至右、由上至下排列；格位從 1 編號。', '',
                       '影格表：result/spritesheet.png']
    for slot, index in enumerate(indices, 1):
        selection_lines.append(f'第 {slot} 格 → 來源第 {index} 幀（frames/all/frame_{index:06d}.png）')
    playback = report.get('playback')
    if playback:
        sequence = ', '.join(str(indices[i]) for i in playback['sequence'])
        selection_lines.append('播放來源幀順序：' + sequence)
        selection_lines.append(f"播放 FPS：{playback['fps']}；每輪秒數：{playback['seconds']}")
    selection_lines.append('')
    selection_name='影格選取說明.txt'
    reserved = {selection_name}
    for name, value in config.get('files', {}).items():
        name = archive_name(name)
        if PurePosixPath(name).suffix.lower()=='.json':
            raise ValueError('JSON is local processing data, not a delivery asset')
        if (name in assets or name in reserved or name.startswith('frames/')):
            raise ValueError(f'Reserved or duplicate archive path: {name}')
        assets[name] = source_file(value, base)
    names = list(assets) + list(reserved)
    from job_contract import file_digest
    for role,item in config.get('required_materials',{}).items():
        name=archive_name(item['path'])
        if name not in assets or file_digest(assets[name])!=item['sha256']:
            raise ValueError('Required material missing or changed: '+role)
    if len({name.casefold() for name in names}) != len(names):
        raise ValueError('Archive paths conflict on case-insensitive filesystems')
    output = Path(output).resolve()
    inventory_path=output.with_suffix('.manifest.json')
    if output.exists() or inventory_path.exists():
        raise ValueError('Output already exists; choose a new ZIP filename')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='delivery-', dir=output.parent) as temporary:
        folder = Path(temporary)
        frames = folder / 'all'
        frames.mkdir()
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', str(video),
                        '-map', '0:v:0', '-fps_mode', 'passthrough', '-start_number', '0',
                        str(frames / 'frame_%06d.png')], check=True)
        paths = sorted(frames.glob('frame_*.png'))
        if not paths or max(indices) >= len(paths):
            raise ValueError('Video does not contain every selected frame')
        selected = []
        for order, index in enumerate(indices):
            name = f'frames/selected/{order:03d}_frame_{index:06d}.png'
            selected.append({'order': order, 'source_frame_index': index, 'path': name})
        inventory = {'video': video_name, 'files': list(assets),
                     'required_materials':config.get('required_materials',{}),
                     'all_frames': {'directory': 'frames/all', 'count': len(paths)},
                     'selected_frames': selected, 'frame_index_origin': 0,
                     'selected_frame_stage': 'original source frames before scaling and crop'}
        inventory['animation'] = str(animation)
        pending = folder / 'delivery.zip'
        with zipfile.ZipFile(pending, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
            for name, source in assets.items():
                archive.write(source, name)
            for path in paths:
                archive.write(path, 'frames/all/' + path.name)
            for item in selected:
                archive.write(paths[item['source_frame_index']], item['path'])
            archive.writestr(selection_name, '\n'.join(selection_lines))
        with zipfile.ZipFile(pending) as archive:
            expected=set(assets)|set(reserved)|{'frames/all/'+p.name for p in paths}|{s['path'] for s in selected}
            names=archive.namelist()
            if len(names)!=len(expected) or set(names)!=expected:
                raise ValueError('ZIP inventory differs from registered assets and generated frames')
            broken = archive.testzip()
            if broken:
                raise ValueError(f'ZIP verification failed: {broken}')
            file_count = len(names)
        os.replace(pending, output)
        inventory_path.write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
    return {'zip': str(output), 'bytes': output.stat().st_size, 'files': file_count,
            'local_manifest':str(inventory_path),
            'all_frames': len(paths), 'selected_frames': len(indices), 'verified': True,
            'verification':{'crc':'pass','inventory':'pass','animation':{'frames':len(indices),'sheet':'result/spritesheet.png',
                             'preview':'result/preview.gif','final_frames':len(report['final_frames'])},
                'materials':sum(n.startswith('materials/') for n in names),
                'prompts':sum(n.endswith('.txt') for n in names),
                'required_material_roles':len(config.get('required_materials',{}))}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True,
                        help='JSON with video, animation, and explicit files mapping')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(package(args.manifest, args.output), ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({'error': str(exc)}, ensure_ascii=False))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
