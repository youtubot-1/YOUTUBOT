from dataclasses import dataclass
from typing import Optional, List
from argparse import Namespace
from pathlib import Path
from src.audio.music import get_background_music

@dataclass
class ProductionConfig:
    """Type-safe configuration object for video production."""
    # Core
    topic: str
    duration: float
    style: str
    visual_source: str  # 'ai_images' or 'stock_video'
    language: str
    
    # Providers
    script_provider: str
    audio_provider: str
    image_provider: str
    
    # Optional inputs
    source_url: Optional[str]
    instructions: Optional[str]
    
    # Settings
    total_images: Optional[int]
    enable_music: bool
    music_path: Optional[str]
    enable_effects: bool
    effect_filter: Optional[str]
    subtitle_style: str
    skip_video: bool
    
    # New Refactored Fields
    visual_model: Optional[str]
    voice: Optional[str]
    video_preset: Optional[str]
    output_file: Optional[str]
    overlays: Optional[List[str]]
    
    # Web GUI specific - custom output directory
    output_dir: Optional[str] = None

@dataclass
class ScriptConfig:
    """Configuration for the script generation workflow."""
    topic: str
    duration: float
    visual_source: str
    language: str
    provider: str
    style: Optional[str] = None
    total_images: Optional[int] = None
    source_url: Optional[str] = None
    instructions: Optional[str] = None
    output_path: Optional[str] = None

def script_config_from_args(args: Namespace) -> ScriptConfig:
    """Create ScriptConfig from CLI arguments."""
    return ScriptConfig(
        topic=args.topic,
        duration=args.duration,
        style=getattr(args, 'style', None), # Optional
        visual_source=getattr(args, 'visual_source', 'ai_images'),
        language=getattr(args, 'language', 'en'),
        provider=args.provider,
        source_url=args.url,
        instructions=args.instructions,
        total_images=getattr(args, 'total_images', None), # Optional
        output_path=getattr(args, 'output', None)
    )

@dataclass
class AudioConfig:
    """Configuration for the audio generation workflow."""
    output_path: str
    provider: str
    input_text: Optional[str] = None
    input_file: Optional[str] = None # Support for project.json
    voice: Optional[str] = None
    style: Optional[str] = None
    instructions: Optional[str] = None

def audio_config_from_args(args: Namespace) -> AudioConfig:
    """Create AudioConfig from CLI arguments."""
    return AudioConfig(
        input_text=getattr(args, 'text', None),
        input_file=getattr(args, 'input', None), # Check for --input
        output_path=args.output,
        provider=args.provider,
        voice=getattr(args, 'voice', None),
        style=getattr(args, 'style', None),
        instructions=getattr(args, 'instructions', None)
    )

@dataclass
class VisualConfig:
    """Configuration for the visual generation workflow."""
    input_file: str  # Path to project.json or prompts file
    output_dir: str
    mode: str       # 'ai_images' or 'stock_video'
    provider: str   # 'openai', 'google', 'pixabay'
    model: Optional[str] = None

def visual_config_from_args(args: Namespace) -> VisualConfig:
    """Create VisualConfig from CLI arguments."""
    return VisualConfig(
        input_file=args.input,
        output_dir=args.output,
        mode=getattr(args, 'mode', 'ai_images'),
        provider=args.provider,
        model=getattr(args, 'model', None)
    )

@dataclass
class AssetsConfig:
    """Configuration for the unified assets generation workflow."""
    output_dir: str
    audio_provider: str
    voice: Optional[str]
    visual_mode: str
    visual_provider: str
    visual_model: Optional[str]
    # Optional Script Generation Inputs
    project_file: Optional[str] = None # Existing project
    topic: Optional[str] = None # Start from scratch
    script_provider: Optional[str] = "google"
    # Fields needed for script generation (from web GUI)
    duration: float = 1.0
    language: str = "en"
    style: Optional[str] = None
    total_images: Optional[int] = None
    source_url: Optional[str] = None
    instructions: Optional[str] = None

def assets_config_from_args(args: Namespace) -> AssetsConfig:
    """Create AssetsConfig from CLI arguments."""
    return AssetsConfig(
        project_file=args.input,
        topic=getattr(args, 'topic', None),
        output_dir=args.output,
        audio_provider=args.audio_provider,
        voice=getattr(args, 'voice', None),
        script_provider=getattr(args, 'script_provider', 'google'),
        visual_mode=getattr(args, 'visual_mode', 'ai_images'),
        visual_provider=args.visual_provider,
        visual_model=getattr(args, 'visual_model', None)
    )

@dataclass
class VideoConfig:
    """Configuration for the video assembly workflow."""
    project_file: str
    output_file: str
    # Visual Settings
    resolution: tuple[int, int] = (1920, 1080)
    fps: int = 30
    transition_type: Optional[str] = "fade"
    effect_type: Optional[str] = "ken_burns" # For static images
    overlays: Optional[List[str]] = None # List of overlay effects to apply
    # Audio Settings
    background_music: Optional[str] = None
    music_volume: float = 0.2
    # Subtitles
    subtitle_style: Optional[str] = "default"
    highlight_keywords: bool = True
    # Presets
    preset: Optional[str] = None # Name of a style preset (e.g. 'cinematic_documentary')

import json
import os

# Get project root for reliable path resolution
_CONFIG_FILE_PATH = Path(__file__)
_PROJECT_ROOT = _CONFIG_FILE_PATH.parent.parent.parent

def load_video_preset(preset_name: str) -> dict:
    """Load video preset configuration from assets/presets."""
    if not preset_name:
        return {}
    
    # Use absolute path based on project root
    preset_path = _PROJECT_ROOT / "assets" / "presets" / f"{preset_name}.json"
    try:
        if preset_path.exists():
            with open(preset_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        print(f"Warning: Preset file not found: {preset_path}")
        return {}
    except Exception as e:
        print(f"Warning: Failed to load preset {preset_name}: {e}")
        return {}

def video_config_from_args(args: Namespace) -> VideoConfig:
    """Create VideoConfig from CLI arguments, applying preset defaults."""
    preset_name = getattr(args, 'preset', None)
    preset_data = load_video_preset(preset_name)
    
    # helper to prefer arg (if explicit) over preset over default
    # Note: args often have defaults in parser, checking against 'default' string might be needed 
    # or just let CLI take precedence if we assume user intentions override preset.
    # However, if CLI default is 'fade' and preset says 'dissolve', we want 'dissolve'.
    # We'll use the check: if arg != parser_default -> use arg. Else use preset. Else use default.
    # Simpler approach for now: Use preset values if arg is missing or matches basic default.
    
    transition = getattr(args, 'transition', 'fade')
    if transition == 'fade' and 'transition' in preset_data:
        transition = preset_data['transition']
        
    effect = getattr(args, 'effect', 'ken_burns')
    if effect == 'ken_burns' and 'effect' in preset_data:
        effect = preset_data['effect']
        
    subtitle_style = getattr(args, 'subtitle_style', 'default')
    if subtitle_style == 'default' and 'subtitle_style' in preset_data:
        subtitle_style = preset_data['subtitle_style']
        
    # Overlays: CLI appends, preset provides a list. Combine them?
    # Or preset provides base list, CLI adds more.
    overlays = getattr(args, 'overlay', None) or []
    if 'overlay' in preset_data:
        preset_overlays = preset_data['overlay']
        if isinstance(preset_overlays, str):
            preset_overlays = [preset_overlays]
        # Prepend preset overlays so CLI ones come after (or concurrent, order matters for render?)
        if preset_overlays:
            overlays = list(preset_overlays) + (overlays if overlays else [])

    return VideoConfig(
        project_file=args.project,
        output_file=args.output,
        transition_type=transition,
        effect_type=effect,
        overlays=overlays if overlays else None, 
        background_music=getattr(args, 'music', None), # Music preset logic could go here too
        subtitle_style=subtitle_style,
        preset=preset_name
    )

def process_args(args: Namespace) -> ProductionConfig:
    """
    Transform raw CLI arguments into a clean configuration object.
    
    Args:
        args: argparse.Namespace object containing CLI arguments
        
    Returns:
        ProductionConfig populated with processed settings
    """
    # Determine music settings
    enable_music = not args.no_music
    music_path = None
    if enable_music:
        # Assuming get_background_music returns a path string or None
        music_path = get_background_music(mood=args.style)
    
    # Determine effect settings
    enable_effects = not args.no_effects
    effect_filter = None
    if enable_effects:
        if 'film' in args.style.lower() or 'cinematic' in args.style.lower():
            effect_filter = 'film_grain'
        else:
            effect_filter = 'subtle_enhance' # Default filter if enabled
            
    # Calculate estimated images needed (approx 1 per 5 seconds is a safe default)
    # This might be refined by the script generator, but useful as a config limit
    total_images = int(args.duration * 60 / 5) if args.visual_source == 'ai_images' else None

    return ProductionConfig(
        topic=args.topic,
        duration=args.duration,
        style=args.style,
        visual_source=args.visual_source,
        language=args.language,
        script_provider=args.provider,
        audio_provider=args.audio_provider,
        image_provider=args.provider, # Assuming same provider for script/images unless separated in future
        source_url=args.url,
        instructions=args.instructions,
        total_images=total_images,
        enable_music=enable_music,
        music_path=music_path,
        enable_effects=enable_effects,
        effect_filter=effect_filter,
        subtitle_style=args.subtitle_style,
        skip_video=args.skip_video,
        # New Fields
        visual_model=getattr(args, 'visual_model', None),
        voice=getattr(args, 'voice', None),
        video_preset=getattr(args, 'preset', None),
        output_file=getattr(args, 'output', None),
        overlays=getattr(args, 'overlay', None) # Expected to be a list if action='append' is used
    )
