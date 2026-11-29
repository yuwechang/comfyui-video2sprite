"""Extract pose landmarks and select major poses for the production pipeline."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import numpy as np
from pose_reliability import (JOINTS,input_quality,confidence_weights,weighted_smooth,
                              EvidenceMetric,POLICY)


def pose_distance(a,b):
    return np.linalg.norm(a-b,axis=-1).mean(axis=-1)


def recursive_knee(poses,times,weights=None,appearance=None):
    """Hierarchical largest-error splitting; automatic error/complexity knee."""
    metric=EvidenceMetric(poses,weights,appearance) if weights is not None else None
    def interval(a,b):
        if b<=a+1:return (0,None)
        t=(times[a+1:b]-times[a])/(times[b]-times[a])
        prediction=poses[a]+t[:,None,None]*(poses[b]-poses[a])
        errors=(pose_distance(poses[a+1:b],prediction) if metric is None else
                metric.interpolation(a,b,np.arange(a+1,b),t))
        return float(errors.max()),a+1+int(np.argmax(errors))
    indices=[0,len(poses)-1];states=[]
    while True:
        candidates=[(interval(a,b),a,b) for a,b in zip(indices,indices[1:])]
        best=max(candidates,key=lambda row:row[0][0])
        error,i=best[0];states.append({'indices':indices.copy(),'max_error':error})
        if i is None or error<=1e-12:break
        indices=sorted(indices+[i])
    initial=states[0]['max_error']
    if initial<=1e-12:return states[0]['indices'],states
    for state in states:
        complexity=(len(state['indices'])-2)/max(len(poses)-2,1)
        state['knee_score']=1-state['max_error']/initial-complexity
    chosen=max(states,key=lambda state:(state['knee_score'],-len(state['indices'])))
    return chosen['indices'],states


def select_major(poses,times,weights=None,appearance=None):
    filtered=weighted_smooth(poses,weights) if weights is not None else np.asarray([
        np.mean(poses[max(0,i-1):min(len(poses),i+2)],axis=0) for i in range(len(poses))])
    indices,trace=recursive_knee(filtered,times,weights,appearance)
    return {'major':{'indices':indices,'count':len(indices),'trace':trace}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--video',required=True);parser.add_argument('--model',required=True)
    parser.add_argument('--start',type=int,required=True);parser.add_argument('--end',type=int,required=True)
    parser.add_argument('--output',required=True)
    parser.add_argument('--analysis-masks',help='Existing original-size RGB/Alpha analysis masks for occlusion evidence')
    args=parser.parse_args();folder=Path(args.output).resolve();folder.mkdir(parents=True,exist_ok=True)
    signature={'video_sha256':hashlib.sha256(Path(args.video).read_bytes()).hexdigest(),
        'model_sha256':hashlib.sha256(Path(args.model).read_bytes()).hexdigest(),
        'start':args.start,'end':args.end,'joints':JOINTS}
    cache=folder/'landmarks.json';started=time.perf_counter()
    if cache.exists():
        data=json.loads(cache.read_text())
        if json.dumps(data['signature'],sort_keys=True)!=json.dumps(signature,sort_keys=True):
            raise ValueError('Pose cache inputs changed')
    else:
        import mediapipe as mp
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
            '-show_entries','stream=width,height,avg_frame_rate','-of','json',args.video]))['streams'][0]
        width,height=info['width'],info['height'];p,q=map(int,info['avg_frame_rate'].split('/'));fps=p/q
        command=['ffmpeg','-v','error','-i',args.video,'-vf',
            f'select=between(n\\,{args.start}\\,{args.end})','-fps_mode','vfr','-f','rawvideo','-pix_fmt','rgb24','-']
        rows=[];visibility=[];missing=[]
        options=vision.PoseLandmarkerOptions(base_options=python.BaseOptions(model_asset_path=args.model),
            running_mode=vision.RunningMode.VIDEO,num_poses=1)
        with vision.PoseLandmarker.create_from_options(options) as model,subprocess.Popen(command,stdout=subprocess.PIPE) as process:
            index=args.start
            while raw:=process.stdout.read(width*height*3):
                image=np.frombuffer(raw,dtype=np.uint8).reshape(height,width,3).copy()
                result=model.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=image),round(index/fps*1000))
                if not result.pose_landmarks:missing.append(index)
                else:
                    landmarks=result.pose_landmarks[0]
                    rows.append([[landmarks[j].x*width,landmarks[j].y*height] for j in JOINTS])
                    visibility.append([landmarks[j].visibility for j in JOINTS])
                index+=1
            if process.wait()!=0:raise ValueError('Video decode failed')
        if missing:raise ValueError('Automatic pose extraction failed at frames '+str(missing))
        data={'signature':signature,'positions':rows,'visibility':visibility,
              'times':[(args.start+i)/fps for i in range(len(rows))]}
        cache.write_text(json.dumps(data),encoding='utf-8')
    positions=np.asarray(data['positions']);visibility=np.asarray(data['visibility'])
    if len(positions)!=args.end-args.start+1:raise ValueError('Incomplete pose sequence')
    appearance=None;appearance_contract=None
    if args.analysis_masks:
        from pose_appearance import extract
        appearance,appearance_contract=extract(args.video,args.analysis_masks,args.start,args.end,folder/'appearance.npz')
    quality=input_quality(positions,visibility,args.start,args.end,appearance)
    if not quality['passed']:
        report={'status':'input_rejected','quality':quality,'source_signature':signature}
        (folder/'major-poses.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(json.dumps({'status':'input_rejected','quality':quality}));return
    # One constant scale retains global movement and natural height changes.
    left_shoulder=JOINTS.index(11);left_hip=JOINTS.index(23)
    right_shoulder=JOINTS.index(12);right_hip=JOINTS.index(24)
    shoulders=(positions[:,left_shoulder]+positions[:,right_shoulder])/2
    hips=(positions[:,left_hip]+positions[:,right_hip])/2
    torso_reliable=(visibility[:,[JOINTS.index(j) for j in (11,12,23,24)]]>=.5).all(axis=1)
    scale_source='reliable_torso'
    if torso_reliable.any():scale=float(np.median(np.linalg.norm(shoulders-hips,axis=-1)[torso_reliable]))
    else:
        spans=[float(np.linalg.norm(np.ptp(row[v>=.5],axis=0)))
               for row,v in zip(positions,visibility) if (v>=.5).sum()>=2]
        spans=[span for span in spans if span>0]
        scale=float(np.median(spans)) if spans else 1.0
        scale_source='visible_joint_extent' if spans else 'appearance_only'
    if scale<=0:raise ValueError('Invalid pose scale')
    report=select_major(positions/scale,np.asarray(data['times']),confidence_weights(visibility),appearance)
    report.update(quality=quality,reliability_policy=POLICY,common_scale=scale,scale_source=scale_source,
                  appearance_contract=appearance_contract,
                  method='recursive_automatic_knee')
    report.update(source_start=args.start,source_end=args.end,pose_extraction_seconds=time.perf_counter()-started,
        min_visibility=float(visibility.min()),low_visibility_fraction=float((visibility<.5).mean()),
        per_joint_min_visibility={str(j):float(visibility[:,i].min()) for i,j in enumerate(JOINTS)},
        manual_frame_selection=False,source_signature=signature)
    report['major']['source_indices']=[args.start+i for i in report['major']['indices']]
    (folder/'major-poses.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'report':str(folder/'major-poses.json'),'low_visibility_fraction':report['low_visibility_fraction'],
        'major_indices':report['major']['source_indices']}))


if __name__=='__main__':main()
