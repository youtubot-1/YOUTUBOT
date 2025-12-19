import os
import json
import re
from datetime import datetime
from pathlib import Path

PROJECTS_DIR = Path("projects")
ASSETS_DIR = Path("assets")
PROMPTS_DIR = ASSETS_DIR / "prompts"

def slugify(text: str) -> str:
    """Converts text to a slug."""
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    text = text.strip('-')
    return text

def create_project_folder(topic: str) -> Path:
    """
    Creates a project folder with the format YYYY-MM-DD_HH-MM-SS_video-slug.
    Returns the Path object of the created folder.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    slug = slugify(topic)
    folder_name = f"{timestamp}_{slug}"
    project_path = PROJECTS_DIR / folder_name
    
    # Create subdirectories
    (project_path / "images").mkdir(parents=True, exist_ok=True)
    (project_path / "audio").mkdir(parents=True, exist_ok=True)
    (project_path / "output").mkdir(parents=True, exist_ok=True)
    
    return project_path

def safe_save(project_path: Path, filename: str) -> Path:
    """
    Returns a safe path for saving a file, appending _v2, _v3, etc. if it exists.
    """
    base_path = project_path / filename
    if not base_path.exists():
        return base_path
    
    stem = base_path.stem
    suffix = base_path.suffix
    parent = base_path.parent
    
    counter = 2
    while True:
        new_filename = f"{stem}_v{counter}{suffix}"
        new_path = parent / new_filename
        if not new_path.exists():
            return new_path
        counter += 1

def save_project_config(project_path: Path, config_data: dict):
    """Saves the project configuration to config.json."""
    config_path = project_path / "config.json"
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=4, ensure_ascii=False)

def save_prompt_template(template_content: str, metadata: dict):
    """
    Saves the prompt template to assets/prompts/ and updates index.json.
    """
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    index_path = PROMPTS_DIR / "index.json"
    
    # Load existing index or create new
    if index_path.exists():
        with open(index_path, "r", encoding="utf-8") as f:
            try:
                index_data = json.load(f)
            except json.JSONDecodeError:
                index_data = []
    else:
        index_data = []
        
    # Generate unique ID for the template
    template_id = f"prompt_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    template_filename = f"{template_id}.txt"
    template_path = PROMPTS_DIR / template_filename
    
    # Save template content
    with open(template_path, "w", encoding="utf-8") as f:
        f.write(template_content)
        
    # Update metadata
    metadata["id"] = template_id
    metadata["filename"] = template_filename
    metadata["created_at"] = datetime.now().isoformat()
    
    index_data.append(metadata)
    
    # Save updated index
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index_data, f, indent=4, ensure_ascii=False)
