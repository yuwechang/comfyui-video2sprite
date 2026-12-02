"""Create analysis-only subject masks locally, with an explicit execution device."""
import json
from pathlib import Path
from PIL import Image


class WorkflowMask:
    """Generate analysis masks with the same built-in ComfyUI alpha profile."""
    def __init__(self,profile,job):
        config=json.loads(Path(profile).read_text(encoding='utf-8-sig'))
        if config.get('output_mode')!='mask':raise ValueError('Analysis requires a mask-output profile')
        self.profile=str(Path(profile).resolve());self.job=Path(job);self.index=0;self.source_index=None
        self.metadata={'provider':'comfyui','profile':self.profile}

    def mask(self,image):
        from process_image import process
        folder=self.job/f'{(self.index if self.source_index is None else self.source_index):04d}';folder.mkdir(parents=True,exist_ok=True)
        source=folder/'input.png';image.convert('RGB').save(source)
        result=process(self.profile,source,None,folder/'mask-job')
        with Image.open(result['file']) as output:
            if output.size!=image.size:raise ValueError('Analysis mask changed source dimensions')
            mask=output.convert('L')
        if mask.getextrema()[0]!=0 or mask.getextrema()[1]<128:
            raise ValueError('Analysis mask is opaque or empty')
        self.index+=1
        return mask
