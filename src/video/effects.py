"""
Effects Module
Handles video overlay effects (grain, scratches, etc)
"""
import os
import random
import ffmpeg


def add_overlay_effects(video_stream, intensity=0.5, blend_mode='auto', effect_name=None):
    """
    Add film grain, scratches, or other overlay effects with auto-detection.
    
    Args:
        video_stream: FFmpeg video stream
        intensity: Effect intensity (0.0 to 1.0)
        blend_mode: 'auto', 'screen', 'lighten', 'overlay', 'multiply'
        effect_name: Optional string to filter effect filename (e.g. 'film', 'snow')
    
    Returns:
        Video stream with overlay effects
    """
    assets_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
        "assets",
        "overlays"
    )
    
    if not os.path.exists(assets_dir):
        return video_stream
    
    effect_files = [f for f in os.listdir(assets_dir) if f.endswith('.mp4')]
    
    if effect_name:
        filtered = [f for f in effect_files if effect_name.lower() in f.lower()]
        if filtered:
            effect_files = filtered
        else:
            print(f"Warning: No overlay found matching '{effect_name}'. Using random fallback.")
    
    if not effect_files:
        return video_stream
    
    print(f"Adding overlay effects from {assets_dir}...")
    
    # 1. Select random effect
    effect_filename = random.choice(effect_files)
    effect_path = os.path.join(assets_dir, effect_filename)
    
    # 2. Auto-detect blend mode if 'auto'
    if blend_mode == 'auto':
        # Revert to simple overlay to avoid purple tint issues
        fname = effect_filename.lower()
        blend_mode = 'overlay'
            
    print(f"Using effect: {effect_filename} with mode: {blend_mode}")
    
    # 3. Load and prepare effect overlay
    effect_stream = ffmpeg.input(effect_path, stream_loop=-1)
    
    # Fix color space to prevent purple tint
    effect_stream = effect_stream.filter('format', 'yuv420p')
    
    # Add brightness boost to compensate for darkening
    effect_stream = effect_stream.filter('eq', brightness=0.15, contrast=1.1)
        
    effect_stream = effect_stream.filter('scale', 1920, 1080)
    
    # 4. Blend with video
    return ffmpeg.filter(
        [video_stream, effect_stream],
        'blend',
        all_mode=blend_mode,
        all_opacity=intensity,
        shortest=1
    )
