import os
import logging
import asyncio
from typing import Optional, Callable
from src.config.config_manager import ProductionConfig, AssetsConfig, VideoConfig
from src.workflows.assets import run_assets_workflow
from src.workflows.video import run_video_workflow

logger = logging.getLogger(__name__)

# Type alias for progress callback: (progress_percent: int, phase_name: str) -> None
ProgressCallback = Optional[Callable[[int, str], None]]


async def run_production_workflow(
    config: ProductionConfig,
    on_progress: ProgressCallback = None
):
    """
    Orchestrate the full video production pipeline:
    Topic -> Script -> Audio/Visuals -> Video Assembly
    
    Args:
        config: ProductionConfig with all settings
        on_progress: Optional callback function(progress: int, phase: str)
                     Called to report progress (0-100) and current phase name.
                     Used by web GUI to update database with real-time progress.
    """
    def report(progress: int, phase: str):
        """Report progress if callback is provided."""
        if on_progress:
            try:
                on_progress(progress, phase)
            except Exception as e:
                logger.warning(f"Progress callback failed: {e}")
        print(f"  [{progress}%] {phase}")
    
    print(f"[PRODUCTION] Starting Full Production for Topic: {config.topic}")
    report(5, "Initializing")
    
    # 1. Setup Directories
    # Use output_dir from config if provided (web mode), otherwise generate from topic (CLI mode)
    if config.output_dir:
        base_dir = config.output_dir
        project_slug = os.path.basename(base_dir)
    else:
        project_slug = config.topic.lower().replace(" ", "_")[:50]
        base_dir = os.path.join("projects", project_slug)
    
    os.makedirs(base_dir, exist_ok=True)
    
    # 2. Run Assets Workflow (Script + Audio + Visuals)
    # We map ProductionConfig to AssetsConfig with ALL relevant fields
    print("\n[ASSETS] STEP 1: Generating Assets...")
    report(10, "Script Generation")
    
    assets_config = AssetsConfig(
        output_dir=base_dir,
        topic=config.topic,
        script_provider=config.script_provider,
        audio_provider=config.audio_provider,
        voice=config.voice,
        visual_mode=config.visual_source, # 'ai_images' or 'stock_video'
        visual_provider=config.image_provider,
        visual_model=config.visual_model,
        project_file=None, # Signal to start from scratch
        # Pass all script generation fields
        duration=config.duration,
        language=config.language,
        style=config.style,
        total_images=config.total_images,
        source_url=config.source_url,
        instructions=config.instructions
    )
    
    try:
        # Create a sub-progress reporter for assets (10% to 60%)
        def assets_progress(sub_progress: int, sub_phase: str):
            # Map 0-100 to 10-60 range
            mapped = 10 + int(sub_progress * 0.5)
            report(mapped, sub_phase)
        
        project_file = await run_assets_workflow(assets_config, on_progress=assets_progress)
    except Exception as e:
        logger.error(f"Assets workflow failed: {e}")
        raise RuntimeError(f"Assets generation failed: {e}")

    if config.skip_video:
        print("[SKIP] Video assembly skipped by config.")
        report(100, "Completed (assets only)")
        return project_file

    # 3. Run Video Assembly
    print("\n[VIDEO] STEP 2: Assembling Video...")
    report(65, "Video Assembly")
    
    # Determine output file
    if config.output_file:
        output_video_path = config.output_file
    else:
        output_video_path = os.path.join(base_dir, f"{project_slug}_final.mp4")
        
    # Load preset settings if applicable
    from src.config.config_manager import load_video_preset
    preset_data = load_video_preset(config.video_preset)
    
    # Determine settings with Preset -> Default precedence
    # NOTE: In a more advanced CLI, we would check if arguments were explicitly provided.
    # Here we assume preset overrides basic defaults, but we stick to sensible defaults if neither exist.
    
    transition_type = preset_data.get('transition', 'fade')
    effect_type = preset_data.get('effect', 'ken_burns')
    
    # Subtitle Style: Use preset if config is just the default
    final_subtitle_style = config.subtitle_style
    if final_subtitle_style == 'default' and 'subtitle_style' in preset_data:
        final_subtitle_style = preset_data['subtitle_style']
        
    # Overlays: Combine preset and config
    final_overlays = []
    preset_overlays = preset_data.get('overlay', [])
    if isinstance(preset_overlays, str):
        preset_overlays = [preset_overlays]
    if preset_overlays:
        final_overlays.extend(preset_overlays)
        
    if config.overlays:
        final_overlays.extend(config.overlays)

    video_config = VideoConfig(
        project_file=project_file,
        output_file=output_video_path,
        fps=30,
        transition_type=transition_type,
        effect_type=effect_type,
        background_music=config.music_path,
        music_volume=0.2,
        subtitle_style=final_subtitle_style,
        preset=config.video_preset,
        overlays=final_overlays if final_overlays else None
    )
    
    try:
        report(70, "Rendering Video")
        
        # Create a sub-progress reporter for video (70% to 95%)
        def video_progress(sub_progress: int, sub_phase: str):
            # Map 0-100 to 70-95 range
            mapped = 70 + int(sub_progress * 0.25)
            report(mapped, sub_phase)
        
        final_video = await run_video_workflow(video_config, on_progress=video_progress)
    except Exception as e:
        logger.error(f"Video workflow failed: {e}")
        raise RuntimeError(f"Video assembly failed: {e}")
    
    report(95, "Finalizing")
    print(f"\n[COMPLETE] Production Complete! Video saved to: {final_video}")
    report(100, "Completed")
    
    return final_video

