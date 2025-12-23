"""
Voice Library - Central voice management and routing.

Handles voice selection, provider routing, and fallback logic.
"""
import json
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Callable, Any

# Get project root
PROJECT_ROOT = Path(__file__).parent.parent.parent
VOICES_JSON = PROJECT_ROOT / "assets" / "voices" / "voices.json"
PREVIEWS_DIR = PROJECT_ROOT / "assets" / "voices" / "previews"


@dataclass
class Voice:
    """Voice metadata."""
    id: str
    voice_id: str
    name: str
    provider: str  # "inworld", "elevenlabs", "gemini"
    language: str  # "en", "es"
    gender: str    # "male", "female"
    preview: str
    is_cloned: bool = False
    
    @property
    def preview_path(self) -> Path:
        return PREVIEWS_DIR / self.preview


class VoiceLibrary:
    """Voice library management."""
    
    _voices: list[Voice] = []
    _loaded: bool = False
    
    @classmethod
    def load(cls) -> None:
        """Load voices from JSON file."""
        if cls._loaded:
            return
        
        try:
            with open(VOICES_JSON, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            cls._voices = [
                Voice(
                    id=v['id'],
                    voice_id=v['voice_id'],
                    name=v['name'],
                    provider=v['provider'],
                    language=v['language'],
                    gender=v['gender'],
                    preview=v.get('preview', ''),
                    is_cloned=v.get('is_cloned', False)
                )
                for v in data.get('voices', [])
            ]
            cls._loaded = True
            print(f"✅ Loaded {len(cls._voices)} voices from library")
        except Exception as e:
            print(f"Warning: Failed to load voice library: {e}")
            cls._voices = []
    
    @classmethod
    def get_all(cls) -> list[Voice]:
        """Get all voices."""
        cls.load()
        return cls._voices
    
    @classmethod
    def get_by_language(cls, language: str) -> list[Voice]:
        """Get voices by language code."""
        cls.load()
        return [v for v in cls._voices if v.language == language]
    
    @classmethod
    def get_by_provider(cls, provider: str) -> list[Voice]:
        """Get voices by provider."""
        cls.load()
        return [v for v in cls._voices if v.provider == provider]
    
    @classmethod
    def get_voice(cls, voice_id: str) -> Optional[Voice]:
        """Get a specific voice by ID."""
        cls.load()
        for v in cls._voices:
            if v.id == voice_id:
                return v
        return None


class VoiceRouter:
    """Routes voice requests to appropriate TTS providers with fallback."""
    
    # Fallback order: Inworld -> ElevenLabs (ai33pro) -> Gemini
    FALLBACK_ORDER = ["inworld", "elevenlabs", "gemini"]
    
    @classmethod
    async def generate_audio(cls, text: str, output_file: str, voice_id: str) -> str:
        """
        Generate audio using the specified voice with fallback support.
        
        Args:
            text: Text to convert to speech
            output_file: Path to save the audio file
            voice_id: Voice ID from the library
            
        Returns:
            Path to the generated audio file
        """
        voice = VoiceLibrary.get_voice(voice_id)
        
        if not voice:
            print(f"Warning: Voice '{voice_id}' not found, using default")
            voice = VoiceLibrary.get_voice("alex")  # Default to Alex
            if not voice:
                # Fallback to Gemini if library is empty
                from src.utils.apis.gemini_tts import call_gemini_tts_api
                return await call_gemini_tts_api(text, output_file)
        
        # Try primary provider
        try:
            return await cls._generate_with_provider(text, output_file, voice)
        except Exception as e:
            print(f"Primary provider {voice.provider} failed: {e}")
            
            # Try fallback providers
            for fallback_provider in cls.FALLBACK_ORDER:
                if fallback_provider == voice.provider:
                    continue  # Skip the one that already failed
                
                try:
                    return await cls._generate_with_fallback(text, output_file, voice.language, fallback_provider)
                except Exception as fe:
                    print(f"Fallback provider {fallback_provider} failed: {fe}")
                    continue
            
            raise Exception(f"All TTS providers failed for voice '{voice_id}'")
    
    @classmethod
    async def _generate_with_provider(cls, text: str, output_file: str, voice: Voice) -> str:
        """Generate audio with the voice's designated provider."""
        if voice.provider == "inworld":
            from src.utils.apis.inworld_tts import call_inworld_api
            return await call_inworld_api(text, output_file, voice.voice_id)
        
        elif voice.provider == "elevenlabs":
            from src.utils.apis.ai33pro_tts import call_ai33pro_api
            return await call_ai33pro_api(text, output_file, voice.voice_id)
        
        elif voice.provider == "gemini":
            from src.utils.apis.gemini_tts import call_gemini_tts_api
            # Map language to language_code
            language_code = "es-ES" if voice.language == "es" else "en-US"
            return await call_gemini_tts_api(text, output_file, voice.voice_id, language_code)
        
        else:
            raise ValueError(f"Unknown provider: {voice.provider}")
    
    @classmethod
    async def _generate_with_fallback(cls, text: str, output_file: str, language: str, provider: str) -> str:
        """Generate audio with a fallback provider using a default voice for the language."""
        if provider == "inworld":
            from src.utils.apis.inworld_tts import call_inworld_api
            default_voice = "Diego" if language == "es" else "Alex"
            return await call_inworld_api(text, output_file, default_voice)
        
        elif provider == "elevenlabs":
            from src.utils.apis.ai33pro_tts import call_ai33pro_api, AI33PRO_SPANISH_VOICES, AI33PRO_ENGLISH_VOICES
            if language == "es":
                default_voice_id = AI33PRO_SPANISH_VOICES.get("david", "Nh2zY9kknu6z4pZy6FhD")
            else:
                default_voice_id = AI33PRO_ENGLISH_VOICES.get("mark", "UgBBYS2sOqTuMpoF3BR0")
            return await call_ai33pro_api(text, output_file, default_voice_id)
        
        elif provider == "gemini":
            from src.utils.apis.gemini_tts import call_gemini_tts_api
            language_code = "es-ES" if language == "es" else "en-US"
            return await call_gemini_tts_api(text, output_file, "Puck", language_code)
        
        else:
            raise ValueError(f"Unknown fallback provider: {provider}")
