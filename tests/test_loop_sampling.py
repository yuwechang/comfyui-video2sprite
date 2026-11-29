import sys
from pathlib import Path
import unittest
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path(__file__).parents[1]/'scripts'))
from loop_sampling import select
from equal_playback import from_sequence,validate,presentation
from select_segment import locate


def pose(x):
    image=Image.new('L',(48,64))
    ImageDraw.Draw(image).rectangle((x,16,x+8,54),fill=220)
    return image


class LoopKneeTests(unittest.TestCase):
    def test_final_stage_excludes_18_after_11_through_18_were_selected(self):
        from loop_sampling import exclude_closing_frame
        from unittest.mock import patch
        images=[pose(4) for _ in range(19)]
        for index,x in zip(range(12,18),[8,14,20,26,20,8]):images[index]=pose(x)
        # Near-identical pose, but not identical pixels or the same source frame.
        images[18].putpixel((0,0),10)
        before=dict(source_sequence=list(range(11,19)),slots=8,cells=8,phase=11,
                    max_error=0,error=0,knee_score=1)
        with patch('loop_sampling._select_clock',return_value=(before,{})) as adaptive:
            chosen,report=select(images,[1]*19,.6)
        adaptive.assert_called_once()
        self.assertEqual(chosen['source_sequence'],list(range(11,18)))
        self.assertEqual(chosen['slots'],7)
        self.assertEqual(report['endpoint_exclusion']['removed_source_index'],18)
        self.assertEqual(report['endpoint_exclusion']['stage'],'after_all_adaptive_selection')
        self.assertEqual(report['adaptive_candidate_before_exclusion'],before)
        indices,timeline=from_sequence(chosen['source_sequence'],1)
        self.assertEqual(timeline['playback']['fps'],7)
        self.assertEqual(sum(timeline['frame_durations_ms']),1000)

    def test_terminal_exclusion_is_once_and_does_not_reselect_or_refill(self):
        from loop_sampling import exclude_closing_frame
        images=[pose(4),pose(16),pose(26),pose(4),pose(4)]
        before=dict(source_sequence=[0,1,2,3,4],slots=5,cells=5,phase=0)
        chosen,report=exclude_closing_frame(images,before,{})
        self.assertEqual(chosen['source_sequence'],[0,1,2,3])
        self.assertFalse(report['endpoint_exclusion']['additional_exclusion_performed'])

    def test_distinct_closing_pose_is_checked_without_deleting_a_valid_frame(self):
        from loop_sampling import exclude_closing_frame
        images=[pose(x) for x in [4,12,22,30]]
        before=dict(source_sequence=[2,3,0,1],slots=4,cells=4,phase=2)
        chosen,report=exclude_closing_frame(images,before,{})
        self.assertEqual(chosen,before)
        self.assertFalse(report['endpoint_exclusion']['removed'])

    def test_adaptive_stage_is_preserved_before_uniform_terminal_exclusion(self):
        from loop_sampling import _select_clock
        images=[pose(x) for x in [4,10,18,26,18,10]]
        baseline,_=_select_clock(images,[1]*6,.6)
        chosen,report=select(images,[1]*6,.6)
        self.assertEqual(report['clock_mode'],'source_time')
        self.assertEqual(chosen,baseline)

    def test_explicit_hold_keeps_source_timing(self):
        from loop_sampling import _select_clock
        images=[pose(x) for x in [4]*5+[10,20,30,20,10]+[4]*6]
        baseline,_=_select_clock(images,[1]*len(images),.6)
        chosen,report=select(images,[1]*len(images),.6)
        self.assertGreater(chosen['slots'],chosen['cells'])
        self.assertEqual(report['clock_mode'],'source_time')
        self.assertEqual(chosen,baseline)

    def test_common_rule_across_motion_patterns(self):
        patterns=([4,6,10,16,24,30,24,16,10,6], [4,30,4,30,4,30],
                  [4]*5+[10,20,30,20,10]+[4]*6)
        for values in patterns:
            with self.subTest(values=values):
                chosen,report=select([pose(x) for x in values],[1]*len(values),.6)
                self.assertLessEqual(chosen['max_error'],.600001)
                feasible=[state for state in report['curve'] if state['feasible']]
                adaptive=report.get('adaptive_candidate_before_exclusion',chosen)
                self.assertEqual(adaptive['slots'],max(feasible,key=lambda s:(s['knee_score'],-s['slots']))['slots'])
                self.assertGreaterEqual(chosen['cells'],2)
                self.assertLessEqual(chosen['slots'],100)
                if report['unsearched_score_upper_bound'] is not None:
                    self.assertGreaterEqual(adaptive['knee_score'],report['unsearched_score_upper_bound'])
                indices,playback=from_sequence(chosen['source_sequence'],1)
                validate(playback['playback'],playback['frame_durations_ms'])
                self.assertEqual(sum(playback['frame_durations_ms']),1000)

    def test_phase_rotation_time_scale_and_exact_temporal_upsampling(self):
        values=[4,8,16,26,16,8]
        images=[pose(x) for x in values]
        chosen,_=select(images,[1]*6,.6)
        for rotation in range(6):
            shifted=images[rotation:]+images[:rotation]
            actual,_=select(shifted,[2]*6,.6)
            self.assertEqual(actual['slots'],chosen['slots'])
            self.assertAlmostEqual(actual['error'],chosen['error'])
        doubled=[image for image in images for _ in range(2)]
        actual,_=select(doubled,[.5]*12,.6)
        self.assertEqual(actual['slots'],chosen['slots'])
        self.assertAlmostEqual(actual['error'],chosen['error'])
        for phase in range(len(doubled)):
            shifted=doubled[phase:]+doubled[:phase]
            rotated,_=select(shifted,[.5]*12,.6)
            self.assertEqual(rotated['slots'],chosen['slots'])

    def test_small_secondary_motion_survives_static_body(self):
        images=[]
        for x in [2,5,9,13,9,5]:
            image=Image.new('L',(48,64));draw=ImageDraw.Draw(image)
            draw.rectangle((18,20,34,60),fill=180)
            draw.rectangle((x,8,x+4,16),fill=220);images.append(image)
        chosen,_=select(images,[1]*6,.6)
        self.assertGreaterEqual(chosen['cells'],2)
        self.assertLessEqual(chosen['max_error'],.600001)

    def test_automatic_detection_does_not_dilute_small_motion_with_static_body(self):
        images=[]
        for x in [2,5,9,13,9,5]*2+[2]:
            image=Image.new('L',(48,64));draw=ImageDraw.Draw(image)
            draw.rectangle((18,20,34,60),fill=180)
            draw.rectangle((x,8,x+4,16),fill=220);images.append(image)
        result=locate(images,'loop')
        self.assertEqual(result['status'],'selected')
        self.assertEqual(result['complete_cycle_count'],2)

    def test_closing_visit_stops_before_later_settled_match(self):
        images=[pose(x) for x in [4,4,4,8,16,24,16,8]+[5]*6+[4]*10]
        result=locate(images,'loop',stable_threshold=.01)
        self.assertEqual(result['status'],'selected')
        self.assertLess(result['matching_tail'],14)
        self.assertEqual(result['end'],result['matching_tail']-1)

    def test_constant_input_and_unrepresentable_quality_fail_explicitly(self):
        with self.assertRaisesRegex(ValueError,'stationary'):
            select([pose(4)]*8,[1]*8,.6)
        with self.assertRaisesRegex(ValueError,'resolution'):
            select([pose(4),pose(30)]*4,[1]*8,.6,seconds=.01)

    def test_presentation_uses_rotated_sequence_and_repeats(self):
        indices,report=from_sequence([8,8,12,0,4],1)
        self.assertEqual(indices,[0,4,8,12])
        frames,durations=presentation(indices,report['frame_durations_ms'],report['playback'])
        self.assertEqual(frames,[8,8,12,0,4])
        self.assertEqual(durations,[200]*5)


if __name__=='__main__':unittest.main()
