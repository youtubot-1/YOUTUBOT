import os
import asyncio
import aiohttp
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type(Exception)
)
async def call_genaipro_api(text, output_file, voice_id="226893671006272", model_id="speech-2.5-hd-preview"):
    """
    Generates audio from text using GenAIPro API (Async).
    """
    api_key = os.getenv("GENAIPRO_API_KEY")
    if not api_key:
        raise ValueError("GENAIPRO_API_KEY not found in environment variables.")

    base_url = "https://genaipro.vn/api/v1"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    # 5 minute timeout for long generations
    timeout = aiohttp.ClientTimeout(total=300)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        # 1. Create Task
        create_task_url = f"{base_url}/max/tasks"
        payload = {
            "text": text,
            "title": "TTS Task",
            "voice_id": voice_id,
            "model_id": model_id,
            "speed": 1.0,
            "pitch": 0,
            "volume": 1.0,
            "is_clone": False
        }

        try:
            async with session.post(create_task_url, headers=headers, json=payload) as response:
                response.raise_for_status()
                task_data = await response.json()
                task_id = task_data.get("id")
                
                if not task_id:
                    raise Exception(f"Failed to create task: {task_data}")
                
                print(f"GenAIPro Task created: {task_id}")

            # 2. Poll for completion
            get_task_url = f"{base_url}/max/tasks/{task_id}"
            audio_url = None
            
            # Poll for up to 300 seconds
            start_time = asyncio.get_event_loop().time()
            
            while True:
                if asyncio.get_event_loop().time() - start_time > 300:
                    raise TimeoutError("GenAIPro task polling timed out")

                await asyncio.sleep(2) # Wait 2 seconds between polls
                async with session.get(get_task_url, headers=headers) as response:
                    response.raise_for_status()
                    task_status = await response.json()
                    
                    status = task_status.get("status")
                    if status == "completed":
                        audio_url = task_status.get("result")
                        break
                    elif status == "failed" or status == "error":
                        raise Exception(f"Task failed: {task_status.get('error')}")
                    
                    print(f"Task status: {status}...")

            # 3. Download Audio
            if not audio_url:
                raise Exception("Task completed but no result URL found.")

            print(f"Downloading audio from {audio_url}...")
            async with session.get(audio_url) as audio_response:
                audio_response.raise_for_status()
                content = await audio_response.read()

                # Ensure directory exists
                os.makedirs(os.path.dirname(output_file), exist_ok=True)

                with open(output_file, "wb") as f:
                    f.write(content)
                    
                return output_file

        except Exception as e:
            raise Exception(f"Error generating audio with GenAIPro: {e}")
