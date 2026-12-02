"""Offer explicit geometry/background candidates; contact meaning requires review."""
import argparse
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw
from generate import save
from image_features import main_component,row_background_mask

def propose(image_path):
    with Image.open(image_path) as image:
        original=image.size;factor=min(1,320/max(original))
        image=image.convert('RGBA').resize(tuple(max(1,round(v*factor)) for v in original))
    alpha=image.getchannel('A')
    foreground=alpha.point(lambda v:255 if v>=16 else 0) if alpha.getextrema()[0]<255 else main_component(row_background_mask(image))
    box=foreground.getbbox()
    if box is None:return {'status':'needs_input','reason':'No distinct foreground candidate'}
    w,h=image.size;x0,y0,x1,y1=box
    bbox=[math.floor(x0/factor),math.floor(y0/factor),min(original[0],math.ceil(x1/factor)),min(original[1],math.ceil(y1/factor))]
    bottom=[x for y in range(max(y0,y1-max(1,(y1-y0)//20)),y1) for x in range(x0,x1) if foreground.getpixel((x,y))]
    return {'status':'candidate','image':str(Path(image_path).resolve()),'source_size':list(original),
        'subject_box':bbox,'ground_anchor':[round((min(bottom)+max(bottom))/2/factor,2),bbox[3]],
        'checks':{'touches_edge':x0==0 or y0==0 or x1==w or y1==h,
                  'foreground_area_fraction':round(sum(1 for v in foreground.tobytes() if v)/(w*h),4)},
        'requires_confirmation':True,
        'reason':'Foreground extent and lowest visible region are candidates, not proof of shoe contact; inspect shadows, effects and detached parts'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image',required=True)
    parser.add_argument('--output',required=True);args=parser.parse_args()
    result=propose(args.image)
    if result['status']=='candidate':
        with Image.open(args.image) as im:preview=im.convert('RGB')
        draw=ImageDraw.Draw(preview)
        draw.rectangle(result['subject_box'],outline='yellow',width=2)
        x,y=result['ground_anchor'];draw.ellipse((x-5,y-5,x+5,y+5),fill='red')
        target=Path(args.output).with_suffix('.png');target.parent.mkdir(parents=True,exist_ok=True)
        preview.save(target);result['preview']=str(target.resolve())
    save(args.output,result);print(json.dumps(result))

if __name__=='__main__':main()
