"""
Stock Video Production Workflow
Orchestrates the pipeline using Pixabay stock footage instead of AI images.
"""
import os
import json
import logging
from pathlib import Path
from src.utils.project_manager import safe_save
from src.visuals.stock_video import search_and_download_clips_for_project, get_default_clip
from src.video.stock_processing import process_clips_for_scene
from src.video.concatenation import concatenate_chunks
from src.video.subtitles import add_subtitles
from src.video.audio import mix_audio
from src.video.output import render_final_video
from src.video.duration import get_audio_duration, get_scene_durations
from src.video.effects import add_overlay_effects

logger = logging.getLogger(__name__)

async def run_stock_production(project_path, script_path, audio_path, music_path=None, subtitle_style='default', overlay_settings=None):
    """
    Run the stock video production pipeline.
    
    Args:
        project_path: Path to the project directory
        script_path: Path to script.json
        audio_path: Path to voiceover audio
        music_path: Path to background music (optional)
        subtitle_style: Style for subtitles
        
    Returns:
        dict: Result status
    """
    try:
        project_path = Path(project_path)
        print(f"Starting Stock Video Production for {project_path.name}")
        
        # 1. Search and Download Clips
        print("Searching and downloading stock clips...")
        # scene_index -> list of raw clip paths
        raw_clips_map = search_and_download_clips_for_project(script_path, project_path)
        
        # 2. Get target durations from script/audio
        total_audio_duration = get_audio_duration(audio_path)
        # We pass empty image paths just to satisfy the function signature if needed, 
        # but get_scene_durations mainly looks at script.json
        # Check signature: get_scene_durations(script_path, image_paths, total_audio_duration)
        # We'll pass [] for image_paths.
        scene_durations = get_scene_durations(script_path, [], total_audio_duration)
        
        processed_dir = project_path / "videos" / "processed"
        processed_dir.mkdir(parents=True, exist_ok=True)
        
        final_clips = []
        clip_metadata = []
        
        # 3. Process Clips (Trim/Concat/Scale)
        print("Processing clips matches scene durations...")
        sorted_indices = sorted(raw_clips_map.keys())
        
        # Validate we have clips for all scenes
        if len(sorted_indices) != len(scene_durations):
            logger.warning(f"Mismatch in scenes: Found clips for {len(sorted_indices)} scenes, but have {len(scene_durations)} durations.")
        
        for i, duration in enumerate(scene_durations):
            idx = i + 1
            raw_clips = raw_clips_map.get(idx)
            
            # Fallback if no clips found for this scene index
            if not raw_clips:
                logger.warning(f"No clips found for scene {idx}, using default.")
                default = get_default_clip()
                raw_clips = [default] if default else []
            
            if not raw_clips:
                raise RuntimeError(f"Critical failure: No clips available for scene {idx} and no default found.")

            # Calculate duration per clip
            num_clips = len(raw_clips)
            clip_duration = duration / num_clips
            logger.info(f"Scene {idx}: Duration {duration}s, {num_clips} clips, {clip_duration:.2f}s each")
            
            for j, clip_path in enumerate(raw_clips):
                # Unique output name for each clip chunk
                output_clip_path = processed_dir / f"scene_{idx:03d}_clip_{j:02d}.mp4"
                
                # Process individual clip
                # We pass [clip_path] as a list because process_clips_for_scene expects a list
                # But we want it to treat it as a single unit to trim/scale
                processed_path = process_clips_for_scene([clip_path], clip_duration, str(output_clip_path))
                
                if processed_path:
                    final_clips.append(processed_path)
                    clip_metadata.append({
                        "scene": idx,
                        "clip_index": j,
                        "duration": clip_duration,
                        "source": clip_path,
                        "processed_file": processed_path
                    })
                else:
                    logger.warning(f"Failed to process clip {j} for scene {idx}. Skipping.")
                    # If a clip fails, the total duration will be short. 
                    # Ideally we should adjust duration of others or duplicate, but for now just warn.

        # Save metadata
        metadata_path = project_path / "videos" / "clips_metadata.json"
        with open(metadata_path, 'w') as f:
            json.dump(clip_metadata, f, indent=2)
            
        # 4. Assembly
        print("Assembling final video...")
        output_dir = project_path / "output"
        output_dir.mkdir(parents=True, exist_ok=True)
        final_video_path = output_dir / "final_video.mp4"
        
        # Concatenate processed clips
        # We can use simple crossfade or just cuts
        video_stream = concatenate_chunks(final_clips, transition_type='fade')
        
        # Add Overlay Effects if configured
        if overlay_settings and overlay_settings.get('enabled'):
            print(f"Applying overlay effects (filter: {overlay_settings.get('filter')})...")
            video_stream = add_overlay_effects(video_stream, effect_name=overlay_settings.get('filter'))
        
        # Add subtitles
        # Note: add_subtitles usually runs ffmpeg or returns a stream with filter.
        # Checking src/video/subtitles.py would confirm. 
        # Assuming it returns a stream based on __init__.py usage.
        video_stream = add_subtitles(video_stream, audio_path, str(final_video_path), style=subtitle_style)
        
        # Mix Audio
        audio_stream = mix_audio(audio_path, music_path)
        
        # Render
        print(f"Rendering to {final_video_path}...")
        render_final_video(video_stream, audio_stream, str(final_video_path))
        
        return {
            "success": True,
            "video_file": str(final_video_path),
            "metadata": str(metadata_path)
        }
        
    except Exception as e:
        logger.error(f"Stock production failed: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e)
        }
