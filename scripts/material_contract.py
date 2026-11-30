"""Require only actual video-generation images in the user delivery."""
from pathlib import Path
from job_contract import file_digest


def requirements(plan, task_id, inventory, files):
    indexed={str(Path(item['path']).resolve()):item for item in inventory.values()}
    archived={str(Path(path).resolve()):name for name,path in files.items()}
    needed={}
    task=next(t for t in plan.config['tasks'] if t['id']==task_id)
    for step in task['steps']:
        record=plan.state['tasks'].get(task_id,{}).get('steps',{}).get(step['id'],{})
        if step['operation']!='video' or record.get('status')!='completed':continue
        args=plan.resolve(step['args'])
        result = record.get('result', {})
        normalized = result.get('keyframe_background')
        first_frame = result.get('effective_first_frame', args.get('image'))
        images=(normalized['images'] if normalized else
                [path for path in (first_frame, args.get('image2')) if path]+(args.get('extra_images') or []))
        for i,value in enumerate(images):
            path=str(Path(value).resolve());role=step['id']+'/image_'+str(i+1)
            if path not in indexed or path not in archived:raise ValueError('Missing registered material role: '+role)
            digest=file_digest(path)
            if indexed[path]['sha256']!=digest:raise ValueError('Material changed: '+role)
            needed[role]={'path':archived[path],'sha256':digest}
    return needed
