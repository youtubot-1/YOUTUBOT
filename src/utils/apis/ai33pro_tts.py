import os
import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception)
)
async def call_ai33pro_api(text, output_file, voice_id="1", model_id="gpt-4o-audio-preview"):
    """
    Generates audio using AI33Pro API.
    """
    api_key = os.getenv("AI33PRO_API_KEY") # User needs to set this
    if not api_key:
        # Fallback or error? Let's error.
        print("AI33PRO_API_KEY not found. Please set it in secrets.env")
        raise ValueError("AI33PRO_API_KEY not found.")

    url = "https://api.ai33.pro/v1/audio/speech" # Common pattern for AI33/OneAPI providers
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model_id,
        "input": text,
        "voice": "alloy" # Default OpenAI voice, or specific AI33 voice
    }
    
    # 5 minute timeout
    timeout = aiohttp.ClientTimeout(total=300)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            async with session.post(url, headers=headers, json=payload) as response:
                response.raise_for_status()
                content = await response.read()
                
                os.makedirs(os.path.dirname(output_file), exist_ok=True)
                with open(output_file, "wb") as f:
                    f.write(content)
                return output_file
        except Exception as e:
             raise Exception(f"Error generating audio with AI33Pro: {e}")
