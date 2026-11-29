"""Write concrete ComfyUI instructions without exporting internal workflows."""
import json
from pathlib import Path
from generate import align_frames


def write_guide(plan, task_id, required, output, video=None):
    task=next(t for t in plan.config['tasks'] if t['id']==task_id)
    lines=['ComfyUI 來源影片重新生成與手動選幀', '',
           '影片：video/source.mp4（實際副檔名以封存檔為準）',
           '完整來源逐幀圖片：frames/all/frame_000000.png 起，從 0 編號；可自行檢視並重新選幀。',
           'GIF 與影格表位於 result/ 或 variants/。', '']
    if video is not None:
        from source_clock import FrameClock
        clock=FrameClock.read(video)
        lines += [f'附檔來源影片實際總影格數：{len(clock.pts)}。', '']
    found=False
    for step in task['steps']:
        record=plan.state['tasks'].get(task_id,{}).get('steps',{}).get(step['id'],{})
        if step['operation']!='video' or record.get('status')!='completed':continue
        found=True;args=plan.resolve(step['args'])
        profile=json.loads(Path(args['profile']).read_text(encoding='utf-8-sig'))
        rules=profile['generation'];frames=align_frames(args['seconds'],rules)
        job=Path(args['job'])/'job.json'
        state=json.loads(job.read_text(encoding='utf-8-sig')) if job.is_file() else {}
        frames=state.get('frames',frames);fps=state.get('fps',rules['fps'])
        values={'positive_prompt':Path(args['prompt_file']).read_text(encoding='utf-8-sig'),
                'length':frames if rules['length_unit']=='frames' else frames/fps,
                'fps':fps,'width':state.get('width',args['width']),
                'height':state.get('height',args['height']),'seed':args['seed']}
        for role,item in required.items():
            prefix=step['id']+'/'
            if role.startswith(prefix):values[role[len(prefix):]]=item['path']
        lines += ['在本次使用的 ComfyUI 影片工作流中設定：',
                  f'來源影片生成設定：{frames} 格，{fps} FPS，約 {frames/fps:g} 秒。',
                  '此為來源影片長度，與最終動畫預設播放 1 秒不同。']
        for role,value in values.items():
            if role.startswith('image_'):
                label={'image_1':'首幀','image_2':'尾幀'}.get(role,'額外參考圖 '+role)
                lines.append(label+'：'+str(value))
        for role,value in values.items():
            targets=profile.get('bindings',{}).get(role,[])
            if isinstance(targets,dict):targets=[targets]
            for target in targets:
                node=str(target['node']);info=profile['workflow'][node]
                title=info.get('_meta',{}).get('title',info.get('class_type',''))
                action='載入附檔' if role.startswith('image_') else '填入'
                lines.append(f"節點 {node}（{title}），欄位 {target['input']}：{action} {value}")
        if not args.get('image2'):
            lines.append('本次沒有尾幀；使用此工作流的單首幀模式，不另填尾幀。')
            for target in profile.get('image_2_mode',{}).get('omit_inputs',[]):
                lines.append(f"單首幀模式：取消節點 {target['node']} 的 {target['input']} 輸入連線。")
        lines += ['提示詞全文：',values['positive_prompt'],'',
                  '確認上述圖片及數值後，按 ComfyUI 的執行／Queue Prompt，等待影片輸出節點完成。','']
    if not found:
        lines += ['本次直接使用既有來源影片，沒有來源生成工作流、首尾幀與提示詞紀錄；無法提供可核實的重新生成設定。',
                  '若影片本身正常，可直接使用 frames/all 的完整圖片自行選幀。']
    Path(output).write_text('\n'.join(lines),encoding='utf-8')
    return str(Path(output).resolve())
