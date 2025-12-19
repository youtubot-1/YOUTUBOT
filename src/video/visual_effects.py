"""
Visual Effects Module
Handles generation of visual effects using MoviePy
"""
import random
import math
import PIL.Image

# Patch ANTIALIAS for MoviePy compatibility with newer Pillow
if not hasattr(PIL.Image, 'ANTIALIAS'):
    PIL.Image.ANTIALIAS = PIL.Image.LANCZOS

from moviepy.editor import ImageClip, CompositeVideoClip


def apply_visual_effect(image_path, duration, effect_type):
    """
    Apply visual effects to an image and return a VideoClip.
    
    Args:
        image_path: Path to the input image
        duration: Duration in seconds
        effect_type: Type of effect to apply
    
    Returns:
        moviepy.editor.VideoClip: Processed video clip
    """
    # Create base clip
    clip = ImageClip(image_path).set_duration(duration)
    
    if effect_type == 'random':
        options = [
            'ken_burns', 'zoom_in', 'zoom_out', 
            'pan_left', 'pan_right', 'pan_up', 'pan_down',
            'pan_diag_tl_br', 'pan_diag_tr_bl', 'pan_diag_bl_tr', 'pan_diag_br_tl'
        ]
        effect_type = random.choice(options)
    
    # Calculate dimensions
    # We want to output 1920x1080
    w, h = clip.size
    target_ratio = 1920 / 1080
    current_ratio = w / h
    
    # Initial crop to 16:9 if needed (maximize area)
    if current_ratio > target_ratio:
        # Image is wider than 16:9, crop width
        new_w = int(h * target_ratio)
        clip = clip.crop(x1=w//2 - new_w//2, width=new_w, height=h)
    elif current_ratio < target_ratio:
        # Image is taller than 16:9, crop height
        new_h = int(w / target_ratio)
        clip = clip.crop(y1=h//2 - new_h//2, width=w, height=new_h)
        
    # Now clip is 16:9 aspect ratio.
    # We will resize it to be slightly larger than 1920x1080 to allow for movement
    # For zooms/pans, we typically want a buffer.
    # Let's standardize the base size to 1920x1080 for 'static' 
    # and larger for effects.
    
    if effect_type == 'static':
        return clip.resize(newsize=(1920, 1080))
        
    # For effects, we resize the clip to be larger, then crop a moving window.
    # Zoom/Pan factor: how much larger the start/end view is compared to the frame.
    zoom_factor = 1.15  # 15% extra room for movement
    
    # Base resize: ensure the image is at least coverable for the largest zoom
    # We'll work with a standardized coordinate system where the final view is 1920x1080
    # So we resize the image to (1920 * zoom_factor, 1080 * zoom_factor)
    base_w = int(1920 * zoom_factor)
    base_h = int(1080 * zoom_factor)
    
    large_clip = clip.resize(newsize=(base_w, base_h))
    
    # Helper to create a moving crop
    def make_moving_crop(func_x, func_y):
        # fl requires a filter that takes (get_frame, t)
        # get_frame is a function that returns the frame of the *original* clip at time t
        # But here 'large_clip' is an ImageClip, so get_frame(t) is constant/fast?
        # Actually large_clip is an ImageClip (VideoClip).
        
        def filter_frame(get_frame, t):
            # Get the frame from the large clip
            frame = get_frame(t)
            # Calculate coordinates
            x = int(func_x(t))
            y = int(func_y(t))
            
            # Ensure bounds
            x = max(0, min(x, base_w - 1920))
            y = max(0, min(y, base_h - 1080))
            
            return frame[y:y+1080, x:x+1920]
            
        return large_clip.fl(filter_frame, apply_to=['mask', 'video'])
        
    cw, ch = base_w, base_h
    fw, fh = 1920, 1080
    
    # Center coordinates (fixed values for reference, not used in moving functions directly if we use relative movement)
    center_x = (cw - fw) / 2
    center_y = (ch - fh) / 2
    
    if effect_type == 'ken_burns':
        return apply_zoom_in(clip.resize(newsize=(1920, 1080)), duration)

    elif effect_type == 'zoom_in':
        return apply_zoom_in(clip.resize(newsize=(1920, 1080)), duration)
        
    elif effect_type == 'zoom_out':
        return apply_zoom_out(clip.resize(newsize=(1920, 1080)), duration)

    # PANS - Using make_moving_crop
    
    elif effect_type == 'pan_left':
        # Move window from Right to Left
        # x: starts at (cw - fw) -> ends at 0
        return make_moving_crop(
            lambda t: (cw - fw) * (1 - t/duration),
            lambda t: center_y
        )
        
    elif effect_type == 'pan_right':
        # Move window from Left to Right
        # x: starts at 0 -> ends at (cw - fw)
        return make_moving_crop(
            lambda t: (cw - fw) * (t/duration),
            lambda t: center_y
        )
        
    elif effect_type == 'pan_up':
        # Move window from Bottom to Top
        # y: starts at (ch - fh) -> ends at 0
        return make_moving_crop(
            lambda t: center_x,
            lambda t: (ch - fh) * (1 - t/duration)
        )
        
    elif effect_type == 'pan_down':
        # Move window from Top to Bottom
        # y: starts at 0 -> ends at (ch - fh)
         return make_moving_crop(
            lambda t: center_x,
            lambda t: (ch - fh) * (t/duration)
        )

    # DIAGONAL PANS
    
    elif effect_type == 'pan_diag_tl_br':
        # Top-Left to Bottom-Right
        return make_moving_crop(
            lambda t: (cw - fw) * (t/duration),
            lambda t: (ch - fh) * (t/duration)
        )

    elif effect_type == 'pan_diag_tr_bl':
        # Top-Right to Bottom-Left
        return make_moving_crop(
            lambda t: (cw - fw) * (1 - t/duration),
            lambda t: (ch - fh) * (t/duration)
        )
        
    elif effect_type == 'pan_diag_bl_tr':
        # Bottom-Left to Top-Right
        return make_moving_crop(
            lambda t: (cw - fw) * (t/duration),
            lambda t: (ch - fh) * (1 - t/duration)
        )
        
    elif effect_type == 'pan_diag_br_tl':
        # Bottom-Right to Top-Left
        return make_moving_crop(
            lambda t: (cw - fw) * (1 - t/duration),
            lambda t: (ch - fh) * (1 - t/duration)
        )

    return clip.resize(newsize=(1920, 1080))


def apply_zoom_in(clip, duration, zoom_ratio=0.15):
    """
    Zoom In effect using resize.
    Starts at 1.0, ends at 1.0 + zoom_ratio.
    """
    w, h = clip.size
    
    def resize_func(t):
        return 1 + (zoom_ratio * (t / duration))

    # We resize the clip, but we need to keep the 1920x1080 viewport centered.
    # MoviePy's 'resize' changes the clip dimensions. 
    # We naturally need to crop it back to 1920x1080.
    
    return (clip.resize(resize_func)
            .set_position(('center', 'center'))
            .set_duration(duration)
            .crop(x_center=w/2, y_center=h/2, width=1920, height=1080))

def apply_zoom_out(clip, duration, zoom_ratio=0.15):
    """
    Zoom Out effect using resize.
    Starts at 1.0 + zoom_ratio, ends at 1.0.
    """
    w, h = clip.size
    
    def resize_func(t):
        return 1 + (zoom_ratio * (1 - t / duration))
        
    return (clip.resize(resize_func)
            .set_position(('center', 'center'))
            .set_duration(duration)
            .crop(x_center=w/2, y_center=h/2, width=1920, height=1080))
