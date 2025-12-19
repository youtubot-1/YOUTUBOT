import re
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter

def extract_video_id(url):
    """
    Extracts the video ID from a YouTube URL.
    """
    # Regex to match various YouTube URL formats
    regex = r"(?:v=|\/)([0-9A-Za-z_-]{11}).*"
    match = re.search(regex, url)
    if match:
        return match.group(1)
    return None

def get_transcript(video_url, languages=['en', 'es']):
    """
    Extracts the transcript from a YouTube video.
    Returns the formatted transcript string.
    """
    video_id = extract_video_id(video_url)
    if not video_id:
        raise ValueError("Invalid YouTube URL")

    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(video_id, languages=languages)
        formatter = TextFormatter()
        return formatter.format_transcript(transcript)
    except Exception as e:
        raise Exception(f"Error extracting transcript: {e}")
