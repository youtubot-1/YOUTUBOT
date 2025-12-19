import asyncio
import sys
from argparse import ArgumentParser
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()
load_dotenv("config/secrets.env") # Load secrets if present
from src.workflows.script import run_script_workflow
from src.workflows.audio import run_audio_workflow
from src.workflows.visuals import run_visual_workflow
from src.workflows.assets import run_assets_workflow
from src.workflows.video import run_video_workflow
from src.workflows.production import run_production_workflow
from src.config.config_manager import (
    process_args, 
    script_config_from_args, 
    audio_config_from_args,
    visual_config_from_args,
    assets_config_from_args,
    video_config_from_args
)

async def main():
    parser = ArgumentParser(description="YouTube Automation Bot")
    subparsers = parser.add_subparsers(dest="command")
    
    # Full production command
    auto_parser = subparsers.add_parser("generate_video")
    auto_parser.add_argument("--topic", required=True)
    auto_parser.add_argument("--duration", type=float, default=1.0)
    auto_parser.add_argument("--style", default="cinematic")
    auto_parser.add_argument("--visual-source", choices=["ai_images", "stock_video"], default="ai_images")
    auto_parser.add_argument("--provider", default="google")
    auto_parser.add_argument("--audio-provider", default="gemini")
    auto_parser.add_argument("--language", default="en")
    auto_parser.add_argument("--url", help="YouTube URL for transcript")
    auto_parser.add_argument("--instructions", help="Target audience")
    auto_parser.add_argument("--subtitle-style", default="default")
    auto_parser.add_argument("--no-music", action="store_true")
    auto_parser.add_argument("--no-effects", action="store_true")
    auto_parser.add_argument("--skip-video", action="store_true")
    
    # Batch production command
    batch_parser = subparsers.add_parser("batch")
    batch_parser.add_argument("--topics", required=True, help="Comma-separated topics OR path to .txt file")
    batch_parser.add_argument("--config", help="JSON config file for shared settings")
    batch_parser.add_argument("--max-concurrent", type=int, default=3)
    
    # Upload command
    upload_parser = subparsers.add_parser("upload")
    upload_parser.add_argument("--file", required=True)
    upload_parser.add_argument("--title", required=True)
    upload_parser.add_argument("--description", default="")
    upload_parser.add_argument("--tags", default="")

    # Script Generation command (Standalone)
    script_parser = subparsers.add_parser("generate_script")
    script_parser.add_argument("--topic", required=True)
    script_parser.add_argument("--duration", type=float, default=1.0)
    script_parser.add_argument("--style", default=None) # Optional
    script_parser.add_argument("--provider", default="google")
    script_parser.add_argument("--output", required=True, help="Output path for script file")
    script_parser.add_argument("--url", help="YouTube URL for transcript")
    script_parser.add_argument("--instructions", help="Target audience/Instruction")
    script_parser.add_argument("--total-images", type=int, default=None) # Optional
    script_parser.add_argument("--visual-source", default="ai_images")
    script_parser.add_argument("--language", default="en")

    # Audio Generation
    audio_parser = subparsers.add_parser("generate_audio", help="Generate audio/voiceover")
    audio_parser.add_argument("--text", help="Input text for voiceover (optional if input file provided)")
    audio_parser.add_argument("--input", help="Input project.json file (optional if text provided)")
    audio_parser.add_argument("--output", required=True, help="Output audio file path or directory")
    audio_parser.add_argument("--provider", default="gemini", choices=["gemini", "elevenlabs", "genaipro", "ai33pro"], help="Audio provider")
    audio_parser.add_argument("--voice", help="Voice ID or name")
    audio_parser.add_argument("--style", help="Voice style (if supported)")
    audio_parser.add_argument("--instructions", help="Instructions for voice generation")

    # Visual Generation
    visual_parser = subparsers.add_parser("generate_visuals", help="Generate visuals (images or stock video)")
    visual_parser.add_argument("--input", required=True, help="Input file (project.json or prompts file)")
    visual_parser.add_argument("--output", required=True, help="Output directory")
    visual_parser.add_argument("--mode", default="ai_images", choices=["ai_images", "stock_video"], help="Visual mode")
    visual_parser.add_argument("--provider", required=True, choices=["openai", "google", "pixabay"], help="Visual provider")
    visual_parser.add_argument("--model", help="Specific model name (e.g., dall-e-3, imagen-3.0)")

    # Assets Generation (Batch Audio + Visuals, optional Script)
    assets_parser = subparsers.add_parser("generate_assets", help="Generate/Update all assets for a project")
    assets_parser.add_argument("--input", help="Input project.json file (Required if no topic)")
    assets_parser.add_argument("--topic", help="Topic to generate script from scratch (Optional)")
    assets_parser.add_argument("--output", required=True, help="Output base directory")
    assets_parser.add_argument("--audio-provider", default="gemini", choices=["gemini", "elevenlabs", "genaipro", "ai33pro"], help="Audio provider")
    assets_parser.add_argument("--script-provider", default="google", help="Script provider (if generating script)")
    assets_parser.add_argument("--voice", help="Voice ID/Name")
    assets_parser.add_argument("--visual-mode", default="ai_images", choices=["ai_images", "stock_video"], help="Visual mode")
    assets_parser.add_argument("--visual-provider", required=True, choices=["openai", "google", "pixabay"], help="Visual provider")
    assets_parser.add_argument("--visual-model", help="Specific visual model")

    # Video Assembly (Final Step)
    video_parser = subparsers.add_parser("generate_video_assembly", help="Assemble final video from project assets")
    video_parser.add_argument("--project", required=True, help="Input project.json file")
    video_parser.add_argument("--output", required=True, help="Output video file path")
    video_parser.add_argument("--transition", default="fade", help="Transition type")
    video_parser.add_argument("--effect", default="ken_burns", help="Effect type (for images)")
    video_parser.add_argument("--music", help="Path to background music")
    video_parser.add_argument("--subtitle-style", default="default", help="Subtitle style")
    video_parser.add_argument("--preset", help="Style preset (e.g. cinematic, fast_paced)")
    video_parser.add_argument("--overlay", action="append", help="Overlay effect (can use multiple times)")

    # Full Production (Unified)
    prod_parser = subparsers.add_parser("produce_video", help="Run full production (Topic -> Video)")
    prod_parser.add_argument("--topic", required=True, help="Video topic")
    prod_parser.add_argument("--provider", default="google", help="Script/Image provider")
    prod_parser.add_argument("--audio-provider", default="gemini", help="Audio provider")
    prod_parser.add_argument("--voice", help="Specific voice ID")
    prod_parser.add_argument("--visual-source", default="ai_images", choices=["ai_images", "stock_video"], help="Visual source")
    prod_parser.add_argument("--visual-model", help="Specific visual model")
    prod_parser.add_argument("--output", help="Final output file path")
    prod_parser.add_argument("--duration", type=float, default=60.0, help="Target duration in seconds")
    prod_parser.add_argument("--style", default="documentary", help="Video style")
    prod_parser.add_argument("--language", default="en", help="Language code")
    prod_parser.add_argument("--preset", help="Video style preset")
    prod_parser.add_argument("--subtitle-style", default="default", help="Subtitle style")
    prod_parser.add_argument("--overlay", action="append", help="Overlay effect (can use multiple times)")
    prod_parser.add_argument("--music", help="Background music path")
    # Compatibility flags for process_args (legacy support)
    prod_parser.add_argument("--url", help="Source URL")
    prod_parser.add_argument("--instructions", help="Extra instructions")
    prod_parser.add_argument("--no-music", action="store_true", help="Disable music")
    prod_parser.add_argument("--no-effects", action="store_true", help="Disable effects")
    prod_parser.add_argument("--skip-video", action="store_true", help="Skip video assembly")

    args = parser.parse_args()
    
    # Route to workflows (NO BUSINESS LOGIC HERE)
    if args.command == "generate_video":
        config = process_args(args)
        result = await run_full_production(config)
        
        if result["success"]:
            print(f"✓ Video created: {result['data']['video_path']}")
        else:
            print(f"✗ Failed: {result['error']}")
            sys.exit(1)
    
    elif args.command == "generate_script":
        print(f"📜 Starting script generation for: {args.topic}")
        
        # 1. Create typed config
        config = script_config_from_args(args)
        
        # 2. Run workflow
        result = await run_script_workflow(config)
        
        if result["success"]:
            print(f"✓ Script created at: {result['script_file']}")
            print(f"✓ Project data: {result['project_file']}")
        else:
            print(f"✗ Script generation failed: {result['error']}")
            sys.exit(1)

    elif args.command == "generate_audio":
        print(f"🎙️ Starting audio generation ({args.provider})...")
        config = audio_config_from_args(args)
        try:
            output_file = await run_audio_workflow(config)
            print(f"✓ Audio created at: {output_file}")
        except Exception as e:
            print(f"✗ Audio generation failed: {e}")
            sys.exit(1)
            
    elif args.command == "generate_visuals":
        print(f"🎨 Starting visual generation ({args.mode})...")
        config = visual_config_from_args(args)
        try:
            await run_visual_workflow(config)
            print("✓ Visual workflow completed.")
        except Exception as e:
            print(f"✗ Visual generation failed: {e}")
            sys.exit(1)

    elif args.command == "generate_assets":
        print(f"📦 Starting asset generation for project: {args.input}")
        config = assets_config_from_args(args)
        try:
            await run_assets_workflow(config)
            print("✓ Assets generation completed.")
        except Exception as e:
            print(f"✗ Assets generation failed: {e}")
            sys.exit(1)

    elif args.command == "generate_video_assembly":
        print(f"🎬 Starting video assembly for project: {args.project}")
        config = video_config_from_args(args)
        try:
            await run_video_workflow(config)
            print("✓ Video assembly completed.")
        except Exception as e:
            print(f"✗ Video assembly failed: {e}")
            sys.exit(1)

    elif args.command == "produce_video":
        config = process_args(args) # Use process_args to populate ProductionConfig
        try:
            await run_production_workflow(config)
        except Exception as e:
            print(f"✗ Production failed: {e}")
            sys.exit(1)
    
    elif args.command == "batch":
        print(f"🚀 Starting batch production for: {args.topics}")
        results = await run_batch_production(
            args.topics,
            args.config,
            args.max_concurrent
        )
        
        success_count = sum(1 for r in results if r["success"])
        print(f"Completed: {success_count}/{len(results)} successful")
        
        # Print details for failed items
        for r in results:
            if not r["success"]:
                print(f"  - Failed: {r.get('data', {}).get('topic', 'Unknown Topic')} -> {r['error']}")
    
    elif args.command == "upload":
        tags_list = args.tags.split(',') if args.tags else []
        result = run_upload_workflow(
            args.file,
            args.title,
            args.description,
            tags_list
        )
        
        if result["success"]:
            print("✓ Upload successful")
            print(f"URL: {result['data']['url']}")
        else:
            print(f"✗ Upload failed: {result['error']}")
            sys.exit(1)
    
    else:
        parser.print_help()

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
