import sys
import os

# Add src to path
sys.path.append(os.getcwd())

from src.video.duration import calculate_scene_durations

def test_duration_logic():
    # Mock scenes with explicit (deprecated) durations and word counts
    scenes = [
        {"narration": "one two three four five", "duration": 100.0}, # 5 words
        {"narration": "one two three four five", "duration": 100.0}  # 5 words
    ]
    total_audio = 10.0 # Total 10 seconds
    
    # Expected: 5 words each = 50% each = 5.0s each. 
    # If it uses JSON duration, it would stay 100.0 or something else.
    
    durations = calculate_scene_durations(scenes, total_audio)
    print(f"Total Audio: {total_audio}")
    print(f"Durations: {durations}")
    
    if durations == [5.0, 5.0]:
        print("PASS: Logic uses word count proportion.")
    else:
        print("FAIL: Logic does NOT match expectation.")

if __name__ == "__main__":
    test_duration_logic()
