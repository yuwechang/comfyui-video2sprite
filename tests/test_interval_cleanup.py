import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
import interval_cleanup as cleanup
import workflow_ops as ops
from source_clock import FrameClock


class IntervalTests(unittest.TestCase):
    def fixture(self,root):
        video=root/'source.mp4';video.write_bytes(b'source')
        segment=root/'segment.json'
        segment.write_text(json.dumps(dict(video=str(video.resolve()),start=2,end=6,
            lead_start=1,motion_type='hold_end_pose',scale=.5)))
        profile=root/'profile.json';profile.write_text('{}')
        frames=[]
        for index in range(1,7):
            image=Image.new('RGBA',(64,64),(128,128,128,255))
            ImageDraw.Draw(image).rectangle((10+index,10+index,25+index,40+index),fill='red')
            frames.append(image)
        return video,segment,profile,frames

    def test_complete_interval_before_sampling_and_no_second_cleanup(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);video,segment,profile,frames=self.fixture(root)
            processed=[]
            def alpha(profile,image,job):
                with Image.open(image) as source:result=source.convert('RGBA')
                result.putalpha(result.convert('RGB').point(lambda v:255 if v>180 else 0).getchannel('R'))
                target=Path(job)/'alpha.png';target.parent.mkdir(parents=True,exist_ok=True);result.save(target)
                processed.append(str(image));return {'file':str(target)}
            clock=FrameClock([i/24 for i in range(8)],8/24)
            with patch('spritesheet.extract_frames',return_value=frames) as extract, \
                 patch('source_clock.FrameClock.read',return_value=clock), \
                 patch('background_removal.remove_background',side_effect=alpha), \
                 patch('finish_animation.process',side_effect=AssertionError('Refine should be skipped')):
                interval=cleanup.run(segment,profile,profile,root/'job',root/'clean',False,False)
                self.assertEqual(extract.call_args.args[1],list(range(1,7)))
                self.assertEqual(len(processed),6)
                self.assertEqual(interval['size'],[64,64])
                self.assertEqual(interval['assembly_scale'],.5)
                with patch('spritesheet.extract_frames',side_effect=AssertionError('Sampling decoded raw source')):
                    features,stride=cleanup.features(interval['interval_file'],video,2,6)
                    self.assertEqual(len(features),5)
                    self.assertEqual(stride,1)
                result=ops.selection(video,root/'selection',1,'hold_end_pose',
                    indices=[1,2,4,6],frame_durations_ms=[160,280,280,280],
                    interval_file=interval['interval_file'])
                with patch('finish_animation.refine_frames',side_effect=AssertionError('Cleanup repeated')):
                    final=ops.finish(result['selection_file'],profile,None,root/'finish',root/'out',False,
                        background_profile=profile,refine_required=False)
                self.assertEqual(final['sample_indices'],[1,2,4,6])
                self.assertEqual(final['duration_ms'],1000)
                self.assertEqual(final['variants']['clean']['delivery_scale'],.5)
                saved=json.loads(Path(final['variants']['clean']['sheet']).with_name('animation.json').read_text())
                self.assertEqual(saved['effect_variant'],'clean')
                extract.return_value=[frames[i-1] for i in [1,2,4,6]]
                with patch('airborne.load_reference',return_value=(frames[0].convert('RGB'),[10,10,24,24])), \
                     patch('finish_animation.refine_frames',side_effect=AssertionError('Air cleanup repeated')):
                    air=ops.finish(result['selection_file'],profile,None,root/'air-finish',root/'air-out',False,
                        reference_profile='air-reference.json',refine_required=False,
                        overrides={str(i):[15,15+order*3] for order,i in enumerate([1,2,4,6])})
                self.assertEqual(air['variants']['clean']['anchor_type'],'waist')
                self.assertEqual(air['variants']['clean']['delivery_scale'],.5)
                analysis_video,masks=cleanup.pose_inputs(interval['interval_file'],video,root/'pose')
                metadata=json.loads((Path(masks)/'analysis.json').read_text())
                self.assertEqual(metadata['source_indices'],list(range(1,7)))
                # Container IDs include placeholder frames preceding the interval.
                import subprocess
                count=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames',
                    '-show_entries','stream=nb_read_frames','-of','json',analysis_video]))['streams'][0]['nb_read_frames']
                self.assertEqual(int(count),8)
                before=cleanup.digest(analysis_video)
                self.assertEqual(cleanup.pose_inputs(interval['interval_file'],video,root/'pose'),(analysis_video,masks))
                self.assertEqual(cleanup.digest(analysis_video),before)
                replacement=Path(interval['records'][2]['refined'])
                repaired=cleanup.adopt(interval,{'clean':{'3':{'image':str(replacement),'prompt':str(profile)}}},root/'repaired')
                self.assertEqual(len(repaired['records']),6)
                self.assertEqual(repaired['records'][0],interval['records'][0])
                self.assertEqual(cleanup.load(repaired['interval_file'],video)['records'][2]['source_frame_index'],3)
            Path(interval['records'][0]['refined']).write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'changed'):cleanup.load(interval['interval_file'],video)

    def test_template_order_and_cleanup_references(self):
        from plan_templates import from_video
        config=from_video('source.mp4','.', 'profile.json')
        steps=config['tasks'][0]['steps']
        self.assertEqual([s['operation'] for s in steps],
            ['source','segment','interval_cleanup','selection','finish','package'])
        self.assertEqual(steps[3]['args']['interval_file']['from'],'provided-animation.cleanup')
        self.assertFalse(steps[4]['args']['refine_required'])

    def test_incomplete_cleanup_is_rejected_before_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);video,segment,profile,frames=self.fixture(root)
            path=root/'interval.json'
            path.write_text(json.dumps(dict(video=str(video.resolve()),video_sha256=cleanup.digest(video),
                lead_start=1,end=6,records=[])))
            with self.assertRaisesRegex(ValueError,'every source frame'):
                cleanup.load(path,video)

    def test_selection_gif_keeps_clean_alpha_and_equal_sequence(self):
        from execution_plan import Plan
        from equal_playback import build
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);paths=[]
            for i in range(2):
                image=Image.new('RGBA',(32,32),(128,128,128,0))
                ImageDraw.Draw(image).rectangle((8+i*4,8,15+i*4,24),fill=(255,0,0,255))
                path=root/f'{i}.png';image.save(path);paths.append(str(path))
            _,sampling=build([2,4],[.5,.5],1)
            result=dict(selected_frames=paths,interval_file='cleaned.json',sampling=sampling,
                frame_durations_ms=sampling['frame_durations_ms'])
            plan=Plan.__new__(Plan);plan.workspace=root;plan.fingerprint=lambda value:'same'
            plan.state={'tasks':{'task':{'steps':{'selection':dict(status='needs_review',
                result=result,result_fingerprint='same')}}}}
            preview=Plan.preview_selection.__wrapped__(plan,'task','selection',root/'preview.gif')
            self.assertFalse(preview['source_background_retained'])
            with Image.open(preview['preview']) as gif:
                self.assertEqual(gif.info['loop'],0)
                for i in range(2):
                    gif.seek(i);self.assertEqual(gif.info['duration'],500)
                    self.assertEqual(gif.convert('RGBA').getpixel((0,0))[3],0)


if __name__=='__main__':unittest.main()
