"""
Script Generation Workflow
Handles the creation of video scripts from various sources using typed configuration.
"""
import os
import json
import logging
from pathlib import Path
from src.config.config_manager import ScriptConfig
from src.content.transcript import get_transcript
from src.content.llm import generate_script
from src.utils.project_manager import create_project_folder

logger = logging.getLogger(__name__)

async def run_script_workflow(config: ScriptConfig) -> dict:
    """
    Run the script generation workflow.
    
    Args:
        config: ScriptConfig object containing all settings
        
    Returns:
        dict: Result containing paths and status
    """
    try:
        logger.info(f"Starting script generation for: {config.topic}")
        print(f"[SCRIPT] Starting script generation for: {config.topic}")

        # 1. Setup Project
        if config.output_path:
            out_file = Path(config.output_path)
            project_path = out_file.parent
            project_path.mkdir(parents=True, exist_ok=True)
            script_file = out_file
        else:
            project_path = create_project_folder(config.topic)
            script_file = project_path / f"script_{config.topic.replace(' ', '_')}.txt"
            
        project_json_file = project_path / "project.json"
        
        # 2. Transcript
        transcript = None
        if config.source_url:
            print(f"[URL] Extracting transcript from {config.source_url}...")
            # Assuming get_transcript is synchronous as per legacy usage
            transcript = get_transcript(config.source_url)

        # 3. Generate
        print(f"[GEN] Generating script with {config.provider}...")
        
        # Determine duration logic (pass through raw value, assumed minutes)
        duration_val = config.duration
        
        project_data, prompt, params = await generate_script(
            transcript=transcript,
            instructions=config.instructions,
            topic=config.topic,
            duration=duration_val,
            style=config.style or "cinematic", # Default if None
            model=config.provider,
            total_images=config.total_images,
            language=config.language,
            visual_source=config.visual_source
        )

        # 4. Save Project JSON
        with open(project_json_file, "w", encoding="utf-8") as f:
            json.dump(project_data, f, indent=2, ensure_ascii=False)
        print(f"[SAVE] Project data saved to {project_json_file}")

        # 5. Extract & Save Script Text (Legacy support / Verification convenience)
        script_content = ""
        scenes = project_data.get("scenes", [])
        if scenes:
            for scene in scenes:
                script_content += f"{scene.get('narration', '')}\n\n"
        else:
            logger.warning("No scenes returned in project data")
            
        with open(script_file, "w", encoding="utf-8") as f:
            f.write(script_content)
        print(f"[FILE] Script text saved to {script_file}")
        
        return {
            "success": True,
            "project_path": str(project_path),
            "project_file": str(project_json_file),
            "script_file": str(script_file),
            "data": project_data
        }

    except Exception as e:
        logger.error(f"Script generation failed: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }
