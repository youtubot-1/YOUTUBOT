from pathlib import Path

def load_prompt_template(template_name: str = "generic_script_v2.txt") -> str:
    """
    Load a prompt template from the assets/prompts directory.
    
    Args:
        template_name: Name of the template file (e.g., "youtube_script_v2.txt")
    
    Returns:
        str: The template content
    """
    # Get the project root directory (assuming this file is in src/content/)
    current_file = Path(__file__)
    # src/content/llm.py -> src/content -> src -> project_root
    project_root = current_file.parent.parent.parent
    template_path = project_root / "assets" / "prompts" / template_name
    
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")
    
    with open(template_path, 'r', encoding='utf-8') as f:
        return f.read()




def create_script_prompt(
    topic: str,
    duration_minutes: float,
    reference_transcript: str = None,
    total_images: int = None,
    target_audience: str = None,
    visual_style: str = "cinematic realism",
    language: str = "en",
    visual_source: str = "ai_images"
):
    """
    Generates an optimized prompt for creating YouTube scripts
    """

    duration_seconds = int(duration_minutes * 60)

    # Validation: total_images is now required (or has default logic handled by caller, but here we expect it)
    # If None, we calculate a default just to be safe, e.g. 1 image every 5 seconds
    if not total_images:
        total_images = max(5, duration_seconds // 5)
        # However, plan said "simplify i want to eliminate seconds_per_image and just work with total_images"
        # Ideally the caller provides it.
    
    # Select template based on language and visual source
    if visual_source == "stock_video":
        template_name = f"generic_stock_v5_{language}.txt"
    else:
        template_name = f"generic_ai_v3_{language}.txt"

    try:
        template = load_prompt_template(template_name)
    except FileNotFoundError:
        print(f"Warning: Template {template_name} not found. Falling back to English AI Default.")
        template = load_prompt_template("generic_ai_v3_en.txt")

    params_dict = {
        "topic": topic,
        "duration_minutes": duration_minutes,
        "duration_seconds": duration_seconds,
        "reference_transcript": reference_transcript if reference_transcript else "N/A",
        # "target_audience" is used directly in template
        "target_audience": target_audience if target_audience else "N/A",
        "total_images": total_images,
        "visual_style": visual_style,
    }

    prompt = template.format(**params_dict)

    return prompt, params_dict


async def generate_script(transcript=None, instructions=None, topic="Video Topic", duration=1.0, style="cinematic realism", model="google", total_images=None, language="en", visual_source="ai_images"):
    """
    Generates a YouTube script using the specified model (google or claude).
    Returns a tuple: (script_json, prompt, params_dict)
    """
    import json
    import re
    from ..utils.apis.llm_client import call_gemini_api, call_claude_api

    # 1. Generate the unified prompt
    prompt, params_dict = create_script_prompt(
        topic=topic,
        duration_minutes=duration,
        reference_transcript=transcript,
        visual_style=style,
        target_audience=instructions,
        total_images=total_images,
        language=language,
        visual_source=visual_source
    )

    # 2. Call the appropriate API
    try:
        if model == "google":
            text_response = await call_gemini_api(prompt)
        elif model == "claude":
            text_response = await call_claude_api(prompt)
        else:
            raise ValueError(f"Unknown model provider: {model}")
    except Exception as e:
        raise RuntimeError(f"Failed to generate script after retries: {e}")
    
    # 3. Parse JSON response
    # Clean up markdown if present
    text_response = re.sub(r'^```json\s*', '', text_response)
    text_response = re.sub(r'\s*```$', '', text_response)
    
    # robust extraction of JSON object
    start = text_response.find('{')
    end = text_response.rfind('}')
    
    if start != -1 and end != -1:
        json_str = text_response[start:end+1]
        try:
            data = json.loads(json_str)
            
            # Validation
            if "scenes" not in data:
                raise ValueError("JSON output missing 'scenes' key")
            if "metadata" not in data:
                raise ValueError("JSON output missing 'metadata' key")
                
            return data, prompt, params_dict
        except json.JSONDecodeError:
            pass # Try fallback fixes if needed, or just fail with better message
            
    # If we are here, parsing failed
    raise ValueError(f"Failed to parse JSON from model output. Response snippet: {text_response[:200]}...")


