"""
Audio Generation Workflow
Handles the creation of audio/voiceovers from text using typed configuration.
"""
import os
import logging
from src.config.config_manager import AudioConfig
from src.audio.audio_gen import generate_audio, generate_audio_from_project

logger = logging.getLogger(__name__)

async def run_audio_workflow(config: AudioConfig) -> dict:
    """
    Run the audio generation workflow.
    
    Args:
        config: AudioConfig object containing all settings
        
    Returns:
        dict: Result containing paths and status
    """
    try:
        logger.info(f"Starting audio generation with provider: {config.provider}")
        print(f"[AUDIO] Starting audio generation ({config.provider})...")

        # Case A: Project File (Batch Scenes)
        if config.input_file:
            print(f"   Input Project: {config.input_file}")
            # Ensure output directory exists (output_path in config is likely a directory in this case)
            if not os.path.exists(config.output_path):
                 # If output_path looks like a file extension, get parent dir
                 if config.output_path.endswith('.mp3') or config.output_path.endswith('.wav'):
                     output_dir = os.path.dirname(config.output_path)
                 else:
                     output_dir = config.output_path
            else:
                output_dir = config.output_path
                
            project_file = await generate_audio_from_project(
                input_file=config.input_file,
                output_dir=output_dir,
                provider=config.provider,
                voice_id=config.voice  # Pass voice as voice_id for VoiceRouter
            )
            
            print(f"✅ Audio generated for project. Updated project file: {project_file}")
            return {
                "success": True,
                "project_file": project_file
            }

        # Case B: Direct Text (Single File)
        elif config.input_text:
            if not config.output_path:
                raise ValueError("Output path required for text input.")
                
            output_file = await generate_audio(
                text=config.input_text,
                output_file=config.output_path,
                provider=config.provider,
                voice_name=config.voice,
                target_audience=config.instructions,
                style=config.style
            )
            
            if output_file and os.path.exists(output_file):
                size = os.path.getsize(output_file)
                print(f"✅ Audio saved to {output_file} ({size} bytes)")
                return {
                    "success": True,
                    "audio_file": output_file,
                    "size": size
                }
            else:
                raise RuntimeError("Audio generation completed but file not found.")
        
        else:
             raise ValueError("Either --text or --input (project file) must be provided.")

    except Exception as e:
        logger.error(f"Audio generation failed: {e}", exc_info=True)
        raise e # Let main.py handle the clean exit/print
