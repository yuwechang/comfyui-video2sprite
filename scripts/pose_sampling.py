"""Formal pose sampling adapter: automatic segment -> major poses -> transitions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from source_clock import FrameClock,total_ticks,QUANTUM_MS


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run_script(python,script,args):
    result=subprocess.run([python,str(Path(__file__).with_name(script))]+list(map(str,args)),
                          capture_output=True,text=True,encoding='utf-8',errors='replace')
    if result.returncode:raise ValueError('Pose sampling failed: '+(result.stdout+'\n'+result.stderr)[-2000:])


def combine(clock,start,end,seconds,result):
    indices=result['source_indices']
    durations=result['frame_durations_ms']
    if (not indices or indices!=sorted(set(indices)) or indices[0]!=start
            or indices[-1]!=end or sum(durations)!=total_ticks(seconds)*QUANTUM_MS):
        raise ValueError('Pose timing or interval endpoints do not match')
    return indices,dict(source_coverage_seconds=result['source_weights'],strategy='pose_transition',
        method='pose',major_indices=result['source_major_indices'],added_indices=result['source_added_indices'],
        frame_durations_ms=durations,source_timestamps_seconds=[float(clock.boundary(i)) for i in indices],
        review_required=True,manual_frame_selection=False,target_count=None)


def sample(video,start,end,output,seconds,motion_type,pose,foreground):
    if motion_type not in ('return_to_start','hold_end_pose'):
        raise ValueError('Pose sampling supports return_to_start and hold_end_pose; choose another explicit method for other types')
    if not pose or not pose.get('model'):raise ValueError('Pose sampling requires pose.model and an environment with mediapipe')
    if not foreground:raise ValueError('Pose sampling requires foreground Alpha for occlusion evidence')
    python=pose.get('python',sys.executable);model=str(Path(pose['model']).resolve())
    clock=FrameClock.read(video)
    steps=[float(clock.boundary(i+1)-clock.boundary(i)) for i in range(len(clock.pts))]
    if max(steps)-min(steps)>1e-4:raise ValueError('Pose extraction currently requires constant frame rate')
    seconds=1 if seconds is None else seconds
    root=Path(output).resolve()/'pose-analysis';root.mkdir(parents=True,exist_ok=True)
    analysis_video=video;clean_masks=None
    if 'interval_file' in foreground:
        from interval_cleanup import pose_inputs
        analysis_video,clean_masks=pose_inputs(foreground['interval_file'],video,root/'clean-input')
    # Explicit contract enables restart without silently recomputing a changed job.
    names=('pose_sampling.py','pose_reliability.py','pose_appearance.py','pose_keyframes.py','pose_transitions.py')
    contract={'video':digest(video),'model':digest(model),'start':start,'end':end,
        'seconds':seconds,'foreground':foreground,'python':python,
        'foreground_profile':digest(foreground['profile']) if foreground.get('profile') else None,
        'code':{name:digest(Path(__file__).with_name(name)) for name in names}}
    state=root/'contract.json'
    if state.exists() and json.loads(state.read_text())!=contract:
        raise ValueError('Pose sampling inputs changed; use a new output directory')
    state.write_text(json.dumps(contract,indent=2),encoding='utf-8')
    masks=Path(clean_masks) if clean_masks else Path(output).resolve()/'analysis-masks'
    metadata=masks/'analysis.json'
    available=[]
    if metadata.exists():available=json.loads(metadata.read_text())['source_indices']
    if not set(range(start,end+1)).issubset(available):
        from select_segment import features
        features(video,start,end,full_rate=True,foreground=foreground,mask_output=masks)
    keyframes=root/'keyframes';keyframe_file=keyframes/'major-poses.json'
    if not keyframe_file.exists():
        run_script(python,'pose_keyframes.py',['--video',analysis_video,'--model',model,'--start',start,
            '--end',end,'--analysis-masks',masks,'--output',keyframes])
    report=json.loads(keyframe_file.read_text())
    if not report.get('quality',{}).get('passed'):raise ValueError('Pose analysis rejected: '+str(report.get('quality')))
    transitions=root/'transition';transition_file=transitions/'report.json'
    if not transition_file.exists():
        run_script(python,'pose_transitions.py',['--video',analysis_video,'--landmarks',keyframes/'landmarks.json',
            '--keyframes',keyframe_file,'--seconds',total_ticks(seconds)*QUANTUM_MS/1000,
            '--motion-type',motion_type,'--output',transitions])
    result=json.loads(transition_file.read_text())
    if result.get('status')=='input_rejected':raise ValueError('Pose transitions rejected: '+str(result.get('quality')))
    from pose_appearance import load
    load(report['appearance_contract'],analysis_video,start,end)
    indices,sampling=combine(clock,start,end,seconds,result)
    sampling.update(pose_report=str(keyframe_file),pose_landmarks=str(keyframes/'landmarks.json'),
        pose_transition_report=str(transition_file),pose_contract=str(state),
        pose_evidence=report['appearance_contract'],reliability_policy=report['reliability_policy'])
    return indices,sampling,seconds
