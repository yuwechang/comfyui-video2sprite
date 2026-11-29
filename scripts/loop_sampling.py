"""A loop's error/complexity knee, evaluated on the final equal-duration clock."""
import math
import numpy as np
from frame_sampling import AdaptiveScorer


class CircularMetric(AdaptiveScorer):
    def __init__(self,images):
        super().__init__(images+[images[0]])
        self.motion=[0.0]
        for i in range(1,len(images)+1):
            self.motion.append(self.motion[-1]+self.distance(i-1,i))

    def error(self,source,representative):
        difference=abs(self.motion[source]-self.motion[representative])
        return max(self.distance(source,representative),
                   min(difference,max(0,self.motion[-1]-difference)))


def _select_clock(images,durations,tolerance,seconds=1,count=None):
    """Optimize ordered holds for every count and phase; repeats are allowed.

    Candidates must satisfy the quality bound at every distinct source observation. The knee
    trades normalized error reduction against added slots, scaled by movement
    rather than source frame count. No action names or target counts are inputs.
    """
    n=len(images);dt=np.asarray(durations,dtype=float)
    if (n<2 or len(dt)!=n or not np.isfinite(dt).all() or (dt<=0).any()
            or not math.isfinite(tolerance) or tolerance<=0
            or not math.isfinite(seconds) or seconds<=0):
        raise ValueError('Need a positive clock, quality tolerance and complete cycle')
    upper=round(seconds*100)  # Preview format limit, not a target count.
    if count is not None and (type(count) is not int or not 2<=count<=upper):
        raise ValueError('Explicit loop count exceeds GIF resolution')
    # Equal consecutive observations contain no extra motion information.
    # Keep all of their exposure time, including the wraparound group.
    groups=[]
    for index,image in enumerate(images):
        if groups and image.tobytes()==images[groups[-1][0]].tobytes():
            groups[-1].append(index)
        else:groups.append([index])
    if len(groups)>1 and images[groups[0][0]].tobytes()==images[groups[-1][0]].tobytes():
        groups[0]=groups.pop()+groups[0]
    source_map=[group[0] for group in groups]
    images=[images[group[0]] for group in groups]
    dt=np.asarray([dt[group].sum() for group in groups]);n=len(images)
    if n<2:raise ValueError('A stationary image is not an animated loop')
    metric=CircularMetric(images)
    distance=np.asarray([[metric.error(i,j)**2 for j in range(n)] for i in range(n)])
    initial=float((dt[:,None]*distance).sum(axis=0).min()/dt.sum())
    if initial<=1e-14:raise ValueError('A stationary image is not an animated loop')
    scale=max(metric.motion[-1]/tolerance-1,1)
    counts=[count] if count is not None else range(2,upper+1)
    states=[];curve=[];remaining_bound=None
    for slots in counts:
        if slots>upper:break
        # Even zero reconstruction error can improve gain by at most 1.
        # Once this upper bound cannot beat the incumbent, no larger count
        # can win. This is a stopping proof, not a clip-specific frame cap.
        bound=1-(slots-1)/scale
        if states and max(state['knee_score'] for state in states)>=bound:
            remaining_bound=bound
            break
        candidates=[]
        for phase in range(n):
            order=np.roll(np.arange(n),-phase)
            edges=np.r_[0,np.cumsum(dt[order])]
            clock=np.linspace(0,edges[-1],slots+1)
            overlap=np.maximum(0,np.minimum(clock[1:,None],edges[None,1:])-
                               np.maximum(clock[:-1,None],edges[None,:-1]))
            local=distance[np.ix_(order,order)];cost=overlap@local
            peak=np.zeros_like(cost)
            for slot in range(slots):
                # Pose observations are discrete. Time-weighted error below
                # still integrates every exposure; peak error uses observation
                # centers rather than mistaking timestamp jitter for a new pose.
                centers=(edges[:-1]+edges[1:])/2
                active=(centers>=clock[slot]) & (centers<clock[slot+1])
                if active.any():peak[slot]=np.sqrt(local[active].max(axis=0))
            cost=np.where(peak<=tolerance+1e-6,cost,np.inf)
            previous=cost[0].copy();back=[]
            for slot in range(1,slots):
                best=np.minimum.accumulate(previous)
                parent=np.maximum.accumulate(np.where(
                    previous<np.r_[np.inf,best[:-1]],np.arange(n),0))
                back.append(parent);previous=cost[slot]+best
            if not np.isfinite(previous).any():continue
            label=int(np.argmin(previous));labels=[label]
            for parent in reversed(back):labels.append(int(parent[labels[-1]]))
            labels.reverse();sequence=[int(order[i]) for i in labels]
            if len(set(sequence))<2:continue
            error=float(previous[label]/edges[-1])
            maximum=max(float(peak[slot,j]) for slot,j in enumerate(labels))
            candidates.append((error,len(set(sequence)),phase,sequence,maximum))
        if not candidates:
            curve.append(dict(slots=slots,feasible=False));continue
        error,cells,phase,sequence,maximum=min(candidates)
        score=1-error/initial-(slots-1)/scale
        state=dict(slots=slots,cells=cells,error=error,phase=source_map[phase],
                   source_sequence=[source_map[i] for i in sequence],max_error=maximum,knee_score=score)
        states.append(state)
        curve.append({k:v for k,v in state.items() if k!='source_sequence'}|{'feasible':True})
    if not states:raise ValueError('No equal-clock loop meets quality within source/GIF resolution')
    chosen=max(states,key=lambda state:(state['knee_score'],-state['slots']))
    return chosen,dict(method='equal_clock_circular_knee',threshold=tolerance,
        count=chosen['cells'],playback_frames=chosen['slots'],curve=curve,
        minimum_feasible_slots=min(s['slots'] for s in states),initial_error=initial,
        selected_error=chosen['error'],motion_travel=metric.motion[-1],
        searched_through=curve[-1]['slots'],unsearched_score_upper_bound=remaining_bound,
        max_reconstruction_error=chosen['max_error'],source_phase=chosen['phase'],
        stopping_rule='quality-constrained error reduction minus motion-scaled slot complexity',
        error_model='source-duration-weighted squared pose and circular motion hold error on equal slots',
        virtual_endpoint_exported=False)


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


def select(images,durations,tolerance,seconds=1,count=None):
    chosen,report=_select_clock(images,durations,tolerance,seconds,count)
    return exclude_closing_frame(images,chosen,report)
