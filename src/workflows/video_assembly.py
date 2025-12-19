"""
Video Assembly Workflow
Handles the creation of the final video from assets.
"""
from src.video import create_video


def run_video_assembly(audio_path, image_paths, output_path, script_path=None, music_path=None, enable_overlays=True, subtitle_style='default', effect_type='random', transition_type='random'):
    """
    Run video assembly workflow.
    
    Args:
        audio_path: Path to voiceover audio
        image_paths: List of image paths
        output_path: Output video path
        script_path: Path to script.json (optional)
        music_path: Path to background music (optional)
        enable_overlays: Whether to add overlay effects
        subtitle_style: Style of subtitles
        effect_type: Type of visual effect
        transition_type: Type of transition
            
    Returns:
        dict: Result status
    """
    try:
        print(f"Creating video from {audio_path} and images...")
        
        create_video(
            audio_path, 
            image_paths, 
            output_path, 
            script_path=script_path, 
            music_path=music_path,
            enable_overlays=enable_overlays,
            subtitle_style=subtitle_style,
            effect_type=effect_type,
            transition_type=transition_type
        )
        print(f"Video saved to {output_path}")
        
        return {
            "success": True,
            "video_file": output_path
        }
    except Exception as e:
        print(f"Error in video assembly: {e}")
        return {
            "success": False,
            "error": str(e)
        }
