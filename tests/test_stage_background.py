import sys,json,tempfile,unittest,argparse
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
 def test_actor_height_and_size_do_not_define_ground_distances(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);reports=[]
   for n,(height,side) in enumerate(((180,256),(100,128))):
    source=self.setup_source(root,height,f'{n}.png');args=self.args(root,source,side=side,output=str(root/f'out{n}'))
    r=prepare(args);reports.append(r)
    self.assertEqual(r['stage']['ground_margin'],40);self.assertEqual(r['stage']['wall_offset'],26)
    self.assertAlmostEqual(r['placement']['anchor'][1],r['stage']['ground_y'],delta=.500001)
    self.assertAlmostEqual(r['geometry']['margins']['bottom']*r['restore_scale'],40,delta=r['restore_scale'])
    self.assertAlmostEqual((r['stage']['ground_y']-r['stage']['boundary_y'])*r['restore_scale'],26,delta=r['restore_scale'])
    self.assertTrue(geometry_check(vars(args),r)['passed'])
   self.assertLess(reports[1]['placement']['placed_bbox'][3]-reports[1]['placement']['placed_bbox'][1],reports[0]['placement']['placed_bbox'][3]-reports[0]['placement']['placed_bbox'][1])
 def test_crouch_same_scale_and_shared_stage_has_same_scene(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);first=self.setup_source(root);r=prepare(self.args(root,first))
   crouch=self.setup_source(root,100,'crouch.png');args=self.args(root,crouch,output=str(root/'crouch-out'),reference_geometry=str(root/'out/preparation.json'))
   second=prepare(args)
   self.assertEqual(r['stage'],second['stage'])
   self.assertEqual(r['geometry'],second['geometry'])
   self.assertEqual(Path(r['background']).read_bytes(),Path(second['background']).read_bytes())
   with self.assertRaisesRegex(ValueError,'cannot change'):
    prepare(self.args(root,crouch,reference_geometry=str(root/'out/preparation.json'),ground_margin=50))
 def test_left_and_upper_expansion_keep_fixed_ground(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);source=self.setup_source(root);a=prepare(self.args(root,source));b=prepare(self.args(root,source,output=str(root/'expanded'),expand_horizontal=2,expand_top=2))
   self.assertEqual(a['stage']['ground_margin'],b['stage']['ground_margin'])
   self.assertEqual(a['stage']['wall_offset'],b['stage']['wall_offset'])
   for key in ('expand_bottom','bottom_ratio'):
    with self.assertRaisesRegex(ValueError,'not allowed'):prepare(self.args(root,source,**{key:1}))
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

if __name__=='__main__':unittest.main()
