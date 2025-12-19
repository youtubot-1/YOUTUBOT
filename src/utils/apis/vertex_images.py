import os
import json
import asyncio
from pathlib import Path
import vertexai
from vertexai.preview.vision_models import ImageGenerationModel

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SERVICE_ACCOUNT_FILE = PROJECT_ROOT / "config" / "service_account.json"

async def call_vertex_image_api(prompt, output_file, model_name="imagen-3.0-generate-001"):
    """
    Generates an image using Vertex AI (Imagen) - Wrapper for Sync SDK.
    """
    def _generate():
        try:
            # Initialize Vertex AI
            service_account_file = str(SERVICE_ACCOUNT_FILE)
            if os.path.exists(service_account_file):
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = service_account_file
                with open(service_account_file) as f:
                    info = json.load(f)
                    project_id = info.get("project_id")
                vertexai.init(project=project_id, location="us-central1")
            
            model = ImageGenerationModel.from_pretrained(model_name)
            
            images = model.generate_images(
                prompt=prompt,
                number_of_images=1,
                language="en",
                aspect_ratio="16:9",
                safety_filter_level="block_some",
                person_generation="allow_adult",
            )
            
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            images[0].save(location=output_file, include_generation_parameters=False)
            return output_file
        except Exception as e:
            raise Exception(f"Error generating image with Vertex AI ({model_name}): {e}")

    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _generate)
