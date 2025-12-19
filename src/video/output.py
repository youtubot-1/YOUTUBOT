"""
Output Module
Handles final video rendering
"""
import ffmpeg


def render_final_video(video_stream, audio_stream, output_path):
    """
    Render final video with audio.
    
    Args:
        video_stream: FFmpeg video stream
        audio_stream: FFmpeg audio stream
        output_path: Output file path
    """
    output = ffmpeg.output(
        video_stream,
        audio_stream,
        output_path,
        vcodec='libx264',
        acodec='aac',
        strict='experimental',
        pix_fmt='yuv420p',
        preset='medium',
        crf=23
    )
    
    print(f"Rendering final video to {output_path}...")
    
    try:
        output.run(overwrite_output=True, capture_stdout=True, capture_stderr=True)
        print("[OK] Final render complete")
    except ffmpeg.Error as e:
        error_msg = e.stderr.decode() if e.stderr else str(e)
        print(f"ERROR in final render: {error_msg}")
        raise
