"""
Audio Module
Handles audio mixing
"""
import os
import ffmpeg


def mix_audio(voice_path, music_path=None, music_volume=0.1):
    """
    Mix narration with background music.
    
    Args:
        voice_path: Path to narration audio
        music_path: Optional path to background music
        music_volume: Volume for background music (0.0 to 1.0)
    
    Returns:
        FFmpeg audio stream
    """
    voice_stream = ffmpeg.input(voice_path)
    
    if not music_path or not os.path.exists(music_path):
        return voice_stream
    
    print(f"Adding background music: {music_path}")
    
    music_stream = ffmpeg.input(music_path, stream_loop=-1)
    music_stream = music_stream.filter('volume', music_volume)
    
    # Mix voice and music (voice takes priority)
    return ffmpeg.filter(
        [voice_stream, music_stream],
        'amix',
        duration='first',
        weights=f'1 {music_volume}'
    )
