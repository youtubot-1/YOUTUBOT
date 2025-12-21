"""
Subtitles Module
Handles generation and burning of subtitles
"""
import os
import shutil
import json
from pathlib import Path

# Get project root for reliable path resolution
_SUBTITLES_FILE_PATH = Path(__file__)
_PROJECT_ROOT = _SUBTITLES_FILE_PATH.parent.parent.parent

def load_subtitle_styles():
    """Load subtitle styles from assets/subtitles/subtitle_styles.json."""
    style_path = _PROJECT_ROOT / 'assets' / 'subtitles' / 'subtitle_styles.json'
    try:
        with open(style_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Warning: Could not load subtitle styles from {style_path}: {e}")
        return {'default': {'Fontname': 'Arial', 'Fontsize': '24'}} # Minimal fallback

SUBTITLE_STYLES = load_subtitle_styles()

def add_subtitles(video_stream, audio_path, output_path, style='default'):
    """
    Add subtitles to video stream.
    """
    try:
        print(f"Generating subtitles with faster-whisper (Style: {style})...")
        srt_path = os.path.join(os.path.dirname(output_path), "subtitles.srt")
        generate_subtitles(audio_path, srt_path)
        
        # Fix path for Windows ffmpeg - use relative path to avoid drive letter colon issues
        try:
            srt_path_fixed = os.path.relpath(srt_path).replace("\\", "/")
        except ValueError:
            # Fallback if paths are on different drives
            srt_path_fixed = srt_path.replace("\\", "/").replace(":", "\\:")
        
        # Build style string from template
        style_config = SUBTITLE_STYLES.get(style, SUBTITLE_STYLES['default'])
        force_style = ','.join([f'{k}={v}' for k, v in style_config.items()])

        return video_stream.filter('subtitles', srt_path_fixed, force_style=force_style)
    
    except Exception as e:
        print(f"WARNING: Could not add subtitles: {e}")
        print("Continuing without subtitles...")
        return video_stream


def generate_subtitles(audio_path, output_srt):
    """
    Generates SRT subtitles from audio using faster-whisper.
    """
    from faster_whisper import WhisperModel
    
    # Use tiny model for speed
    model_size = "tiny"
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    
    segments, info = model.transcribe(audio_path, beam_size=5)
    
    # Split long segments into shorter chunks
    split_segments = []
    for segment in segments:
        split_segments.extend(split_segment(segment))
    
    with open(output_srt, "w", encoding="utf-8") as f:
        for i, segment in enumerate(split_segments):
            start = format_timestamp(segment['start'])
            end = format_timestamp(segment['end'])
            text = segment['text']
            
            f.write(f"{i + 1}\n")
            f.write(f"{start} --> {end}\n")
            f.write(f"{text}\n\n")
    
    print(f"Subtitles saved to: {output_srt}")


def split_segment(segment, max_words=6):
    """
    Split a subtitle segment into shorter chunks.
    
    Args:
        segment: Whisper segment object
        max_words: Maximum words per subtitle line (default: 6)
    
    Returns:
        List of segment dictionaries with split text
    """
    text = segment.text.strip()
    words = text.split()
    
    if len(words) <= max_words:
        return [{'start': segment.start, 'end': segment.end, 'text': text}]
    
    # Split into chunks
    chunks = []
    duration = segment.end - segment.start
    time_per_word = duration / len(words)
    
    for i in range(0, len(words), max_words):
        chunk_words = words[i:i + max_words]
        chunk_text = ' '.join(chunk_words)
        
        chunk_start = segment.start + (i * time_per_word)
        chunk_end = min(segment.start + ((i + len(chunk_words)) * time_per_word), segment.end)
        
        chunks.append({
            'start': chunk_start,
            'end': chunk_end,
            'text': chunk_text
        })
    
    return chunks


def format_timestamp(seconds):
    """Format seconds to SRT timestamp format (HH:MM:SS,mmm)."""
    total_seconds = int(seconds)
    milliseconds = int((seconds - total_seconds) * 1000)
    
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    sec = total_seconds % 60
    
    return f"{hours:02d}:{minutes:02d}:{sec:02d},{milliseconds:03d}"
