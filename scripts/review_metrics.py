"""Numerical review aids; never infer identity, correct action or effect removal."""
import math
from statistics import median
from PIL import Image, ImageChops, ImageStat
from image_features import main_component


def geometry_check(arguments, result):
    with Image.open(arguments['image']) as im:original=im.convert('RGBA')
    from stage_background import plate
    from keyframe_background import contact_shadow
    if result.get('alpha_source'):
        return {'passed':False,'reason':'New Alpha extraction requires visual edge and contact review',
                'scope':'Check mask quality, sole anchor and character proportions before continuing'}
    geometry=result['geometry'];stage=result['stage'];placement=result['placement']
    size=tuple(max(1,round(v*placement['factor'])) for v in original.size)
    scaled=original.resize(size,Image.Resampling.LANCZOS)
    subject=Image.new('RGBA',(geometry['width'],geometry['height']))
    subject.alpha_composite(scaled,tuple(placement['offset']))
    background,boundary=plate(subject.size,stage['ground_y'],round(geometry['height'] / 16))
    expected=Image.composite(Image.new('RGB',subject.size),background,contact_shadow(subject.getchannel('A'))).convert('RGBA')
    expected.alpha_composite(subject)
    with Image.open(result['prepared']) as im:actual=im.convert('RGBA')
    same=(actual.size==expected.size and actual.tobytes()==expected.tobytes()
          and boundary==stage['boundary_y']
          and geometry['margins']['top']==round(geometry['height']/4)
          and geometry['margins']['bottom']==round(geometry['height']/8)
          and stage['ground_y']==geometry['height']-geometry['margins']['bottom']
          and abs(placement['anchor'][1]-stage['ground_y'])<=.500001)
    return {'passed':same,'reason':'Exact fixed-stage placement and background transform' if same else 'Stage transform mismatch',
            'scope':'Pixel geometry only; shoe contact meaning and body proportions require reviewed inputs'}

def foreground(image, alpha=False):
    image=image.convert('RGBA')
    if alpha:
        return image.getchannel('A').point(lambda a:255 if a>=16 else 0)
    rgb=image.convert('RGB');w,h=rgb.size
    corners=[rgb.getpixel(p) for p in ((0,0),(w-1,0),(0,h-1),(w-1,h-1))]
    bg=tuple(round(median(p[c] for p in corners)) for c in range(3))
    channels=ImageChops.difference(rgb,Image.new('RGB',rgb.size,bg)).split()
    return ImageChops.lighter(ImageChops.lighter(channels[0],channels[1]),channels[2]).point(
        lambda v:255 if v>32 else 0)


def compare_pair(source, refined):
    """Same-coordinate coarse silhouette checks, independent of final crop sizes."""
    if source.size!=refined.size:
        return {'flags':['size_changed'],'source_size':list(source.size),'refined_size':list(refined.size)}
    factor=min(1,128/max(source.size))
    size=tuple(max(1,round(v*factor)) for v in source.size)
    masks=[main_component(foreground(im.resize(size,Image.Resampling.BILINEAR),alpha))
           for im,alpha in ((source,False),(refined,True))]
    boxes=[m.getbbox() for m in masks]
    if any(b is None for b in boxes):return {'flags':['empty_subject'],'boxes':boxes}
    a,b=boxes
    ratio=lambda v,w:v/max(w,1)
    shift=math.hypot((a[0]+a[2]-b[0]-b[2])/2,(a[1]+a[3]-b[1]-b[3])/2)/max(1,math.hypot(a[2]-a[0],a[3]-a[1]))
    intersection=sum(ImageStat.Stat(ImageChops.darker(*masks)).sum)
    union=sum(ImageStat.Stat(ImageChops.lighter(*masks)).sum)
    overlap=intersection/max(1,union)
    area=[sum(ImageStat.Stat(m).sum) for m in masks]
    area_ratio=ratio(area[1],area[0]);height_ratio=ratio(b[3]-b[1],a[3]-a[1])
    flags=[]
    if shift>.12:flags.append('position_change')
    if not .80<=height_ratio<=1.20:flags.append('height_change')
    if not .65<=area_ratio<=1.50:flags.append('silhouette_area_change')
    if overlap<.55:flags.append('low_silhouette_overlap')
    return {'flags':flags,'center_shift':round(shift,4),'height_ratio':round(height_ratio,4),
            'area_ratio':round(area_ratio,4),'silhouette_iou':round(overlap,4),
            'interpretation':'Review hints only; connected effects or low contrast may affect measurements'}


def refinement_checks(report):
    """List source images and suspicious changes from cleanup."""
    entries=[]
    records=report.get('refinement',[])
    representatives={0,len(records)//2,len(records)-1}
    for item in records:
        with Image.open(item['input']) as im:source=im.convert('RGBA')
        with Image.open(item['refined']) as im:refined=im.convert('RGBA')
        padding=item.get('padding',[0,0])
        unpadded=(source.width-padding[0],source.height-padding[1])
        if any(padding) and unpadded==refined.size:
            source=source.crop((0,0,*unpadded))
        metrics=compare_pair(source,refined)
        index=item['source_frame_index']
        entries.append({'source_index':index,**metrics,'source':item['input'],'refined':item['refined']})
    return {'frames':entries,'suspect_indices':[e['source_index'] for e in entries if e['flags']],
            'representative_orders':sorted(representatives) if records else [],
            'semantic_status':'requires_visual_review'}
