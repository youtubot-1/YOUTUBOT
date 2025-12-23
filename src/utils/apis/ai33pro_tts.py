"""
AI33Pro TTS Provider - Fallback provider for ElevenLabs voices.

Uses ElevenLabs voices through the ai33.pro unified API.
"""
import os
import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception)
)
async def call_ai33pro_api(text: str, output_file: str, voice_id: str = "UgBBYS2sOqTuMpoF3BR0", model_id: str = "eleven_flash_v2_5"):
    """
    Generate audio using AI33Pro API with ElevenLabs voices.
    
    Args:
        text: Text to convert to speech
        output_file: Path to save the audio file
        voice_id: ElevenLabs voice ID
        model_id: ElevenLabs model (eleven_flash_v2_5, eleven_turbo_v2_5, eleven_multilingual_v2)
    
    Returns:
        Path to the generated audio file
    """
    api_key = os.getenv("AI33PRO_API_KEY")
    if not api_key:
        raise ValueError("AI33PRO_API_KEY not found. Please set it in secrets.env")

    url = "https://api.ai33.pro/v1/audio/speech"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model_id,
        "input": text,
        "voice": voice_id
    }
    
    # 5 minute timeout
    timeout = aiohttp.ClientTimeout(total=300)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            async with session.post(url, headers=headers, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"AI33Pro API error {response.status}: {error_text}")
                
                content = await response.read()
                
                os.makedirs(os.path.dirname(output_file), exist_ok=True)
                with open(output_file, "wb") as f:
                    f.write(content)
                
                print(f"✅ Generated audio with AI33Pro voice '{voice_id}': {output_file}")
                return output_file
                
        except Exception as e:
            raise Exception(f"Error generating audio with AI33Pro: {e}")


# Spanish voice IDs (ElevenLabs via ai33.pro)
AI33PRO_SPANISH_VOICES = {
    "david": "Nh2zY9kknu6z4pZy6FhD",
    "alberto": "l1zE9xgNpUTaQCZzpNJa",
    "benjamin": "80lPKtzJMPh1vjYMUgwe",
    "fernando": "dlGxemPxFMTY7iXagmOj",
    "carmelo": "5egO01tkUjEzu7xSSE8M",
    "martin": "W5JElH3dK1UYYAiHH7uh",
    "faraon": "9TcPbUAhHnAV8mzFDAWU",
    "jhenny": "2Lb1en5ujrODDIqmp7F3",
    "tatiana": "2rigMbVWLdqtBSCahJFX",
    "kate": "EYBbN7OENxAX5QX56IiW",
    "arturo": "N2HSRirbsHTZ8DE2WqjB",
    "luis": "ziigB5Dny14v5lDIHo0x"
}

# English voice IDs
AI33PRO_ENGLISH_VOICES = {
    "mark": "UgBBYS2sOqTuMpoF3BR0"
}
