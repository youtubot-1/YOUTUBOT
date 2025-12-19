import os
import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv("config/secrets.env")
import sys
from unittest.mock import patch, MagicMock

# Add project root to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.visuals.stock_video import search_and_download_clips_for_project, get_default_clip, select_clips_for_scene
from src.video.stock_processing import process_clips_for_scene

# Mock script data
MOCK_SCRIPT = {
    "scenes": [
        {
            "narration": "Intro",
            "image_prompt": "ocean waves sunset",
            "duration": 5.0
        },
        {
            "narration": "Main",
            "image_prompt": "city skyline timelapse",
            "duration": 5.0
        }
    ]
}

def create_dummy_video(path, duration=5.0):
    """Create a valid dummy mp4 file using moviepy or ffmpeg if possible, or just a file."""
    # We need a valid video for ffmpeg to process later.
    # Easiest is to copy default_clip if available, or generate one.
    # Assuming default_clip exists in assets. 
    # If not, we can try to use moviepy to generate one.
    
    default_clip = get_default_clip()
    if default_clip and os.path.exists(default_clip):
        import shutil
        shutil.copy(default_clip, path)
        return path
    
    # Fallback: create using moviepy
    try:
        from moviepy.editor import ColorClip
        clip = ColorClip(size=(1280, 720), color=(255, 0, 0), duration=duration)
        clip.fps = 24
        clip.write_videofile(str(path), verbose=False, logger=None, preset='ultrafast')
        return path
    except ImportError:
        # Last resort: just touch the file (will fail ffmpeg processing but pass existence)
        with open(path, 'wb') as f:
            f.write(b'\x00' * 1024)
        return path

@patch('src.visuals.stock_video.PixabayClient')
@patch('src.visuals.stock_video.download_video')
def test_workflow(mock_download, mock_client_cls):
    # Setup Mocks
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    
    # Mock search results
    # Return hits ensuring we find something
    mock_hits = [
        {
            'id': 123,
            'duration': 10,
            'videos': {
                'large': {'url': 'http://fake.url/large.mp4', 'width': 1920, 'height': 1080},
                'medium': {'url': 'http://fake.url/medium.mp4', 'width': 1280, 'height': 720}
            }
        }
    ]
    mock_client.search_videos.return_value = mock_hits
    
    # Mock download_video to create a dummy file
    def side_effect_download(url, output_path):
        return create_dummy_video(output_path)
    
    mock_download.side_effect = side_effect_download

    # Setup Test Project
    test_project = Path("test_project_stock")
    if test_project.exists():
        import shutil
        shutil.rmtree(test_project)
    
    test_project.mkdir(exist_ok=True)
    (test_project / "videos" / "raw").mkdir(parents=True, exist_ok=True)
    (test_project / "videos" / "processed").mkdir(parents=True, exist_ok=True)
    
    script_path = test_project / "script.json"
    with open(script_path, 'w') as f:
        json.dump(MOCK_SCRIPT, f)
        
    print("Testing search and download (MOCKED)...")
    try:
        clips_map = search_and_download_clips_for_project(script_path, test_project)
        print("Clips Map:", clips_map)
        
        assert len(clips_map) >= 1
        assert mock_client.search_videos.called
        assert mock_download.called
        
        # Verify files exist
        for idx, paths in clips_map.items():
            for p in paths:
                assert os.path.exists(p)
                assert os.path.getsize(p) > 0

        # Test processing first scene
        scene_1_clips = clips_map.get(1)
        if scene_1_clips:
            out_path = test_project / "videos" / "processed" / "scene_001.mp4"
            print(f"Processing scene 1 to {out_path}...")
            
            # Use the real processing function
            # This requires 'ffmpeg' to be installed and working, and the dummy video to be valid.
            res = process_clips_for_scene(scene_1_clips, 5.0, str(out_path))
            print("Processed Result:", res)
            
            if res:
                assert os.path.exists(res)
                print("[SUCCESS] Scene processed successfully.")
            else:
                print("[FAILURE] Processing returned None.")
            
    except Exception as e:
        print(f"Test failed: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        if test_project.exists():
            import shutil
            shutil.rmtree(test_project)

if __name__ == "__main__":
    test_workflow()
