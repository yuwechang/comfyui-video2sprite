import unittest
import shutil
import subprocess
import tempfile
from fractions import Fraction
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from source_clock import FrameClock,allocate_ticks,y_weights

class ClockTests(unittest.TestCase):
 def cfr(self,fps=30,seconds=3):return FrameClock([Fraction(i,fps) for i in range(fps*seconds)],seconds)
 def test_y_weights_cover_phase(self):
  c=self.cfr();w=y_weights(c,[30,45,70,89],30,89);self.assertEqual(sum(w),2);self.assertTrue(all(x>0 for x in w))
 def test_cannot_stretch_to_fit_images(self):
  with self.assertRaises(ValueError):allocate_ticks([1]*20,16)
 def test_invalid_timestamps(self):
  with self.assertRaises(ValueError):FrameClock([0,.2,.1],1)
 @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg required')
 def test_read_real_variable_rate_video_timestamps(self):
  with tempfile.TemporaryDirectory() as folder:
   video=Path(folder)/'variable.mkv'
   subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
    'color=size=32x32:rate=10:duration=0.6','-vf',
    r'setpts=if(lt(N\,3)\,N\,3+2*(N-3))/(10*TB)',
    '-fps_mode','vfr','-c:v','ffv1',str(video)],check=True)
   c=FrameClock.read(video)
   self.assertEqual(len(c.pts),6)
   self.assertGreater(len({b-a for a,b in zip(c.pts,c.pts[1:])}),1)
   self.assertEqual(sum(y_weights(c,[3,5],3,5)),c.boundary(6)-c.boundary(3))

if __name__=='__main__':unittest.main()
