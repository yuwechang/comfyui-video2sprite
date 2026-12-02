"""Sample a selected video interval, pack fixed cells, and preview the final sheet."""
import json
import math
from pathlib import Path
import subprocess
import tempfile
from PIL import Image


def pack(frames, background=None):
    size = frames[0].size
    if any(frame.size != size for frame in frames):
        raise ValueError('All cell sizes must match')
    count = len(frames)
    columns = count if count <= 6 else math.ceil(count / 2) if count <= 12 else 6
    rows = math.ceil(count / columns)
    fill = tuple(background) + (255,) if background is not None else (0, 0, 0, 0)
    sheet = Image.new('RGBA', (columns * size[0], rows * size[1]), fill)
    for i, frame in enumerate(frames):
        sheet.paste(frame, ((i % columns) * size[0], (i // columns) * size[1]))
    return sheet, columns, rows


def timings(seconds, count):
    from frame_sampling import weighted_timings
    return weighted_timings(seconds, [1] * count)


def gif_frame(frame):
    transparent = frame.getchannel('A').point(lambda alpha: 255 if alpha < 128 else 0)
    rgb = frame.convert('RGB')
    rgb.paste((0, 0, 0), mask=transparent)
    indexed = rgb.quantize(colors=255, dither=Image.Dither.NONE)
    indexed.putpalette(indexed.getpalette()[:765] + [0, 0, 0])
    indexed.paste(255, mask=transparent)
    indexed.info['transparency'] = 255
    return indexed


def common_crop(boxes, video_width):
    if not boxes or video_width <= 0:
        raise ValueError('Need foreground boxes and a positive video width')
    left = min(box[0] for box in boxes)
    top = min(box[1] for box in boxes)
    right = max(box[2] for box in boxes)
    bottom = max(box[3] for box in boxes)
    centre = video_width / 2
    radius = max(centre - left, right - centre)
    return [math.floor(centre - radius), top, math.ceil(centre + radius), bottom]


def scale_frames(frames, scale):
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('Frame scale must be finite and positive')
    size = frames[0].size
    if any(frame.size != size for frame in frames):
        raise ValueError('Selected frames have different dimensions')
    target = tuple(max(1, round(value*scale)) for value in size)
    return [frame.resize(target, Image.Resampling.LANCZOS) if target != size else frame.copy()
            for frame in frames]


def extract_frames(video, indices, folder):
    if not indices or indices != sorted(set(indices)) or any(type(i) is not int or i < 0 for i in indices):
        raise ValueError('Frame indices must be sorted unique nonnegative integers')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    selection = '+'.join(f'eq(n\\,{index})' for index in indices)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', str(video),
                        '-vf', 'select=' + selection, '-fps_mode', 'vfr',
                        str(Path(tmp) / '%06d.png')], check=True)
        paths = sorted(Path(tmp).glob('*.png'))
        if len(paths) != len(indices):
            raise ValueError('Video did not contain every requested frame')
        frames = []
        for path in paths:
            with Image.open(path) as source:
                frames.append(source.convert('RGBA'))
    return frames


def playback_timings(seconds, count, sampling=None):
    if sampling and 'playback' in sampling:
        from equal_playback import validate
        durations=sampling['frame_durations_ms']
        validate(sampling['playback'],durations)
        if len(durations)!=count or not math.isclose(sampling['playback']['seconds'],seconds):
            raise ValueError('Frame durations differ from equal playback')
        return durations
    if sampling and 'frame_durations_ms' in sampling:
        from source_clock import total_ticks, QUANTUM_MS
        durations = sampling['frame_durations_ms']
        if (len(durations) != count or any(type(d) is not int or d < QUANTUM_MS or d % QUANTUM_MS for d in durations)
                or sum(durations) != total_ticks(seconds) * QUANTUM_MS):
            raise ValueError('Frame durations must match selected frames and requested total')
        return durations
    return timings(seconds, count)


def finish(processed_sheet, report, output):
    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    width, height, columns = report['cell_width'], report['cell_height'], report['columns']
    with Image.open(processed_sheet) as source:
        if source.size != (width * columns, height * report['rows']):
            raise ValueError(f'Image workflow changed sheet dimensions to {source.size}')
        if 'A' not in source.getbands() or source.getchannel('A').getextrema()[0] == 255:
            raise ValueError('Image output does not contain transparent pixels')
        sheet = source.convert('RGBA')
    padding = report.get('bottom_padding', 0)
    if padding:
        for i in range(report['frames']):
            x, bottom = (i % columns) * width, (i // columns + 1) * height
            sheet.paste((0, 0, 0, 0), (x, bottom - padding, x + width, bottom))
    for i in range(report['frames'], columns * report['rows']):
        sheet.paste((0, 0, 0, 0), ((i % columns) * width, (i // columns) * height,
                                 (i % columns + 1) * width, (i // columns + 1) * height))
    frames = [sheet.crop(((i % columns) * width, (i // columns) * height,
                          (i % columns + 1) * width, (i // columns + 1) * height))
              for i in range(report['frames'])]
    for i, frame in enumerate(frames):
        low, high = frame.getchannel('A').getextrema()
        if low == 255 or high == 0:
            raise ValueError(f'Cell {i} is opaque or empty; inspect image result')
    sheet_path, gif_path = folder / 'spritesheet.png', folder / 'preview.gif'
    sheet.save(sheet_path)
    preview = [gif_frame(frame) for frame in frames]
    durations = report.get('frame_durations_ms')
    if durations is None:
        durations = timings(report['requested_seconds'], len(frames))
    playback=report.get('sampling',{}).get('playback')
    if playback:
        from equal_playback import validate
        validate(playback,durations)
    else:
        from source_clock import total_ticks, QUANTUM_MS
        if (len(durations) != len(frames) or any(type(d) is not int or d < QUANTUM_MS or d % QUANTUM_MS for d in durations)
                or sum(durations) != total_ticks(report['requested_seconds']) * QUANTUM_MS):
            raise ValueError('Frame durations must match frame count and requested total on the 20 ms grid')
    from equal_playback import presentation
    preview,preview_durations=presentation(preview,durations,playback)
    preview[0].save(gif_path, save_all=True, append_images=preview[1:],
                    duration=preview_durations, disposal=2, transparency=255,
                    background=255, optimize=False, loop=0)
    with Image.open(gif_path) as gif:
        if gif.info.get('loop') != 0:
            raise ValueError('GIF preview must repeat indefinitely')
        actual_duration = 0
        for i in range(gif.n_frames):
            gif.seek(i)
            actual_duration += gif.info['duration']
            if gif.convert('RGBA').getchannel('A').getextrema()[0] != 0:
                raise ValueError('GIF frame has no transparent background')
        if actual_duration != sum(durations) or gif.size != (width, height):
            raise ValueError('GIF verification failed')
    result = {**report, 'frame_durations_ms': durations, 'duration_ms': sum(durations),
              'sheet': str(sheet_path.resolve()), 'preview': str(gif_path.resolve()),
              'verified': {'dimensions': True, 'cell_alpha': True, 'gif_transparency': True,
                           'gif_duration_ms': actual_duration}}
    if 'playback' in report.get('sampling', {}):
        result['playback'] = report['sampling']['playback']
    (folder / 'animation.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result
