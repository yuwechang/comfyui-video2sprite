"""Prepare a character on the fixed wall and floor stage."""
import argparse
import json
from pathlib import Path

def visible_mask(image):
    # Small alpha noise from image decoders is not part of the visible silhouette.
    return image.convert('RGBA').getchannel('A').point(lambda a: 255 if a >= 16 else 0)


def transparent_subject(image):
    alpha = image.convert('RGBA').getchannel('A')
    histogram = alpha.histogram()
    return sum(histogram[:16]) > image.width * image.height * .005 and visible_mask(image).getbbox() is not None


def prepare(args):
    from stage_background import prepare as prepare_stage
    previous = getattr(args, 'preparation', None)
    if not previous:
        sidecar = Path(args.image).parent / 'preparation.json'
        previous = sidecar if sidecar.exists() else None
    prior = json.loads(Path(previous).read_text(encoding='utf-8')) if previous else None
    return prepare_stage(args, prior)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('image','job','output'):
        parser.add_argument('--'+name, required=True)
    parser.add_argument('--side', type=int, required=True)
    parser.add_argument('--canvas-limit', type=int, nargs=2)
    parser.add_argument('--stage-column', choices=('left','center','right'))
    parser.add_argument('--background-profile')
    parser.add_argument('--ground-anchor', type=float, nargs=2)
    parser.add_argument('--preparation')
    parser.add_argument('--reference-geometry')
    parser.add_argument('--source-coordinate-scale', type=float)
    print(json.dumps(prepare(parser.parse_args()), ensure_ascii=False))


if __name__ == '__main__':
    main()
