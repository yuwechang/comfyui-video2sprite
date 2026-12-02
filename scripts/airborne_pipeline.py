"""Create the rise and fall assets from the shared, aligned jump frames."""
import json
from pathlib import Path

from PIL import Image

from finish_animation import variant_summary
from generate import save
from spritesheet import finish, pack


def split_jump(result, rise, fall, apex, job, output, rise_seconds, fall_seconds, profile, joint_summary, phase_sampling=None):
    """Reuse joint processed pixels for both phases, including corrected shared cut points."""
    job, output = Path(job), Path(output)
    indices = result['sample_indices']
    paired = 'variants' in result
    joint_variants = result['variants'] if paired else {None: result}
    results = {}
    from spritesheet import playback_timings
    for name, selected, seconds in (('rise', rise, rise_seconds), ('fall', fall, fall_seconds)):
        sampling = phase_sampling[name] if phase_sampling else {'strategy': 'uniform', 'phase': name}
        from equal_playback import from_sequence
        _, timing = from_sequence(selected, seconds)
        sampling = {**sampling, **timing}
        durations = playback_timings(seconds, len(selected), sampling)
        orders = [indices.index(i) for i in selected]
        phase_variants = {}
        for variant, joint in joint_variants.items():
            images = []
            for order in orders:
                with Image.open(joint['final_frames'][order]) as im:
                    images.append(im.convert('RGBA'))
            sheet, columns, rows = pack(images)
            stage = job / variant if variant else job
            stage.mkdir(parents=True, exist_ok=True)
            sheet_path = stage/(name+'-sheet.png')
            sheet.save(sheet_path)
            report = dict(joint)
            report.update(frames=len(selected), sample_indices=selected, requested_seconds=seconds,
                      duration_ms=sum(durations),
                      frame_durations_ms=durations,
                      columns=columns, rows=rows, loop=False, motion_type='hold_end_pose',
                      shared_apex_source_index=apex if rise[-1] == fall[0] else None,
                      rise_end_source_index=rise[-1], fall_start_source_index=fall[0],
                      shared_crop_source_indices=indices,
                      sampling=sampling)
            for field in ('cropped_frames', 'final_frames', 'refinement'):
                if field not in joint:continue
                report[field] = [joint[field][i] for i in orders]
            # Within each variant, both phases share the same processed cut point.
            report['vertical_alignment'] = dict(joint['vertical_alignment'])
            report['vertical_alignment']['matches'] = [joint['vertical_alignment']['matches'][i] for i in orders]
            destination = output / name / variant if variant else output / name
            phase_variants[variant] = finish(sheet_path, report, destination)
        results[name] = variant_summary(phase_variants, output / name) if paired else phase_variants[None]
    summary = {'rise': results['rise'], 'fall': results['fall'], 'airborne_reference': str(Path(profile).resolve()),
               'joint_summary': str(Path(joint_summary).resolve()),
               'split': dict(rise=rise, fall=fall, apex=apex, rise_seconds=rise_seconds, fall_seconds=fall_seconds)}
    if phase_sampling:summary['split']['phase_sampling'] = phase_sampling
    reference = Path(json.loads(Path(profile).read_text(encoding='utf-8-sig'))['reference_image'])
    summary['reference_image'] = str((reference if reference.is_absolute() else Path(profile).parent/reference).resolve())
    save(output/'jump.json', summary)
    return summary
