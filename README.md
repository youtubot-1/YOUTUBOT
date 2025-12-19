# YouTube Automation Bot

A modular Python application to automate faceless YouTube video creation.

## Workflow

### Phase 1: Script Creation
1.  **Transcript Extraction**: Extract transcript from a source YouTube video.
2.  **Script Generation**: Use Claude (Anthropic) to rewrite the transcript into a YouTube script, including titles, tags, and thumbnail ideas.
3.  **Voiceover**: Generate audio using a TTS API (e.g., ElevenLabs).

### Phase 2: Image Generation
4.  **Prompt Generation**: Analyze the script to generate image prompts for each scene.
5.  **Image Creation**: Generate images using an AI Image Generator (e.g., Leonardo.ai, DALL-E).
6.  **Thumbnail**: Create a thumbnail based on generated ideas.

### Phase 3: Edit and Upload
7.  **Video Editing**: Combine voiceover and images into a video using `moviepy`.
8.  **Upload**: Upload the final video to YouTube with metadata.

## Project Structure

- `src/content`: Handling text, scripts, and LLM interactions.
- `src/audio`: Text-to-Speech generation.
- `src/visuals`: Image generation and processing.
- `src/video`: Video editing and composition.
- `src/upload`: YouTube API integration.

## Setup

1.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
2.  Set up `.env` file with your API keys.
3.  Run the bot:
    ```bash
    python main.py
    ```
