"""
Concatenation Module
Handles joining of video chunks with transitions
"""
import ffmpeg
import random


def concatenate_chunks(chunk_files, transition_type='fade'):
    """
    Concatenate video chunks with optional transitions.
    
    Args:
        chunk_files: List of video chunk paths
        transition_type: 'fade', 'wipe', 'dissolve', None
    
    Returns:
        FFmpeg video stream
    """
    if transition_type and (transition_type == 'random' or transition_type in ['fade', 'wipe', 'dissolve']) and len(chunk_files) > 1:
        return concatenate_with_transitions(chunk_files, transition_type)
    else:
        # Simple concatenation without transitions
        inputs = [ffmpeg.input(f) for f in chunk_files]
        joined = ffmpeg.concat(*inputs, v=1, a=0).node
        return joined[0]


def concatenate_with_transitions(chunk_files, transition_type, transition_duration=1.0):
    """
    Concatenate chunks with xfade transitions.
    
    Args:
        chunk_files: List of video chunk paths
        transition_type: 'fade', 'wipe', 'dissolve'
        transition_duration: Transition duration in seconds
    
    Returns:
        FFmpeg video stream with transitions
    """
    if len(chunk_files) < 2:
        return ffmpeg.input(chunk_files[0])
    
    # Get duration of each chunk for offset calculation
    durations = []
    for chunk in chunk_files:
        probe = ffmpeg.probe(chunk)
        video_info = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        durations.append(float(video_info['duration']))
    
    # Build xfade chain
    inputs = [ffmpeg.input(f) for f in chunk_files]
    
    current = inputs[0]
    offset = durations[0] - transition_duration
    
    for i in range(1, len(inputs)):
        # Handle random transition per cut
        t_type = transition_type
        if transition_type == 'random':
            t_type = random.choice(['fade', 'wipeleft', 'wiperight', 'slideleft', 'slideright', 'dissolve', 'circleopen'])

        current = ffmpeg.filter(
            [current, inputs[i]],
            'xfade',
            transition=t_type,
            duration=transition_duration,
            offset=offset
        )
        if i < len(inputs) - 1:
            offset += durations[i] - transition_duration
    
    return current
