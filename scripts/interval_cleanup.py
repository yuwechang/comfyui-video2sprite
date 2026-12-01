"""Complete interval cleanup, preserving source frame identity and shared geometry."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image
from generate import save


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path, video=None):
    data=json.loads(Path(path).read_text(encoding='utf-8'))
    if video and (str(Path(video).resolve())!=data['video'] or digest(video)!=data['video_sha256']):
        raise ValueError('Clean interval belongs to a different source video')
    expected=list(range(data['start'],data['end']+1))
    if [r['source_frame_index'] for r in data['records']]!=expected:
        raise ValueError('Clean interval must contain every source frame, in order')
    for record in data['records']:
        if digest(record['refined'])!=record['sha256']:
            raise ValueError('Clean interval image changed: '+record['refined'])
        with Image.open(record['refined']) as image:
            if list(image.size)!=data['size'] or image.mode!='RGBA':
                raise ValueError('Clean interval dimensions or Alpha changed')
    return data


def run(segment_file, image_profile, background_profile, job, output,
        effects_present, refine_required, prompt_file=None, scale=None):
    from spritesheet import extract_frames
    from finish_animation import refine_frames
    from source_clock import FrameClock
    from job_contract import guard_inputs
    segment=json.loads(Path(segment_file).read_text(encoding='utf-8'))
    if type(effects_present) is not bool or type(refine_required) is not bool:
        raise ValueError('Cleanup requires reviewed effects and refinement booleans')
    native_alpha = background_profile is None
    if native_alpha and not prompt_file:
        raise ValueError('Native Alpha cleanup requires a transparency prompt')
    scale=segment.get('scale',1) if scale is None else scale
    if not isinstance(scale,(int,float)) or not math.isfinite(scale) or scale<=0:
        raise ValueError('Scale must be finite and positive')
    guard_inputs(job,dict(segment=segment_file,video=segment['video'],profile=image_profile,
        background_profile=background_profile,prompt=prompt_file),dict(scale=scale,refine_required=refine_required))
    indices=list(range(segment['start'],segment['end']+1))
    images=extract_frames(segment['video'],indices,Path(job)/'source')
    original_size=list(images[0].size)
    paths=[]
    for index,image in zip(indices,images):
        target=Path(job)/'inputs'/f'{index:06d}.png'
        target.parent.mkdir(parents=True,exist_ok=True)
        image.save(target);paths.append(str(target.resolve()))
    report=dict(cropped_frames=paths,sample_indices=indices,frame_backgrounds=[[128,128,128]]*len(paths))
    records=refine_frames(report,image_profile,prompt_file,job,background_profile,
                          refine_required or native_alpha, alpha_erosion=native_alpha)
    clock=FrameClock.read(segment['video'])
    for record in records:
        record['sha256']=digest(record['refined'])
        record['source_timestamp_seconds']=float(clock.boundary(record['source_frame_index']))
    result={**segment,'records':records,'size':list(images[0].size),
        'original_frame_size':original_size,'frame_scale':scale,
        'assembly_scale':scale,
        'video_sha256':digest(segment['video']),'image_edit_performed':refine_required or native_alpha,
        'background_profile':str(Path(background_profile).resolve()) if background_profile else None}
    if report.get('refinement_prompt'):result['refinement_prompt']=report['refinement_prompt']
    target=Path(output)/'interval.json';save(target,result)
    return {**result,'interval_file':str(target.resolve())}


def features(path,video,start,end):
    from select_segment import appearance_feature
    data=load(path,video)
    mapping={r['source_frame_index']:r['refined'] for r in data['records']}
    images=[]
    for index in range(start,end+1):
        if index not in mapping:raise ValueError('Sampling outside the cleaned interval')
        with Image.open(mapping[index]) as source:
            size=tuple(max(1,round(v*96/max(source.size))) for v in source.size)
            rgb=source.convert('RGB').resize(size,Image.Resampling.BILINEAR)
            mask=source.getchannel('A').point(lambda v:255 if v>=128 else 0).resize(size,Image.Resampling.NEAREST)
            images.append(appearance_feature(rgb,mask))
    boxes=[im.getbbox() for im in images if im.getbbox()]
    if not boxes:raise ValueError('Clean interval has no visible foreground')
    box=(min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
    return [im.crop(box).resize((48,64),Image.Resampling.BILINEAR) for im in images],1


def pose_inputs(path, video, output):
    """Lossless cleaned RGB container; absolute frame IDs stay equal to the source."""
    import subprocess
    from source_clock import FrameClock
    data=load(path,video);clock=FrameClock.read(video)
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    from job_contract import guard_inputs
    guard_inputs(output,{'interval':path,'video':video},{})
    mapping={r['source_frame_index']:r for r in data['records']}
    masks=output/'masks';masks.mkdir(exist_ok=True)
    target=output/'cleaned.mkv'
    cache=output/'container.json'
    if cache.exists():
        saved=json.loads(cache.read_text())
        for item in saved['files']:
            if digest(item['path'])!=item['sha256']:raise ValueError('Clean pose input changed')
        return str(target.resolve()),str(masks.resolve())
    fps=str(1/(clock.boundary(1)-clock.boundary(0)))
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',
        'x'.join(map(str,data['size'])),'-r',fps,'-i','-','-c:v','ffv1',str(target)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as process:
        for index in range(len(clock.pts)):
            canvas=Image.new('RGB',tuple(data['size']),(128,128,128))
            if index in mapping:
                with Image.open(mapping[index]['refined']) as image:
                    canvas.paste(image.convert('RGB'),(0,0),image.getchannel('A'))
                    image.getchannel('A').save(masks/f'mask-{index-data["start"]:04d}.png')
            process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait():raise ValueError('Cleaned pose analysis encoding failed')
    save(masks/'analysis.json',dict(video=str(target.resolve()),source_indices=list(mapping),
        analysis_size=data['size'],mask_threshold=128,interval_file=str(Path(path).resolve())))
    paths=[target,masks/'analysis.json',*sorted(masks.glob('mask-*.png'))]
    save(cache,{'files':[{'path':str(p.resolve()),'sha256':digest(p)} for p in paths]})
    return str(target.resolve()),str(masks.resolve())


def adopt(current, replacements, output):
    """Replace failed interval frames before any sampling; retain all accepted frames."""
    import copy
    data=copy.deepcopy(current)
    for index,item in replacements['clean'].items():
        record=next(r for r in data['records'] if r['source_frame_index']==int(index))
        with Image.open(item['image']) as source:
            with Image.open(record['input']) as original:
                if source.size!=original.size:raise ValueError('Interval correction dimensions changed')
            frame=source.convert('RGBA').crop((0,0,*data['size']))
        if data.get('background_profile') is None:
            from finish_animation import erode_alpha
            frame = erode_alpha(frame)
        low,high=frame.getchannel('A').getextrema()
        if low!=0 or high<128:raise ValueError('Interval correction is opaque or empty')
        target=Path(output)/f'accepted-{index}.png';target.parent.mkdir(parents=True,exist_ok=True)
        frame.save(target)
        record.update(refined=str(target.resolve()),sha256=digest(target),correction_prompt=item['prompt'])
        record.update({k:item[k] for k in ('background_job','before_background_removal') if k in item})
    target=Path(output)/'interval.json';data.pop('review',None);data.pop('result_file',None)
    data['interval_file']=str(target.resolve());save(target,data)
    return data
