import os
from elevenlabs.client import AsyncElevenLabs
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception)
)
async def call_elevenlabs_api(text, output_file, voice_id="21m00Tcm4TlvDq8ikWAM"):
    """
    Generates audio from text using ElevenLabs API (Async).
    Default voice_id is 'Rachel'.
    """
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        raise ValueError("ELEVENLABS_API_KEY not found in environment variables.")

    client = AsyncElevenLabs(api_key=api_key)

    try:
        # Generate audio stream
        audio_stream = await client.generate(
            text=text,
            voice=voice_id,
            model="eleven_monolingual_v1"
        )
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(output_file), exist_ok=True)

        # Collect all chunks and write to file
        # The async client returns an async generator for the stream
        with open(output_file, "wb") as f:
            async for chunk in audio_stream:
                f.write(chunk)
                
        return output_file
    except Exception as e:
        raise Exception(f"Error generating audio with ElevenLabs: {e}")
