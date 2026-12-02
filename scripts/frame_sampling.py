"""Local novelty sampling and source-proportional timing."""
import math
from PIL import ImageChops, ImageStat
from source_clock import (FrameClock, QUANTUM_MS, allocate_ticks,
                          total_ticks, y_weights)

PROFILES = {'compact': .75, 'balanced': .60, 'smooth': .45}


class AdaptiveScorer:
    """Split intervals only when an interior pose differs enough from both ends."""
    def __init__(self, images, noise_floor=4):
        if len(images) < 2 or any(im.mode not in ('L','RGB') or im.mode != images[0].mode or im.size != images[0].size for im in images):
            raise ValueError('Need at least two same-size, same-mode L or RGB analysis images')
        if not 0 <= noise_floor < 255:
            raise ValueError('Invalid noise floor')
        baseline = images[0].copy()
        for image in images[1:]:
            baseline = ImageChops.darker(baseline, image)
        self.images = [ImageChops.subtract(im, baseline).point(
            lambda v: 0 if v <= noise_floor else v) for im in images]
        self.energy = [sum(ImageStat.Stat(im).sum) for im in self.images]
        self.cache = {}

    def distance(self, a, b):
        key = (min(a, b), max(a, b))
        if key not in self.cache:
            difference=ImageChops.difference(self.images[a],self.images[b])
            energy=max(self.energy[a],self.energy[b],1)
            global_score=sum(ImageStat.Stat(difference).sum)/energy
            self.cache[key] = global_score
        return self.cache[key]

    def candidate(self, a, b):
        best = None
        for i in range(a + 1, b):
            score = round(min(self.distance(a, i), self.distance(i, b)), 6)
            activity = max(self.distance(i - 1, i),
                           self.distance(i, i + 1) if i + 1 < len(self.images) else 0)
            key = (score, activity, -abs(i - (a + b) / 2), -i)
            if best is None or key > best[0]:
                best = (key, i)
        return best

    def select(self, threshold, anchors=()):
        if not math.isfinite(threshold) or threshold < 0:
            raise ValueError('Threshold must be finite and nonnegative')
        last = len(self.images) - 1
        selected={0,last}
        for i in anchors:
            if not 0<=i<=last:raise ValueError('Anchor outside interval')
            selected.add(i)
        ordered=sorted(selected)
        spans={(a,b):self.candidate(a,b) for a,b in zip(ordered,ordered[1:])}
        trace=[]
        while True:
            available = [(span, candidate) for span, candidate in spans.items() if candidate]
            residual = max((c[0][0] for _, c in available), default=0)
            if not available:
                reason = 'source_exhausted'
                break
            if residual <= threshold:
                reason = 'all_local_scores_within_tolerance'
                break
            (a, b), best = max(available, key=lambda item: item[1][0])
            i = best[1]
            selected.add(i)
            trace.append(dict(frame=i, left=a, right=b, score=best[0][0]))
            del spans[a, b]
            spans[a, i], spans[i, b] = self.candidate(a, i), self.candidate(i, b)
        return dict(indices=sorted(selected), count=len(selected), threshold=threshold,
                    max_remaining_score=residual, stop_reason=reason, insertions=trace)


def extent_anchors(images):
    """Preserve pronounced silhouette excursions beyond both endpoint silhouettes."""
    boxes=[im.point(lambda v:255 if v>16 else 0).getbbox() for im in images]
    if not boxes[0] or not boxes[-1]:return []
    candidates=[]
    for axis in range(4):
        sign=-1 if axis<2 else 1
        baseline=max(sign*boxes[0][axis],sign*boxes[-1][axis])
        scored=[(sign*b[axis]-baseline,i) for i,b in enumerate(boxes) if b]
        value=max(v for v,i in scored)
        dimension=images[0].size[axis%2]
        if value<max(2,dimension*.10):continue
        tied=[i for v,i in scored if v==value]
        candidates.append((value/dimension,tied[len(tied)//2]))
    return list(dict.fromkeys(i for _,i in sorted(candidates,reverse=True)))


def weighted_timings(seconds, weights):
    return [n * QUANTUM_MS for n in allocate_ticks(weights, total_ticks(seconds))]


def pose_timing(images, indices, clock, start, end):
    """Assign source time to adjacent representatives by ordered visual fit.

    Each boundary stays between its two selected source frames. A sustained pose
    therefore contributes time to its representative instead of a distant temporal
    midpoint assigning that hold to an unrelated transition pose.
    """
    y_weights(clock,indices,start,end)  # Validate source bounds and ordered endpoints.
    if len(images)!=end-start+1:raise ValueError('Timing needs every source analysis frame')
    scorer=AdaptiveScorer(images)
    cuts=[]
    for left,right in zip(indices,indices[1:]):
        a,b=left-start,right-start
        durations=[float(clock.boundary(i+1)-clock.boundary(i)) for i in range(left,right+1)]
        to_left=[scorer.distance(a,i)*w for i,w in zip(range(a,b+1),durations)]
        to_right=[scorer.distance(i,b)*w for i,w in zip(range(a,b+1),durations)]
        cost=sum(to_right);candidates=[]
        for split in range(a+1,b+1):
            offset=split-a-1
            cost+=to_left[offset]-to_right[offset]
            candidates.append((round(cost,12),abs(split-(a+b+1)/2),split))
        cuts.append(start+min(candidates)[2])
    edges=[start]+cuts+[end+1]
    weights=[clock.boundary(b)-clock.boundary(a) for a,b in zip(edges,edges[1:])]
    return weights,{'method':'ordered_pose_similarity','source_bins':[[a,b] for a,b in zip(edges,edges[1:])]}


FULL_INTERVAL_LIMIT = 12


def supplement_spans(indices, times, exposures, distance, tolerance, *, cycle=None, excluded=()):
    """Check wider source spans first and accept meaningful weighted error reductions."""
    selected = sorted(set(indices))
    excluded = set(excluded)
    size = len(times)

    def timestamp(i):
        return times[i % size] + (i // size) * (cycle or 0)

    def measure(points):
        errors = []
        for i in range(points[0] + 1, points[-1]):
            if i % size in excluded:
                continue
            nearest = min(points, key=lambda j: abs(timestamp(j) - timestamp(i)))
            errors.append((distance(i % size, nearest % size), exposures[i % size]))
        return sum(error ** 2 * weight for error, weight in errors), max(
            (error for error, _ in errors), default=0)

    added = []
    while True:
        ends = selected[1:] + ([selected[0] + size] if cycle else [])
        spans = sorted(zip(selected, ends), key=lambda pair: -(pair[1] - pair[0]))
        for left, right in spans:
            candidates = [i for i in range(left + 1, right) if i % size not in excluded]
            before, peak = measure([left, right])
            if not candidates or before <= 1e-12 or (len(selected) >= 7 and peak <= tolerance):
                continue
            after, index = min((measure([left, i, right])[0], i) for i in candidates)
            if after >= .85 * before:
                continue
            added.append(index % size)
            selected = sorted([*selected, index % size])
            break
        else:
            return selected, added


def adaptive_rhythm(scorer, times, exposures, tolerance, *, anchors=(), cycle=None):
    """Select representative poses and fill the widest gaps using source timing."""
    selection = scorer.select(tolerance, anchors=anchors)
    size = len(times)
    primary = [index for index in selection['indices'] if index < size]
    selected, added = supplement_spans(
        primary, times, exposures, scorer.distance, tolerance, cycle=cycle)
    selection.update(primary_indices=primary, indices=selected, count=len(selected),
                     span_supplements=added, method='adaptive_rhythm')
    return selected, selection


def sample_video(video, start, end, motion_type,
                 seconds=None, quality='compact',foreground=None,
                 *, pose_only=False):
    if quality not in PROFILES:
        raise ValueError('Unknown sampling quality')
    if motion_type not in ('loop', 'return_to_start', 'hold_end_pose'):
        raise ValueError('Unknown motion type')
    seconds = 1 if seconds is None else seconds
    if motion_type != 'loop' and 0 <= start <= end and end - start + 1 <= FULL_INTERVAL_LIMIT:
        clock = FrameClock.read(video)
        if end >= len(clock.pts):
            raise ValueError('Sampling interval extends beyond source video')
        indices = list(range(start, end + 1))
        from equal_playback import from_sequence
        _, playback = from_sequence(indices, seconds)
        return indices, dict(strategy='full_interval', analysis_frames=len(indices),
                             review_required=True, **playback,
                             source_timestamps_seconds=[float(clock.boundary(i)) for i in indices])
    from select_segment import features
    images, _ = features(video, start, end, full_rate=True,
                         subject_only=motion_type in ('return_to_start','loop'),foreground=foreground,
                         horizontal_background=motion_type=='loop')
    if motion_type == 'loop':
        from loop_sampling import exclude_closing_frame
        from equal_playback import from_sequence
        clock = FrameClock.read(video)
        durations = [float(clock.boundary(i+1)-clock.boundary(i)) for i in range(start,end+1)]
        if len(images) < 2:
            raise ValueError('A loop requires at least two animated source frames')
        source = list(range(len(images)))
        complete, check = exclude_closing_frame(images, dict(source_sequence=source,
            slots=len(source), cells=len(source), phase=0), {})
        effective = complete['source_sequence']
        if len(effective) <= FULL_INTERVAL_LIMIT:
            chosen, selection = complete, dict(method='full_interval', **check)
            selection.update(count=len(effective), playback_frames=len(effective), source_phase=0)
        else:
            size = len(effective)
            times = [float(clock.center(start+i)) for i in effective]
            active = [images[i] for i in effective]
            selected, selection = adaptive_rhythm(
                AdaptiveScorer([*active, active[0]]), times, durations[:size],
                PROFILES[quality], cycle=sum(durations[:size]))
            if len(selected) < 2:
                raise ValueError('No distinct moving pose found in the loop; review the source interval')
            selection['source_endpoint'] = check['endpoint_exclusion']
            chosen, selection = exclude_closing_frame(active, dict(
                source_sequence=selected, slots=len(selected), cells=len(selected), phase=0), selection)
            selection.update(count=chosen['cells'], playback_frames=chosen['slots'], source_phase=chosen['phase'])
            selection['span_supplements'] = [start+i for i in selection['span_supplements']]
        endpoint=selection['endpoint_exclusion']
        for key in ('first','last','removed_source_index','remaining_last'):
            if key in endpoint:endpoint[key]+=start
        endpoint['index_space']='source_video_frame'
        sequence=[start+i for i in chosen['source_sequence']]
        indices,playback=from_sequence(sequence,seconds)
        playback['playback'].update(source_phase_offset=chosen['phase'],count_basis=selection['method'])
        selection['indices']=[i-start for i in indices]
        return indices,dict(strategy='circular_equal_clock',quality=quality,selection=selection,
            timing_assignment=dict(method=selection['method'],phase_origin_offset=chosen['phase'],
                clock_mode=selection['clock_mode'],endpoint_exclusion=selection['endpoint_exclusion'],
                error_scope=selection.get('error_scope','adaptive_selection'),
                max_reconstruction_error=chosen.get('max_error'),virtual_endpoint_exported=False),
            analysis_frames=len(images),review_required=True,**playback)
    anchors = extent_anchors(images) if motion_type == 'return_to_start' else []
    clock = FrameClock.read(video)
    selected, selection = adaptive_rhythm(
        AdaptiveScorer(images), [float(clock.center(i)) for i in range(start,end+1)],
        [float(clock.boundary(i+1)-clock.boundary(i)) for i in range(start,end+1)],
        PROFILES[quality], anchors=anchors)
    selection['span_supplements'] = [start+i for i in selection['span_supplements']]
    selection['extent_anchors'] = anchors
    indices = [start+i for i in selected]
    if pose_only:
        return indices, dict(strategy='local_novelty', quality=quality,
                             analysis_frames=len(images), selection=selection,
                             review_required=True,
                             source_timestamps_seconds=[float(clock.boundary(i)) for i in indices])
    weights,timing_assignment=pose_timing(images,indices,clock,start,end)
    report=dict(strategy='local_novelty',quality=quality,analysis_frames=len(images),
                analysis_size=list(images[0].size),selection=selection,
                review_required=True,timing_assignment=timing_assignment)
    from equal_playback import build
    indices,playback=build(indices,weights,seconds)
    report.update(playback)
    report['source_timestamps_seconds']=[float(clock.boundary(i)) for i in indices]
    return indices, report
