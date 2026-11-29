import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from execution_plan import Plan
from pose_reference import accept

class EndPoseTests(unittest.TestCase):
 def fixture(self,root,support=True):
  Image.new('RGB',(48,32),'white').save(root/'first.png');(root/'prompt.txt').write_text('move')
  (root/'profile.json').write_text(json.dumps({'bindings':{'image_2':[{'node':'2','input':'image'}]} if support else {}}))
  video=dict(profile=str(root/'profile.json'),image=str(root/'first.png'),prompt_file=str(root/'prompt.txt'),job=str(root/'old-video'),width=48,height=32,seconds=3,seed=1)
  config={'workspace':str(root),'tasks':[{'id':'action','effect_type':'none','steps':[
   {'id':'video','operation':'video','args':video},
   {'id':'selection','operation':'selection','args':{'video':{'from':'action.video','key':'videos.0.path'},'output':str(root/'old-selection'),'motion_type':'hold_end_pose','seconds':1}}]}]}
  path=root/'plan.json';path.write_text(json.dumps(config));plan=Plan(path)
  plan.state['tasks']={'action':{'status':'needs_attention','assets':{},'steps':{'video':{'status':'completed','result':{'failed_clip':'original'}},'selection':{'status':'review_failed','result':{'reason':'wrong ending'}}}}}
  plan.persist();return plan
 def test_failed_source_gets_reviewed_tail_and_fresh_video_without_overwriting(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);plan=self.fixture(root)
   request=plan.prepare_end_pose('action',{'attempt':'tail1','prompt':{'text':'ending pose, same canvas and scale'}})
   self.assertEqual(request['canvas_size'],[48,32])
   config=json.loads(plan.path.read_text());steps=config['tasks'][0]['steps']
   self.assertEqual([s['id'] for s in steps],['end-pose-tail1','video-tail1','selection-tail1'])
   self.assertEqual(steps[1]['args']['image2'],{'from':'action.end-pose-tail1','key':'file'})
   self.assertEqual(steps[1]['args']['job'],str(root/'old-video')+'-tail1')
   self.assertEqual(steps[2]['args']['video']['from'],'action.video-tail1')
   previous=json.loads((Path(request['job']).parent/'previous-attempt.json').read_text())
   self.assertEqual(previous['selection']['status'],'review_failed')
   result=accept(request['job'],root/'first.png')
   with patch.dict('execution_plan.OPERATIONS',video=lambda **kw:self.fail('Video ran before tail review')):
    status=plan.run();self.assertEqual(status['requests'][0]['stage'],'end-pose-tail1')
   decision=root/'review.json';decision.write_text(json.dumps({'items':{name:{'status':'pass','reason':'fixture reviewed','evidence':result['file']} for name in ('pose','identity','body_scale','background')}}))
   plan.review('action','end-pose-tail1',decision)
   calls=[]
   def generated(**kw):calls.append(kw);return {'videos':[{'path':str(root/'first.png')}]}
   with patch.dict('execution_plan.OPERATIONS',video=generated):plan.run()
   self.assertEqual(calls[0]['image2'],result['file'])
 def test_unavailable_tail_binding_leaves_plan_unchanged(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);plan=self.fixture(root,False);before=plan.path.read_bytes()
   with self.assertRaisesRegex(ValueError,'second image'):
    plan.prepare_end_pose('action',{'attempt':'tail1','prompt':{'text':'ending'}})
   self.assertEqual(plan.path.read_bytes(),before)
 def test_wrong_canvas_rejected_before_video(self):
  from workflow_ops import pose_reference
  from pose_reference import prepare
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);self.fixture(root);prepare(root/'first.png',root/'prompt.txt',root/'pose')
   Image.new('RGB',(16,16)).save(root/'wrong.png');result=accept(root/'pose',root/'wrong.png')
   with self.assertRaisesRegex(ValueError,'canvas size'):pose_reference(result['manifest'],[48,32])

if __name__=='__main__':unittest.main()
