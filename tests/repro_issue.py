import asyncio
import os

async def mock_image_gen():
    print("Image gen started...")
    await asyncio.sleep(2)
    print("Image gen finished!")
    return ["image1.png", "image2.png"]

async def mock_audio_gen():
    print("Audio gen started...")
    await asyncio.sleep(1)
    raise Exception("Audio gen failed!")

async def main():
    print("Starting concurrent tasks...")
    # This mimics the fix in main.py
    results = await asyncio.gather(mock_image_gen(), mock_audio_gen(), return_exceptions=True)
    
    generated_images = []
    audio_file = None
    
    for result in results:
        if isinstance(result, Exception):
            print(f"Task failed with exception: {result}")
        elif isinstance(result, list):
            generated_images = result
        elif isinstance(result, str):
            audio_file = result
            
    print(f"Generated images: {generated_images}")
    print(f"Audio file: {audio_file}")

if __name__ == "__main__":
    asyncio.run(main())
