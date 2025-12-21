import os
import json
import logging
import asyncio
from typing import List, Optional, Callable
from src.config.config_manager import VideoConfig
# Reuse existing assembly logic components
from src.video.rendering import render_scene_chunks
from src.video.concatenation import concatenate_chunks
from src.video.subtitles import add_subtitles
from src.video.audio import mix_audio
from src.video.output import render_final_video
from src.video.utils import cleanup_temp_files
from src.video.duration import get_audio_duration, calculate_scene_durations
from src.video.stock_processing import process_clips_for_scene

logger = logging.getLogger(__name__)

# Type alias for progress callback
ProgressCallback = Optional[Callable[[int, str], None]]


async def run_video_workflow(
    config: VideoConfig,
    on_progress: ProgressCallback = None
):
    """
    Orchestrate video assembly from a project file.
    
    Args:
        config: VideoConfig with all settings
        on_progress: Optional callback function(progress: int, phase: str)
                     Progress is 0-100 for this workflow's portion.
    """
    def report(progress: int, phase: str):
        """Report progress if callback is provided."""
        if on_progress:
            try:
                on_progress(progress, phase)
            except Exception as e:
                logger.warning(f"Progress callback failed: {e}")
    
    print(f"[VIDEO] Starting Video Assembly for: {config.project_file}")
    report(5, "Loading Project")
    
    # 1. Load Project
    with open(config.project_file, 'r', encoding='utf-8') as f:
        project_data = json.load(f)
        
    scenes = project_data.get('scenes', [])
    audio_path = project_data.get('audio_path')
    
    if not audio_path or not os.path.exists(audio_path):
        raise ValueError(f"Valid audio_path not found in project: {audio_path}")
    
    # Check visual mode (inferred from first scene)
    visual_mode = "unknown"
    if scenes and 'video_clips' in scenes[0]:
        visual_mode = "stock_video"
    elif scenes and 'image_path' in scenes[0]:
        visual_mode = "ai_images"
    
    print(f"   Mode determined: {visual_mode}")
    print(f"   Audio: {audio_path}")
    report(10, "Calculating Durations")
    
    # 2. Prepare Temp Dir
    output_dir = os.path.dirname(config.output_file)
    temp_dir = os.path.join(output_dir, "temp_chunks")
    os.makedirs(temp_dir, exist_ok=True)
    
    chunk_files = []
    
    try:
        # 3. Calculate Precise Durations (Audio Alignment)
        # Verify audio duration
        total_audio_duration = get_audio_duration(audio_path)
        print(f"   Audio Duration: {total_audio_duration:.2f}s")
        
        # Calculate scene durations based on script word count for better flow
        # This replaces the static 'duration' in project.json which is often an estimate
        scene_durations = calculate_scene_durations(scenes, total_audio_duration)
        print(f"   Calculated {len(scene_durations)} scene durations based on audio.")
        report(15, "Rendering Scenes")

        # 4. Render/Prepare Chunks - 15-60%
        total_scenes = len(scenes)
        
        if visual_mode == "ai_images":
            # Filter to valid images only (handle partial generation gracefully)
            valid_pairs = [(s, d) for s, d in zip(scenes, scene_durations) 
                           if s.get('image_path') and os.path.exists(s.get('image_path', ''))]
            
            if not valid_pairs:
                raise ValueError("No valid images available for video assembly")
            
            missing_count = len(scenes) - len(valid_pairs)
            if missing_count > 0:
                print(f"   Warning: Skipping {missing_count} scenes with missing images ({len(valid_pairs)}/{len(scenes)} available)")
            
            # Extract valid paths and durations
            valid_scenes, valid_durations = zip(*valid_pairs)
            image_paths = [s.get('image_path') for s in valid_scenes]
            scene_durations = list(valid_durations)
            
            # Using thread executor for CPU bound rendering
            loop = asyncio.get_running_loop()
            chunk_files = await loop.run_in_executor(
                None, 
                render_scene_chunks, 
                image_paths, 
                scene_durations, 
                temp_dir, 
                config.effect_type
            )
            report(60, "Scenes Rendered")
            
        elif visual_mode == "stock_video":
            # Use process_clips_for_scene from stock_processing logic
            loop = asyncio.get_running_loop()
            
            # Process scenes specifically with their calculated duration
            for i, (scene, duration) in enumerate(zip(scenes, scene_durations)):
                clips = scene.get('video_clips', [])
                if not clips:
                    logger.warning(f"Scene {i} has no clips.")
                    continue
                
                output_chunk = os.path.join(temp_dir, f"scene_stock_{i:03d}.mp4")
                
                # Run sync function in executor
                # process_clips_for_scene(clip_paths, target_duration, output_path)
                result_path = await loop.run_in_executor(
                    None,
                    process_clips_for_scene,
                    clips,
                    duration,
                    output_chunk
                )
                
                if result_path:
                    chunk_files.append(result_path)
                    print(f"   Processed scene {i+1}: {duration:.2f}s")
                    # Report scene progress (15-60 range)
                    scene_progress = 15 + int((i + 1) / total_scenes * 45)
                    report(scene_progress, f"Scene {i+1}/{total_scenes}")
                else:
                    raise RuntimeError(f"Failed to process stock clips for scene {i+1}")
            
        else:
            raise ValueError("Could not determine visual mode (missing image_path or video_clips in scenes)")

        if not chunk_files:
            raise RuntimeError("No video chunks generated.")

        # 5. Concatenate - 60-70%
        print("   Concatenating chunks...")
        report(65, "Concatenating")
        video_stream = concatenate_chunks(chunk_files, config.transition_type)
        
        # 6. Subtitles - 70-80%
        if config.subtitle_style:
            print("   Adding subtitles...")
            report(70, "Adding Subtitles")
            video_stream = add_subtitles(video_stream, audio_path, config.output_file, style=config.subtitle_style)
            
        # 6.5 Overlays - 80%
        if config.overlays:
            print(f"   Adding {len(config.overlays)} overlay(s)...")
            report(80, "Adding Overlays")
            from src.video.effects import add_overlay_effects
            for overlay_name in config.overlays:
                video_stream = add_overlay_effects(video_stream, effect_name=overlay_name)
            
        # 7. Audio Mix - 85%
        print("   Mixing audio...")
        report(85, "Mixing Audio")
        audio_stream = mix_audio(audio_path, config.background_music, music_volume=config.music_volume)
        
        # 8. Final Render - 90-100%
        print(f"   Rendering final video to: {config.output_file}")
        report(90, "Final Render")
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            render_final_video,
            video_stream,
            audio_stream,
            config.output_file
        )
        
        print(f"[OK] Video assembly complete: {config.output_file}")
        report(100, "Video Complete")
        return config.output_file

    finally:
        # Cleanup
        cleanup_temp_files(temp_dir)

# Removed inline process_stock_scenes as we now reuse src.video.stock_processing

