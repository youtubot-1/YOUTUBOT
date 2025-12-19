
import asyncio
import sys
import os
from unittest.mock import MagicMock, AsyncMock, patch
from pathlib import Path

# Add project root to path
sys.path.append(os.getcwd())

from src.config.config_manager import ProductionConfig

async def test_full_production_flow():
    print("Starting Dry Run Test for Full Production Flow...")
    
    # Mock Config
    config = ProductionConfig(
        topic="Test Topic",
        duration=1.0, # 1 minute
        style="cinematic",
        visual_source="ai_images", # Test AI path
        language="en",
        script_provider="google",
        audio_provider="gemini",
        image_provider="openai",
        source_url=None,
        instructions="Test instructions",
        total_images=5,
        enable_music=True,
        music_path="test_music.mp3",
        enable_effects=True,
        effect_filter="film_grain",
        subtitle_style="default",
        skip_video=True # Skip actual heavy rendering
    )
    
    # Mocks
    with patch('src.workflows.full_production.create_project_folder') as mock_create_folder, \
         patch('src.workflows.full_production.generate_script') as mock_gen_script, \
         patch('src.workflows.full_production.generate_audio_from_project') as mock_gen_audio, \
         patch('src.workflows.full_production.generate_images_batch') as mock_gen_images, \
         patch('src.workflows.full_production.create_video') as mock_create_video, \
         patch('src.workflows.full_production.save_project_config') as mock_save_config, \
         patch('builtins.open', new_callable=MagicMock) as mock_open:

        # Setup Mock Returns
        mock_create_folder.return_value = Path("test_project_dir")
        
        # generate_script returns (data, prompt, params)
        mock_gen_script.return_value = ({"scenes": []}, "prompt", {})
        
        # generate_audio returns path
        mock_gen_audio.return_value = "audio.mp3"
        
        # generate_images returns list
        mock_gen_images.return_value = ["img1.png", "img2.png"]
        
        # Import the function to test
        from src.workflows.full_production import run_full_production
        
        # Execute
        print("Executing run_full_production...")
        result = await run_full_production(config)
        
        # Verification
        print("\nVerifying Assertions...")
        
        # 1. Check if script generation was awaited (called)
        if mock_gen_script.called:
            print("OK: generate_script called")
        else:
            print("FAIL: generate_script NOT called")
            
        # 2. Check if audio and visuals were called
        if mock_gen_audio.called:
            print("OK: generate_audio_from_project called")
        else:
            print("FAIL: generate_audio_from_project NOT called")
            
        if mock_gen_images.called:
            print("OK: generate_images_batch called")
        else:
            print("FAIL: generate_images_batch NOT called")
            
        # 3. Check if assembly was called
        if mock_create_video.called:
            print("OK: create_video called")
        else:
            if config.skip_video:
                print("OK: create_video correctly SKIPPED")
            else:
                print("FAIL: create_video NOT called")

        if result['success']:
            print("OK: Workflow returned success")
        else:
            print(f"FAIL: Workflow failed: {result.get('error')}")

if __name__ == "__main__":
    try:
        if sys.platform == "win32":
             asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(test_full_production_flow())
    except Exception as e:
        print(f"Test crashed: {e}")
