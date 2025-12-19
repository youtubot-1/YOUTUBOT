"""
Video Editor Package
Modularized video generation pipeline with checkpoint support.
"""
import os
from .duration import get_audio_duration, calculate_scene_durations
from .rendering import render_scene_chunks
from .concatenation import concatenate_chunks
from .subtitles import add_subtitles
from .effects import add_overlay_effects
from .audio import mix_audio
from .output import render_final_video
from .utils import cleanup_temp_files


def create_video(audio_path, image_paths, output_path, script_path=None, music_path=None, 
                 effect_type='random', transition_type='random', enable_subtitles=True, 
                 enable_overlays=True, subtitle_style='default', enable_checkpoint=True):
    """
    Creates a video from images and audio using FFmpeg.
    
    Args:
        enable_checkpoint: If True, saves progress every 5 scenes (default: True)
    """
    
    # Setup checkpoint path
    checkpoint_path = None
    if enable_checkpoint:
        checkpoint_path = output_path.replace('.mp4', '_checkpoint.json')
    
    # 1. Get scene durations
    total_audio_duration = get_audio_duration(audio_path)
    
    scene_durations = []
    if script_path and os.path.exists(script_path):
        import json
        with open(script_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            scenes = data.get('scenes', [])
            scene_durations = calculate_scene_durations(scenes, total_audio_duration)
    
    # Fallback logic
    if not scene_durations and image_paths:
         per_image = total_audio_duration / len(image_paths)
         scene_durations = [per_image] * len(image_paths)
    
    # 2. Render video chunks (with checkpoint support)
    temp_dir = os.path.join(os.path.dirname(output_path), "temp_chunks")
    os.makedirs(temp_dir, exist_ok=True)
    
    chunk_files = render_scene_chunks(
        image_paths, 
        scene_durations, 
        temp_dir, 
        effect_type=effect_type,
        checkpoint_path=checkpoint_path
    )
    
    if not chunk_files:
        raise Exception("No video chunks were generated successfully.")
    
    # 3. Concatenate and apply post-processing
    video_stream = concatenate_chunks(chunk_files, transition_type)
    
    # 4. Add subtitles
    if enable_subtitles:
        video_stream = add_subtitles(video_stream, audio_path, output_path, style=subtitle_style)
    
    # 5. Add visual effects overlay
    if enable_overlays:
        video_stream = add_overlay_effects(video_stream)
    
    # 6. Mix audio (narration + music)
    audio_stream = mix_audio(audio_path, music_path)
    
    # 7. Render final video
    render_final_video(video_stream, audio_stream, output_path)
    
    # 8. Cleanup
    cleanup_temp_files(temp_dir)
    
    # 9. Cleanup checkpoint on success
    if checkpoint_path and os.path.exists(checkpoint_path):
        os.remove(checkpoint_path)
        print("[OK] Cleaned up checkpoint file")
    
    print(f"[OK] Video creation complete: {output_path}")
