import os
from pathlib import Path
from google.cloud import texttospeech

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SERVICE_ACCOUNT_FILE = PROJECT_ROOT / "config" / "service_account.json"

async def call_gemini_tts_api(text, output_file, voice_name="en-US-Journey-D"):
    """
    Generates audio using Google Cloud Text-to-Speech (Gemini Voices).
    Pure API wrapper. Voice selection handled by caller.
    """
    # Setup Client
    service_account_file = str(SERVICE_ACCOUNT_FILE)
    if os.path.exists(service_account_file):
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = service_account_file
    
    client = texttospeech.TextToSpeechAsyncClient()
    
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    # Use provided voice_name or default
    # If the voice_name is just "Puck" or similar short code, the caller should have mapped it.
    # But for robustness, we handle the full name construction here if needed, 
    # OR we expect the caller to pass "en-US-Journey-D". 
    # Let's expect the caller to pass the FULL Google TTS name if possible, 
    # but strictly, if we receive "Puck", we might fail if we don't map it.
    # However, the user said "move api logic... not the whole voice selection logic".
    # So this function should probably just take the standardized google voice name.
    
    # Construct proper name if not already formatted? 
    # Let's assume the caller does the heavy lifting of selection.
    # But we need to ensure valid API call.
    
    final_voice_name = voice_name
    if not voice_name.startswith("en-US-"):
         final_voice_name = f"en-US-{voice_name}"

    voice_params = texttospeech.VoiceSelectionParams(
        language_code="en-US",
        name=final_voice_name
    )
    
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3
    )

    # Ensure directory exists before any attempts
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    try:
        response = await client.synthesize_speech(
            input=synthesis_input,
            voice=voice_params,
            audio_config=audio_config
        )
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, "wb") as f:
            f.write(response.audio_content)
            
        return output_file
    except Exception as e:
        # Simple fallback for robustness if specific voice fails
        print(f"API Error with voice {final_voice_name}: {e}. Retrying with fallback.")
        try:
             fallback_params = texttospeech.VoiceSelectionParams(
                language_code="en-US", 
                name="en-US-Journey-D"
             )
             response = await client.synthesize_speech(
                input=synthesis_input,
                voice=fallback_params,
                audio_config=audio_config
            )
             with open(output_file, "wb") as f:
                f.write(response.audio_content)
             return output_file
        except Exception as e2:
             raise Exception(f"Gemini TTS API failed: {e2}")
