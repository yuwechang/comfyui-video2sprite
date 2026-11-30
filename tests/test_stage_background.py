import sys,math,tempfile,unittest,argparse
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from prepare_character import prepare
from review_metrics import geometry_check

class FixedStageTests(unittest.TestCase):
 def setup_source(self,root,height=180,name='actor.png'):
  image=Image.new('RGBA',(128,256));ImageDraw.Draw(image).rectangle((40,235-height,88,235),fill=(220,40,30,255));p=root/name;image.save(p);return p
 def args(self,root,source,**kw):
  values=dict(image=str(source),side=256,background_mode='stage',ground_anchor=[64,236],job=str(root/'job'),output=str(root/'out'),multiple_x=32,multiple_y=32,video_profile=None)
  values.update(kw);return argparse.Namespace(**values)
 def test_actor_height_defines_canvas_without_upscaling(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)
   for height in (180,100):
    source=self.setup_source(root,height,f'{height}.png')
    args=self.args(root,source,output=str(root/f'out{height}'))
    result=prepare(args)
    geometry=result['geometry']
    h=geometry['height']
    self.assertEqual(h, math.ceil((height+1)*8/5))
    self.assertEqual(result['placement']['factor'],1)
    self.assertEqual(geometry['margins']['bottom'],round(h/8))
    self.assertEqual(result['stage']['ground_y']-result['stage']['boundary_y'],round(h/16))
    self.assertTrue(geometry_check(vars(args),result)['passed'])
 def test_crouch_same_scale_and_shared_stage_has_same_scene(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);first=self.setup_source(root);r=prepare(self.args(root,first))
   crouch=self.setup_source(root,100,'crouch.png');args=self.args(root,crouch,output=str(root/'crouch-out'),reference_geometry=str(root/'out/preparation.json'))
   second=prepare(args)
   self.assertEqual(r['stage'],second['stage'])
   self.assertEqual(r['geometry'],second['geometry'])
   self.assertEqual(Path(r['background']).read_bytes(),Path(second['background']).read_bytes())
   with self.assertRaisesRegex(ValueError,'must match'):
    prepare(self.args(root,crouch,reference_geometry=str(root/'out/preparation.json'),stage_column='left'))
 def test_independent_canvas_caps(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)
   source=root/'large.png'
   image=Image.new('RGBA',(600,1600))
   ImageDraw.Draw(image).rectangle((40,30,550,1528),fill=(220,40,30,255))
   image.save(source)
   for limit, expected in (((3840,2160),(3200,2160,1350)),((1920,1080),(1600,1080,675))):
    args=self.args(root,source,canvas_limit=limit,ground_anchor=[300,1529],output=str(root/f'out{limit[0]}'))
    result=prepare(args)
    width,height,character_height=expected
    self.assertEqual((result['geometry']['width'],result['geometry']['height']),(width,height))
    self.assertEqual(result['stage']['ground_y']-result['placement']['placed_bbox'][1],character_height)
    self.assertTrue(geometry_check(vars(args),result)['passed'])
 def test_resume_keeps_original_character_and_scene(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);source=self.setup_source(root);first=prepare(self.args(root,source));second=prepare(self.args(root,Path(first['prepared']),output=str(root/'resume'),preparation=str(root/'out/preparation.json')))
   self.assertEqual(Path(first['prepared']).read_bytes(),Path(second['prepared']).read_bytes())
 def test_default_template_routes_to_stage_without_standing_edit(self):
  import character_plan
  from plan_templates import create
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);source=self.setup_source(root);character=character_plan.initialize(root,source,['normal','combat'],['walk'],256)
   config=create(character,root,'image.json','video.json')
   self.assertEqual(config['background_mode'],'stage')
   geometry=[s['args'] for t in config['tasks'] for s in t['steps'] if s['operation']=='geometry']
   self.assertTrue(geometry);self.assertTrue(all(g['background_mode']=='stage' for g in geometry))
   self.assertTrue(all('standing_reference' not in g for g in geometry))
   from task_inputs import missing_inputs
   missing=missing_inputs(config,{})
   self.assertTrue(any('ground_anchor' in row['fields'] for row in missing))

 def test_blue_line_reposition_retains_scale_and_ground(self):
  from stage_background import reposition
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);source=self.setup_source(root)
   reference=prepare(self.args(root,source))
   width=reference['geometry']['width']
   for column,fraction in (('left',.25),('center',.5),('right',.75)):
    result=prepare(self.args(root,source,stage_column=column,output=str(root/column)))
    self.assertEqual(result['geometry']['anchor_x'],round(width*fraction))
    self.assertEqual(result['stage'],reference['stage'])
    moved,anchor=reposition(reference['prepared'],root/'out/preparation.json',column,root/f'move-{column}')
    self.assertEqual(round(width*anchor),result['geometry']['anchor_x'])
    self.assertEqual(Path(moved).read_bytes(),Path(result['prepared']).read_bytes())

 def test_stage_crop_has_a_shared_pivot_and_preserves_motion(self):
  from finish_animation import crop_refined
  for anchor in (.25,.5,.75):
   pivot=round(80*anchor)
   frames=[]
   for offset in (0,-8):
    frame=Image.new('RGBA',(80,40))
    frame.paste((12,30,230,255),(pivot+offset-3,10,pivot+offset+4,30))
    frames.append(frame)
   cells,crop=crop_refined(frames,stage_anchor=anchor)
   first,second=[cell.getchannel('A').getbbox() for cell in cells]
   self.assertEqual(crop['horizontal_anchor'],pivot)
   self.assertEqual(first[0],cells[0].width//2-3)
   self.assertEqual(second[0]-first[0],-8)
   self.assertEqual(cells[1].crop(second).tobytes(),frames[1].crop(frames[1].getchannel('A').getbbox()).tobytes())

if __name__=='__main__':unittest.main()
