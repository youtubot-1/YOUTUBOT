import argparse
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

def extract_transcript(video_url, languages=['en', 'es']):
    """
    Extracts the transcript from a YouTube video.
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

import os

# ... (imports remain the same)

# ... (extract_video_id and extract_transcript remain the same)

def save_transcript(transcript, filename):
    """
    Saves the transcript to a file in the 'transcripts' directory.
    """
    output_dir = "transcripts"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    filepath = os.path.join(output_dir, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(transcript)
    return filepath

def main():
    parser = argparse.ArgumentParser(description="Extract transcript from a YouTube video.")
    parser.add_argument("--url", required=True, help="URL of the YouTube video")
    parser.add_argument("--output", default="transcript.txt", help="Output filename (default: transcript.txt)")
    parser.add_argument("--languages", default="en,es", help="Comma-separated list of languages to fetch (default: en,es)")
    
    args = parser.parse_args()
    languages = args.languages.split(',')
    
    try:
        print(f"Extracting transcript for {args.url} (languages: {languages})...")
        transcript = extract_transcript(args.url, languages=languages)
        filepath = save_transcript(transcript, args.output)
        print(f"Transcript saved to {filepath}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
