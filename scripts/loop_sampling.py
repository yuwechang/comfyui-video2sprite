"""A loop's error/complexity knee, evaluated on the final equal-duration clock."""
import numpy as np


def exclude_closing_frame(images,chosen,report):
    """Final loop step: check every loop and remove one duplicate closing frame.

    All adaptive selection and supplements must finish first. Keep surviving
    source images and order; do not reselect, refill, or redistribute phases.
    Single-shot actions never call this step.
    """
    sequence=chosen['source_sequence']
    ordered=sorted(set(sequence))
    head,tail=ordered[0],ordered[-1]
    def distance(a,b):
        first=np.asarray(images[a],dtype=float);last=np.asarray(images[b],dtype=float)
        return float(np.abs(first-last).sum()/max(first.sum(),last.sum(),1))
    from select_segment import return_match_tolerance
    threshold=return_match_tolerance(max(distance(head,i) for i in ordered))
    difference=distance(head,tail)
    check=dict(stage='after_all_adaptive_selection',first=head,last=tail,
               pose_distance=difference,threshold=threshold,removed=False,
               before_slots=len(sequence),before_cells=len(ordered))
    report.update(clock_mode='source_time',endpoint_exclusion=check)
    if difference>threshold+1e-9:return chosen,report
    # Exclude the final playback frame exactly once. Surviving source
    # images are unchanged. Start at the surviving first selected image, so
    # the sheet and actual GIF share the endpoint being checked.
    pivot=next(i for i,value in enumerate(sequence)
               if value==head and sequence[i-1]!=head)
    canonical=sequence[pivot:]+sequence[:pivot]
    remaining=canonical[:-1]  # Exactly one final frame, after every adaptive step.
    if len(set(remaining))<2:
        raise ValueError('Closing-frame exclusion leaves no animated loop; review source')
    before=dict(chosen)
    chosen={**chosen,'source_sequence':remaining,'slots':len(remaining),
            'cells':len(set(remaining)),'phase':head}
    check.update(removed=True,removed_source_index=tail,after_slots=len(remaining),
                 after_cells=len(set(remaining)),remaining_last=remaining[-1],
                 additional_exclusion_performed=False,removed_playback_frames=1)
    report.update(count=chosen['cells'],playback_frames=chosen['slots'],source_phase=head,
                  adaptive_candidate_before_exclusion=before,
                  error_scope='adaptive_candidate_before_terminal_exclusion')
    return chosen,report
