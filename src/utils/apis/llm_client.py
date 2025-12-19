import os
import json
import anthropic
import google.generativeai as genai
from google.oauth2 import service_account
import vertexai
from vertexai.generative_models import GenerativeModel
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from pathlib import Path

# Get project root (src/utils/apis -> src/utils -> src -> project root)
PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
SERVICE_ACCOUNT_FILE = PROJECT_ROOT / "config" / "service_account.json"

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception)
)
async def call_claude_api(prompt):
    """
    Calls the Claude API with the given prompt.
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not found in environment variables.")

    client = anthropic.AsyncAnthropic(api_key=api_key)
    
    message = await client.messages.create(
        model="claude-3-opus-20240229",
        max_tokens=4000,
        temperature=0.7,
        system="You are a professional YouTube content strategist and scriptwriter.",
        messages=[
            {"role": "user", "content": prompt}
        ]
    )
    
    return message.content[0].text

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception)
)
async def call_gemini_api(prompt):
    """
    Calls the Google Gemini API with the given prompt.
    """
    # Path to service account file (absolute)
    service_account_file = str(SERVICE_ACCOUNT_FILE)
    
    if not os.path.exists(service_account_file):
        raise ValueError(f"Service account file not found at {service_account_file}")

    # Set the environment variable for the library to pick up
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = service_account_file
    
    with open(service_account_file) as f:
        info = json.load(f)
        project_id = info.get("project_id")
        
    vertexai.init(project=project_id, location="us-central1")
    model = GenerativeModel("gemini-2.5-flash")

    response = await model.generate_content_async(prompt)
    if not response or not response.text:
       raise ValueError("Received empty response from Gemini API")
    return response.text
