import os
import asyncio
from src.config.config_manager import VisualConfig
from src.visuals.image_gen import generate_images_batch
from src.visuals.stock_video import search_and_download_clips_for_project

async def run_visual_workflow(config: VisualConfig):
    """
    Orchestrate the visual generation workflow based on configuration.
    Handles both AI Image Generation and Stock Video Search.
    """
    print(f"[VISUAL] Starting Visual Workflow ({config.mode})...")
    print(f"   Provider: {config.provider}")
    print(f"   Input: {config.input_file}")
    print(f"   Output: {config.output_dir}")
    
    # Ensure output directory exists
    os.makedirs(config.output_dir, exist_ok=True)
    
    if config.mode == "ai_images":
        print("   Generating AI Images...")
        try:
            # Check if input is a project file (JSON)
            if config.input_file.endswith('.json'):
                from src.visuals.image_gen import generate_images_from_project
                result_file = await generate_images_from_project(
                    project_file=config.input_file,
                    output_dir=config.output_dir,
                    provider=config.provider,
                    model=config.model
                )
                print(f"✅ Visuals updated in project: {result_file}")
                return result_file
            else:
                # Prompt file list
                results = await generate_images_batch(
                    input_file=config.input_file, 
                    output_dir=config.output_dir, 
                    provider=config.provider, 
                    model=config.model
                )
                print(f"✅ Generated {len(results)} images in {config.output_dir}")
                return results

        except Exception as e:
            print(f"❌ Image generation failed: {e}")
            raise
            
    elif config.mode == "stock_video":
        print("   Searching Stock Videos (Pixabay)...")
        try:
            # search_and_download_clips_for_project is now async
            results = await search_and_download_clips_for_project(
                config.input_file, 
                config.output_dir
            )
            
            # Count total clips
            total_clips = sum(len(clips) for clips in results.values())
            print(f"✅ Downloaded {total_clips} clips across {len(results)} scenes in {config.output_dir}/videos/raw")
            return results
        except Exception as e:
             print(f"❌ Stock video search failed: {e}")
             raise
             
    else:
        raise ValueError(f"Unknown visual mode: {config.mode}")

if __name__ == "__main__":
    # Simple test header
    print("Run via main.py to test.")
