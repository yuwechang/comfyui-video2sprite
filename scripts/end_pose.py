"""Prepare a reviewed end pose and a fresh video attempt in the existing plan."""
import copy
import json
from pathlib import Path
from PIL import Image
from task_inputs import render
from pose_reference import prepare


def prepare_end_pose(plan, task_id, values):
    attempt=values['attempt'];plan.identifier(attempt)
    config=copy.deepcopy(plan.config)
    task=next(t for t in config['tasks'] if t['id']==task_id)
    selection=next((s for s in task['steps'] if s['operation']=='selection'),None)
    if not selection or selection['args'].get('motion_type')!='hold_end_pose':
        raise ValueError('End-pose recovery requires hold_end_pose')
    video=next(s for s in task['steps'] if s['operation']=='video')
    args=plan.resolve(video['args'])
    profile=json.loads(Path(args['profile']).read_text(encoding='utf-8-sig'))
    if not profile.get('bindings',{}).get('image_2'):
        raise ValueError('Video workflow must support a second image as the end frame')
    index=task['steps'].index(video);old=task['steps'][index:]
    records=plan.state['tasks'].get(task_id,{}).get('steps',{})
    if any(records.get(s['id'],{}).get('status') in ('running','repairing') for s in old):
        raise ValueError('Wait for active stages before preparing an end pose')
    if any(s['operation']=='package' and records.get(s['id'],{}).get('status')=='completed' for s in old):
        raise ValueError('Delivered tasks require a new animation task')
    ids={s['id']:s['id']+'-'+attempt for s in old}
    pose_id='end-pose-'+attempt
    if pose_id in records or any(s['id']==pose_id for s in task['steps']):
        raise ValueError('Use a new end-pose attempt name')
    dependents={task_id}
    while True:
        expanded=dependents|{t['id'] for t in config['tasks'] if dependents.intersection(t.get('depends_on',[]))}
        if expanded==dependents:break
        dependents=expanded
    for identifier in dependents-{task_id}:
        if plan.state['tasks'].get(identifier,{}).get('steps'):
            raise ValueError('A dependent task has started; use a new animation task')
    root=plan.workspace/'work/end-poses'/task_id/attempt
    if root.exists():raise ValueError('Use a new end-pose attempt directory')
    first_frame = records.get(video['id'], {}).get('result', {}).get('effective_first_frame', args['image'])
    if first_frame == args['image'] and args.get('stage_preparation') and args.get('stage_column'):
        from stage_background import reposition
        first_frame, _ = reposition(first_frame, args['stage_preparation'], args['stage_column'], root/'stage-input')
    with Image.open(first_frame) as image:size=list(image.size)
    def rewrite(value,key=None):
        if isinstance(value,dict):
            result={k:rewrite(v,k) for k,v in value.items()}
            if value.get('from','').startswith(task_id+'.'):
                stage=value['from'].split('.',1)[1]
                if stage in ids:result['from']=task_id+'.'+ids[stage]
            return result
        if isinstance(value,list):return [rewrite(v) for v in value]
        if key in ('job','output') and isinstance(value,str):return value+'-'+attempt
        return value
    for step in old:
        step['id']=ids[step['id']];step['args']=rewrite(step['args'])
    video['args']['image2']={'from':task_id+'.'+pose_id,'key':'file'}
    pose={'id':pose_id,'operation':'pose_reference','args':{
        'manifest':str(root/'pose/manifest.json'),'canvas_size':size}}
    task['steps'].insert(index,pose)
    # Other tasks may refer to the regenerated video/finish; keep data references current.
    for other in config['tasks']:
        if other['id']!=task_id:
            for step in other['steps']:
                def refs(value):
                    if isinstance(value,list):return [refs(v) for v in value]
                    if not isinstance(value,dict):return value
                    result={k:refs(v) for k,v in value.items()}
                    if value.get('from','').startswith(task_id+'.'):
                        stage=value['from'].split('.',1)[1]
                        if stage in ids:result['from']=task_id+'.'+ids[stage]
                    return result
                step['args']=refs(step['args'])
    text=render(values['prompt']);root.mkdir(parents=True, exist_ok=True)
    prompt=root/'prompt.txt';prompt.write_text(text,encoding='utf-8')
    request=prepare(first_frame,prompt,root/'pose')
    previous={name:records[name] for name in ids if name in records}
    (root/'previous-attempt.json').write_text(json.dumps(previous,ensure_ascii=False,indent=2),encoding='utf-8')
    state=copy.deepcopy(plan.state)
    current=state['tasks'].setdefault(task_id,{'steps':{},'assets':{}})
    for name in ids:current['steps'].pop(name,None)
    current['status']='pending'
    # Superseded job files remain in the workspace; only the active plan changes.
    plan.config=config;plan.state=state
    from generate import save
    save(plan.path,config);plan.persist()
    return {**request,'prompt_text':text,'task':task_id,'stage':pose_id,
            'canvas_size':size,'video_stage':video['id'],'job':str(root/'pose'),
            'instruction':'Generate the end pose on the same canvas, accept it, then run and review the pose before video generation.'}
