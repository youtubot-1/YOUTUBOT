import os
import requests
import asyncio
from openai import AsyncOpenAI

async def call_openai_image_api(prompt, output_file):
    """
    Generates an image using OpenAI's DALL-E 3 (Async).
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not found in environment variables.")

    client = AsyncOpenAI(api_key=api_key)

    try:
        response = await client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="standard",
            n=1,
        )

        image_url = response.data[0].url
        loop = asyncio.get_running_loop()
        img_data = await loop.run_in_executor(None, lambda: requests.get(image_url).content)
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'wb') as handler:
            handler.write(img_data)
            
        return output_file
    except Exception as e:
        raise Exception(f"Error generating image with OpenAI: {e}")
