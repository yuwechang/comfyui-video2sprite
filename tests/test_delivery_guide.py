import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from delivery_guide import write_guide

class GuideTests(unittest.TestCase):
 def test_actual_bindings_normalized_inputs_and_source_length(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);(root/'prompt.txt').write_text('run continuously',encoding='utf-8')
   roles=['image_1','image_2','positive_prompt','length','fps','width','height','seed']
   profile={'generation':{'fps':24,'frame_min':1,'frame_step':1,'frame_offset':0,'length_unit':'frames'},
    'bindings':{role:[{'node':str(i),'input':role}] for i,role in enumerate(roles)},
    'workflow':{str(i):{'class_type':'Test','_meta':{'title':'Node '+role}} for i,role in enumerate(roles)}}
   (root/'profile.json').write_text(json.dumps(profile))
   job=root/'job';job.mkdir();(job/'job.json').write_text(json.dumps({'frames':73,'fps':24,'width':1120,'height':928}))
   args=dict(profile=str(root/'profile.json'),prompt_file=str(root/'prompt.txt'),job=str(job),seconds=3,width=1100,height=900,seed=8,image2='tail.png')
   plan=SimpleNamespace(config={'tasks':[{'id':'a','steps':[{'id':'video','operation':'video','args':args}]}]},state={'tasks':{'a':{'steps':{'video':{'status':'completed'}}}}},resolve=lambda x:x)
   required={'video/image_1':{'path':'materials/normalized-first.png'},'video/image_2':{'path':'materials/normalized-tail.png'}}
   write_guide(plan,'a',required,root/'instructions.txt');text=(root/'instructions.txt').read_text(encoding='utf-8')
   for expected in ('73 格','24 FPS','length：填入 73','width：填入 1120','materials/normalized-first.png','materials/normalized-tail.png','run continuously','Queue Prompt'):
    self.assertIn(expected,text)
   self.assertNotIn(str(root),text)
 def test_external_video_does_not_invent_generation_settings(self):
  with tempfile.TemporaryDirectory() as folder:
   plan=SimpleNamespace(config={'tasks':[{'id':'a','steps':[]}]},state={'tasks':{'a':{'steps':{}}}})
   output=Path(folder)/'instructions.txt';write_guide(plan,'a',{},output)
   self.assertIn('沒有來源生成工作流',output.read_text(encoding='utf-8'))

if __name__=='__main__':unittest.main()
