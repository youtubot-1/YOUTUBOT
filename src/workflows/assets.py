import os
import logging
from typing import Optional, Callable
from src.config.config_manager import AudioConfig, VisualConfig, AssetsConfig, ScriptConfig
from src.workflows.audio import run_audio_workflow
from src.workflows.visuals import run_visual_workflow
from src.workflows.script import run_script_workflow

logger = logging.getLogger(__name__)

# Type alias for progress callback
ProgressCallback = Optional[Callable[[int, str], None]]


async def run_assets_workflow(
    config: AssetsConfig,
    on_progress: ProgressCallback = None
):
    """
    Orchestrate the generation of ALL assets (Audio + Visuals) for a project.
    Can start from scratch (Topic) or use existing project file.
    
    Args:
        config: AssetsConfig with all settings
        on_progress: Optional callback function(progress: int, phase: str)
                     Progress is 0-100 for this workflow's portion.
    """
    def report(progress: int, phase: str):
        """Report progress if callback is provided."""
        if on_progress:
            try:
                on_progress(progress, phase)
            except Exception as e:
                logger.warning(f"Progress callback failed: {e}")
    
    project_file = config.project_file
    
    # 0. Generate Script (if Topic provided) - 0-30%
    if config.topic and not project_file:
        print(f"[SCRIPT] Starting Script Generation for topic: {config.topic}")
        report(5, "Script Generation")
        
        # Create temp script config with all relevant fields
        script_config = ScriptConfig(
            topic=config.topic,
            duration=config.duration,
            visual_source=config.visual_mode,
            language=config.language,
            provider=config.script_provider,
            style=config.style,
            total_images=config.total_images,
            source_url=config.source_url,
            instructions=config.instructions,
            output_path=os.path.join(config.output_dir, "script_generated.txt")
        )
        
        result = await run_script_workflow(script_config)
        if result["success"]:
             project_file = result["project_file"]
             print(f"[OK] Script generated. Using project file: {project_file}")
             report(30, "Script Complete")
        else:
            raise RuntimeError(f"Script generation failed: {result['error']}")

    print(f"[ASSETS] Starting Asset Generation for: {project_file}")
    report(35, "Loading Project")
    
    if not project_file or not os.path.exists(project_file):
        raise FileNotFoundError(f"Project file not found: {project_file}")

    # 1. Generate Audio - 35-60%
    print("\n--- Step 1: generating Audio ---")
    report(40, "Audio Synthesis")
    
    audio_config = AudioConfig(
        input_text=None,
        input_file=project_file, # Pass project file
        output_path=os.path.join(config.output_dir, "audio"), # Folder for audio
        provider=config.audio_provider,
        voice=config.voice
    )
    
    try:
        await run_audio_workflow(audio_config)
        report(60, "Audio Complete")
    except Exception as e:
        logger.warning(f"Audio generation warning (continuing): {e}")
        report(60, "Audio Skipped")

    # 2. Generate Visuals - 60-100%
    print("\n--- Step 2: Generating Visuals ---")
    report(65, "Visual Generation")
    
    visual_config = VisualConfig(
        input_file=project_file,
        output_dir=config.output_dir, # visuals.py usually appends/uses this as base or specific
        mode=config.visual_mode,
        provider=config.visual_provider,
        model=config.visual_model
    )
    
    try:
        await run_visual_workflow(visual_config)
        report(95, "Visuals Complete")
    except Exception as e:
        logger.warning(f"Visual generation warning (continuing): {e}")
        report(95, "Visuals Skipped")

    print(f"\n[OK] Asset generation complete. Project file updated: {project_file}")
    report(100, "Assets Complete")
    return project_file

if __name__ == "__main__":
    print("Run via main.py")

