import os
import json
import asyncio
from pathlib import Path
import vertexai
from vertexai.preview.vision_models import ImageGenerationModel

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SERVICE_ACCOUNT_FILE = PROJECT_ROOT / "config" / "service_account.json"

# Preferred locations (Europe first for Spain, then US fallbacks)
PREFERRED_LOCATIONS = [
    "europe-southwest1",   # Madrid, Spain - closest to user
    "europe-west1",        # Belgium - low latency for Europe
    "europe-west4",        # Netherlands - good capacity
    "us-central1",         # US fallback - high capacity
    "us-east4",            # US East fallback
]

# Default model - fast version has higher quota (not 1 req/min limit)
DEFAULT_MODEL = "imagen-3.0-fast-generate-001"

async def call_vertex_image_api(prompt, output_file, model_name=None):
    """
    Generates an image using Vertex AI (Imagen) - Wrapper for Sync SDK.
    Tries multiple regions for better availability.
    """
    # Use default model if not specified
    if model_name is None:
        model_name = DEFAULT_MODEL
    
    def _generate_with_location(location):
        # Initialize Vertex AI
        service_account_file = str(SERVICE_ACCOUNT_FILE)
        if os.path.exists(service_account_file):
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = service_account_file
            with open(service_account_file) as f:
                info = json.load(f)
                project_id = info.get("project_id")
            vertexai.init(project=project_id, location=location)
        
        model = ImageGenerationModel.from_pretrained(model_name)
        
        images = model.generate_images(
            prompt=prompt,
            number_of_images=1,
            language="en",
            aspect_ratio="16:9",
            safety_filter_level="block_only_high",  # Relaxed from block_some
            person_generation="allow_adult",
        )
        
        # Save the generated image (ImageGenerationResponse doesn't support len())
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        try:
            images[0].save(location=output_file, include_generation_parameters=False)
        except (IndexError, TypeError):
            raise Exception(f"No images generated (likely blocked by safety filter). Prompt: {prompt[:100]}...")
        return output_file

    def _generate():
        last_error = None
        for location in PREFERRED_LOCATIONS:
            try:
                return _generate_with_location(location)
            except Exception as e:
                error_str = str(e).lower()
                # If quota/capacity issue, try next region
                if "429" in error_str or "quota" in error_str or "exhausted" in error_str or "capacity" in error_str:
                    print(f"   Region {location} busy, trying next...")
                    last_error = e
                    continue
                else:
                    # Other errors (invalid prompt, etc) - don't retry
                    raise Exception(f"Error generating image with Vertex AI ({model_name}): {e}")
        
        # All regions exhausted
        raise Exception(f"All regions exhausted. Last error: {last_error}")

    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _generate)

