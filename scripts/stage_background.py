"""Compose a character on a deterministic wall/floor stage with fixed ground units."""
import hashlib
import json
import math
from pathlib import Path
from PIL import Image

DEFAULT_GROUND_MARGIN=40
DEFAULT_WALL_OFFSET=26
WALL=(104,102,104)
FLOOR=(80,78,80)


def plate(size,ground_y,wall_offset):
    boundary=ground_y-wall_offset
    if not 0<boundary<ground_y<=size[1]:raise ValueError('Stage boundary must be above the sole contact line and inside the canvas')
    image=Image.new('RGB',size,WALL)
    image.paste(FLOOR,(0,boundary,size[0],size[1]))
    return image,boundary


def prepare(args,prior=None):
    from prepare_character import generation_layout,transparent_subject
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
    settings=(shared or prior or {}).get('stage',{})
    def setting(name,default):
        value=getattr(args,name,None)
        if value is not None and settings and value!=settings[name]:raise ValueError('Shared stage ground settings cannot change per pose')
        value=settings.get(name,default) if value is None else value
        if type(value) not in (int,float) or not math.isfinite(value) or value<=0:raise ValueError('Stage distances must be finite and positive')
        return value
    margin=setting('ground_margin',DEFAULT_GROUND_MARGIN);offset=setting('wall_offset',DEFAULT_WALL_OFFSET)
    if getattr(args,'expand_bottom',None) not in (None,0) or getattr(args,'bottom_ratio',None) is not None:
        raise ValueError('Fixed stage uses ground_margin; bottom expansion and character-relative bottom_ratio are not allowed')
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
    source_side=(shared or prior or {}).get('geometry',{}).get('source_side',max(original.size))
    coordinate=getattr(args,'source_coordinate_scale',None)
    if coordinate is None:coordinate=(prior or {}).get('source_coordinate_scale',1)
    if shared and original.size!=tuple(shared['source_size']) and getattr(args,'source_coordinate_scale',None) is None and not prior:
        raise ValueError('Different source canvas requires explicit source_coordinate_scale')
    if type(coordinate) not in (int,float) or not math.isfinite(coordinate) or coordinate<=0:raise ValueError('Invalid source coordinate scale')
    previous=(prior or {}).get('geometry',{})
    levels={name:(getattr(args,name,None) if getattr(args,name,None) is not None else previous.get(name,0)) for name in ('expand_horizontal','expand_top')}
    rules=json.loads(Path(args.video_profile).read_text(encoding='utf-8-sig'))['generation'] if getattr(args,'video_profile',None) else {}
    geometry=generation_layout(args.side,source_side,rules.get('width_multiple',args.multiple_x),rules.get('height_multiple',args.multiple_y),max_pixels=rules.get('max_pixels',1000000),ground_margin=margin,**levels)
    factor=geometry['side']/source_side/coordinate
    scaled=image.resize(tuple(max(1,round(v*factor)) for v in image.size),Image.Resampling.LANCZOS)
    sx,sy=scaled.width/image.width,scaled.height/image.height
    ground=geometry['height']-geometry['margins']['bottom']
    dx=round(geometry['width']/2-ax*sx);dy=round(ground-ay*sy)
    placed=(math.floor(box[0]*sx)+dx,math.floor(box[1]*sy)+dy,math.ceil(box[2]*sx)+dx,math.ceil(box[3]*sy)+dy)
    if min(placed[:2])<0 or placed[2]>geometry['width'] or placed[3]>geometry['height']:
        raise ValueError('Character would be clipped; increase left/right or upper stage space')
    subject=Image.new('RGBA',(geometry['width'],geometry['height']));subject.alpha_composite(scaled,(dx,dy))
    pixel_offset=max(1,round(offset*geometry['generation_scale']))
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
        stage=dict(ground_margin=margin,wall_offset=offset,ground_y=ground,boundary_y=boundary,wall_rgb=list(WALL),floor_rgb=list(FLOOR),units='fixed output-scale pixels; independent of character side'),
        placement=dict(offset=[dx,dy],factor=factor,placed_bbox=list(placed),anchor=[ax*sx+dx,ay*sy+dy]),
        subject=str(subjectpath.resolve()),background=str(bgpath.resolve()))
    if shared_path:report.update(reference_geometry=str(Path(shared_path).resolve()),reference_geometry_sha256=digest(shared_path))
    if alpha_file:report['alpha_source']=str(alpha_file)
    save(output/'preparation.json',report)
    return report
