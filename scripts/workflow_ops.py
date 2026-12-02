"""Explicit data-flow adapters; leaves remain independently usable."""
import argparse
import json
from pathlib import Path
from generate import save


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def pose_reference(manifest, canvas_size=None, require_transparent=False):
    from pose_reference import load_manifest
    result=load_manifest(manifest)
    if require_transparent:
        from PIL import Image
        from prepare_character import transparent_subject
        with Image.open(result['file']) as image:
            if not transparent_subject(image):
                raise ValueError('New GPT pose requires genuine transparent Alpha; regenerate the pose instead of adding background removal')
    if canvas_size is not None:
        from PIL import Image
        with Image.open(result['file']) as image:
            if list(image.size)!=canvas_size:
                raise ValueError('End pose must preserve the first-frame canvas size')
    return result


def image(profile, image, prompt_file, job, flatten_alpha=True):
    from PIL import Image
    from process_image import process
    source = Path(image)
    if flatten_alpha:
        with Image.open(source) as original:
            if 'A' in original.getbands() and original.getchannel('A').getextrema()[0] < 255:
                canvas = Image.new('RGBA', original.size, (128,128,128,255))
                canvas.alpha_composite(original.convert('RGBA'))
                source = Path(job)/'editing-input.png'
                source.parent.mkdir(parents=True, exist_ok=True)
                canvas.convert('RGB').save(source)
    result = process(profile, source, Path(prompt_file).read_text(encoding='utf-8'), job)
    return {**result, 'editing_input': str(source.resolve())}


def geometry(image, job, output, side, ground_anchor, background_mode='stage',
             preparation=None, reference_geometry=None, source_coordinate_scale=None,
             canvas_limit=None, stage_column=None, background_profile=None):
    if background_mode != 'stage':
        raise ValueError('Geometry uses the fixed stage')
    values = locals().copy()
    from prepare_character import prepare
    result = prepare(argparse.Namespace(**values))
    result['metadata_file'] = str((Path(output)/'preparation.json').resolve())
    from review_metrics import geometry_check
    result['geometry_verification'] = geometry_check(values,result)
    return result


def video(profile, image, prompt_file, job, width, height, seconds, seed, image2=None, timeout=3600,extra_images=None,
          keyframe_background=None, megapixels=None, restore_scale=1,
          stage_preparation=None, stage_column=None, stage_anchor=None):
    values = locals().copy()
    for name in ('keyframe_background', 'restore_scale', 'stage_preparation', 'stage_column', 'stage_anchor'):
        values.pop(name)
    normalization = None
    if stage_preparation:
        stage = read(stage_preparation)
        if stage_column is not None and stage_column != stage['stage_column']:
            from stage_background import reposition
            values['image'], stage_anchor = reposition(image, stage_preparation, stage_column, Path(job)/'stage-input'/stage_column)
        else:
            stage_anchor = (0.5 if stage['stage_column'] == 'center' else
                            stage['geometry']['anchor_x'] / stage['geometry']['width'])
    elif stage_column is not None:
        raise ValueError('Stage column requires a prepared stance input')
    if keyframe_background and (image2 or extra_images):
        from keyframe_background import normalize
        normalization=normalize([values['image']]+([image2] if image2 else [])+(extra_images or []),**keyframe_background)
        paths=normalization['images'];values['image']=paths[0]
        if image2:values['image2']=paths[1]
        if extra_images:values['extra_images']=paths[2:]
    from generate import run
    result=run(argparse.Namespace(**values))
    actual_height = result['videos'][0]['info']['streams'][0]['height']
    result['restore_scale'] = restore_scale * height / actual_height
    result['stage_anchor'] = stage_anchor
    if values['image'] != image:result['effective_first_frame'] = str(Path(values['image']).resolve())
    if normalization:result['keyframe_background']=normalization
    return result


def source(video, output):
    from source_clock import FrameClock
    from check_video_bounds import check
    clock = FrameClock.read(video)
    bounds = check(video)
    save(Path(output)/'bounds.json', bounds)
    return {'bounds':bounds, 'bounds_file':str((Path(output)/'bounds.json').resolve()),
            'video':str(Path(video).resolve()), 'source_frames':len(clock.pts)}


def segment(video, output, motion_type, scale=1, start=None, end=None,
            foreground=None, source_overview=None, source_checks=None):
    from select_segment import select
    from source_clock import FrameClock
    candidate=None
    if motion_type not in ('loop','return_to_start','hold_end_pose'):
        raise ValueError('Unknown motion type')
    if start is None and end is None:
        candidate=select(video,motion_type,foreground=foreground,
            mask_output=Path(output)/'analysis-masks' if foreground else None)
        if candidate['status']!='selected':raise ValueError('No clear complete motion interval')
        start,end=candidate['start'],candidate['end']
    clock=FrameClock.read(video)
    if not isinstance(start,int) or not isinstance(end,int) or not 0<=start<end<len(clock.pts):
        raise ValueError('Require valid complete source interval')
    result=dict(video=str(Path(video).resolve()),start=start,end=end,
        motion_type=motion_type,scale=scale,source_overview=source_overview,source_checks=source_checks)
    if candidate:result.update(candidate=candidate,**{k:candidate[k] for k in ('analysis_metadata','analysis_masks') if k in candidate})
    target=Path(output)/'segment.json';save(target,result)
    return {**result,'segment_file':str(target.resolve())}


def selection(video, output, seconds, motion_type, scale=1, start=None, end=None,
              quality='compact', source_overview=None,
              indices=None, frame_durations_ms=None, source_checks=None,foreground=None,
              source_timing=False,interval_file=None):
    from spritesheet import extract_frames
    from frame_sampling import sample_video
    interval=None
    if interval_file:
        from interval_cleanup import load
        interval=load(interval_file,video)
        if motion_type!=interval['motion_type']:raise ValueError('Clean interval motion type differs')
        for name,value in (('start',start),('end',end)):
            if value is not None and value!=interval[name]:raise ValueError('Do not change the cleaned motion interval')
        start,end=interval['start'],interval['end']
        scale=interval['frame_scale']
        foreground={'interval_file':str(Path(interval_file).resolve())}
    seconds=1 if seconds is None else seconds
    if source_timing and not indices:raise ValueError('Source timing requires explicit nonempty indices')
    if indices is not None:
        if source_timing:
            if frame_durations_ms is not None:
                raise ValueError('Source midpoint timing requires no explicit durations')
            from source_clock import FrameClock,y_weights,allocate_ticks,total_ticks,QUANTUM_MS
            clock=FrameClock.read(video)
            frame_durations_ms=[tick*QUANTUM_MS for tick in allocate_ticks(
                y_weights(clock,indices,indices[0],indices[-1]),total_ticks(seconds))]
        if frame_durations_ms is None:
            raise ValueError('Explicit indices need frame_durations_ms')
        sampling = {'strategy':'explicit','frame_durations_ms':frame_durations_ms}
        if source_timing:sampling['timing_assignment']={'method':'source_timestamp_midpoints'}
        if motion_type == 'hold_end_pose':
            if start is None or end is None or not indices or indices[0]!=start or indices[-1]!=end:
                raise ValueError('Explicit hold_end_pose indices must include both endpoints')
    if indices is None:
        if not interval:
            raise ValueError('Automatic selection requires a cleaned interval')
        indices,sampling = sample_video(video,start,end,motion_type=motion_type,
            seconds=seconds,quality=quality,foreground=foreground)
    if interval:
        from PIL import Image
        mapping={r['source_frame_index']:r['refined'] for r in interval['records']}
        images=[]
        for index in indices:
            with Image.open(mapping[index]) as image:images.append(image.convert('RGBA'))
    else:
        images = extract_frames(video,indices,output)
    paths = []
    Path(output).mkdir(parents=True,exist_ok=True)
    for index,image in zip(indices,images):
        path = Path(output)/f'selected-{index}.png'
        image.save(path)
        paths.append(str(path.resolve()))
    from spritesheet import playback_timings
    result = {'video':str(Path(video).resolve()),'selected_frames':paths,'sample_indices':indices,
              'sampling':sampling,'frame_durations_ms':playback_timings(seconds,len(paths),sampling),
              'source_overview':source_overview or str(Path(video).resolve()),'source_checks':source_checks,
              'seconds':seconds,'scale':scale,'motion_type':motion_type}
    if interval:result['interval_file']=str(Path(interval_file).resolve())
    save(Path(output)/'selection.json',result)
    return {**result,'selection_file':str((Path(output)/'selection.json').resolve())}


def jump_segment(video, output, rise_start, apex, fall_end, scale=1,
                 source_overview=None, source_checks=None, fall_start=None):
    fall_start = apex if fall_start is None else fall_start
    if not 0 <= rise_start < apex <= fall_start < fall_end:
        raise ValueError('Require rise_start < apex <= fall_start < fall_end')
    result = segment(video, output, 'hold_end_pose', scale, rise_start, fall_end,
                     source_overview=source_overview, source_checks=source_checks)
    result.update(apex=apex, fall_start=fall_start)
    return result


def jump_selection(video, output, rise_start, apex, fall_end, roi, rise_seconds, fall_seconds,
                   scale=1, source_overview=None, source_checks=None, interval_file=None, fall_start=None):
    from spritesheet import extract_frames
    from airborne import validate_roi
    fall_start = apex if fall_start is None else fall_start
    if not 0 <= rise_start < apex <= fall_start < fall_end:
        raise ValueError('Require rise_start < apex <= fall_start < fall_end')
    if not interval_file:
        raise ValueError('Jump selection requires a cleaned interval')
    from frame_sampling import sample_video
    from interval_cleanup import load
    interval = load(interval_file, video)
    if (rise_start, fall_end) != (interval['start'], interval['end']):
        raise ValueError('Jump bounds must match the cleaned interval')
    foreground = {'interval_file': interval_file}
    rise, rise_sampling = sample_video(video, rise_start, apex, motion_type='hold_end_pose',
                                      seconds=rise_seconds, foreground=foreground, pose_only=True)
    fall, fall_sampling = sample_video(video, fall_start, fall_end, motion_type='hold_end_pose',
                                      seconds=fall_seconds, foreground=foreground, pose_only=True)
    phase_sampling = {'rise': rise_sampling, 'fall': fall_sampling}
    indices = sorted(set(rise+fall))
    images = extract_frames(video,indices,output)
    validate_roi(images[indices.index(apex)],roi)
    paths = []
    for index,image in zip(indices,images):
        path = Path(output)/f'selected-{index}.png';image.save(path);paths.append(str(path.resolve()))
    result = dict(video=str(Path(video).resolve()),selected_frames=paths,sample_indices=indices,
        rise=rise,fall=fall,apex=apex,roi=roi,rise_seconds=rise_seconds,fall_seconds=fall_seconds,scale=scale,
        source_overview=source_overview,source_checks=source_checks)
    if phase_sampling:
        cleaned = {record['source_frame_index']: record['refined'] for record in interval['records']}
        result.update(interval_file=interval_file, phase_sampling=phase_sampling,
                      raw_apex=paths[indices.index(apex)], selected_frames=[cleaned[i] for i in indices])
    save(Path(output)/'selection.json',result)
    return {**result,'selection_file':str((Path(output)/'selection.json').resolve())}


def jump_finish(selection_file, image_profile, job, output, effects_present,
                max_side=None, alpha_cutoff=8,background_profile=None,stage_anchor=None):
    from PIL import Image
    from airborne import create_reference
    from airborne_pipeline import split_jump
    data = read(selection_file)
    if not data.get('interval_file') or not data.get('phase_sampling') or not data.get('raw_apex'):
        raise ValueError('Jump assembly requires selection from a cleaned interval')
    with Image.open(data['raw_apex']) as raw:
        reference = raw.convert('RGBA')
    profile = create_reference(reference,data['roi'],Path(output)/'airborne-reference',data['scale'])
    joint_output = Path(job)/'joint-result'
    joint_selection = Path(job)/'joint-selection.json'
    # Joint assembly establishes geometry; each phase supplies its own playback.
    seconds = max(data['rise_seconds'] + data['fall_seconds'], len(data['sample_indices']) * .02)
    save(joint_selection, {**data, 'seconds': seconds, 'motion_type': 'hold_end_pose', 'sampling': {}})
    result = finish(joint_selection, image_profile, job, joint_output,
                    effects_present, max_side=max_side, alpha_cutoff=alpha_cutoff,
                    reference_profile=profile, background_profile=background_profile,
                    stage_anchor=stage_anchor, align_x=True)
    result = split_jump(result,data['rise'],data['fall'],data['apex'],job,output,data['rise_seconds'],
                       data['fall_seconds'],profile,joint_output/'variants.json',data.get('phase_sampling'))
    result['reference_image'] = str((Path(output)/'airborne-reference/reference.png').resolve())
    save(Path(output)/'jump.json',result)
    return result


def clean(report, output):
    from finish_animation import variant_summary
    report['effect_variant'] = 'clean'
    save(Path(output)/'animation.json',report)
    return variant_summary({'clean':report},output)


def finish(selection_file, image_profile, job, output, effects_present,
           max_side=None, alpha_cutoff=8, reference_profile=None,
           overrides=None,background_profile=None,stage_anchor=None,align_x=False):
    from PIL import Image
    if type(effects_present) is not bool:
        raise ValueError('effects_present must be the reviewed selected-frame boolean')
    data = read(selection_file)
    if not data.get('interval_file'):
        raise ValueError('Assembly requires selection from a cleaned interval')
    if align_x and not reference_profile:
        raise ValueError('Horizontal waist alignment requires a waist reference')
    from interval_cleanup import load
    from finish_animation import finish_refined
    from spritesheet import playback_timings
    interval=load(data['interval_file'],data['video'])
    mapping={r['source_frame_index']:r for r in interval['records']}
    records=[mapping[i] for i in data['sample_indices']]
    size=interval['size'];boxes=[]
    alignment=None
    if reference_profile:
        from airborne import load_reference,align_selected
        from spritesheet import extract_frames
        reference,roi=load_reference(reference_profile)
        raw=extract_frames(data['video'],data['sample_indices'],Path(job)/'alignment-source')
        _,alignment=align_selected(raw,data['sample_indices'],reference,roi,Path(job)/'alignment',overrides,align_x=align_x)
        shifts=[r['dy'] for r in alignment['matches']];minimum=min(shifts)
        horizontal=[r.get('dx',0) for r in alignment['matches']]
        left=min(horizontal)
        size=[size[0]+max(horizontal)-left,size[1]+max(shifts)-minimum]
        adjusted=[]
        for record,dx,dy in zip(records,horizontal,shifts):
            with Image.open(record['refined']) as image:
                canvas=Image.new('RGBA',tuple(size));canvas.paste(image,(dx-left,dy-minimum))
            target=Path(job)/'aligned-clean'/f'{record["source_frame_index"]}.png'
            target.parent.mkdir(parents=True,exist_ok=True);canvas.save(target)
            adjusted.append({**record,'refined':str(target.resolve())})
        records=adjusted
    for record in records:
        with Image.open(record['refined']) as image:
            if interval.get('assembly_scale'):
                from spritesheet import scale_frames
                image=scale_frames([image.convert('RGBA')],interval['assembly_scale'])[0]
                size=list(image.size)
            boxes.append(list(image.getchannel('A').getbbox()))
    report=dict(frames=len(records),sample_indices=data['sample_indices'],sampling=data['sampling'],
        effect_variant='clean',
        requested_seconds=data['seconds'],loop=data['motion_type']=='loop',motion_type=data['motion_type'],
        frame_durations_ms=playback_timings(data['seconds'],len(records),data['sampling']),
        frame_scale=interval['frame_scale'],original_frame_size=interval['original_frame_size'],
        crop_box=[0,0,*size],source_size=size,source_content_boxes=boxes,bottom_padding=0,
        image_edit_performed=interval['image_edit_performed'],background_profile=interval['background_profile'],
        interval_file=data['interval_file'])
    if interval.get('assembly_scale'):report['assembly_scale']=interval['assembly_scale']
    if stage_anchor is not None and not align_x:report['stage_anchor']=stage_anchor
    if interval.get('refinement_prompt'):report['refinement_prompt']=interval['refinement_prompt']
    if alignment:report.update(vertical_alignment=alignment,environment='air')
    result=finish_refined(report,records,job,Path(output)/'clean',max_side,alpha_cutoff)
    return clean(result,output)

def corrections(summary, corrections, job, output):
    from apply_corrections import apply
    return apply(summary, corrections, job, output)


def frames(video, indices, output):
    from spritesheet import extract_frames
    folder = Path(output)
    images = extract_frames(video, indices, folder)
    paths = []
    for index, image in zip(indices, images):
        path = folder/f'frame-{index}.png'
        image.save(path)
        paths.append(str(path.resolve()))
    return {'files': paths}


from interval_cleanup import run as interval_cleanup

OPERATIONS = {'segment':segment, 'interval_cleanup':interval_cleanup, 'pose_reference':pose_reference, 'image': image, 'geometry': geometry, 'video': video, 'selection': selection,
              'source': source, 'jump_segment': jump_segment, 'jump_selection': jump_selection, 'jump_finish': jump_finish, 'finish': finish, 'corrections': corrections, 'frames': frames}

REVIEWS = {'jump_segment':['coverage','effects','body_scale'],'segment':['coverage','effects','body_scale'],
           'interval_cleanup':['coverage','identity','body_scale','background','effects'],
           'jump_selection':['coverage','timing','effects','body_scale'],
           'pose_reference':['pose','identity','body_scale','background'],
           'jump_finish':['motion','alignment','identity','body_scale','background','effects'],
           'image': ['pose', 'identity', 'body_scale', 'background'],
           'geometry': ['body_scale', 'placement'],
           'selection': ['coverage', 'timing', 'effects', 'body_scale'],
           'finish': ['motion', 'identity', 'body_scale', 'background', 'effects'],
           'corrections': ['correction', 'identity', 'body_scale', 'background']}
