"""Source presentation times and bounded playback budgets (20 ms preview grid)."""
from fractions import Fraction
import bisect
import json
import math
import subprocess

QUANTUM_MS = 20


def total_ticks(seconds):
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('Duration must be finite and positive')
    ticks = int(Fraction(str(seconds)) * 1000 // QUANTUM_MS)
    if ticks < 1:
        raise ValueError('Duration below 20 ms preview resolution')
    return ticks


class FrameClock:
    def __init__(self, timestamps, end_time):
        self.pts = [Fraction(str(t)) for t in timestamps]
        self.end = Fraction(str(end_time))
        if (not self.pts or any(b <= a for a, b in zip(self.pts, self.pts[1:]))
                or self.end <= self.pts[-1]):
            raise ValueError('Invalid presentation timestamps')

    def boundary(self, index):
        if type(index) is not int or not 0 <= index <= len(self.pts):
            raise ValueError('Frame boundary outside source')
        return self.end if index == len(self.pts) else self.pts[index]

    def center(self, index):
        return (self.boundary(index) + self.boundary(index + 1)) / 2

    @classmethod
    def read(cls, video):
        data = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
            'frame=best_effort_timestamp_time,duration_time,pkt_duration_time:'
            'stream=avg_frame_rate,duration:format=duration', '-of', 'json', str(video)]))
        frames = data.get('frames', [])
        if not frames or any('best_effort_timestamp_time' not in f for f in frames):
            raise ValueError('Source has no usable presentation timestamps')
        pts = [Fraction(f['best_effort_timestamp_time']) for f in frames]
        duration = frames[-1].get('duration_time', frames[-1].get('pkt_duration_time'))
        if duration and Fraction(duration) > 0:
            end = pts[-1] + Fraction(duration)
        else:
            stream = data['streams'][0]
            # Stream duration is relative to its start, not necessarily timestamp zero.
            duration = stream.get('duration')
            if duration and duration != 'N/A':
                end = pts[0] + Fraction(duration)
            elif len(pts) > 1:
                end = pts[-1] + (pts[-1] - pts[-2])
            else:
                rate = Fraction(stream['avg_frame_rate'])
                if rate <= 0:
                    raise ValueError('Cannot determine final source frame duration')
                end = pts[-1] + 1 / rate
            if end <= pts[-1]:
                raise ValueError('Final source duration is inconsistent with timestamps')
        return cls(pts, end)


def allocate_ticks(weights, ticks):
    if not weights or any(not math.isfinite(w) or w <= 0 for w in weights):
        raise ValueError('Timing weights must be finite and positive')
    if ticks < len(weights):
        raise ValueError('Too many images for phase time budget; use fewer samples or a longer duration')
    weights = [Fraction(w) for w in weights]
    total, cumulative, edges = sum(weights), 0, [0]
    for i, weight in enumerate(weights[:-1]):
        cumulative += weight
        ideal = round(cumulative / total * ticks)
        edges.append(max(edges[-1] + 1, min(ticks - (len(weights) - i - 1), ideal)))
    edges.append(ticks)
    return [b - a for a, b in zip(edges, edges[1:])]


def y_weights(clock, indices, start, end):
    if (not indices or indices != sorted(set(indices)) or indices[0] != start
            or indices[-1] != end or not 0 <= start <= end < len(clock.pts)):
        raise ValueError('Timing indices must include ordered endpoints within source')
    edges = ([clock.boundary(start)]
             + [(clock.center(a) + clock.center(b)) / 2 for a, b in zip(indices, indices[1:])]
             + [clock.boundary(end + 1)])
    return [b - a for a, b in zip(edges, edges[1:])]
