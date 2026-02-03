# YOUTUBOT - Claude Code Context

## What This Is
Faceless YouTube video automation SaaS. Takes a topic → generates script → voiceover → visuals → assembles video.

## Tech Stack
- **Python 3** with asyncio
- **Video**: MoviePy (<2.0), FFmpeg
- **LLMs**: Claude (Anthropic), Google Gemini
- **TTS**: Gemini, ElevenLabs, Inworld, AI33Pro, GenAIPro
- **Images**: DALL-E 3 (OpenAI), Google Imagen (Vertex AI)
- **Stock**: Pixabay API
- **Web GUI**: Streamlit + Supabase (auth/credits)

## Directory Structure
```
main.py                 # CLI entry point
src/
  config/               # Typed dataclass configs
  content/              # LLM script generation, transcripts
  audio/                # TTS orchestration, voice library
  visuals/              # Image gen, stock video sourcing
  video/                # MoviePy composition, effects, subtitles
  upload/               # YouTube API (not fully wired)
  workflows/            # Orchestration layer (script→audio→visuals→video)
  utils/apis/           # API clients for each provider
web/
  app.py                # Streamlit main
  pages/                # Generate, Processing, Library pages
  components/           # Auth, voice selector
  services/             # Supabase, storage, credits
assets/
  prompts/              # Script generation prompts (v3 AI, v5 stock)
  voices/               # Voice configs + preview audio
  presets/              # Video style presets
  subtitles/            # Subtitle style configs
scripts/
  generate_previews.py  # Utility to generate voice preview MP3s
```

## CLI Commands (Working)
```bash
# Full pipeline
python main.py produce_video --topic "..." --provider google --audio-provider gemini

# Individual steps
python main.py generate_script --topic "..." --output ./project
python main.py generate_audio --input project.json --output ./audio
python main.py generate_visuals --input project.json --output ./visuals --provider google
python main.py generate_assets --input project.json --output ./project --visual-provider google
python main.py generate_video_assembly --project project.json --output final.mp4
```

## Not Yet Implemented
- `upload` command (YouTube upload via CLI)
- `batch` command (multiple topics)

## Key Files to Know
| File | Purpose |
|------|---------|
| `src/workflows/production.py` | Main orchestration, runs full pipeline |
| `src/config/config_manager.py` | All typed configs (ProductionConfig, etc.) |
| `src/utils/apis/llm_client.py` | LLM API client |
| `src/audio/voice_library.py` | Voice provider configs |
| `assets/prompts/index.json` | Prompt registry |
| `web/app.py` | Web GUI entry |

## Environment Variables
Needs `.env` or `config/secrets.env` with:
- `ANTHROPIC_API_KEY`
- `GOOGLE_API_KEY` / `GOOGLE_APPLICATION_CREDENTIALS`
- `OPENAI_API_KEY`
- `ELEVENLABS_API_KEY`
- `PIXABAY_API_KEY`
- Supabase keys for web GUI

## Common Issues
- MoviePy must be <2.0 (API changed in v2)
- Google Vertex requires project/region setup
- Stock video caching in `assets/cache/pixabay_responses/` (can delete to reset)
