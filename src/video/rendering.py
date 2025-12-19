"""
Rendering Module
Handles rendering of individual video chunks using MoviePy with parallel execution and checkpoint support.
"""
import os
import json
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing
from .visual_effects import apply_visual_effect


# ============================================================================
# CHECKPOINT HELPERS
# ============================================================================

def save_checkpoint(checkpoint_path, chunk_files):
    """Save rendering progress to a checkpoint file."""
    data = {
        "completed_scenes": len(chunk_files),
        "chunk_files": chunk_files,
        "timestamp": datetime.now().isoformat()
    }
    with open(checkpoint_path, 'w') as f:
        json.dump(data, f, indent=2)


def load_checkpoint(checkpoint_path):
    """Load rendering progress from a checkpoint file."""
    if not os.path.exists(checkpoint_path):
        return None
    try:
        with open(checkpoint_path, 'r') as f:
            return json.load(f)
    except:
        return None


# ============================================================================
# MAIN RENDERING FUNCTIONS
# ============================================================================

def render_scene_chunks(image_paths, scene_durations, temp_dir, effect_type='ken_burns', checkpoint_path=None):
    """
    Render individual scene chunks with visual effects (PARALLEL with checkpointing).
    
    Args:
        image_paths: List of image file paths
        scene_durations: List of durations in seconds
        temp_dir: Directory for temporary chunk files
        effect_type: Type of visual effect to apply
        checkpoint_path: Optional path for checkpoint file (enables resume)
    
    Returns:
        List of rendered chunk file paths (ordered by scene index)
    """
    # ------------------------------------------------------------------
    # INPUT VALIDATION
    # ------------------------------------------------------------------
    original_count = len(image_paths)
    valid_inputs = []
    missing_files = []
    
    for img_path, duration in zip(image_paths, scene_durations):
        if os.path.exists(img_path):
            valid_inputs.append((img_path, duration))
        else:
            missing_files.append(img_path)
            print(f"⚠️ Missing input file: {img_path}")
    
    if missing_files:
        print(f"⚠️ Warning: {len(missing_files)} of {original_count} input files missing")
    
    if not valid_inputs:
        raise ValueError("No valid input files found. Cannot proceed with rendering.")
    
    print(f"✓ Validated {len(valid_inputs)} of {original_count} inputs")
    
    # Unpack validated inputs
    image_paths = [v[0] for v in valid_inputs]
    scene_durations = [v[1] for v in valid_inputs]
    
    # ------------------------------------------------------------------
    # CHECKPOINT LOADING
    # ------------------------------------------------------------------
    chunk_files = [None] * len(image_paths)  # Pre-allocate for order preservation
    start_index = 0
    
    if checkpoint_path:
        checkpoint_data = load_checkpoint(checkpoint_path)
        if checkpoint_data:
            saved_chunks = checkpoint_data.get('chunk_files', [])
            # Validate saved chunks still exist
            valid_saved = [c for c in saved_chunks if c and os.path.exists(c)]
            if valid_saved:
                for i, chunk in enumerate(valid_saved):
                    if i < len(chunk_files):
                        chunk_files[i] = chunk
                start_index = len(valid_saved)
                print(f"[RESUME] Resuming from checkpoint: {start_index} scenes already rendered")
    
    # ------------------------------------------------------------------
    # PARALLEL RENDERING
    # ------------------------------------------------------------------
    # Reduce workers for RAM safety (FFmpeg + MoviePy are memory-intensive)
    max_workers = min(multiprocessing.cpu_count() - 1, 4)
    max_workers = max(1, max_workers)  # At least 1 worker
    
    remaining_count = len(image_paths) - start_index
    if remaining_count <= 0:
        print("[OK] All scenes already rendered from checkpoint")
        return [f for f in chunk_files if f is not None]
    
    print(f"[RENDER] Rendering {remaining_count} chunks in parallel (workers: {max_workers})...")
    
    # Prepare task arguments (only for scenes not yet rendered)
    tasks = []
    for i in range(start_index, len(image_paths)):
        img_path = image_paths[i]
        duration = scene_durations[i]
        chunk_path = os.path.join(temp_dir, f"scene_{i:03d}.mp4")
        tasks.append((i, img_path, chunk_path, duration, effect_type))
    
    errors = []
    completed_since_checkpoint = 0
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_idx = {
            executor.submit(_render_chunk_worker, *task): task[0] 
            for task in tasks
        }
        
        # Collect results as they complete
        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            try:
                result_path = future.result()
                if result_path:
                    chunk_files[idx] = result_path
                    completed_since_checkpoint += 1
                    print(f"   ✓ Chunk {idx+1}/{len(image_paths)} complete")
                    
                    # Save checkpoint every 5 scenes
                    if checkpoint_path and completed_since_checkpoint % 5 == 0:
                        valid_chunks = [f for f in chunk_files if f is not None]
                        save_checkpoint(checkpoint_path, valid_chunks)
                        print(f"   [SAVE] Checkpoint saved ({len(valid_chunks)} scenes)")
                        
            except Exception as e:
                errors.append((idx, str(e)))
                print(f"   ✗ Chunk {idx+1} failed: {e}")
    
    # ------------------------------------------------------------------
    # FINALIZE
    # ------------------------------------------------------------------
    if errors:
        print(f"⚠️ {len(errors)} chunk(s) failed to render")
    
    # Save final checkpoint
    if checkpoint_path:
        valid_chunks = [f for f in chunk_files if f is not None]
        save_checkpoint(checkpoint_path, valid_chunks)
        print(f"[SAVE] Final checkpoint saved ({len(valid_chunks)} scenes)")
    
    # Return ordered list of successful chunks (filter None)
    return [f for f in chunk_files if f is not None]


def _render_chunk_worker(idx, img_path, chunk_path, duration, effect_type):
    """Worker function for parallel rendering."""
    render_single_chunk(img_path, chunk_path, duration, effect_type)
    return chunk_path


def render_single_chunk(image_path, output_path, duration, effect_type='ken_burns'):
    """
    Render a single image with effect into a video chunk.
    
    args:
        image_path: Input image path
        output_path: Output video chunk path
        duration: Duration in seconds
        effect_type: 'ken_burns', 'zoom_in', 'zoom_out', 'pan_left', 'pan_right', 'static', etc.
    """
    # Validation to prevent errors on 0 duration
    duration = max(0.1, duration)
    clip = None
    
    try:
        # Apply visual effect (returns a VideoClip)
        clip = apply_visual_effect(image_path, duration, effect_type)
        
        # Write to file
        # codec='libx264', audio=False, fps=30
        # threads=4 for speed
        # preset='medium' is default
        clip.write_videofile(
            output_path,
            fps=30,
            codec='libx264',
            audio=False,
            preset='medium',
            threads=4,
            logger='bar'  # Progress bar
        )
        
    except Exception as e:
        raise RuntimeError(f"Failed to render chunk {output_path}: {str(e)}")
        
    finally:
        # CLEANUP to avoid memory leaks and file locks
        if clip:
            try:
                clip.close()
                # Also close the internal image clip if simpler cleanup didn't catch it
                if hasattr(clip, 'img'):
                    del clip.img
            except:
                pass
