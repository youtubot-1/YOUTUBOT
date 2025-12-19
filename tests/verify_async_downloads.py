import asyncio
import os
import json
import shutil
import time
from pathlib import Path
from dotenv import load_dotenv
from src.visuals.stock_video import search_and_download_clips_for_project

load_dotenv(Path("config/secrets.env"))

async def test_async_downloads():
    print("🧪 Starting Async Stock Video Test...")
    
    # Setup Paths
    test_dir = Path("tests/async_test")
    if test_dir.exists():
        shutil.rmtree(test_dir)
    test_dir.mkdir(parents=True, exist_ok=True)
    
    script_path = test_dir / "script.json"
    
    # Create Dummy Script
    script_data = {
        "scenes": [
            {
                "duration": 5,
                "narration": "A beautiful sunrise over the ocean.",
                "search_terms": "sunrise ocean"
            },
            {
                "duration": 5,
                "narration": "Modern city skyline at night with traffic.",
                "search_terms": "city night traffic"
            }
        ]
    }
    
    with open(script_path, "w") as f:
        json.dump(script_data, f)
        
    print("   Created dummy project at tests/async_test")
    
    # Run Async Function
    start_time = time.time()
    try:
        # Note: calling the specific function from stock_video module
        result_map = await search_and_download_clips_for_project(str(script_path), str(test_dir))
        
        duration = time.time() - start_time
        print(f"✅ Async function completed in {duration:.2f} seconds")
        
        # Validation
        raw_dir = test_dir / "videos" / "raw"
        files = list(raw_dir.glob("*.mp4"))
        print(f"   Downloaded {len(files)} files.")
        
        if len(files) > 0:
            print("   PASS: Files exist.")
        else:
            print("   FAIL: No files downloaded.")
            
        return result_map
        
    except Exception as e:
        print(f"❌ Test Failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_async_downloads())
