import sys,unittest
from pathlib import Path
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from linear_supplements import select

def pose(y,color=220):
 im=Image.new('L',(48,64));ImageDraw.Draw(im).rectangle((16,y,26,y+15),fill=color);return im

class SupplementTests(unittest.TestCase):
 def test_same_pose_at_different_heights_keeps_falling_motion(self):
  images=[pose(2+i*2) for i in range(20)]
  groups,r=select(images,[0,19],[10,10],[(0,10),(10,20)])
  chosen=sum(groups,[])
  self.assertTrue({0,19}.issubset(chosen));self.assertGreater(len(chosen),2)
  self.assertLess(len(chosen),20);self.assertLess(r['selected_error'],r['initial_error']*.5)
 def test_static_noise_does_not_fill_a_whole_hold_bin(self):
  images=[pose(2,220+i%3) for i in range(10)]+[pose(2+i*3) for i in range(10)]
  groups,r=select(images,[0,10,19],[10,5,5],[(0,10),(10,15),(15,20)])
  self.assertEqual(groups[0],[0]);self.assertGreater(len(groups[1])+len(groups[2]),2)
 def test_resolution_does_not_change_selection(self):
  images=[pose(2+i*2) for i in range(20)]
  args=([0,19],[10,10],[(0,10),(10,20)])
  first=select(images,*args)[0]
  second=select([im.resize((96,128),Image.Resampling.NEAREST) for im in images],*args)[0]
  self.assertEqual(first,second)
 def test_primary_poses_and_separate_lead_in_are_preserved(self):
  images=[pose(2+i) for i in range(20)]
  groups,_=select(images,[0,5,19],[5,10,5],[None,(5,15),(15,20)],phases={'b':5})
  self.assertEqual(groups[0],[0]);self.assertIn(5,groups[1]);self.assertIn(19,groups[2])
 def test_no_motion_does_not_add_materials(self):
  groups,r=select([pose(2)]*20,[0,19],[10,10],[(0,10),(10,20)])
  self.assertEqual(groups,[[0],[19]]);self.assertEqual(r['added_cells'],0)
 def test_unrelated_busy_bin_cannot_suppress_a_short_transition(self):
  images=[pose(y) for y in (2,2,8,18,26,18,8,2)]+[pose(2+i*2) for i in range(20)]
  first,_=select(images,[0],[6],[(0,8)])
  combined,report=select(images,[0,8,27],[6,10,10],[(0,8),(8,18),(18,28)])
  self.assertGreater(len(first[0]),1)
  self.assertEqual(combined[0],first[0])
  self.assertEqual(report['bins'][0]['bounds'],[0,8])
 def test_sub_noise_variation_alone_cannot_create_supplements(self):
  images=[pose(2,220+i%3) for i in range(12)]
  groups,report=select(images,[0],[12],[(0,12)])
  self.assertEqual(groups,[[0]])
  self.assertEqual(report['added_cells'],0)
 def test_each_bin_respects_its_existing_playback_capacity(self):
  images=[pose(2+i*2) for i in range(20)]
  groups,_=select(images,[0,10,19],[1,3,2],[(0,5),(5,15),(15,20)])
  self.assertEqual(groups[0],[0])
  self.assertLessEqual(len(groups[1]),3)
  self.assertLessEqual(len(groups[2]),2)
 def test_weak_flicker_is_not_amplified_by_independent_bin_scoring(self):
  images=[pose(2,220+(i%2)*8) for i in range(10)]+[pose(2+i*2) for i in range(20)]
  groups,_=select(images,[0,10,29],[10,10,10],[(0,10),(10,20),(20,30)])
  self.assertEqual(groups[0],[0])
  self.assertGreater(len(groups[1])+len(groups[2]),2)

if __name__=='__main__':unittest.main()
