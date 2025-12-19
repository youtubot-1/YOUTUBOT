"""
Duration Calculation Module
Handles logic for calculating scene durations
"""
import os
import json
import ffmpeg


def get_audio_duration(audio_path):
    """Get total duration of audio file in seconds."""
    try:
        probe = ffmpeg.probe(audio_path)
        audio_stream = next(s for s in probe['streams'] if s['codec_type'] == 'audio')
        duration = float(audio_stream['duration'])
        print(f"Total audio duration: {duration:.2f}s")
        return duration
    except Exception as e:
        print(f"Warning: Could not determine audio duration: {e}")
        return 60.0  # Fallback


def get_video_duration(video_path):
    """Get total duration of video file in seconds."""
    try:
        probe = ffmpeg.probe(video_path)
        video_stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
        # Format might be float string
        return float(video_stream['duration'])
    except Exception as e:
        print(f"Warning: Could not determine video duration for {video_path}: {e}")
        return 0.0


def calculate_scene_durations(scenes, total_audio_duration):
    """
    Calculate duration for each scene based on word count proportion.
    
    Args:
        scenes: List of scene dictionaries (must contain 'narration' or 'text')
        total_audio_duration: Total audio duration in seconds
    
    Returns:
        List of durations in seconds for each scene
    """
    def get_text_len(scene):
        text = scene.get('narration') or scene.get('text') or ""
        return len(text.split())
    
    total_words = sum(get_text_len(scene) for scene in scenes)
    
    if total_words == 0:
        # Fallback if no narration: Divide equally
        if not scenes:
            return []
        print("Warning: No narration found in scenes. Using equal duration.")
        duration = total_audio_duration / len(scenes)
        return [duration] * len(scenes)
    
    scene_durations = []
    for scene in scenes:
        word_count = get_text_len(scene)
        proportion = word_count / total_words
        duration = total_audio_duration * proportion
        scene_durations.append(duration)
    
    return scene_durations
