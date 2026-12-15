import os
import io
import json
import time
import uuid
import random
import base64
import sqlite3
import tempfile
import urllib.parse
import urllib3
import requests
from PIL import Image
import streamlit as st
from dotenv import load_dotenv

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

NET_SESSION = requests.Session()
NET_SESSION.trust_env = False

# ==========================================
# 1. Optional Audio & Video Imports
# ==========================================
try:
    from gtts import gTTS
    HAS_GTTS = True
except ImportError:
    HAS_GTTS = False

try:
    from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
    HAS_MOVIEPY = True
except Exception:
    try:
        from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
        HAS_MOVIEPY = True
    except Exception:
        HAS_MOVIEPY = False

# ==========================================
# 2. Custom Logo & Page Setup
# ==========================================
ICON_PATH = "logo.png"

def get_page_icon():
    if os.path.exists(ICON_PATH):
        try:
            return Image.open(ICON_PATH)
        except Exception:
            pass
    return "🤖"

def get_base64_icon():
    if os.path.exists(ICON_PATH):
        try:
            with open(ICON_PATH, "rb") as f:
                return base64.b64encode(f.read()).decode()
        except Exception:
            pass
    return None

st.set_page_config(
    page_title="Aziko AI",
    page_icon=get_page_icon(),
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# 3. API Keys Loader
# ==========================================
load_dotenv(override=True)
API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip().strip('"').strip("'")
POLLINATIONS_KEY = (os.getenv("POLLINATIONS_API_KEY") or "sk_douAGFKCyaRW6LdFroD7GAYqNvEkswG").strip().strip('"').strip("'")
HF_TOKEN = (os.getenv("HF_TOKEN") or "").strip().strip('"').strip("'")

# ==========================================
# 4. World Languages & Dynamic AI Translation Engine
# ==========================================
WORLD_LANGUAGES = {
    "English": {"code": "en", "rtl": False},
    "العربية (Arabic)": {"code": "ar", "rtl": True},
    "Français (French)": {"code": "fr", "rtl": False},
    "Español (Spanish)": {"code": "es", "rtl": False},
    "Deutsch (German)": {"code": "de", "rtl": False},
    "Türkçe (Turkish)": {"code": "tr", "rtl": False},
    "Italiano (Italian)": {"code": "it", "rtl": False},
    "Português (Portuguese)": {"code": "pt", "rtl": False},
    "Русский (Russian)": {"code": "ru", "rtl": False},
    "日本語 (Japanese)": {"code": "ja", "rtl": False},
    "한국어 (Korean)": {"code": "ko", "rtl": False},
    "中文 (Chinese)": {"code": "zh-CN", "rtl": False},
    "हिन्दी (Hindi)": {"code": "hi", "rtl": False},
    "اردو (Urdu)": {"code": "ur", "rtl": True},
    "فارسی (Persian)": {"code": "fa", "rtl": True},
    "Bahasa Indonesia": {"code": "id", "rtl": False},
    "Nederlands (Dutch)": {"code": "nl", "rtl": False},
    "Polski (Polish)": {"code": "pl", "rtl": False},
    "Svenska (Swedish)": {"code": "sv", "rtl": False},
    "Ελληνικά (Greek)": {"code": "el", "rtl": False},
    "🌐 Other Language...": {"code": "en", "rtl": False},
}

BASE_UI_PACK = {
    "new_chat": "New Chat",
    "settings": "Settings",
    "theme_label": "Appearance",
    "theme_light": "Light",
    "theme_dark": "Dark",
    "lang_label": "Language",
    "mode_label": "Mode",
    "mode_chat": "Chat",
    "mode_image": "Create Image",
    "mode_video": "Create Video",
    "recent": "Recent",
    "live_btn": "Live",
    "end_live_btn": "End Live",
    "live_banner": "Aziko Live Mode — Speak below:",
    "input_placeholder": "Ask Aziko AI...",
    "download_img": "Download HD Image",
    "creating_img": "Creating HD image...",
    "creating_vid": "Creating video (this takes ~15 seconds)...",
    "greetings": [
        ["Hi! Let’s get into it", "Ask anything, create HD images, or explore new ideas."],
        ["Hello!", "How can I help you today?"],
        ["Hi there!", "From daily advice and stories to ultra-clear art & videos."],
        ["Hello, welcome back!", "Choose a quick suggestion below or type whatever you need."],
        ["Hi! Ready to create?", "Unlimited answers, instant visuals, and live voice chat."],
        ["Hello! What’s on your mind?", "Ask a question, generate an image, or make a video."]
    ],
    "suggestions": [
        ["🌍", "Plan a fun 3-day travel itinerary with unique ideas", "Chat"],
        ["🎨", "Create an HD image of scenic mountains and a lake at sunset", "Create Image"],
        ["🍳", "Suggest a quick and delicious recipe with simple ingredients", "Chat"],
        ["🎬", "Make a short video about wonders of the world and space", "Create Video"],
        ["📖", "Write an exciting, long adventure story without cutting short", "Chat"],
        ["🧠", "Tell me 5 surprising and useful facts I have never heard before", "Chat"],
        ["✨", "Build a bucket list of amazing places to visit", "Chat"],
        ["🖼️", "Design an image of a futuristic green city filled with trees", "Create Image"],
        ["💡", "Help me organize my day and boost my focus and productivity", "Chat"],
        ["📚", "Summarize the key lessons from a famous self-improvement book", "Chat"],
        ["🌊", "Create an image of a tropical beach with crystal water at sunrise", "Create Image"],
        ["🎯", "Suggest new hobbies and skills I can learn at home", "Chat"]
    ]
}

MODELS_LIST = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3-flash-preview",
    "gemini-2.5-flash-lite"
]

def ask_gemini_single(prompt):
    if not API_KEY:
        return None
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    for model in MODELS_LIST:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        try:
            resp = NET_SESSION.post(url, json=payload, timeout=20)
            resp.encoding = "utf-8"
            if resp.status_code == 200:
                return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        except Exception:
            continue
    return None

def get_localized_ui(target_lang_name):
    if target_lang_name == "English":
        return BASE_UI_PACK, "en", False

    cache_key = f"ui_lang_pack_v2_{target_lang_name}"
    if cache_key in st.session_state:
        return st.session_state[cache_key]

    prompt = (
        f"Translate ALL human-readable strings in this JSON object naturally into '{target_lang_name}'. "
        f"CRITICAL RULES:\n"
        f"1. Keep exact JSON structure and keys unchanged.\n"
        f"2. Do NOT translate emojis or the 3rd element of each suggestion ('Chat', 'Create Image', 'Create Video').\n"
        f"3. Keep greetings natural, welcoming, and without any person names.\n"
        f"4. Also add two top-level keys: \"_lang_code\" (ISO 639-1 two-letter code like 'ar', 'fr', 'es') and \"_is_rtl\" (true if right-to-left script like Arabic/Hebrew/Persian/Urdu, else false).\n"
        f"5. Return ONLY valid raw JSON without markdown fences:\n"
        f"{json.dumps(BASE_UI_PACK, ensure_ascii=False)}"
    )
    raw = ask_gemini_single(prompt)
    if raw:
        try:
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            parsed = json.loads(cleaned)
            lang_code = parsed.pop("_lang_code", WORLD_LANGUAGES.get(target_lang_name, {}).get("code", "en"))
            is_rtl = bool(parsed.pop("_is_rtl", WORLD_LANGUAGES.get(target_lang_name, {}).get("rtl", False)))
            st.session_state[cache_key] = (parsed, lang_code, is_rtl)
            return parsed, lang_code, is_rtl
        except Exception:
            pass

    meta = WORLD_LANGUAGES.get(target_lang_name, {"code": "en", "rtl": False})
    return BASE_UI_PACK, meta["code"], meta["rtl"]

# ==========================================
# 5. Session States for Settings (Language & Theme)
# ==========================================
if "selected_language" not in st.session_state:
    st.session_state["selected_language"] = "English"

if "custom_language_text" not in st.session_state:
    st.session_state["custom_language_text"] = "Spanish"

if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "Light"

if "show_settings_panel" not in st.session_state:
    st.session_state["show_settings_panel"] = False

if "live_mode" not in st.session_state:
    st.session_state["live_mode"] = False

if "pending_prompt" not in st.session_state:
    st.session_state["pending_prompt"] = None

active_lang = (
    st.session_state["custom_language_text"]
    if st.session_state["selected_language"] == "🌐 Other Language..."
    else st.session_state["selected_language"]
)

with st.spinner(f"Loading {active_lang}..." if active_lang != "English" else ""):
    UI, LANG_CODE, IS_RTL = get_localized_ui(active_lang)

# ==========================================
# 6. Dynamic Light / Dark Theme CSS Engine
# ==========================================
DIR_ATTR = "rtl" if IS_RTL else "ltr"
ALIGN_TEXT = "right" if IS_RTL else "left"
IS_DARK = (st.session_state["theme_mode"] == "Dark")

if IS_DARK:
    BG_MAIN = "#131314"
    BG_SIDEBAR = "#1e1f20"
    BG_CARD = "#1e1f20"
    BG_CARD_HOVER = "#282a2c"
    BG_USER_BUBBLE = "#282a2c"
    TEXT_PRIMARY = "#e3e3e3"
    TEXT_SECONDARY = "#9aa0a6"
    BORDER_COLOR = "#333537"
    INPUT_BG = "#1e1f20"
else:
    BG_MAIN = "#ffffff"
    BG_SIDEBAR = "#f8fafc"
    BG_CARD = "#f8fafc"
    BG_CARD_HOVER = "#f0f4f9"
    BG_USER_BUBBLE = "#f0f4f9"
    TEXT_PRIMARY = "#1f1f1f"
    TEXT_SECONDARY = "#5f6368"
    BORDER_COLOR = "#e2e8f0"
    INPUT_BG = "#f0f4f9"

st.markdown(f"""
<style>
    .stApp {{ background-color: {BG_MAIN} !important; color: {TEXT_PRIMARY} !important; direction: {DIR_ATTR}; }}
    header[data-testid="stHeader"] {{ background-color: {BG_MAIN} !important; }}
    section[data-testid="stSidebar"] {{
        background-color: {BG_SIDEBAR} !important;
        border-right: 1px solid {BORDER_COLOR} !important;
        direction: {DIR_ATTR};
    }}
    section[data-testid="stSidebar"] * {{
        color: {TEXT_PRIMARY} !important;
    }}
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
        background-color: {BG_MAIN} !important;
        border-color: {BORDER_COLOR} !important;
    }}
    section[data-testid="stSidebar"] input {{
        background-color: {BG_MAIN} !important;
        color: {TEXT_PRIMARY} !important;
        border-color: {BORDER_COLOR} !important;
    }}
    
    .gemini-header {{ display: flex; align-items: center; gap: 12px; padding: 4px 4px 10px 4px; direction: ltr; }}
    .gemini-header img {{ width: 34px; height: 34px; border-radius: 10px; object-fit: cover; }}
    .gemini-title {{ font-size: 1.35rem; font-weight: 600; color: {TEXT_PRIMARY}; margin: 0; }}

    .hero-welcome-box {{
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 40px 20px 24px 20px;
        direction: {DIR_ATTR};
    }}
    .hero-logo-img {{
        width: 68px;
        height: 68px;
        border-radius: 20px;
        object-fit: cover;
        margin-bottom: 18px;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
    }}
    .hero-logo-emoji {{
        font-size: 3.6rem;
        margin-bottom: 14px;
    }}
    .hero-greeting {{
        font-size: 2.45rem !important;
        font-weight: 700 !important;
        line-height: 1.3 !important;
        background: linear-gradient(90deg, #4285f4, #9b72cb, #d96570);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 8px 0 !important;
    }}
    .hero-subtitle {{
        font-size: 1.05rem;
        color: {TEXT_SECONDARY};
        margin-bottom: 22px;
    }}

    .suggestion-area .stButton button {{
        background-color: {BG_CARD} !important;
        color: {TEXT_PRIMARY} !important;
        border: 1px solid {BORDER_COLOR} !important;
        border-radius: 16px !important;
        padding: 14px 18px !important;
        font-size: 0.98rem !important;
        font-weight: 500 !important;
        text-align: {ALIGN_TEXT} !important;
        justify-content: flex-start !important;
        direction: {DIR_ATTR} !important;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05) !important;
        transition: all 0.2s ease !important;
    }}
    .suggestion-area .stButton button:hover {{
        background-color: {BG_CARD_HOVER} !important;
        border-color: #4285f4 !important;
        transform: translateY(-1px);
    }}

    .user-bubble-wrap {{ display: flex; justify-content: flex-end; width: 100%; margin: 8px 0; }}
    .user-bubble {{
        background-color: {BG_USER_BUBBLE}; color: {TEXT_PRIMARY}; padding: 12px 18px;
        border-radius: 20px 20px 4px 20px; max-width: 75%; font-size: 1rem; line-height: 1.6;
        direction: {DIR_ATTR}; text-align: {ALIGN_TEXT};
        border: 1px solid {BORDER_COLOR};
    }}
    .bot-message-wrap {{
        padding: 8px 4px; margin: 6px 0; color: {TEXT_PRIMARY}; font-size: 1rem; line-height: 1.7;
        direction: {DIR_ATTR}; text-align: {ALIGN_TEXT};
    }}
    .bot-message-wrap p, .bot-message-wrap li, .bot-message-wrap h1, .bot-message-wrap h2, .bot-message-wrap h3 {{
        color: {TEXT_PRIMARY} !important;
    }}

    [data-testid="stImage"] img {{
        max-height: 60vh !important;
        width: auto !important;
        max-width: 100% !important;
        object-fit: contain !important;
        border-radius: 16px !important;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
    }}

    [data-testid="stBottom"] {{ background-color: {BG_MAIN} !important; }}
    [data-testid="stChatInput"] {{
        border-radius: 28px !important; background-color: {INPUT_BG} !important; border: 1px solid {BORDER_COLOR} !important;
        direction: {DIR_ATTR};
    }}
    [data-testid="stChatInput"] textarea {{
        color: {TEXT_PRIMARY} !important;
    }}
    section[data-testid="stSidebar"] .stButton button {{
        text-align: {ALIGN_TEXT} !important;
        justify-content: flex-start !important;
        border-radius: 12px !important;
        font-weight: 400 !important;
        background-color: transparent !important;
        border: 1px solid transparent !important;
    }}
    section[data-testid="stSidebar"] .stButton button:hover {{
        background-color: {BG_CARD_HOVER} !important;
    }}
    section[data-testid="stSidebar"] .stButton button[kind="primary"] {{
        background-color: #1a73e8 !important;
        color: #ffffff !important;
        font-weight: 500 !important;
    }}
    .settings-box {{
        background-color: {BG_MAIN};
        border: 1px solid {BORDER_COLOR};
        border-radius: 14px;
        padding: 12px;
        margin: 8px 0;
    }}
    hr {{ border-color: {BORDER_COLOR} !important; }}
</style>
""", unsafe_allow_html=True)

def get_session_welcome_data(session_id, lang_name):
    key = f"welcome_indices_{session_id}"
    if key not in st.session_state:
        g_idx = random.randrange(len(BASE_UI_PACK["greetings"]))
        s_indices = random.sample(range(len(BASE_UI_PACK["suggestions"])), 4)
        st.session_state[key] = (g_idx, s_indices)
    g_idx, s_indices = st.session_state[key]
    greetings_list = UI.get("greetings", BASE_UI_PACK["greetings"])
    suggestions_list = UI.get("suggestions", BASE_UI_PACK["suggestions"])
    greeting = greetings_list[g_idx % len(greetings_list)]
    picks = [suggestions_list[i % len(suggestions_list)] for i in s_indices]
    return {"greeting": greeting, "suggestions": picks}

# ==========================================
# 7. Multi-Session SQLite Database
# ==========================================
DB_PATH = "aziko_chats_v3.db"

def init_db():
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS sessions (session_id TEXT PRIMARY KEY, title TEXT NOT NULL, updated_at REAL NOT NULL)")
        conn.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL, role TEXT NOT NULL, msg_type TEXT NOT NULL, content TEXT NOT NULL)")
        conn.commit()

def get_all_sessions():
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        return conn.execute("SELECT session_id, title FROM sessions ORDER BY updated_at DESC").fetchall()

def create_or_update_session(session_id, title=None):
    now = time.time()
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        row = conn.execute("SELECT title FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
        if row is None:
            conn.execute("INSERT INTO sessions (session_id, title, updated_at) VALUES (?, ?, ?)", (session_id, title or "New Chat", now))
        elif title:
            conn.execute("UPDATE sessions SET title = ?, updated_at = ? WHERE session_id = ?", (title, now, session_id))
        else:
            conn.execute("UPDATE sessions SET updated_at = ? WHERE session_id = ?", (now, session_id))
        conn.commit()

def save_message(session_id, role, msg_type, content):
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.execute("INSERT INTO messages (session_id, role, msg_type, content) VALUES (?, ?, ?, ?)", (session_id, role, msg_type, content))
        conn.commit()

def load_session_messages(session_id):
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        cur = conn.execute("SELECT role, msg_type, content FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
        return [{"role": r[0], "type": r[1], "content": r[2]} for r in cur.fetchall()]

def delete_session(session_id):
    with sqlite3.connect(DB_PATH, timeout=10) as conn:
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        conn.commit()

init_db()

# ==========================================
# 8. Gemini 3.5 Engine (Unlimited Text + HD Image + Video)
# ==========================================
def generate_unlimited_response(prompt, placeholder, target_lang="English", image_bytes=None, audio_bytes=None, audio_mime="audio/wav"):
    if not API_KEY:
        msg = "GEMINI_API_KEY is missing in your .env file."
        placeholder.markdown(f'<div class="bot-message-wrap">{msg}</div>', unsafe_allow_html=True)
        return msg

    parts = []
    if image_bytes:
        parts.append({"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(image_bytes).decode("utf-8")}})
    if audio_bytes:
        parts.append({"inline_data": {"mime_type": audio_mime, "data": base64.b64encode(audio_bytes).decode("utf-8")}})

    lang_instruction = f"[System Note: Respond naturally and fluently in {target_lang} unless the user explicitly asks for another language.]\n\n"
    user_body = prompt if prompt else "Respond naturally and completely to this input."
    parts.append({"text": lang_instruction + user_body})

    conversation_contents = [{"role": "user", "parts": parts}]
    last_err = ""

    for model in MODELS_LIST:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        full_reply = ""
        for _ in range(5):
            payload = {
                "contents": conversation_contents,
                "generationConfig": {"maxOutputTokens": 65536, "temperature": 0.7}
            }
            try:
                resp = NET_SESSION.post(url, json=payload, timeout=(15, 180))
                resp.encoding = "utf-8"
                if resp.status_code == 200:
                    data = resp.json()
                    candidates = data.get("candidates", [])
                    if not candidates:
                        break
                    candidate = candidates[0]
                    chunk_text = "".join(p.get("text", "") for p in candidate.get("content", {}).get("parts", []))
                    full_reply += chunk_text
                    placeholder.markdown(f'<div class="bot-message-wrap">{full_reply}</div>', unsafe_allow_html=True)

                    if candidate.get("finishReason") == "MAX_TOKENS" and chunk_text:
                        conversation_contents.append({"role": "model", "parts": [{"text": chunk_text}]})
                        conversation_contents.append({"role": "user", "parts": [{"text": "Continue writing seamlessly from the exact word you stopped at."}]})
                        continue
                    return full_reply
                else:
                    try:
                        last_err = resp.json().get("error", {}).get("message", f"HTTP {resp.status_code}")
                    except Exception:
                        last_err = f"HTTP {resp.status_code}"
                    break
            except Exception as e:
                last_err = str(e)
                break

        if full_reply:
            return full_reply

    err_text = f"API Error: {last_err}"
    placeholder.markdown(f'<div class="bot-message-wrap">{err_text}</div>', unsafe_allow_html=True)
    return err_text

def generate_image_safe(user_prompt):
    enhanced_prompt = ask_gemini_single(
        f"Translate and rewrite this image request into a vivid, photorealistic English visual prompt. "
        f"Include realistic lighting, crisp details, natural human faces, and sharp focus. "
        f"Return ONLY the English prompt without quotes: {user_prompt}"
    ) or user_prompt

    hd_prompt = f"{enhanced_prompt}, ultra sharp focus, photorealistic, high clarity, natural lighting, 8k uhd"
    encoded = urllib.parse.quote(hd_prompt)

    if HF_TOKEN:
        try:
            hf_resp = NET_SESSION.post(
                "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell",
                headers={"Authorization": f"Bearer {HF_TOKEN}"},
                json={"inputs": hd_prompt},
                timeout=35
            )
            if hf_resp.status_code == 200 and len(hf_resp.content) > 5000:
                return hf_resp.content
        except Exception:
            pass

    if POLLINATIONS_KEY:
        headers = {"Authorization": f"Bearer {POLLINATIONS_KEY}"}
        for img_model in ["flux", "zimage", "gptimage"]:
            gen_url = (
                f"https://gen.pollinations.ai/image/{encoded}"
                f"?model={img_model}&width=1024&height=1024&nologo=true&seed={int(time.time())}&key={POLLINATIONS_KEY}"
            )
            try:
                r = NET_SESSION.get(gen_url, headers=headers, timeout=45)
                if r.status_code == 200 and len(r.content) > 10000 and "image" in r.headers.get("Content-Type", "image"):
                    return r.content
            except Exception:
                continue

    if API_KEY:
        for img_model in ["imagen-4.0-generate-001", "imagen-3.0-generate-002"]:
            imagen_url = f"https://generativelanguage.googleapis.com/v1beta/models/{img_model}:predict?key={API_KEY}"
            imagen_payload = {
                "instances": [{"prompt": hd_prompt}],
                "parameters": {"sampleCount": 1, "aspectRatio": "1:1"}
            }
            try:
                r = NET_SESSION.post(imagen_url, json=imagen_payload, timeout=25)
                if r.status_code == 200:
                    preds = r.json().get("predictions", [])
                    if preds and "bytesBase64Encoded" in preds[0]:
                        return base64.b64decode(preds[0]["bytesBase64Encoded"])
            except Exception:
                pass

    return None

def generate_video_safe(topic, target_lang="English", lang_code="en"):
    if not HAS_MOVIEPY:
        return None, "Video module (moviepy) is not installed. Run `pip install moviepy gTTS` in your terminal."
    try:
        plan = ask_gemini_single(
            f"Create a 3-scene short video plan about: '{topic}'. Return strictly 4 lines:\n"
            f"LINE 1: Short narration in {target_lang} (max 25 words)\n"
            "LINE 2: English visual prompt for scene 1\n"
            "LINE 3: English visual prompt for scene 2\n"
            "LINE 4: English visual prompt for scene 3"
        )
        script_text = topic
        scenes = [f"{topic} wide cinematic shot", f"{topic} detailed close up", f"{topic} dramatic lighting"]
        if plan:
            lines = [l.strip() for l in plan.splitlines() if l.strip()]
            if len(lines) >= 4:
                script_text = lines[0].replace("LINE 1:", "").strip()
                scenes = [
                    lines[1].replace("LINE 2:", "").strip(),
                    lines[2].replace("LINE 3:", "").strip(),
                    lines[3].replace("LINE 4:", "").strip(),
                ]

        temp_dir = tempfile.mkdtemp()
        clips = []
        for idx, sc in enumerate(scenes):
            img_bytes = generate_image_safe(sc)
            if img_bytes:
                p = os.path.join(temp_dir, f"scene_{idx}.jpg")
                with open(p, "wb") as f:
                    f.write(img_bytes)
                clips.append(ImageClip(p).set_duration(3))

        if not clips:
            return None, "Could not generate video scenes right now. Please try again."

        video = concatenate_videoclips(clips, method="compose")
        if HAS_GTTS:
            try:
                aud_p = os.path.join(temp_dir, "voice.mp3")
                gTTS(text=script_text, lang=lang_code).save(aud_p)
                video = video.set_audio(AudioFileClip(aud_p))
            except Exception:
                pass

        out_p = os.path.join(temp_dir, "aziko_video.mp4")
        video.write_videofile(out_p, fps=24, codec="libx264", audio_codec="aac", logger=None)
        with open(out_p, "rb") as vf:
            return vf.read(), script_text
    except Exception as e:
        return None, f"Video generation error: {e}"

def is_image_request(text):
    t = text.lower().strip()
    triggers = [
        "اعمل صورة", "اعملي صورة", "صمم صورة", "ارسم", "رسمة", "توليد صورة", "صورة ل",
        "create an image", "generate an image", "draw ", "make a picture", "generate image", "create image",
        "créer une image", "dessine", "generar una imagen", "dibuja", "bild erstellen", "resim oluştur"
    ]
    return any(k in t for k in triggers)

def is_video_request(text):
    t = text.lower().strip()
    triggers = [
        "اعمل فيديو", "اعملي فيديو", "انشئ فيديو",
        "create a video", "generate a video", "make a video",
        "créer une vidéo", "generar un video", "video erstellen", "video oluştur"
    ]
    return any(k in t for k in triggers)

def make_instant_title(first_message):
    words = first_message.strip().split()
    short = " ".join(words[:4]) if words else "New Chat"
    return (short[:28] + "...") if len(short) > 28 else short

def text_to_speech_bytes(text, lang_code="en"):
    if not HAS_GTTS:
        return None
    try:
        fp = io.BytesIO()
        gTTS(text=text[:400], lang=lang_code).write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        try:
            fp = io.BytesIO()
            gTTS(text=text[:400], lang="en").write_to_fp(fp)
            fp.seek(0)
            return fp.read()
        except Exception:
            return None

# ==========================================
# 9. Left Sidebar (New Chat + Mode + Recent + Settings Button)
# ==========================================
icon_b64 = get_base64_icon()

def render_user_message(text):
    st.markdown(f'<div class="user-bubble-wrap"><div class="user-bubble">{text}</div></div>', unsafe_allow_html=True)

def render_bot_message(text):
    st.markdown(f'<div class="bot-message-wrap">{text}</div>', unsafe_allow_html=True)

if "current_session_id" not in st.session_state:
    sessions = get_all_sessions()
    st.session_state["current_session_id"] = sessions[0][0] if sessions else str(uuid.uuid4())

with st.sidebar:
    if st.button(f"✏️  {UI.get('new_chat', 'New Chat')}", use_container_width=True, type="primary"):
        st.session_state["current_session_id"] = str(uuid.uuid4())
        st.rerun()

    st.divider()
    mode_options = [
        UI.get("mode_chat", "Chat"),
        UI.get("mode_image", "Create Image"),
        UI.get("mode_video", "Create Video")
    ]
    selected_mode_label = st.radio(UI.get("mode_label", "Mode"), mode_options)
    if selected_mode_label == mode_options[1]:
        mode = "Create Image"
    elif selected_mode_label == mode_options[2]:
        mode = "Create Video"
    else:
        mode = "Chat"

    st.divider()
    st.caption(UI.get("recent", "Recent"))
    for sid, title in get_all_sessions():
        c1, c2 = st.columns([0.82, 0.18])
        active = (sid == st.session_state["current_session_id"])
        with c1:
            if st.button(f"💬 {title}" if active else title, key=f"s_{sid}", use_container_width=True):
                st.session_state["current_session_id"] = sid
                st.rerun()
        with c2:
            if st.button("✕", key=f"d_{sid}"):
                delete_session(sid)
                if active:
                    st.session_state["current_session_id"] = str(uuid.uuid4())
                st.rerun()

    st.divider()

    # Settings Toggle Button in Left Sidebar
    settings_btn_label = f"⚙️  {UI.get('settings', 'Settings')}"
    if st.button(settings_btn_label, key="toggle_settings_btn", use_container_width=True):
        st.session_state["show_settings_panel"] = not st.session_state["show_settings_panel"]
        st.rerun()

    if st.session_state["show_settings_panel"]:
        with st.container(border=True):
            # 1. Theme (Dark / Light) Setting
            theme_options = [
                f"☀️ {UI.get('theme_light', 'Light')}",
                f"🌙 {UI.get('theme_dark', 'Dark')}"
            ]
            current_theme_idx = 1 if st.session_state["theme_mode"] == "Dark" else 0
            chosen_theme = st.radio(
                f"🎨 {UI.get('theme_label', 'Appearance')}",
                theme_options,
                index=current_theme_idx,
                horizontal=True,
                key="theme_selector_radio"
            )
            new_theme = "Dark" if chosen_theme == theme_options[1] else "Light"
            if new_theme != st.session_state["theme_mode"]:
                st.session_state["theme_mode"] = new_theme
                st.rerun()

            # 2. Language Setting
            lang_keys = list(WORLD_LANGUAGES.keys())
            curr_lang_idx = lang_keys.index(st.session_state["selected_language"]) if st.session_state["selected_language"] in lang_keys else 0
            chosen_lang = st.selectbox(
                f"🌐 {UI.get('lang_label', 'Language')}",
                lang_keys,
                index=curr_lang_idx,
                key="lang_selector_box"
            )
            if chosen_lang != st.session_state["selected_language"]:
                st.session_state["selected_language"] = chosen_lang
                st.rerun()

            if st.session_state["selected_language"] == "🌐 Other Language...":
                custom_val = st.text_input(
                    "Language name:",
                    value=st.session_state["custom_language_text"],
                    key="custom_lang_input"
                )
                if custom_val.strip() and custom_val.strip() != st.session_state["custom_language_text"]:
                    st.session_state["custom_language_text"] = custom_val.strip()
                    st.rerun()

# ==========================================
# 10. Top Header & Main Chat Area
# ==========================================
h1, h2 = st.columns([0.82, 0.18])
with h1:
    if icon_b64:
        st.markdown(f'<div class="gemini-header"><img src="data:image/png;base64,{icon_b64}"><span class="gemini-title">Aziko AI</span></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="gemini-header"><span style="font-size:1.5rem;">🤖</span><span class="gemini-title">Aziko AI</span></div>', unsafe_allow_html=True)
with h2:
    live_label = f"🔴 {UI.get('end_live_btn', 'End Live')}" if st.session_state["live_mode"] else f"🎙️ {UI.get('live_btn', 'Live')}"
    if st.button(live_label, use_container_width=True):
        st.session_state["live_mode"] = not st.session_state["live_mode"]
        st.rerun()

st.divider()

current_sid = st.session_state["current_session_id"]
messages = load_session_messages(current_sid)

if not messages:
    welcome_data = get_session_welcome_data(current_sid, active_lang)
    g_title, g_sub = welcome_data["greeting"]

    if icon_b64:
        logo_html = f'<img class="hero-logo-img" src="data:image/png;base64,{icon_b64}">'
    else:
        logo_html = '<div class="hero-logo-emoji">🤖</div>'

    st.markdown(f"""
    <div class="hero-welcome-box">
        {logo_html}
        <h1 class="hero-greeting">{g_title}</h1>
        <div class="hero-subtitle">{g_sub}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="suggestion-area">', unsafe_allow_html=True)
    col_left, col_mid, col_right = st.columns([0.15, 0.7, 0.15])
    with col_mid:
        for idx, (s_icon, s_text, s_mode) in enumerate(welcome_data["suggestions"]):
            if st.button(f"{s_icon}   {s_text}", key=f"sug_{current_sid}_{idx}_{active_lang}", use_container_width=True):
                st.session_state["pending_prompt"] = (s_text, s_mode)
                st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
else:
    for msg in messages:
        if msg["role"] == "user":
            render_user_message(msg["content"])
        elif msg["type"] == "image":
            st.image(msg["content"], width=480)
        else:
            render_bot_message(msg["content"])

# Live Voice Mode
if st.session_state["live_mode"]:
    st.info(f"🎙️ **{UI.get('live_banner', 'Aziko Live Mode — Speak below:')}**")
    try:
        live_audio = st.audio_input("Record")
        if live_audio:
            aud = live_audio.read()
            create_or_update_session(current_sid, None if messages else "Live Voice Chat")
            render_user_message("🎙️ [Voice Message]")
            save_message(current_sid, "user", "text", "🎙️ [Voice Message]")
            box = st.empty()
            with st.spinner(""):
                reply = generate_unlimited_response("", box, target_lang=active_lang, audio_bytes=aud)
            save_message(current_sid, "assistant", "text", reply)
            tts_aud = text_to_speech_bytes(reply, LANG_CODE)
            if tts_aud:
                st.audio(tts_aud, format="audio/mp3", autoplay=True)
            st.rerun()
    except Exception:
        pass

# Chat Input / Suggestion Handler
user_text, img_bytes, aud_bytes, forced_mode = "", None, None, None
placeholder_txt = UI.get("input_placeholder", "Ask Aziko AI...")

if st.session_state["pending_prompt"]:
    user_text, forced_mode = st.session_state["pending_prompt"]
    st.session_state["pending_prompt"] = None
else:
    try:
        sub = st.chat_input(placeholder_txt, accept_file=True, file_type=["png", "jpg", "jpeg"], accept_audio=True)
        if sub:
            user_text = sub.text or ""
            if getattr(sub, "files", None):
                img_bytes = sub.files[0].read()
            if getattr(sub, "audio", None):
                aud_bytes = sub.audio.read()
    except TypeError:
        user_text = st.chat_input(placeholder_txt) or ""

if user_text or img_bytes or aud_bytes:
    disp = user_text if user_text else ("🎙️ Voice Message" if aud_bytes else "📎 Attached Image")
    create_or_update_session(current_sid, None if messages else make_instant_title(disp))
    save_message(current_sid, "user", "text", disp)
    render_user_message(disp)

    effective_mode = forced_mode if forced_mode else mode
    if not forced_mode and not img_bytes and not aud_bytes:
        if mode == "Chat" and is_image_request(user_text):
            effective_mode = "Create Image"
        elif mode == "Chat" and is_video_request(user_text):
            effective_mode = "Create Video"

    if effective_mode == "Create Image" and not img_bytes:
        with st.spinner(UI.get("creating_img", "Creating HD image...")):
            ib = generate_image_safe(user_text)
            if ib:
                st.image(ib, caption=user_text, width=480)
                st.download_button(
                    f"⬇️ {UI.get('download_img', 'Download HD Image')}",
                    data=ib,
                    file_name=f"aziko_{int(time.time())}.png",
                    mime="image/png"
                )
                saved_ref = f"data:image/png;base64,{base64.b64encode(ib).decode('utf-8')}"
                save_message(current_sid, "assistant", "image", saved_ref)
            else:
                msg = "Image generation failed. Check your Pollinations balance or add a free HF_TOKEN in your .env file."
                render_bot_message(msg)
                save_message(current_sid, "assistant", "text", msg)

    elif effective_mode == "Create Video" and not img_bytes:
        with st.spinner(UI.get("creating_vid", "Creating video (this takes ~15 seconds)...")):
            vb, info = generate_video_safe(user_text, target_lang=active_lang, lang_code=LANG_CODE)
            if vb:
                st.video(vb)
                st.caption(info)
                save_message(current_sid, "assistant", "text", f"🎬 {info}")
            else:
                render_bot_message(info)
                save_message(current_sid, "assistant", "text", info)

    else:
        box = st.empty()
        with st.spinner(""):
            reply = generate_unlimited_response(user_text, box, target_lang=active_lang, image_bytes=img_bytes, audio_bytes=aud_bytes)
        save_message(current_sid, "assistant", "text", reply)
        if aud_bytes:
            tts_aud = text_to_speech_bytes(reply, LANG_CODE)
            if tts_aud:
                st.audio(tts_aud, format="audio/mp3", autoplay=True)

    st.rerun()