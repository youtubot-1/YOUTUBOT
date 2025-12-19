import os
import json
import asyncio
import os
import json
import asyncio
import random
from src.utils.apis.gemini_tts import call_gemini_tts_api as execute_gemini_request

# Gemini TTS Voice Definitions
GEMINI_VOICES = {
    "Achernar": {"gender": "Male", "style": "Soft", "desc": "Gentle, friendly, engaging. Best for: Podcast intros, friendly corporate narration."},
    "Achird": {"gender": "Female", "style": "Friendly", "desc": "Youthful, clear, breathy. Best for: E-learning for youth, app tutorials."},
    "Algenib": {"gender": "Female", "style": "Gravelly / Confident", "desc": "Warm, confident, clarity. Best for: Documentaries, mature roles."},
    "Algieba": {"gender": "Male", "style": "Smooth", "desc": "Balanced, fluid, low friction. Best for: Long-form reading, articles."},
    "Alnilam": {"gender": "Male", "style": "Firm / Energetic", "desc": "Excitement, clarity, direct. Best for: Commercials, event hosting."},
    "Aoede": {"gender": "Female", "style": "Breezy", "desc": "Clear, conversational, thoughtful. Best for: Virtual assistants, educational."},
    "Autonoe": {"gender": "Male", "style": "Bright (Deep)", "desc": "Mature, resonant, wisdom. Best for: Serious non-fiction, authoritative."},
    "Callirrhoe": {"gender": "Female", "style": "Easy-going", "desc": "Confident, professional, articulate. Best for: Business presentations."},
    "Charon": {"gender": "Male", "style": "Informative", "desc": "Gravelly, resonant, authoritative. Best for: News, thrillers, horror."},
    "Despina": {"gender": "Female", "style": "Smooth", "desc": "Warm, inviting, trustworthy. Best for: Lifestyle commercials, welcoming."},
    "Enceladus": {"gender": "Male", "style": "Breathy", "desc": "Soft-spoken, intimate. Best for: Bedtime stories, relaxation."},
    "Erinome": {"gender": "Female", "style": "Clear", "desc": "Professional, articulate, composed. Best for: Museum guides, high-end products."},
    "Fenrir": {"gender": "Male", "style": "Excitable", "desc": "High-energy, punchy, crisp. Best for: Gaming, podcasts, hype videos."},
    "Gacrux": {"gender": "Female", "style": "Mature", "desc": "Grounded, experienced. Best for: Historical narration, testimonials."},
    "Iapetus": {"gender": "Male", "style": "Clear", "desc": "High intelligibility, precise. Best for: Dictation, accessibility."},
    "Kore": {"gender": "Female", "style": "Firm (Soothing)", "desc": "Calm, mindful, safe. Best for: Meditation, therapy bots."},
    "Laomedeia": {"gender": "Female", "style": "Upbeat", "desc": "Cheerful, optimistic, light. Best for: Children's books, greetings."},
    "Leda": {"gender": "Female", "style": "Youthful", "desc": "Young, casual, unburdened. Best for: Young adult fiction, casual chat."},
    "Orus": {"gender": "Male", "style": "Firm", "desc": "Mature, resonant, wise elder. Best for: Serious fiction, mentors."},
    "Puck": {"gender": "Male", "style": "Upbeat", "desc": "Guy Next Door, casual, spontaneous. Best for: Chatbots, blogs."},
    "Pulcherrima": {"gender": "Female", "style": "Forward / Bright", "desc": "Energetic, youthful, pop. Best for: Upbeat commercials."},
    "Rasalgethi": {"gender": "Male", "style": "Informative", "desc": "Conversational, nasal, inquisitive. Best for: Quirky character work."},
    "Sadachbia": {"gender": "Male", "style": "Lively", "desc": "Deeper, rasp, cool authority. Best for: Tech reviews, modern narration."},
    "Sadaltager": {"gender": "Male", "style": "Knowledgeable", "desc": "Friendly, enthusiastic, clear. Best for: Webinars, training."},
    "Schedar": {"gender": "Male", "style": "Even", "desc": "Friendly, informal, approachable. Best for: Vlogs, casual tutorials."},
    "Sulafat": {"gender": "Female", "style": "Warm", "desc": "Confident, persuasive, intelligent. Best for: Marketing, hospitality."},
    "Umbriel": {"gender": "Male", "style": "Easy-going", "desc": "Smooth, authoritative yet friendly. Best for: Corporate storytelling."},
    "Vindemiatrix": {"gender": "Female", "style": "Gentle", "desc": "Calm, thoughtful, mature wisdom. Best for: Reflective content."},
    "Zephyr": {"gender": "Female", "style": "Bright", "desc": "Perky, enthusiastic, positive. Best for: Children's content."},
    "Zubenelgenubi": {"gender": "Male", "style": "Casual (Deep)", "desc": "Deep, resonant, serious. Best for: Epic trailers, formal announcements."}
}

def select_gemini_voice(text, target_audience=None, style=None):
    """
    Selects the best Gemini voice based on audience and style.
    """
    # Simple keyword matching for now
    text_lower = text.lower()
    audience_lower = (target_audience or "").lower()
    style_lower = (style or "").lower()
    
    scores = {name: 0 for name in GEMINI_VOICES}
    
    for name, data in GEMINI_VOICES.items():
        desc = data["desc"].lower()
        voice_style = data["style"].lower()
        
        # Match style
        if style_lower in desc or style_lower in voice_style:
            scores[name] += 3
            
        # Match audience/use-case keywords
        if "child" in audience_lower or "youth" in audience_lower:
            if "youthful" in desc or "child" in desc:
                scores[name] += 3
        if "elderly" in audience_lower or "mature" in audience_lower:
            if "mature" in desc or "wisdom" in desc or "older" in desc:
                scores[name] += 3
        if "professional" in audience_lower or "corporate" in audience_lower:
            if "professional" in desc or "corporate" in desc:
                scores[name] += 3
                
        # Match content keywords
        if "horror" in text_lower or "thriller" in text_lower:
            if "horror" in desc:
                scores[name] += 2
        if "meditation" in text_lower or "relax" in text_lower:
            if "meditation" in desc or "soothing" in desc:
                scores[name] += 2
                
    # Get best match
    best_voice = max(scores, key=scores.get)
    
    # If no strong match (score 0), default to versatile voices
    if scores[best_voice] == 0:
        return "Puck" # Default "Guy Next Door"
        
    return best_voice

async def call_gemini_tts_api(text, output_file, voice_name=None, target_audience=None, style=None):
    """
    Orchestrator for Gemini TTS. Handles selection and delegation to API utility.
    """
    # 1. Select Voice if not provided
    if not voice_name:
        voice_name = select_gemini_voice(text, target_audience, style)
        print(f"Auto-selected Gemini voice: {voice_name}")
        
    # 2. Call the API utility
    return await execute_gemini_request(text, output_file, voice_name)


from src.utils.apis.elevenlabs_tts import call_elevenlabs_api
from src.utils.apis.genaipro_tts import call_genaipro_api
from src.utils.apis.ai33pro_tts import call_ai33pro_api

# Providers logic moved to src.utils.apis.*



# call_elevenlabs_api imported from utils

# call_genaipro_api imported from utils

async def generate_audio(text, output_file, provider="gemini", **kwargs):
    """
    Dispatcher for audio generation.
    """
    if provider == "genaipro":
        return await call_genaipro_api(text, output_file, **kwargs)
    elif provider == "elevenlabs":
        return await call_elevenlabs_api(text, output_file, **kwargs)
    elif provider == "ai33pro":
        return await call_ai33pro_api(text, output_file, **kwargs)
    else:
        # Default to Gemini
        return await call_gemini_tts_api(text, output_file, **kwargs)

async def generate_audio_from_project(input_file, output_dir, provider="gemini"):
    """
    Generates audio from a project file (JSON) or text file.
    Concatenates all scene narrations into a single text block for generation.
    """
    full_text = ""
    target_audience = None
    visual_style = None
    
    try:
        if input_file.endswith('.json'):
            try:
                with open(input_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Extract metadata for better voice selection
                    instructions = data.get('metadata', {}).get('description', '') # Using description as proxy for instructions if not available
                    # Or try to find instructions passed in args? 
                    # Actually, let's just use the text content for matching.
                    
                    scenes = data.get('scenes', [])
                    for scene in scenes:
                        narration = scene.get('narration', '')
                        if narration:
                            full_text += narration + " "
            except Exception as e:
                print(f"Error reading JSON input: {e}")
                return None
        else:
            # Legacy text format
            with open(input_file, 'r', encoding='utf-8') as f:
                full_text = f.read()
                
        if not full_text.strip():
            print("No text found to generate audio.")
            return None
            
        output_file = os.path.join(output_dir, "voiceover.mp3")
        print(f"Generating audio for {len(full_text)} characters using {provider}...")
        
        # Pass context to dispatcher for better voice selection
        final_path = await generate_audio(full_text, output_file, provider, target_audience=target_audience, style=visual_style)
        
        if final_path and input_file.endswith('.json'):
             # Update project file with audio path
             try:
                with open(input_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Update root level audio path
                data['audio_path'] = final_path
                
                with open(input_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                print(f"✅ Updated project file with audio path: {input_file}")
             except Exception as e:
                 print(f"Warning: Failed to update project file with audio path: {e}")
                 
        return final_path

    except Exception as e:
        print(f"Error in generate_audio_from_project: {e}")
        return None
