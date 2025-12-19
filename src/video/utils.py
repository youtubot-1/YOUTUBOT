"""
Utilities Module
Helper functions for file management and cleanup
"""
import os
import shutil


def cleanup_temp_files(temp_dir):
    """Remove temporary chunk files."""
    try:
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
            print(f"[OK] Cleaned up temporary files in {temp_dir}")
    except Exception as e:
        print(f"Warning: Could not clean up temp files: {e}")


def setup_ffmpeg():
    """Setup FFmpeg binary path."""
    try:
        import imageio_ffmpeg
        ffmpeg_binary = imageio_ffmpeg.get_ffmpeg_exe()
        os.environ["PATH"] += os.pathsep + os.path.dirname(ffmpeg_binary)
        return ffmpeg_binary
    except:
        return "ffmpeg"  # Assume in PATH


# Set up FFmpeg on module import
FFMPEG_BINARY = setup_ffmpeg()
