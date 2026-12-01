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


def camera_alignment(selection_file,regions_file,output,max_shift=32,max_disagreement=3):
    from camera_alignment import align
    return align(selection_file,regions_file,output,max_shift,max_disagreement)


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


def geometry(image, job, output, stage='layout', side=None, standing_reference=None,
             video_profile='.local/profile.json', image_profile='.local/image-profile.json',
             preparation=None, expand_horizontal=None, expand_top=None, expand_bottom=None,
             bottom_ratio=None,background_mode=None,subject_box=None,ground_anchor=None,
             reference_geometry=None,source_coordinate_scale=None,canvas_limit=None,stage_column=None,background_profile=None):
    values = locals().copy()
    import prepare_character as p
    args = argparse.Namespace(**values, multiple_x=32, multiple_y=32)
    result = p.standing_reference(args) if stage == 'standing' else p.prepare(args)
    result['metadata_file'] = str((Path(output)/('standing.json' if stage=='standing' else 'preparation.json')).resolve())
    from review_metrics import geometry_check
    result['geometry_verification']=geometry_check(values,result)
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
              count=None, quality='compact', source_overview=None,
              indices=None, frame_durations_ms=None, source_checks=None,foreground=None,sampling_method='novelty',
              source_timing=False,pose=None,interval_file=None):
    from spritesheet import extract_frames
    from frame_sampling import sample_video
    candidate=None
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
    elif start is None and end is None:
        from select_segment import select
        candidate = select(video,motion_type,count,foreground=foreground,
                           mask_output=Path(output)/'analysis-masks' if foreground else None)
        save(Path(output)/'candidate.json',candidate)
        if candidate['status'] != 'selected':
            raise ValueError('No clear interval; inspect original source '+str(Path(video).resolve()))
        start,end = candidate['start'],candidate['end']
    if indices is None:
        if sampling_method=='pose':
            if count is not None:raise ValueError('Pose sampling computes its own frame count')
            from pose_sampling import sample
            indices,sampling,seconds=sample(video,start,end,output,seconds,motion_type,pose,foreground)
        else:
            indices,sampling = sample_video(video,start,end,count,motion_type,motion_type=='loop',
                seconds=seconds,quality=quality,foreground=foreground,
                sampling_method=sampling_method)
        if sampling_method=='pose':
            from equal_playback import build
            # Pose transition sampling has already supplied source-based motion
            # supplements and timing. Do not replace it with appearance scoring.
            sampling['source_timing_ms']=sampling['frame_durations_ms']
            indices,playback=build(indices,sampling['source_coverage_seconds'],seconds)
            sampling.update(playback)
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
    if candidate:
        result.update({key:candidate[key] for key in ('analysis_metadata','analysis_masks') if key in candidate})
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
                   rise_count=8, fall_count=8, scale=1, source_overview=None, source_checks=None, interval_file=None, fall_start=None):
    from spritesheet import sample_indices,extract_frames
    from airborne import validate_roi
    fall_start = apex if fall_start is None else fall_start
    if not 0 <= rise_start < apex <= fall_start < fall_end:
        raise ValueError('Require rise_start < apex <= fall_start < fall_end')
    phase_sampling = None
    if interval_file:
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
    else:
        rise = sample_indices(rise_start, apex, rise_count, False)
        fall = sample_indices(fall_start, fall_end, fall_count, False)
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


def jump_finish(selection_file, image_profile, prompt_file, job, output, effects_present,
                remove_effects_prompt_file=None, max_side=None, alpha_cutoff=8,background_profile=None,refine_required=True,stage_anchor=None):
    from PIL import Image
    from airborne import create_reference
    from airborne_pipeline import selected_finish,split_jump
    if type(effects_present) is not bool:
        raise ValueError('Provide reviewed effects flag')
    if effects_present and remove_effects_prompt_file:
        prompt_file = remove_effects_prompt_file
    data = read(selection_file);images = []
    for path in data['selected_frames']:
        with Image.open(path) as image:images.append(image.convert('RGBA'))
    reference = images[data['sample_indices'].index(data['apex'])]
    if data.get('raw_apex'):
        with Image.open(data['raw_apex']) as raw:reference = raw.convert('RGBA')
    profile = create_reference(reference,data['roi'],Path(output)/'airborne-reference',data['scale'])
    joint_output = Path(job)/'joint-result'
    if data.get('phase_sampling'):
        joint_selection = Path(job)/'joint-selection.json'
        # Joint assembly establishes geometry; each phase supplies its own playback.
        seconds = max(data['rise_seconds'] + data['fall_seconds'], len(data['sample_indices']) * .02)
        save(joint_selection, {**data, 'seconds': seconds, 'motion_type': 'hold_end_pose', 'sampling': {}})
        result = finish(joint_selection, image_profile, None, job, joint_output,
                        effects_present, max_side=max_side, alpha_cutoff=alpha_cutoff,
                        reference_profile=profile, background_profile=background_profile,
                        refine_required=False, stage_anchor=stage_anchor)
    else:
        result = selected_finish(data['video'],data['sample_indices'],reference.convert('RGB'),data['roi'],
            job,joint_output,image_profile,prompt_file,data['rise_seconds']+data['fall_seconds'],
            scale=data['scale'],max_side=max_side,motion_type='hold_end_pose',selected_frames=images,
            alpha_cutoff=alpha_cutoff,remove_effects_prompt_file=None,
            background_profile=background_profile,refine_required=refine_required)
        result = clean(result,joint_output)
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


def finish(selection_file, image_profile, prompt_file, job, output, effects_present,
           remove_effects_prompt_file=None, max_side=None, alpha_cutoff=8, reference_profile=None,
           overrides=None,background_profile=None,refine_required=True,stage_anchor=None):
    from PIL import Image
    from finish_animation import finish_prepared_variants
    from spritesheet import prepare_frames
    if type(effects_present) is not bool:
        raise ValueError('effects_present must be the reviewed selected-frame boolean')
    if effects_present and remove_effects_prompt_file:
        prompt_file = remove_effects_prompt_file
    data = read(selection_file)
    if data.get('interval_file'):
        from interval_cleanup import load
        from finish_animation import finish_refined
        from spritesheet import playback_timings
        interval=load(data['interval_file'],data['video'])
        mapping={r['source_frame_index']:r for r in interval['records']}
        records=[mapping[i] for i in data['sample_indices']]
        size=interval['size'];boxes=[]
        alignment=None
        if reference_profile:
            if data.get('camera_alignment'):raise ValueError('Do not combine camera and waist alignment')
            from airborne import load_reference,align_selected
            from spritesheet import extract_frames
            reference,roi=load_reference(reference_profile)
            raw=extract_frames(data['video'],data['sample_indices'],Path(job)/'alignment-source')
            _,alignment=align_selected(raw,data['sample_indices'],reference,roi,Path(job)/'alignment',overrides)
            shifts=[r['dy'] for r in alignment['matches']];minimum=min(shifts)
            size=[size[0],size[1]+max(shifts)-minimum]
            adjusted=[]
            for record,dy in zip(records,shifts):
                with Image.open(record['refined']) as image:
                    canvas=Image.new('RGBA',tuple(size));canvas.paste(image,(0,dy-minimum))
                target=Path(job)/'aligned-clean'/f'{record["source_frame_index"]}.png'
                target.parent.mkdir(parents=True,exist_ok=True);canvas.save(target)
                adjusted.append({**record,'refined':str(target.resolve())})
            records=adjusted
        if data.get('camera_alignment'):
            records=[{**record,'refined':path} for record,path in zip(records,data['selected_frames'])]
            with Image.open(records[0]['refined']) as image:size=list(image.size)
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
        if stage_anchor is not None:report['stage_anchor']=stage_anchor
        if interval.get('refinement_prompt'):report['refinement_prompt']=interval['refinement_prompt']
        if data.get('camera_alignment'):report['camera_alignment']=data['camera_alignment']
        if alignment:report.update(vertical_alignment=alignment,environment='air')
        result=finish_refined(report,records,job,Path(output)/'clean',max_side,alpha_cutoff)
        return clean(result,output)
    images = []
    for path in data['selected_frames']:
        with Image.open(path) as image:
            images.append(image.convert('RGBA'))
    if reference_profile:
        if data.get('camera_alignment'):
            raise ValueError('Do not combine background camera registration with waist alignment')
        from airborne import load_reference
        from airborne_pipeline import selected_finish
        reference,roi = load_reference(reference_profile)
        result = selected_finish(data['video'],data['sample_indices'],reference,roi,job,output,
            image_profile,prompt_file,data['seconds'],scale=data['scale'],max_side=max_side,
            motion_type=data['motion_type'],overrides=overrides,selected_frames=images,
            sampling=data['sampling'],alpha_cutoff=alpha_cutoff,
            remove_effects_prompt_file=None,
            background_profile=background_profile,refine_required=refine_required)
        return clean(result,output)
    prepared = prepare_frames(images,data['sample_indices'],Path(job)/'shared',None,
        data['seconds'],data['motion_type']=='loop',scale=data['scale'],motion_type=data['motion_type'],
        sampling=data['sampling'])
    if data.get('camera_alignment'):prepared['camera_alignment']=data['camera_alignment']
    return finish_prepared_variants(prepared,image_profile,prompt_file,
             None,job,output,max_side,alpha_cutoff,background_profile,refine_required)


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

OPERATIONS = {'segment':segment, 'interval_cleanup':interval_cleanup, 'camera_alignment':camera_alignment, 'pose_reference':pose_reference, 'image': image, 'geometry': geometry, 'video': video, 'selection': selection,
              'source': source, 'jump_segment': jump_segment, 'jump_selection': jump_selection, 'jump_finish': jump_finish, 'finish': finish, 'corrections': corrections, 'frames': frames}

REVIEWS = {'jump_segment':['coverage','effects','body_scale'],'segment':['coverage','effects','body_scale'],
           'interval_cleanup':['coverage','identity','body_scale','background','effects'],
           'jump_selection':['coverage','timing','effects','body_scale'],
           'camera_alignment':['alignment','coverage','body_scale'],
           'pose_reference':['pose','identity','body_scale','background'],
           'jump_finish':['motion','alignment','identity','body_scale','background','effects'],
           'image': ['pose', 'identity', 'body_scale', 'background'],
           'geometry': ['body_scale', 'placement'],
           'selection': ['coverage', 'timing', 'effects', 'body_scale'],
           'finish': ['motion', 'identity', 'body_scale', 'background', 'effects'],
           'corrections': ['correction', 'identity', 'body_scale', 'background']}
