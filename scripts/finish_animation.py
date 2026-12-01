"""Sample, refine each cropped frame, crop transparent results and pack previews."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
from PIL import Image
from process_image import process
from spritesheet import prepare, finish, common_crop, pack, scale_frames
from generate import save
from job_contract import guard_inputs

EFFECT_VARIANTS = ('with_effects', 'without_effects')


def variant_summary(variants, output):
    """Persist paired delivery reports only after both variants are complete."""
    if set(variants) not in ({'clean'}, set(EFFECT_VARIANTS)):
        raise ValueError('Use clean only, or both effect variants')
    order = ['clean'] if set(variants) == {'clean'} else list(EFFECT_VARIANTS)
    first = variants[order[0]]
    for report in variants.values():
        for field in ('sample_indices', 'frame_durations_ms', 'motion_type', 'frame_scale', 'playback'):
            if report.get(field) != first.get(field):
                raise ValueError(f'Effect variants differ in {field}')
    result = {'variants': variants, 'display_order': order,
              'sample_indices': first['sample_indices'],
              'frame_durations_ms': first['frame_durations_ms'],
              'duration_ms': first['duration_ms']}
    save(Path(output) / 'variants.json', result)
    return result


def finish_variants(video, max_side, image_profile, prompt_file, remove_effects_prompt_file,
                    job, output, count, start, end, seconds, loop, tolerance=32, scale=1,
                    motion_type=None, alpha_cutoff=8, quality='compact',
                    background_profile=None):
    guard_inputs(job, {'video': video, 'profile': image_profile, 'keep': prompt_file,
                       'remove': remove_effects_prompt_file,'background_profile':background_profile},
                 dict(count=count, start=start, end=end, seconds=seconds, loop=loop,
                      tolerance=tolerance, scale=scale, motion_type=motion_type,
                      quality=quality))
    report = prepare(video, Path(job) / 'shared', None, count, start, end, seconds, loop,
                     tolerance, scale, motion_type, quality)
    return finish_prepared_variants(report, image_profile, prompt_file, remove_effects_prompt_file,
                                    job, output, max_side, alpha_cutoff,background_profile)


def finish_prepared_variants(report, image_profile, prompt_file, remove_effects_prompt_file,
                             job, output, max_side=None, alpha_cutoff=8, background_profile=None,refine_required=True):
    """Branch immutable selected source frames, never an already refined variant."""
    validate_alpha_cutoff(alpha_cutoff)
    if type(refine_required) is not bool:raise ValueError('refine_required must be a reviewed boolean')
    if not refine_required and (not background_profile or remove_effects_prompt_file):
        raise ValueError('Skipping Refine requires background_profile and no effect-editing branch')
    if max_side is not None and max_side < 2:
        raise ValueError('Target maximum side must be at least 2 pixels')
    prompts = (dict(zip(EFFECT_VARIANTS, (prompt_file, remove_effects_prompt_file)))
               if remove_effects_prompt_file else {'clean': prompt_file})
    for path in prompts.values():
        if refine_required and (not path or not Path(path).read_text(encoding='utf-8-sig').strip()):
            raise ValueError('Refine requires a nonempty prompt')
    shared = copy.deepcopy(report)
    contract = {'selection': shared,
                'profile': hashlib.sha256(Path(image_profile).read_bytes()).hexdigest(),
                'prompts': {name: Path(path).read_text(encoding='utf-8-sig') if refine_required else None for name, path in prompts.items()}}
    contract = json.loads(json.dumps(contract))
    if background_profile:
        contract['background_profile']=hashlib.sha256(Path(background_profile).read_bytes()).hexdigest()
    contract['refine_required']=refine_required
    contract_path = Path(job) / 'variants-job.json'
    if contract_path.exists() and json.loads(contract_path.read_text(encoding='utf-8')) != contract:
        raise ValueError('Variant job inputs changed; use a new job directory')
    save(contract_path, contract)
    save(Path(job) / 'shared-selection.json', shared)
    (Path(output) / 'variants.json').unlink(missing_ok=True)
    variants = {}
    for name, path in prompts.items():
        prepared = copy.deepcopy(shared)
        prepared['effect_variant'] = name
        variants[name] = finish_prepared(prepared, image_profile, path,
                                         Path(job) / name, Path(output) / name,
                                         max_side, alpha_cutoff, background_profile,refine_required)
    return variant_summary(variants, output)


def finish_action(video, max_side, image_profile, prompt_file, job, output,
                  count, start, end, seconds, loop, tolerance=32, scale=1, motion_type=None,
                  alpha_cutoff=8, quality='compact',background_profile=None):
    validate_alpha_cutoff(alpha_cutoff)
    guard_inputs(job, {'video': video, 'profile': image_profile, 'prompt': prompt_file,'background_profile':background_profile},
                 dict(count=count, start=start, end=end, seconds=seconds, loop=loop,
                      tolerance=tolerance, scale=scale, motion_type=motion_type,
                      quality=quality))
    # The optional size cap belongs to the final transparent crop, not the input.
    report = prepare(video, job, None, count, start, end, seconds, loop, tolerance, scale, motion_type,
                     quality)
    return finish_prepared(report, image_profile, prompt_file, job, output, max_side, alpha_cutoff,background_profile)


def finish_prepared(report, image_profile, prompt_file, job, output, max_side=None, alpha_cutoff=8,
                    background_profile=None,refine_required=True):
    """Refine only explicitly prepared selected frames; independent of their source pipeline."""
    records = refine_frames(report, image_profile, prompt_file, job, background_profile, refine_required)
    return finish_refined(report, records, job, output, max_side, alpha_cutoff)


def erode_alpha(frame):
    from PIL import ImageFilter
    frame.putalpha(frame.getchannel('A').filter(ImageFilter.MinFilter(3)))
    return frame


def refine_frames(report, image_profile, prompt_file, job, background_profile=None,
                  refine_required=True, alpha_erosion=False):
    """Process a complete image sequence without selecting frames or assigning playback time."""
    if type(refine_required) is not bool or (not refine_required and not background_profile):
        raise ValueError('Skipping Refine requires a reviewed boolean and background_profile')
    prompt_snapshot = Path(job) / 'refine-prompt.txt'
    prompt = None
    if refine_required:
        prompt = Path(prompt_file).read_text(encoding='utf-8-sig')
        prompt_snapshot.parent.mkdir(parents=True, exist_ok=True)
        if prompt_snapshot.exists() and prompt_snapshot.read_text(encoding='utf-8') != prompt:
            raise ValueError('Refinement prompt changed; use a new job directory')
        prompt_snapshot.write_text(prompt, encoding='utf-8')
    profile = json.loads(Path(image_profile).read_text(encoding='utf-8'))
    alignment = profile.get('input_alignment', {'width': 1, 'height': 1})
    multiples = [alignment[dimension] for dimension in ('width', 'height')]
    if any(type(value) is not int or value <= 0 for value in multiples):
        raise ValueError('Image input alignment must be positive integers')
    records = []
    for i, path in enumerate(report['cropped_frames']):
        frame_job = Path(job) / 'refine' / f'{i:03d}'
        frame_job.mkdir(parents=True, exist_ok=True)
        with Image.open(path) as source:
            size = source.size
            padded_size = tuple(math.ceil(v / m) * m for v, m in zip(size, multiples))
            canvas = Image.new('RGB', padded_size, tuple(report['frame_backgrounds'][i]))
            canvas.paste(source.convert('RGB'), (0, 0))
            image_input = frame_job / 'input.png'
            canvas.save(image_input)
        processed = (process(image_profile, image_input, prompt, frame_job / 'image-job', track_timing=True)
                     if refine_required else {'file':str(image_input)})
        refinement_file=processed['file']
        if background_profile:
            from background_removal import remove_background
            processed=remove_background(background_profile,refinement_file,frame_job/'background-job')
        with Image.open(processed['file']) as source:
            if source.size != padded_size:
                raise ValueError(f'Frame {i}: image workflow changed dimensions to {source.size}')
            if 'A' not in source.getbands():
                raise ValueError(f'Frame {i}: image output has no alpha channel')
            frame = source.convert('RGBA').crop((0, 0, *size))
        if alpha_erosion:
            erode_alpha(frame)
        low, high = frame.getchannel('A').getextrema()
        if low != 0 or high < 128:
            raise ValueError(f'Frame {i}: image output lacks transparent background or visible content')
        target = frame_job / 'refined.png'
        frame.save(target)
        records.append({'source_frame_index': report['sample_indices'][i],
                        'input': str(image_input.resolve()), 'refined': str(target.resolve()),
                        'padding': [padded_size[0]-size[0], padded_size[1]-size[1]]})
        if background_profile:
            records[-1]['before_background_removal']=str(Path(refinement_file).resolve())
            records[-1]['background_job']=str((frame_job/'background-job'/'job.json').resolve())
    report['image_edit_performed']=refine_required
    if refine_required:report['refinement_prompt'] = str(prompt_snapshot.resolve())
    if background_profile:report['background_profile']=str(Path(background_profile).resolve())
    return records


def finish_refined(report, records, job, output, max_side=None, alpha_cutoff=8):
    """Rebuild delivery from accepted refinement records without submitting images."""
    report = copy.deepcopy(report)
    refined = []
    for record in records:
        with Image.open(record['refined']) as image:
            refined.append(image.convert('RGBA'))
    if report.get('assembly_scale'):
        refined=scale_frames(refined,report['assembly_scale'])
    stage_anchor = report.get('stage_anchor')
    frames, crop = crop_refined(refined, max_side, alpha_cutoff, stage_anchor)
    final_paths = []
    for i, frame in enumerate(frames):
        target = Path(job) / 'final-frames' / f'{i:03d}.png'
        target.parent.mkdir(parents=True, exist_ok=True)
        frame.save(target)
        final_paths.append(str(target.resolve()))
    sheet, columns, rows = pack(frames)
    target = Path(job) / 'refined-sheet.png'
    sheet.save(target)
    first_crop = report.get('first_crop') or {key: report[key] for key in
                  ('crop_box', 'source_size', 'source_content_boxes', 'bottom_padding')}
    first_crop.setdefault('scale', report.get('scale', 1))
    report.update({'first_crop': first_crop,
                   'refinement': records, 'final_frames': final_paths,
                   'refined_crop': crop, 'cell_width': frames[0].width,
                   'cell_height': frames[0].height, 'columns': columns, 'rows': rows,
                   'bottom_padding': 1, 'target_max_side': max_side})
    alignment = report.get('vertical_alignment')
    point = alignment['reference_point_aligned'] if alignment else report.get('camera_alignment',{}).get('reference_origin_aligned',[0,0])
    report['anchor_type'] = 'waist' if alignment else 'source_origin'
    report['anchor_px'] = [((point[a] * report.get('frame_scale', 1) - first_crop['crop_box'][a])
                            * first_crop['scale'] - crop['crop_box'][a]) * crop['scale']
                           for a in (0, 1)]
    if stage_anchor is not None:
        report['stage_horizontal_shift_px'] = round(crop['source_size'][0] / 2) - crop['horizontal_anchor']
        if not alignment:
            report['anchor_type'] = 'stage_ground'
            report['anchor_px'][0] = frames[0].width / 2
            report['anchor_px'][1] += (report['original_frame_size'][1] * 7 / 8
                                       * report.get('frame_scale', 1) * first_crop['scale'] * crop['scale'])
    report['delivery_scale'] = report.get('frame_scale', 1) * first_crop['scale'] * crop['scale']
    save(Path(job) / 'selection.json', report)
    return finish(target, report, output)


def validate_alpha_cutoff(cutoff):
    if type(cutoff) is not int or not 0 <= cutoff <= 255:
        raise ValueError('Alpha cutoff must be an integer from 0 to 255')


def clean_alpha(frame, cutoff):
    validate_alpha_cutoff(cutoff)
    if 'A' not in frame.getbands():
        raise ValueError('Refined frame has no alpha channel')
    result = frame.convert('RGBA')
    result.putalpha(result.getchannel('A').point(lambda value: 0 if value < cutoff else value))
    return result


def crop_refined(frames, max_side=None, alpha_cutoff=8, stage_anchor=None):
    validate_alpha_cutoff(alpha_cutoff)
    if not frames or any(frame.size != frames[0].size for frame in frames):
        raise ValueError('Refined frames must have matching dimensions')
    if max_side is not None and max_side < 2:
        raise ValueError('Target maximum side must be at least 2 pixels')
    frames = [clean_alpha(frame, alpha_cutoff) for frame in frames]
    boxes = [frame.getchannel('A').getbbox() for frame in frames]
    if any(box is None for box in boxes):
        raise ValueError('Refined frame is empty')
    rect = common_crop(boxes, frames[0].width)
    anchor = None
    if stage_anchor is not None:
        if not 0 <= stage_anchor <= 1:
            raise ValueError('Stage anchor must be inside the source width')
        anchor = round(frames[0].width * stage_anchor)
        radius = max(max(anchor - box[0], box[2] - anchor) for box in boxes)
        # Crop around the saved pivot on a transparent virtual canvas.
        rect[0], rect[2] = anchor - radius, anchor + radius
    cropped = [frame.crop(rect) for frame in frames]
    width, height = cropped[0].size
    factor = min(1, max_side / width, (max_side-1) / height) if max_side is not None else 1
    cropped = scale_frames(cropped, factor)
    # Rounding must not exceed an explicit final size cap.
    if max_side is not None and (cropped[0].width > max_side or cropped[0].height >= max_side):
        size = (min(cropped[0].width, max_side), min(cropped[0].height, max_side-1))
        cropped = [frame.resize(size, Image.Resampling.LANCZOS) for frame in cropped]
    # Resampling can create tiny alpha values again; enforce the same rule in delivery.
    cropped = [clean_alpha(frame, alpha_cutoff) for frame in cropped]
    result = []
    for frame in cropped:
        cell = Image.new('RGBA', (frame.width, frame.height+1))
        cell.paste(frame, (0, 0))
        result.append(cell)
    return result, {'source_size': list(frames[0].size), 'alpha_boxes': [list(b) for b in boxes],
                    'crop_box': rect, 'scale': factor, 'bottom_padding': 1,
                    'alpha_cutoff': alpha_cutoff, 'horizontal_anchor': anchor}



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('--image-profile', required=True)
    parser.add_argument('--background-profile',default='.local/background-profile.json')
    parser.add_argument('--output', required=True)
    parser.add_argument('--job', required=True)
    parser.add_argument('--prompt-file', required=True)
    parser.add_argument('--remove-effects-prompt-file',
                        help='Produce both variants; --prompt-file preserves effects, this prompt removes them')
    parser.add_argument('--max-side', type=int, help='Optional cap on the final cropped cell')
    parser.add_argument('--scale', type=float, default=1, help='Uniform frame scale before common crop')
    parser.add_argument('--background-tolerance', type=int, default=32)
    parser.add_argument('--alpha-cutoff', type=int, default=8,
                        help='Clear alpha below this value before final crop (0 disables; default 8)')
    parser.add_argument('--count', type=int, help='Explicit sample count for typed motions')
    parser.add_argument('--quality', choices=('compact', 'balanced', 'smooth'), default='compact')
    parser.add_argument('--start', type=int)
    parser.add_argument('--end', type=int)
    parser.add_argument('--motion-type', choices=('loop','return_to_start','hold_end_pose'))
    parser.add_argument('--seconds', type=float, required=True)
    parser.add_argument('--loop', action='store_true',
                        help='Use loop sampling for manual intervals without --motion-type; GIF always repeats')
    args = parser.parse_args()
    try:
        options = (args.job, args.output, args.count, args.start, args.end,
                   args.seconds, args.loop, args.background_tolerance, args.scale,
                   args.motion_type, args.alpha_cutoff, args.quality,args.background_profile)
        if args.remove_effects_prompt_file:
            result = finish_variants(args.video, args.max_side, args.image_profile, args.prompt_file,
                                     args.remove_effects_prompt_file, *options)
            print(json.dumps({'variants': {name: str((Path(args.output) / name / 'animation.json').resolve())
                                           for name in EFFECT_VARIANTS},
                              'summary': str((Path(args.output) / 'variants.json').resolve())}))
        else:
            result = finish_action(args.video, args.max_side, args.image_profile, args.prompt_file, *options)
            print(json.dumps({key: result[key] for key in
                          ('frames', 'cell_width', 'cell_height', 'columns', 'rows', 'sheet', 'preview', 'verified')},
                         ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({'error': str(exc), 'job': args.job}, ensure_ascii=False))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
