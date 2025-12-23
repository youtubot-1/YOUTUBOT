"""
Voice Selector Component - Grid with collapsible section.

Provides a language-filtered voice grid that can be collapsed.
"""
import streamlit as st
import json
from pathlib import Path

# Get voice library path
WEB_ROOT = Path(__file__).parent.parent
PROJECT_ROOT = WEB_ROOT.parent
VOICES_JSON = PROJECT_ROOT / "assets" / "voices" / "voices.json"
PREVIEWS_DIR = PROJECT_ROOT / "assets" / "voices" / "previews"


def load_voices() -> list[dict]:
    """Load voices from JSON file."""
    try:
        with open(VOICES_JSON, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('voices', [])
    except Exception as e:
        st.error(f"Failed to load voice library: {e}")
        return []


def get_voices_by_language(language: str) -> list[dict]:
    """Get voices filtered by language code."""
    voices = load_voices()
    return [v for v in voices if v['language'] == language]


def render_voice_grid(language: str) -> str:
    """
    Render voice selection grid in a collapsible expander.
    Filters voices by language and shows preview buttons.
    
    Args:
        language: Language code ('en' or 'es')
        
    Returns:
        Selected voice ID or None
    """
    voices = get_voices_by_language(language)
    
    if not voices:
        st.warning(f"No voices available for {'English' if language == 'en' else 'Spanish'}.")
        return None
    
    # Initialize selected voice in session state
    if 'selected_voice' not in st.session_state:
        st.session_state.selected_voice = voices[0]['id']
    
    # Validate current selection matches language filter
    current_voice = next((v for v in voices if v['id'] == st.session_state.selected_voice), None)
    if not current_voice:
        # Reset to first voice of this language
        st.session_state.selected_voice = voices[0]['id']
    
    lang_name = "English" if language == "en" else "Spanish"
    
    with st.expander(f"Select Voice ({len(voices)} {lang_name} voices)", expanded=False):
        st.caption("Click a voice to select, then click Preview to hear")
        
        # Show 4 voices per row
        cols_per_row = 4
        
        for i in range(0, len(voices), cols_per_row):
            row_voices = voices[i:i + cols_per_row]
            cols = st.columns(cols_per_row)
            
            for col, voice in zip(cols, row_voices):
                with col:
                    is_selected = st.session_state.selected_voice == voice['id']
                    
                    # Voice name with selection indicator
                    label = f"**{voice['name']}**" if is_selected else voice['name']
                    st.markdown(label)
                    
                    # Select button
                    btn_label = "Selected" if is_selected else "Select"
                    if st.button(btn_label, key=f"sel_{voice['id']}", use_container_width=True, disabled=is_selected):
                        st.session_state.selected_voice = voice['id']
                        st.rerun()
        
        st.divider()
        
        # Preview section for selected voice
        selected = next((v for v in voices if v['id'] == st.session_state.selected_voice), None)
        if selected:
            st.markdown(f"**Selected:** {selected['name']}")
            preview_path = PREVIEWS_DIR / selected.get('preview', '')
            if preview_path.exists():
                st.audio(str(preview_path), format="audio/mp3")
            else:
                st.caption("Preview not available")
    
    # Show current selection outside expander
    selected = next((v for v in voices if v['id'] == st.session_state.selected_voice), None)
    if selected:
        st.caption(f"Voice: **{selected['name']}**")
    
    return st.session_state.selected_voice
