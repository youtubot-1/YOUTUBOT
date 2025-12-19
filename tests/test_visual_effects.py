import os
import sys
import shutil
from PIL import Image

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.video.rendering import render_single_chunk

def test_effects():
    # Setup
    test_dir = "test_output_moviepy"
    if os.path.exists(test_dir):
        shutil.rmtree(test_dir)
    os.makedirs(test_dir)
    
    # Create dummy image
    img_path = os.path.join(test_dir, "test_img.png")
    img = Image.new('RGB', (1920, 1080), color = 'red')
    # Add some pattern to visualize movement
    for i in range(0, 1920, 100):
        for j in range(0, 1080, 100):
            img.putpixel((i, j), (0, 255, 0))
    img.save(img_path)
    
    effects = [
        'ken_burns',
        'zoom_in',
        'zoom_out',
        'pan_left',
        'pan_right',
        'pan_up',
        'pan_down',
        'pan_diag_tl_br',
        'static'
    ]
    
    print("Testing MoviePy Effects...")
    
    for effect in effects:
        print(f"Testing {effect}...")
        output_path = os.path.join(test_dir, f"output_{effect}.mp4")
        try:
            render_single_chunk(img_path, output_path, duration=2.0, effect_type=effect)
            
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                print(f"[PASS] {effect}")
            else:
                print(f"[FAIL] {effect} - File missing or empty")
                
        except Exception as e:
            print(f"[FAIL] {effect} - Exception: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    test_effects()
