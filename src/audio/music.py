import os
import random

def get_background_music(mood=None, target_dir="assets/music"):
    """
    Selects a background music track from the target directory.
    If 'mood' is provided, tries to find a filename containing that mood.
    Otherwise returns a random track.
    """
    if not os.path.exists(target_dir):
        # Create directory if it doesn't exist
        os.makedirs(target_dir, exist_ok=True)
        print(f"Music directory created at {target_dir}. Please add mp3 files here.")
        return None
        
    files = [f for f in os.listdir(target_dir) if f.endswith('.mp3')]
    
    if not files:
        return None
        
    if mood:
        # Simple string matching
        mood_files = [f for f in files if mood.lower() in f.lower()]
        if mood_files:
            selected = random.choice(mood_files)
            return os.path.join(target_dir, selected)
            
    # Fallback to random
    selected = random.choice(files)
    return os.path.join(target_dir, selected)
