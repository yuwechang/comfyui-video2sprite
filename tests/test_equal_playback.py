import sys
from pathlib import Path
from fractions import Fraction
import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from equal_playback import build,validate,gif_ticks
from frame_sampling import sample_video,PROFILES
from source_clock import FrameClock


def pose(x):
    im=Image.new('L',(48,64));ImageDraw.Draw(im).rectangle((x,12,x+8,54),fill=220)
    return im


class EqualPlaybackTests(unittest.TestCase):
    def test_final_sheet_gif_and_delivery_share_equal_sequence(self):
        import tempfile
        from spritesheet import prepare_frames,pack,finish
        from package_delivery import verify_animation
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            frames=[]
            for position in range(12):
                im=Image.new('RGBA',(24,32))
                ImageDraw.Draw(im).rectangle((position,8,position+5,25),fill=(220,30,40,255))
                frames.append(im)
            from equal_playback import from_sequence
            indices,sampling=from_sequence(list(range(8,12))+list(range(8)),1)
            report=prepare_frames(frames,indices,root/'prepare',None,1,sampling=sampling)
            cropped=[Image.open(path).convert('RGBA') for path in report['cropped_frames']]
            # Refine/Alpha normally clears the prepared background and pad.
            # Here the synthetic source is already transparent except its pad.
            for image,path in zip(cropped,report['cropped_frames']):
                image.paste((0,0,0,0),(0,image.height-1,image.width,image.height))
                image.save(path)
            sheet,columns,rows=pack(cropped);sheet.save(root/'sheet.png')
            report.update(columns=columns,rows=rows,final_frames=report['cropped_frames'])
            result=finish(root/'sheet.png',report,root/'finished')
            self.assertEqual(result['playback']['fps'],12)
            self.assertEqual(result['duration_ms'],1000)
            verify_animation(result,root/'finished')

    def test_arbitrary_frame_count_is_not_forced_to_25_or_integer_milliseconds(self):
        for count in (7,8,12,13,31):
            indices,report=build(list(range(count)),[1]*count,1)
            self.assertEqual(indices,list(range(count)))
            playback=report['playback']
            self.assertEqual(playback['sequence'],indices)
            self.assertEqual(playback['fps'],count)
            self.assertEqual(sum(report['frame_durations_ms']),1000)
            for i in range(count+1):
                self.assertLessEqual(abs(sum(playback['gif_slot_durations_ms'][:i])-1000*i/count),5.000001)
            validate(playback,report['frame_durations_ms'])

    def test_source_duration_scaling_does_not_change_sequence(self):
        first=build([0,5,9],[1,6,3],1)[1]
        second=build([0,5,9],[2,12,6],1)[1]
        self.assertEqual(first,second)
        self.assertEqual(first['playback']['frames'],10)

    def test_tampering_fps_order_or_preview_is_rejected(self):
        import copy
        _,report=build([0,1,2],[1,3,1],1)
        for field,value in [('fps',25),('sequence',[0,1,2]),('gif_slot_durations_ms',[200])]:
            playback=copy.deepcopy(report['playback']);playback[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):validate(playback,report['frame_durations_ms'])

    def test_preview_limit_never_drops_frames_or_stretches_duration(self):
        with self.assertRaisesRegex(ValueError,'resolution'):
            gif_ticks(list(range(101)),1)

    def test_selected_count_above_old_twenty_ms_budget_is_preserved(self):
        images=[pose(3 if i%2 else 30) for i in range(55)]
        with patch('select_segment.features',return_value=(images,1)),patch('frame_sampling.FrameClock.read',return_value=FrameClock(range(55),55)):
            indices,report=sample_video('unused',0,54,count=55,motion_type='return_to_start')
        self.assertEqual(indices,list(range(55)))
        self.assertEqual(report['playback']['fps'],55)
        self.assertEqual(sum(report['frame_durations_ms']),1000)

    def test_loop_rotations_cover_closing_motion_without_virtual_duplicate(self):
        values=[3,8,16,26,32,26,16,8]
        for rotation in range(len(values)):
            shifted=values[rotation:]+values[:rotation]
            images=[pose(x) for x in shifted]
            clock=FrameClock([Fraction(i,24) for i in range(8)],Fraction(8,24))
            with patch('select_segment.features',return_value=(images,1)),patch('frame_sampling.FrameClock.read',return_value=clock):
                indices,report=sample_video('unused',0,7,motion_type='loop',quality='balanced')
            self.assertLess(max(indices),8)
            self.assertFalse(report['timing_assignment']['virtual_endpoint_exported'])
            self.assertLessEqual(report['timing_assignment']['max_reconstruction_error'],PROFILES['balanced']+1e-6)
            self.assertEqual(report['playback']['seconds'],1)
            validate(report['playback'],report['frame_durations_ms'])

    def test_return_retains_both_endpoints_and_hold_retains_xy_boundary(self):
        clock=FrameClock(range(12),12)
        for kind,a,b in [('return_to_start',0,0),('hold_end_pose',0,4),('hold_end_pose',4,4)]:
            y=[pose(x) for x in ([3,8,16,26,32,16,8,3] if kind=='return_to_start' else [3,8,16,26,32,32,32,32])]
            x=[pose(3)]*5
            with patch('select_segment.features',side_effect=[(y,1),(x,1)]),patch('frame_sampling.FrameClock.read',return_value=clock):
                indices,report=sample_video('unused',b,b+7,motion_type=kind,lead_start=a if kind=='hold_end_pose' else None)
            self.assertTrue({b,b+7}.issubset(indices))
            validate(report['playback'],report['frame_durations_ms'])
            if a<b:
                self.assertEqual(len(report['phases']['x']['indices']),1)
                self.assertLess(report['phases']['x']['indices'][0],b)
                sequence=report['playback']['sequence']
                xcount=sum(indices[cell]<b for cell in sequence)
                self.assertAlmostEqual(xcount/len(sequence),1/3,delta=1/len(sequence))


if __name__=='__main__':unittest.main()
