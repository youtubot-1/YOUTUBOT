"""
Audio generation dispatcher.

Routes audio generation requests to the appropriate TTS provider.
"""
import os
import json
import asyncio

from src.utils.apis.gemini_tts import call_gemini_tts_api
from src.utils.apis.elevenlabs_tts import call_elevenlabs_api
from src.utils.apis.genaipro_tts import call_genaipro_api
from src.utils.apis.ai33pro_tts import call_ai33pro_api
from src.utils.apis.inworld_tts import call_inworld_api


async def generate_audio(text, output_file, provider="gemini", voice_id=None, **kwargs):
    """
    Dispatcher for audio generation.
    
    If voice_id is provided, uses VoiceRouter for intelligent provider selection.
    Otherwise falls back to direct provider selection.
    """
    # Use VoiceRouter if voice_id is specified
    if voice_id:
        from src.audio.voice_library import VoiceRouter
        return await VoiceRouter.generate_audio(text, output_file, voice_id)
    
    # Legacy provider-based routing
    if provider == "genaipro":
        return await call_genaipro_api(text, output_file, **kwargs)
    elif provider == "elevenlabs":
        return await call_elevenlabs_api(text, output_file, **kwargs)
    elif provider == "ai33pro":
        return await call_ai33pro_api(text, output_file, **kwargs)
    elif provider == "inworld":
        return await call_inworld_api(text, output_file, **kwargs)
    else:
        # Default to Gemini
        return await call_gemini_tts_api(text, output_file, **kwargs)


async def generate_audio_from_project(input_file, output_dir, provider="gemini", voice_id=None):
    """
    Generates audio from a project file (JSON) or text file.
    Concatenates all scene narrations into a single text block for generation.
    
    Args:
        input_file: Path to project.json or text file
        output_dir: Directory to save the voiceover
        provider: TTS provider (legacy, ignored if voice_id is set)
        voice_id: Voice ID from voice library (uses VoiceRouter)
    """
    full_text = ""
    
    try:
        if input_file.endswith('.json'):
            try:
                with open(input_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    scenes = data.get('scenes', [])
                    for scene in scenes:
                        narration = scene.get('narration', '')
                        if narration:
                            full_text += narration + " "
            except Exception as e:
                print(f"Error reading JSON input: {e}")
                return None
        else:
            # Legacy text format
            with open(input_file, 'r', encoding='utf-8') as f:
                full_text = f.read()
                
        if not full_text.strip():
            print("No text found to generate audio.")
            return None
            
        output_file = os.path.join(output_dir, "voiceover.mp3")
        
        # Use voice_id if provided, otherwise fall back to provider
        if voice_id:
            print(f"Generating audio for {len(full_text)} characters using voice '{voice_id}'...")
            final_path = await generate_audio(full_text, output_file, voice_id=voice_id)
        else:
            print(f"Generating audio for {len(full_text)} characters using provider '{provider}'...")
            final_path = await generate_audio(full_text, output_file, provider=provider)
        
        if final_path and input_file.endswith('.json'):
            # Update project file with audio path
            try:
                with open(input_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                data['audio_path'] = final_path
                
                with open(input_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                print(f"Updated project file with audio path: {input_file}")
            except Exception as e:
                print(f"Warning: Failed to update project file with audio path: {e}")
                 
        return final_path

    except Exception as e:
        print(f"Error in generate_audio_from_project: {e}")
        return None
