"""
Stock Video Processing Module
Handles scaling, trimming, and concatenation of stock video clips with parallel execution.
"""
import ffmpeg
import os
import logging
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.video.duration import get_video_duration

logger = logging.getLogger(__name__)

TARGET_WIDTH = 1920
TARGET_HEIGHT = 1080


# ============================================================================
# CORE VIDEO OPERATIONS
# ============================================================================

def scale_video(input_path, output_path, width=TARGET_WIDTH, height=TARGET_HEIGHT):
    """
    Scale video to target resolution with crop (pan/scan style).
    """
    try:
        stream = ffmpeg.input(input_path)
        stream = ffmpeg.filter(stream, 'scale', w=width, h=height, force_original_aspect_ratio='increase')
        stream = ffmpeg.filter(stream, 'crop', w=width, h=height)
        stream = ffmpeg.filter(stream, 'setsar', sar='1:1')  # Normalize SAR for concat compatibility
        stream = ffmpeg.filter(stream, 'fps', fps=30, round='up')
        stream = ffmpeg.filter(stream, 'settb', expr='AVTB')
        stream = ffmpeg.output(stream, output_path, vcodec='libx264', crf=23, preset='fast')
        ffmpeg.run(stream, overwrite_output=True, quiet=True)
        return output_path
    except ffmpeg.Error as e:
        logger.error(f"Error scaling video {input_path}: {e.stderr.decode() if e.stderr else str(e)}")
        return None


def trim_video(input_path, output_path, duration):
    """
    Trim video to specific duration.
    """
    try:
        current_dur = get_video_duration(input_path)
        if current_dur <= duration:
            if input_path != output_path:
                shutil.copy2(input_path, output_path)
            return output_path

        stream = ffmpeg.input(input_path, t=duration)
        stream = ffmpeg.output(stream, output_path, vcodec='libx264')
        ffmpeg.run(stream, overwrite_output=True, quiet=True)
        return output_path
    except ffmpeg.Error as e:
        logger.error(f"Error trimming video {input_path}: {e}")
        return None


# ============================================================================
# PARALLEL WORKERS
# ============================================================================

def _scale_worker(idx, clip, scaled_name):
    """Worker for parallel scaling. Returns (idx, result)."""
    result = scale_video(clip, scaled_name)
    return (idx, result)


def _trim_worker(idx, clip_path, trimmed_name, duration):
    """Worker for parallel trimming. Returns (idx, result)."""
    result = trim_video(clip_path, trimmed_name, duration)
    return (idx, result)


# ============================================================================
# MAIN PROCESSING FUNCTION
# ============================================================================

def process_clips_for_scene(clip_paths, target_duration, output_path):
    """
    Process raw clips: validate, scale, trim, concatenate.
    Uses parallel execution for scaling and trimming.
    """
    if not clip_paths:
        return None
    
    # ------------------------------------------------------------------
    # INPUT VALIDATION
    # ------------------------------------------------------------------
    valid_clips = [c for c in clip_paths if os.path.exists(c)]
    missing = len(clip_paths) - len(valid_clips)
    if missing > 0:
        logger.warning(f"Skipping {missing} missing clip(s)")
    
    if not valid_clips:
        logger.error("No valid clips found for scene")
        return None
    
    clip_paths = valid_clips
    temp_files = []
    
    try:
        # ------------------------------------------------------------------
        # 1. PARALLEL SCALING
        # ------------------------------------------------------------------
        scaled_clips = [None] * len(clip_paths)  # Pre-allocate for order
        scale_tasks = []
        
        for i, clip in enumerate(clip_paths):
            scaled_name = output_path.replace(".mp4", f"_temp_scale_{i}.mp4")
            temp_files.append(scaled_name)
            scale_tasks.append((i, clip, scaled_name))
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(_scale_worker, *task): task[0]
                for task in scale_tasks
            }
            for future in as_completed(futures):
                idx, result = future.result()
                if result:
                    scaled_clips[idx] = result
        
        # Filter None while preserving order
        scaled_clips = [c for c in scaled_clips if c is not None]
        
        if not scaled_clips:
            logger.error("All clips failed to scale")
            return None
        
        # ------------------------------------------------------------------
        # 2. PARALLEL TRIMMING
        # ------------------------------------------------------------------
        num_clips = len(scaled_clips)
        time_per_clip = target_duration / num_clips
        
        trimmed_clips = [None] * num_clips  # Pre-allocate for order
        trim_tasks = []
        
        for i, clip_path in enumerate(scaled_clips):
            trimmed_name = clip_path.replace(".mp4", "_trimmed.mp4")
            temp_files.append(trimmed_name)
            trim_tasks.append((i, clip_path, trimmed_name, time_per_clip))
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {
                executor.submit(_trim_worker, *task): task[0]
                for task in trim_tasks
            }
            for future in as_completed(futures):
                idx, result = future.result()
                if result:
                    trimmed_clips[idx] = result
        
        # Filter None while preserving order
        trimmed_clips = [c for c in trimmed_clips if c is not None]
        
        if not trimmed_clips:
            logger.error("All clips failed to trim")
            return None
        
        # ------------------------------------------------------------------
        # 3. CONCATENATE
        # ------------------------------------------------------------------
        if len(trimmed_clips) > 1:
            concat_temp = output_path.replace(".mp4", "_temp_concat.mp4")
            temp_files.append(concat_temp)
            
            inputs = [ffmpeg.input(f) for f in trimmed_clips]
            stream = ffmpeg.concat(*inputs, v=1, a=0)
            out = ffmpeg.output(stream, concat_temp, vcodec='libx264')
            ffmpeg.run(out, overwrite_output=True, quiet=True)
            
            source_for_trim = concat_temp
        else:
            source_for_trim = trimmed_clips[0]
        
        # ------------------------------------------------------------------
        # 4. FINAL TRIM
        # ------------------------------------------------------------------
        res = trim_video(source_for_trim, output_path, target_duration)
        return res if res else None

    except Exception as e:
        logger.error(f"Error processing scene clips: {e}")
        return None
        
    finally:
        # Cleanup temps
        for f in temp_files:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except:
                    pass
