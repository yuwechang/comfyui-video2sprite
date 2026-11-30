"""Compose a character on a deterministic wall/floor stage with fixed ground units."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

MAX_CANVAS = (3840, 2160)
STAGE_ASPECT = 40 / 27
STAGE_COLUMNS = {'left': 1 / 4, 'center': 1 / 2, 'right': 3 / 4}
WALL=(104,102,104)
FLOOR=(80,78,80)


def plate(size,ground_y,wall_offset):
    boundary=ground_y-wall_offset
    if not 0<boundary<ground_y<=size[1]:raise ValueError('Stage boundary must be above the sole contact line and inside the canvas')
    image=Image.new('RGB',size,WALL)
    image.paste(FLOOR,(0,boundary,size[0],size[1]))
    return image,boundary


def prepare(args,prior=None):
    from prepare_character import transparent_subject
    from generate import save
    digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    source=Path(args.image).resolve()
    if prior:
        if prior.get('background_mode')!='stage':raise ValueError('Expected a fixed-stage preparation')
        if digest(source) not in (prior['source_sha256'],prior['prepared_sha256']):raise ValueError('Image differs from stage preparation')
        source=Path(prior['source_image'])
        if digest(source)!=prior['source_sha256']:raise ValueError('Recorded stage source changed')
    shared_path=getattr(args,'reference_geometry',None) or (prior or {}).get('reference_geometry')
    shared=json.loads(Path(shared_path).read_text(encoding='utf-8-sig')) if shared_path else None
    if shared and (shared.get('background_mode')!='stage' or shared.get('reference_geometry')):
        raise ValueError('Use the canonical fixed-stage reference geometry')
    baseline = shared or prior
    if any(getattr(args, name, None) is not None for name in (
            'expand_horizontal', 'expand_top', 'expand_bottom', 'bottom_ratio')):
        raise ValueError('Stage uses fixed proportional margins')
    requested_limit = getattr(args, 'canvas_limit', None)
    requested_column = getattr(args, 'stage_column', None)
    limit = tuple(requested_limit or (baseline or {}).get('canvas_limit', MAX_CANVAS))
    column = requested_column or (baseline or {}).get('stage_column', 'center')
    if len(limit) != 2 or any(type(v) is not int or not 16 <= v <= maximum
                              for v, maximum in zip(limit, MAX_CANVAS)):
        raise ValueError('Stage canvas limit must fit within 3840x2160')
    if column not in STAGE_COLUMNS:
        raise ValueError('Stage column must be left, center or right')
    if baseline and (list(limit) != baseline['canvas_limit'] or column != baseline['stage_column']):
        raise ValueError('Shared stage canvas limit and column must match the reference')
    with Image.open(source) as im:original=im.convert('RGBA')
    anchor=getattr(args,'ground_anchor',None) or (prior or {}).get('ground_anchor')
    if anchor is None:raise ValueError('Fixed stage requires the reviewed shoe-sole ground_anchor in source pixels')
    ax,ay=anchor
    if not 0<=ax<original.width or not 0<ay<=original.height:raise ValueError('Invalid stage sole anchor')
    image=original;alpha_file=None
    if not transparent_subject(image):
        profile=getattr(args,'background_profile',None)
        if not profile:raise ValueError('Opaque stage input requires background_profile for character-only extraction')
        from background_removal import remove_background
        alpha_file=remove_background(profile,source,Path(args.job)/'stage-alpha')['file']
        with Image.open(alpha_file) as im:image=im.convert('RGBA')
    if not transparent_subject(image):raise ValueError('Stage input has no usable character Alpha')
    box=image.getchannel('A').point(lambda v:255 if v>=16 else 0).getbbox()
    coordinate = getattr(args, 'source_coordinate_scale', None)
    if coordinate is None:
        coordinate = (prior or {}).get('source_coordinate_scale', 1)
    if shared and original.size != tuple(shared['source_size']) and getattr(args, 'source_coordinate_scale', None) is None and not prior:
        raise ValueError('Different source canvas requires explicit source_coordinate_scale')
    if type(coordinate) not in (int, float) or not math.isfinite(coordinate) or coordinate <= 0:
        raise ValueError('Invalid source coordinate scale')
    if baseline:
        geometry = baseline['geometry']
        factor = geometry['generation_scale'] / coordinate
    else:
        character_height = ay - box[1]
        if character_height <= 0:
            raise ValueError('Sole anchor must be below the character top')
        height = min(limit[1], math.floor(limit[0] / STAGE_ASPECT),
                     max(16, math.ceil(character_height * 8 / 5)))
        width = min(limit[0], round(height * STAGE_ASPECT))
        top = round(height / 4)
        bottom = round(height / 8)
        anchor_x = round(width * STAGE_COLUMNS[column])
        factor = min(1, (height - bottom - top) / character_height,
                     anchor_x / max(1, ax - box[0]),
                     (width - anchor_x) / max(1, box[2] - ax))
        geometry = dict(width=width, height=height, source_side=character_height,
                        generation_scale=factor, restore_scale=args.side / (character_height * factor),
                        margins=dict(top=top, bottom=bottom), anchor_x=anchor_x)
    scaled_size = tuple(max(1, round(v * factor)) for v in image.size)
    scaled = image if scaled_size == image.size else image.resize(scaled_size, Image.Resampling.LANCZOS)
    sx, sy = scaled.width / image.width, scaled.height / image.height
    ground = geometry['height'] - geometry['margins']['bottom']
    dx = round(geometry['anchor_x'] - ax * sx)
    dy = round(ground - ay * sy)
    placed = (math.floor(box[0] * sx + dx), round(box[1] * sy + dy),
              math.ceil(box[2] * sx + dx), math.ceil(box[3] * sy + dy))
    if (placed[0] < 0 or placed[1] < geometry['margins']['top']
            or placed[2] > geometry['width'] or placed[3] > geometry['height']):
        raise ValueError('Character would be clipped; increase left/right or upper stage space')
    subject=Image.new('RGBA',(geometry['width'],geometry['height']));subject.alpha_composite(scaled,(dx,dy))
    pixel_offset = round(geometry['height'] / 16)
    background,boundary=plate(subject.size,ground,pixel_offset)
    from keyframe_background import contact_shadow
    shadow=contact_shadow(subject.getchannel('A'))
    canvas=Image.composite(Image.new('RGB',subject.size),background,shadow).convert('RGBA');canvas.alpha_composite(subject)
    output=Path(args.output);output.mkdir(parents=True,exist_ok=True)
    target=output/'prepared.png';canvas.convert('RGB').save(target)
    bgpath=output/'background.png';background.save(bgpath)
    subjectpath=output/'subject.png';subject.save(subjectpath)
    report=dict(background_mode='stage',source_image=str(source),source_sha256=digest(source),source_size=list(original.size),
        source_coordinate_scale=coordinate,ground_anchor=list(anchor),prepared=str(target.resolve()),prepared_sha256=digest(target),
        geometry=geometry,restore_scale=geometry['restore_scale'],background_rgb=list(WALL),
        canvas_limit=list(limit), stage_column=column,
        stage=dict(ground_y=ground, boundary_y=boundary, wall_rgb=list(WALL), floor_rgb=list(FLOOR)),
        placement=dict(offset=[dx,dy],factor=factor,placed_bbox=list(placed),anchor=[ax*sx+dx,ay*sy+dy]),
        subject=str(subjectpath.resolve()),background=str(bgpath.resolve()))
    if shared_path:report.update(reference_geometry=str(Path(shared_path).resolve()),reference_geometry_sha256=digest(shared_path))
    if alpha_file:report['alpha_source']=str(alpha_file)
    save(output/'preparation.json',report)
    return report

def reposition(image, preparation, column, output):
    """Reuse the prepared stage and move only its character layer."""
    from job_contract import file_digest
    from keyframe_background import contact_shadow

    if column not in STAGE_COLUMNS:
        raise ValueError('Stage column must be left, center or right')
    metadata = json.loads(Path(preparation).read_text(encoding='utf-8'))
    if file_digest(image) != metadata['prepared_sha256']:
        raise ValueError('Stage column requires the prepared stance as the first frame')
    with Image.open(metadata['subject']) as source:
        subject = source.convert('RGBA')
    with Image.open(metadata['background']) as source:
        background = source.convert('RGB')
    target_x = round(subject.width * STAGE_COLUMNS[column])
    dx = target_x - metadata['geometry']['anchor_x']
    bounds = subject.getchannel('A').getbbox()
    if bounds[0] + dx < 0 or bounds[2] + dx > subject.width:
        raise ValueError('Character cannot fit at the requested stage column')
    anchor = 0.5 if column == 'center' else target_x / subject.width
    if not dx:
        return str(image), anchor
    moved = Image.new('RGBA', subject.size)
    moved.paste(subject, (dx, 0))
    shadow = contact_shadow(moved.getchannel('A'))
    canvas = Image.composite(Image.new('RGB', moved.size), background, shadow).convert('RGBA')
    canvas.alpha_composite(moved)
    path = Path(output) / 'first-frame.png'
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert('RGB').save(path)
    return str(path.resolve()), anchor
