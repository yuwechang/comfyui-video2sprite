"""Engine playback is an equal-duration sequence; GIF is only its quantized preview."""
import math


def gif_ticks(sequence, seconds):
    """Round cumulative equal-slot boundaries to GIF centiseconds, never pose weights."""
    if not sequence or not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('Need a positive duration and nonempty playback sequence')
    total = round(seconds * 100)
    if abs(total / 100 - seconds) > 1e-9:
        raise ValueError('GIF duration must be representable in centiseconds')
    edges = [round(i * total / len(sequence)) for i in range(len(sequence) + 1)]
    ticks = [(b-a)*10 for a,b in zip(edges,edges[1:])]
    # Very fast GIFs are also inconsistently clamped by viewers; do not silently
    # omit slots or change the engine FPS to fit the preview format.
    if min(ticks) < 10:
        raise ValueError('Equal playback exceeds GIF time resolution; no frames were dropped')
    return ticks


def cell_timings(sequence, seconds, cells):
    durations = [0] * cells
    for cell, duration in zip(sequence, gif_ticks(sequence, seconds)):
        if type(cell) is not int or not 0 <= cell < cells:
            raise ValueError('Playback cell outside spritesheet')
        durations[cell] += duration
    return durations


def from_sequence(source_sequence,seconds):
    indices=sorted(set(source_sequence));cells={value:i for i,value in enumerate(indices)}
    sequence=[cells[value] for value in source_sequence]
    playback=dict(mode='equal_slots',fps=len(sequence)/seconds,sequence=sequence,
                  frames=len(sequence),seconds=seconds,slot_seconds=seconds/len(sequence),
                  primary_source_indices=indices,gif_quantum_ms=10,
                  gif_slot_durations_ms=gif_ticks(sequence,seconds))
    return indices,dict(playback=playback,frame_durations_ms=cell_timings(sequence,seconds,len(indices)))


def presentation(frames,durations,playback=None):
    if playback:
        validate(playback,durations)
        return [frames[i] for i in playback['sequence']],playback['gif_slot_durations_ms']
    return frames,durations


def build(indices, weights, seconds):
    """Assign equal playback slots using the selected source coverage."""
    if len(indices) != len(weights) or not indices or any(w <= 0 for w in weights):
        raise ValueError('Need a positive source coverage for every selected pose')
    if list(indices) != sorted(set(indices)):
        raise ValueError('Selected source frames must be unique and ordered')
    counts = [max(1, round(float(w / min(weights)))) for w in weights]
    frames = list(indices)
    sequence = [cell for cell,count in enumerate(counts) for _ in range(count)]
    durations = cell_timings(sequence, seconds, len(frames))
    total_weight = float(sum(weights))
    ideal_edges = [0.0]
    actual_edges = [0.0]
    for weight,count in zip(weights,counts):
        ideal_edges.append(ideal_edges[-1]+float(weight)/total_weight)
        actual_edges.append(actual_edges[-1]+count/len(sequence))
    playback = dict(mode='equal_slots', fps=len(sequence)/seconds, sequence=sequence,
                    frames=len(sequence), seconds=seconds, slot_seconds=seconds/len(sequence),
                    primary_source_indices=frames,
                    count_basis='shortest_selected_source_coverage',
                    max_source_boundary_error_seconds=max(abs(a-b)*seconds for a,b in zip(ideal_edges,actual_edges)),
                    gif_quantum_ms=10, gif_slot_durations_ms=gif_ticks(sequence,seconds))
    return frames, dict(playback=playback,frame_durations_ms=durations)


def validate(playback, durations):
    sequence = playback['sequence']
    seconds = playback['seconds']
    if (playback.get('mode') != 'equal_slots' or playback['frames'] != len(sequence)
            or not math.isclose(playback['fps'],len(sequence)/seconds)
            or not math.isclose(playback['slot_seconds'],seconds/len(sequence))
            or sum(b<a for a,b in zip(sequence,sequence[1:]+sequence[:1]))>1
            or set(sequence) != set(range(len(durations)))
            or durations != cell_timings(sequence,seconds,len(durations))
            or playback['gif_slot_durations_ms'] != gif_ticks(sequence,seconds)):
        raise ValueError('Equal playback sequence differs from GIF timing')
