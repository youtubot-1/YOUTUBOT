import asyncio
import json
import os
import asyncio
import json
import os


from src.utils.apis.openai_images import call_openai_image_api
from src.utils.apis.vertex_images import call_vertex_image_api

# Logic moved to src.utils.apis.*

async def generate_image(prompt, output_file, provider="google", model=None):
    """
    Dispatcher for image generation.
    """
    if provider == "google":
        # Pass model to vertex API (uses imagen-3.0-fast-generate-001 by default for higher quota)
        return await call_vertex_image_api(prompt, output_file, model)
    else:
        return await call_openai_image_api(prompt, output_file)


async def generate_images_batch(input_data, output_dir, provider="google", model=None):
    """
    Generates images for all prompts in parallel.
    Args:
        input_data (str | List[str]): Path to input file (JSON/Txt) OR List of prompt strings.
        output_dir (str): Directory to save images.
        provider (str): 'openai' or 'google'.
        model (str): Optional model name.
    """
    # 1. Parse Prompts
    prompts = []
    
    if isinstance(input_data, list):
         prompts = input_data
    elif isinstance(input_data, str):
        if input_data.endswith('.json'):
            try:
                with open(input_data, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    scenes = data.get('scenes', [])
                    for scene in scenes:
                        prompts.append(scene.get('image_prompt', ''))
            except Exception as e:
                print(f"Error reading JSON input: {e}")
                return []
        else:
            # Simple text file line by line
            try:
                with open(input_data, 'r', encoding='utf-8') as f:
                    prompts = [line.strip() for line in f if line.strip()]
            except Exception as e:
                print(f"Error reading text input: {e}")
                return []
    else:
        print(f"Invalid input type for generate_images_batch: {type(input_data)}")
        return []

    print(f"Found {len(prompts)} prompts.")
    
    # 2. Adaptive Concurrency Loop
    # Start with conservative limit to avoid quota issues
    # Google Vertex has strict quotas, use 2 to be safe
    current_limit = 5 if provider == "google" else 5
    
    # Max quota retries to prevent infinite loop
    max_quota_retries = 3
    quota_retry_count = 0
    
    # List of (index, prompt) tuples
    pending_items = list(enumerate(prompts))
    final_results = {} # index -> output_file or None
    
    while pending_items:
        print(f"Processing {len(pending_items)} items with concurrency limit {current_limit}...")
        semaphore = asyncio.Semaphore(current_limit)
        
        async def _generate_one(item):
            index, prompt = item
            async with semaphore:
                output_file = os.path.join(output_dir, f"image_{index+1:03d}.png")
                
                print(f"Generating image {index+1}/{len(prompts)}: {prompt[:50]}...")
                
                # Retry loop for non-quota errors
                for attempt in range(3):
                    try:
                        await generate_image(prompt, output_file, provider, model)
                        
                        # Verify file
                        if not os.path.exists(output_file) or os.path.getsize(output_file) == 0:
                            raise Exception("File not created or empty")
                            
                        return (index, "SUCCESS", output_file)
                    except Exception as e:
                        error_msg = str(e).lower()
                        if "quota" in error_msg or "429" in error_msg:
                            # Immediate return for quota handling in outer loop
                            return (index, "RETRY", None)
                        
                        # For other errors, log and retry
                        print(f"Error generating image {index+1} (Attempt {attempt+1}/3): {e}")
                        if attempt < 2:
                            await asyncio.sleep(2 * (attempt + 1)) # Backoff
                        else:
                            return (index, "ERROR", None)
                
                return (index, "ERROR", None)

        tasks = [_generate_one(item) for item in pending_items]
        batch_results = await asyncio.gather(*tasks)
        
        # Process results
        next_pending = []
        retry_needed = False
        
        for index, status, data in batch_results:
            if status == "SUCCESS":
                final_results[index] = data
            elif status == "ERROR":
                final_results[index] = None
            elif status == "RETRY":
                # Find the original item
                original_item = next((i for i in pending_items if i[0] == index), None)
                if original_item:
                    next_pending.append(original_item)
                retry_needed = True
        
        if retry_needed:
            quota_retry_count += 1
            if quota_retry_count >= max_quota_retries:
                print(f"[ERROR] Max quota retries ({max_quota_retries}) reached. Returning partial results.")
                print(f"Successfully generated: {len(final_results)}/{len(prompts)} images")
                break
            
            print(f"Quota exceeded encountered. Retrying {len(next_pending)} items... (attempt {quota_retry_count}/{max_quota_retries})")
            # Reduce limit
            new_limit = max(1, current_limit // 2)
            if new_limit == current_limit and current_limit == 1:
                 # We are already at 1 and failing. Wait longer
                 print("Concurrency is already 1. Waiting 30 seconds before retrying...")
                 await asyncio.sleep(30)
            else:
                 current_limit = new_limit
                 print(f"Reducing concurrency limit to {current_limit}.")
                 await asyncio.sleep(10) # Longer backoff
            
            pending_items = next_pending
        else:
            # All done (success or permanent error)
            break
            
    # 3. Sort and Collect
    sorted_files = []
    for i in range(len(prompts)):
        if i in final_results and final_results[i]:
            sorted_files.append(final_results[i])
            
    return sorted_files

async def generate_images_from_project(project_file, output_dir, provider="openai", model=None):
    """
    Generates images for a project and UPDATES the project file with image paths.
    """
    # 1. Read Project
    with open(project_file, 'r', encoding='utf-8') as f:
        project_data = json.load(f)
        
    scenes = project_data.get('scenes', [])
    if not scenes:
        print("No scenes found in project file.")
        return project_file
        
    # 2. Generate Images
    # Extract prompts from scenes
    prompts = [scene.get('image_prompt', '') for scene in scenes]
    
    # Pass list of prompts to batch generator
    image_paths = await generate_images_batch(prompts, output_dir, provider, model)
    
    # 3. Update Project Data
    if len(image_paths) != len(scenes):
        print(f"Warning: Generated {len(image_paths)} images for {len(scenes)} scenes. Mapping may be partial.")
        
    for i, scene in enumerate(scenes):
        if i < len(image_paths) and image_paths[i]:
            scene['image_path'] = image_paths[i]
            
    # 4. Save Project
    with open(project_file, 'w', encoding='utf-8') as f:
        json.dump(project_data, f, indent=4, ensure_ascii=False)
        
    return project_file
