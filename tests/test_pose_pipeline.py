import sys,json,hashlib,subprocess,tempfile,shutil,unittest
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from pose_reliability import JOINTS

class PosePipelineTests(unittest.TestCase):
 @unittest.skipUnless(shutil.which('ffmpeg'),'FFmpeg required')
 def test_keyframes_and_transitions_use_only_production_outputs(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);scripts=Path(__file__).parents[1]/'scripts'
   for i in range(7):Image.new('RGB',(32,32),'white').save(root/f'{i}.png')
   video=root/'source.mkv';subprocess.run(['ffmpeg','-v','error','-framerate','24','-i',str(root/'%d.png'),'-c:v','ffv1',str(video)],check=True)
   model=root/'model.task';model.write_bytes(b'cached fixture')
   out=root/'keyframes';out.mkdir()
   signature=dict(video_sha256=hashlib.sha256(video.read_bytes()).hexdigest(),model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),start=0,end=6,joints=JOINTS)
   poses=np.zeros((7,len(JOINTS),2));poses[:,:,1]=np.arange(len(JOINTS))[None,:]+1
   poses[:,0,0]=[0,1,2,3,2,1,0]
   (out/'landmarks.json').write_text(json.dumps(dict(signature=signature,positions=poses.tolist(),visibility=np.ones((7,len(JOINTS))).tolist(),times=(np.arange(7)/24).tolist())))
   subprocess.run([sys.executable,str(scripts/'pose_keyframes.py'),'--video',str(video),'--model',str(model),'--start','0','--end','6','--output',str(out)],check=True,capture_output=True)
   report=json.loads((out/'major-poses.json').read_text());self.assertIn('major',report);self.assertNotIn('methods',report)
   transition=root/'transition'
   subprocess.run([sys.executable,str(scripts/'pose_transitions.py'),'--video',str(video),'--landmarks',str(out/'landmarks.json'),'--keyframes',str(out/'major-poses.json'),'--seconds','1','--output',str(transition)],check=True,capture_output=True)
   result=json.loads((transition/'report.json').read_text());self.assertTrue(set(report['major']['source_indices']).issubset(result['source_indices']))
   self.assertEqual({p.name for p in transition.iterdir()},{'report.json'})
   self.assertNotIn('research_only',result)

if __name__=='__main__':unittest.main()
