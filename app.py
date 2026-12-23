# © جميع الحقوق محفوظة — معاذ مختار (السنة تتحدث تلقائياً)

import streamlit as st
from google import genai
import requests
import urllib.parse
import io
import os
import uuid
import random
import json
import time
import re
import shutil
import threading
import subprocess
from datetime import datetime
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont
from fpdf import FPDF
import arabic_reshaper
from bidi.algorithm import get_display

# Load environment variables from .env (for local development)
load_dotenv()

# Model Configuration (Primary + Fallbacks for 503 high-demand spikes)
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash"]

def get_copyright_notice() -> str:
    current_year = datetime.now().year
    return f"© {current_year} جميع الحقوق محفوظة — معاذ مختار"

# 1. Page Configuration
st.set_page_config(
    page_title="Aziko AI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Viewport enforcement for mobile browsers
st.markdown(
    """
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
    """,
    unsafe_allow_html=True,
)

# 2. 115+ Supported Languages List
SUPPORTED_LANGUAGES = [
    "English", "العربية", "Français", "Español", "Deutsch", "Italiano", "Português",
    "Русский", "中文 (简体)", "中文 (繁體)", "日本語", "한국어", "हिन्दी", "Türkçe",
    "Nederlands", "Polski", "Svenska", "Norsk", "Dansk", "Suomi", "Ελληνικά",
    "עברית", "Bahasa Indonesia", "Bahasa Melayu", "ไทย", "Tiếng Việt", "Filipino",
    "বাংলা", "ਪੰਜਾਬੀ", "ગુજરાતી", "मराठी", "தமிழ்", "తెలుగు", "ಕನ್ನಡ", "മലയാളം",
    "اردو", "فارسی", "پښتو", "کوردی", "Українська", "Čeština", "Slovenčina",
    "Magyar", "Română", "Български", "Hrvatski", "Српски", "Slovenščina",
    "Lietuvių", "Latviešu", "Eesti", "Íslenska", "Gaeilge", "Cymraeg", "Shqip",
    "Македонски", "Bosanski", "Azərbaycanca", "Қазақша", "Oʻzbekcha", "Тоҷикӣ",
    "Кыргызча", "Türkmençe", "Հայերեն", "ქართული", "Монгол", "नेपाली", "සිංහල",
    "မြန်မာဘာသာ", "ខ្មែរ", "ລາວ", "አማርኛ", "Kiswahili", "Yorùbá", "Igbo",
    "Hausa", "isiZulu", "isiXhosa", "Afrikaans", "Soomaali", "Malagasy",
    "Kinyarwanda", "ChiShona", "Sesotho", "Setswana", "Wolof", "Fulfulde",
    "Akan", "Lingála", "Oromo", "Tigrinya", "Malti", "Lëtzebuergesch",
    "Euskara", "Català", "Galego", "Asturianu", "Corsu", "Frysk", "Gàidhlig",
    "Hawaiʻian", "Māori", "Gagana Samoa", "Lea faka-Tonga", "Fijian",
    "Kreyòl Ayisyen", "Papiamentu", "Quechua", "Guarani", "Aymara",
    "Esperanto", "Latina", "Yiddish", "Татарча", "Uyghur", "བོད་ཡིག",
    "অসমীয়া", "ଓଡ଼ିଆ", "मैथिली", "संस्कृतम्", "سنڌي"
]

# 3. Built-in Instant UI Packs + Dynamic Translation for All 115+ Languages
BASE_LANG_DATA = {
    "English": {
        "new_chat": "🖋️ New Chat",
        "mode_label": "Mode",
        "modes": ["Chat", "Create Image", "Create PDF"],
        "recent": "Recent",
        "settings": "⚙️ Settings",
        "theme": "Theme",
        "lang_label": "Language (115+)",
        "clear": "🗑️ Clear All History",
        "live_btn": "🎙️ Live",
        "live_info": "🎙️ **Aziko Live Mode Active:** Type below for fast, concise conversational answers!",
        "placeholder": "Ask Aziko AI...",
        "greetings": [
            ("Hi! Let’s get into it", "Ask anything, create HD images, or generate instant PDFs."),
            ("Hello! Ready to create?", "Chat, design AI images, or build structured PDF documents."),
            ("Hi there! Let’s go in", "What would you like to explore, generate, or write today?"),
            ("Welcome to Aziko AI!", "Your smart assistant for chat, HD art, and PDF creation."),
            ("Hey! What’s on your mind?", "Ask a question, describe an image, or request a PDF."),
            ("Let’s build something great!", "Start a conversation, generate visuals, or export a PDF.")
        ],
        "suggestions": [
            ("🌴 Build a bucket list of amazing places to visit", 0),
            ("💡 Tell me 5 surprising and useful facts I have never heard before", 0),
            ("🎯 Suggest new hobbies and skills I can learn at home", 0),
            ("🚀 Explain how artificial intelligence works in simple terms", 0),
            ("💻 Suggest 3 cool Python project ideas for beginners", 0),
            ("⚽ Share 5 legendary moments in football history", 0),
            ("🖼️ Create an image of a tropical beach with crystal water at sunrise", 1),
            ("🌌 Create an image of a futuristic cyberpunk city at night with neon lights", 1),
            ("🤖 Create an image of a cute friendly robot playing football in a stadium", 1),
            ("📄 Create a PDF study guide on the solar system and its planets", 2),
            ("📄 Create a PDF beginner's roadmap to learning Python programming", 2),
            ("📄 Create a PDF report about renewable energy and the future of Earth", 2)
        ]
    },
    "العربية": {
        "new_chat": "🖋️ محادثة جديدة",
        "mode_label": "الوضع",
        "modes": ["محادثة", "إنشاء صورة", "إنشاء PDF"],
        "recent": "المحادثات الأخيرة",
        "settings": "⚙️ الإعدادات",
        "theme": "المظهر",
        "lang_label": "اللغة (+115)",
        "clear": "🗑️ مسح كل السجل",
        "live_btn": "🎙️ مباشر",
        "live_info": "🎙️ **وضع Aziko المباشر مفعل:** اكتب سؤالك للحصول على إجابات سريعة ومباشرة!",
        "placeholder": "اسأل Aziko AI...",
        "greetings": [
            ("أهلاً بك! يلا نبدأ", "اسأل أي سؤال، اصنع صوراً عالية الجودة، أو أنشئ ملفات PDF فوراً."),
            ("مرحباً! جاهز للإبداع؟", "دردش، صمم صوراً بالذكاء الاصطناعي، أو أنشئ مستندات PDF منظمة."),
            ("أهلاً بك في Aziko AI!", "مساعدك الذكي للمحادثة، توليد الصور، وصناعة الملفات."),
            ("هاي! بتفكر في إيه النهاردة؟", "اكتب سؤالك، أوصف صورة، أو اطلب ملف PDF جاهز.")
        ],
        "suggestions": [
            ("🌴 اكتب قائمة بأجمل الأماكن السياحية التي تستحق الزيارة في العالم", 0),
            ("💡 أخبرني بـ 5 حقائق علمية مدهشة ومفيدة لم أسمع بها من قبل", 0),
            ("🎯 اقترح عليّ هوايات ومهارات جديدة يمكنني تعلمها في المنزل", 0),
            ("⚽ اذكر لي 5 لحظات أسطورية لا تُنسى في تاريخ كرة القدم", 0),
            ("🖼️ أنشئ صورة لشاطئ استوائي بمياه صافية وقت شروق الشمس", 1),
            ("🤖 أنشئ صورة لروبوت لطيف يلعب كرة القدم في ملعب حديث", 1),
            ("🌌 أنشئ صورة لمدينة مستقبلية ليلاً بأضواء النيون الساطعة", 1),
            ("📄 أنشئ ملف PDF يشرح المجموعة الشمسية وكواكبها بأسلوب مبسط", 2),
            ("📄 أنشئ ملف PDF عن خارطة طريق لتعلم البرمجة بلغة بايثون للمبتدئين", 2)
        ]
    },
    "Français": {
        "new_chat": "🖋️ Nouvelle discussion",
        "mode_label": "Mode",
        "modes": ["Discussion", "Créer une image", "Créer un PDF"],
        "recent": "Récent",
        "settings": "⚙️ Paramètres",
        "theme": "Thème",
        "lang_label": "Langue (115+)",
        "clear": "🗑️ Effacer l'historique",
        "live_btn": "🎙️ Direct",
        "live_info": "🎙️ **Mode Aziko Live actif :** Écrivez ci-dessous pour des réponses rapides et concises !",
        "placeholder": "Demandez à Aziko AI...",
        "greetings": [
            ("Salut ! C'est parti", "Posez vos questions, créez des images HD ou générez des PDF instantanés."),
            ("Bonjour ! Prêt à créer ?", "Discutez, concevez des images IA ou créez des documents PDF."),
            ("Bienvenue sur Aziko AI !", "Votre assistant intelligent pour discuter, créer des images et des PDF.")
        ],
        "suggestions": [
            ("🌴 Créer une liste des plus beaux endroits à visiter dans le monde", 0),
            ("💡 Donne-moi 5 faits surprenants et utiles que je ne connais pas", 0),
            ("🖼️ Créer une image d'une plage tropicale au lever du soleil", 1),
            ("📄 Créer un guide PDF sur le système solaire et ses planètes", 2)
        ]
    },
    "Español": {
        "new_chat": "🖋️ Nuevo chat",
        "mode_label": "Modo",
        "modes": ["Chat", "Crear imagen", "Crear PDF"],
        "recent": "Reciente",
        "settings": "⚙️ Configuración",
        "theme": "Tema",
        "lang_label": "Idioma (115+)",
        "clear": "🗑️ Borrar historial",
        "live_btn": "🎙️ En vivo",
        "live_info": "🎙️ **Modo Aziko Live activo:** ¡Escribe abajo para respuestas rápidas y concisas!",
        "placeholder": "Pregunta a Aziko AI...",
        "greetings": [
            ("¡Hola! Empecemos", "Pregunta lo que quieras, crea imágenes HD o genera PDFs al instante."),
            ("¡Bienvenido a Aziko AI!", "Tu asistente inteligente para chatear, crear arte y documentos PDF.")
        ],
        "suggestions": [
            ("🌴 Crea una lista de lugares increíbles para visitar", 0),
            ("💡 Dime 5 datos sorprendentes y útiles que nunca haya escuchado", 0),
            ("🖼️ Crea una imagen de una playa tropical al amanecer", 1),
            ("📄 Crea una guía en PDF sobre el sistema solar y sus planetas", 2)
        ]
    }
}

# 4. Session State Initialization
if "chats" not in st.session_state:
    st.session_state.chats = {}
if "current_chat_id" not in st.session_state:
    new_id = str(uuid.uuid4())
    st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
    st.session_state.current_chat_id = new_id
if "theme" not in st.session_state:
    st.session_state.theme = "Light"
if "lang" not in st.session_state:
    st.session_state.lang = "العربية"
if "show_settings" not in st.session_state:
    st.session_state.show_settings = False
if "live_mode" not in st.session_state:
    st.session_state.live_mode = False
if "buddy_mode" not in st.session_state:
    st.session_state.buddy_mode = True
if "greeting_idx" not in st.session_state:
    st.session_state.greeting_idx = random.randint(0, 100)
if "sug_seed" not in st.session_state:
    st.session_state.sug_seed = random.randint(1, 10000)
if "custom_lang_cache" not in st.session_state:
    st.session_state.custom_lang_cache = {}

# Shared background state for reminders (persists across reruns in same process)
@st.cache_resource
def get_reminder_store():
    return {
        "items": [],
        "triggered_queue": [],
        "lock": threading.Lock(),
        "started": False,
    }

reminder_store = get_reminder_store()

def add_reminder(time_hhmm: str, text: str):
    clean_time = time_hhmm.strip()
    clean_text = text.strip()
    if not re.match(r"^\d{2}:\d{2}$", clean_time) or not clean_text:
        return False
    with reminder_store["lock"]:
        reminder_store["items"].append({
            "id": str(uuid.uuid4())[:8],
            "time": clean_time,
            "text": clean_text,
            "fired": False,
        })
    return True

def _reminder_worker():
    while True:
        now_str = datetime.now().strftime("%H:%M")
        with reminder_store["lock"]:
            for item in reminder_store["items"]:
                if not item["fired"] and item["time"] == now_str:
                    item["fired"] = True
                    reminder_store["triggered_queue"].append({
                        "time": item["time"],
                        "text": item["text"],
                    })
        time.sleep(15)

def ensure_reminder_thread():
    with reminder_store["lock"]:
        if not reminder_store["started"]:
            reminder_store["started"] = True
            t = threading.Thread(target=_reminder_worker, daemon=True)
            t.start()

ensure_reminder_thread()

# 5. Safe Secret Retrieval & Resilient Gemini Call
def get_secret(key_name):
    val = os.environ.get(key_name)
    if val:
        return val.strip()
    try:
        return str(st.secrets[key_name]).strip()
    except Exception:
        return ""

GEMINI_KEY = get_secret("GEMINI_API_KEY")
POLLINATIONS_KEY = get_secret("POLLINATIONS_API_KEY")
EXCHANGERATE_KEY = get_secret("EXCHANGERATE_API_KEY")

client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

def call_gemini_resilient(prompt_contents):
    last_err = None
    for model_name in GEMINI_MODELS:
        for attempt in range(2):
            try:
                return client.models.generate_content(
                    model=model_name,
                    contents=prompt_contents
                )
            except Exception as e:
                last_err = e
                err_str = str(e)
                if "503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str:
                    time.sleep(1.2)
                    continue
                break
    raise last_err

# ---------------------------------------------------------
# Live Data Helpers (Prayer Times, Weather, USD/EGP) with Cache
# ---------------------------------------------------------
@st.cache_data(ttl=3600)
def fetch_prayer_times(city="Fakous", country="Egypt"):
    url = "https://api.aladhan.com/v1/timingsByCity"
    resp = requests.get(url, params={"city": city, "country": country}, timeout=10)
    resp.raise_for_status()
    timings = resp.json()["data"]["timings"]
    return {k: timings[k] for k in ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")}

@st.cache_data(ttl=900)
def fetch_weather(lat=30.728, lon=31.737):
    url = "https://api.open-meteo.com/v1/forecast"
    resp = requests.get(
        url,
        params={"latitude": lat, "longitude": lon, "current_weather": True},
        timeout=10,
    )
    resp.raise_for_status()
    cw = resp.json().get("current_weather", {})
    return {"temp_c": cw.get("temperature"), "wind_kmh": cw.get("windspeed")}

@st.cache_data(ttl=1800)
def fetch_usd_egp():
    if EXCHANGERATE_KEY:
        url = f"https://v6.exchangerate-api.com/v6/{EXCHANGERATE_KEY}/pair/USD/EGP"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        rate = resp.json().get("conversion_rate")
        if rate is not None:
            return float(rate), "ExchangeRate-API"
    url = "https://open.er-api.com/v6/latest/USD"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    rate = resp.json().get("rates", {}).get("EGP")
    if rate is not None:
        return float(rate), "open.er-api.com"
    raise ValueError("USD/EGP rate unavailable")

# Cloud detection + safe app launcher + web shortcuts
def is_cloud_environment() -> bool:
    return bool(
        os.environ.get("STREAMLIT_SHARING_MODE")
        or (os.environ.get("STREAMLIT_SERVER_HEADLESS") == "true" and os.path.exists("/mount/src"))
    )

APP_COMMANDS = {
    "vscode": ["code"],
    "calc": ["calc"] if os.name == "nt" else ["gnome-calculator", "xcalc"],
    "notepad": ["notepad"] if os.name == "nt" else ["gedit", "nano", "xdg-open"],
    "browser": ["https://www.google.com"],
}

WEB_SHORTCUTS = {
    "Google": "https://www.google.com",
    "YouTube": "https://www.youtube.com",
    "GitHub": "https://github.com",
    "Google Docs": "https://docs.google.com",
}

def open_local_app(app_key: str):
    key = app_key.lower().strip()
    candidates = APP_COMMANDS.get(key)
    if not candidates:
        return False, "مش متسجل عندي التطبيق ده."

    if key == "browser":
        if os.name == "nt":
            subprocess.Popen(["cmd", "/c", "start", candidates[0]], shell=False)
            return True, "فتحت المتصفح."
        if shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", candidates[0]], shell=False)
            return True, "فتحت المتصفح."
        return False, "المتصفح غير متاح على بيئة السيرفر دي."

    if is_cloud_environment():
        return False, "فتح برامج الجهاز مش مدعوم على السيرفر السحابي؛ الميزة دي للنسخة المحلية أو Raspberry Pi."

    for cmd_name in candidates:
        exe_path = shutil.which(cmd_name)
        if exe_path:
            try:
                subprocess.Popen([exe_path], shell=False)
                return True, f"فتحت {key} على الجهاز."
            except Exception as e:
                return False, f"ماقدرتش أفتح {key}: {e}"

    return False, f"التطبيق {key} مش متثبت على الجهاز ده."

def handle_buddy_commands(prompt_text: str):
    text = prompt_text.strip()
    lower = text.lower()

    m = re.search(
        r"(?:فكرني|ذكرني|رن علي|remind me)\s*(?:الساعة|at)?\s*(\d{1,2}:\d{2})\s*(?:إني|اني|أني|بـ|to)?\s*(.+)",
        text,
        re.IGNORECASE,
    )
    if m:
        hh, mm = m.group(1).split(":")
        time_str = f"{int(hh):02d}:{int(mm):02d}"
        msg = m.group(2).strip()
        if add_reminder(time_str, msg):
            return f"تمام يا صاحبي، هارن عليك الساعة **{time_str}** وأفكرك بـ: **{msg}**."

    if any(k in lower for k in ["مواقيت الصلاة", "الصلاة", "prayer times", "الأذان"]):
        try:
            t = fetch_prayer_times()
            return (
                "مواقيت الصلاة في **فاقوس**:\n"
                f"- الفجر: {t['Fajr']}\n- الظهر: {t['Dhuhr']}\n- العصر: {t['Asr']}\n"
                f"- المغرب: {t['Maghrib']}\n- العشاء: {t['Isha']}"
            )
        except Exception as e:
            return f"ماعرفتش أجيب مواقيت الصلاة دلوقتي: {e}"

    if any(k in lower for k in ["الطقس", "الجو", "weather"]):
        try:
            w = fetch_weather()
            return f"الجو في **فاقوس** دلوقتي حوالي **{w['temp_c']}°C** وسرعة الرياح **{w['wind_kmh']} كم/س**."
        except Exception as e:
            return f"ماعرفتش أجيب الطقس دلوقتي: {e}"

    if any(k in lower for k in ["الدولار", "سعر الدولار", "usd", "exchange rate"]):
        try:
            rate, src = fetch_usd_egp()
            return f"سعر الدولار مقابل الجنيه دلوقتي حوالي **{rate:.2f} ج.م** (مصدر: {src})."
        except Exception as e:
            return f"ماعرفتش أجيب سعر الدولار دلوقتي: {e}"

    if any(k in lower for k in ["افتح", "شغل", "open "]):
        for key in APP_COMMANDS:
            if key in lower:
                _, reply = open_local_app(key)
                return reply
        if "حاسبة" in text or "calculator" in lower:
            _, reply = open_local_app("calc")
            return reply
        if "متصفح" in text or "browser" in lower:
            _, reply = open_local_app("browser")
            return reply

    return None

# Dynamic UI Translator for any of the 115+ Languages
def get_ui_pack(target_lang):
    if target_lang in BASE_LANG_DATA:
        return BASE_LANG_DATA[target_lang]
    if target_lang in st.session_state.custom_lang_cache:
        return st.session_state.custom_lang_cache[target_lang]

    eng = BASE_LANG_DATA["English"]
    if not client:
        return eng

    try:
        prompt = f"""
        Translate these UI strings into {target_lang}. Return ONLY valid JSON with these exact keys (keep emojis):
        {{
            "new_chat": "🖋️ New Chat",
            "mode_label": "Mode",
            "modes": ["Chat", "Create Image", "Create PDF"],
            "recent": "Recent",
            "settings": "⚙️ Settings",
            "theme": "Theme",
            "lang_label": "Language (115+)",
            "clear": "🗑️ Clear All History",
            "live_btn": "🎙️ Live",
            "live_info": "🎙️ Aziko Live Mode Active: Type below for fast, concise answers!",
            "placeholder": "Ask Aziko AI...",
            "g1_title": "Hi! Let’s get into it",
            "g1_sub": "Ask anything, create HD images, or generate instant PDFs.",
            "g2_title": "Hello! Ready to create?",
            "g2_sub": "Chat, design AI images, or build structured PDF documents.",
            "s1": "🌴 Build a bucket list of amazing places to visit",
            "s2": "💡 Tell me 5 surprising and useful facts I have never heard before",
            "s3": "🖼️ Create an image of a tropical beach with crystal water at sunrise",
            "s4": "📄 Create a PDF study guide on the solar system and its planets"
        }}
        """
        res = call_gemini_resilient(prompt)
        raw = res.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        data = json.loads(raw)
        pack = {
            "new_chat": data.get("new_chat", eng["new_chat"]),
            "mode_label": data.get("mode_label", eng["mode_label"]),
            "modes": data.get("modes", eng["modes"]),
            "recent": data.get("recent", eng["recent"]),
            "settings": data.get("settings", eng["settings"]),
            "theme": data.get("theme", eng["theme"]),
            "lang_label": data.get("lang_label", eng["lang_label"]),
            "clear": data.get("clear", eng["clear"]),
            "live_btn": data.get("live_btn", eng["live_btn"]),
            "live_info": data.get("live_info", eng["live_info"]),
            "placeholder": data.get("placeholder", eng["placeholder"]),
            "greetings": [
                (data.get("g1_title", "Hi! Let’s get into it"), data.get("g1_sub", "")),
                (data.get("g2_title", "Hello! Ready to create?"), data.get("g2_sub", ""))
            ],
            "suggestions": [
                (data.get("s1", eng["suggestions"][0][0]), 0),
                (data.get("s2", eng["suggestions"][1][0]), 0),
                (data.get("s3", eng["suggestions"][6][0]), 1),
                (data.get("s4", eng["suggestions"][9][0]), 2),
            ]
        }
        st.session_state.custom_lang_cache[target_lang] = pack
        return pack
    except Exception:
        return eng

ui = get_ui_pack(st.session_state.lang)
current_chat = st.session_state.chats[st.session_state.current_chat_id]
messages = current_chat["messages"]

# Drain any triggered reminders into current chat
with reminder_store["lock"]:
    while reminder_store["triggered_queue"]:
        trig = reminder_store["triggered_queue"].pop(0)
        messages.append({
            "role": "assistant",
            "type": "text",
            "content": f"⏰ **رنّة ميعاد ({trig['time']}):** بذكّرك باللي قلته: **{trig['text']}**"
        })

# 6. Custom CSS
is_dark = st.session_state.theme == "Dark"
bg_color = "#0E1117" if is_dark else "#FFFFFF"
sidebar_bg = "#161B22" if is_dark else "#F8FAFC"
text_color = "#F1F5F9" if is_dark else "#1E293B"
subtext_color = "#94A3B8" if is_dark else "#64748B"
btn_bg = "#1E293B" if is_dark else "#FFFFFF"
btn_border = "#334155" if is_dark else "#E2E8F0"
btn_hover = "#273549" if is_dark else "#F1F5F9"

st.markdown(f"""
<style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stDecoration"], section.main {{
        background-color: {bg_color};
        color: {text_color};
        width: 100% !important;
        max-width: 100vw !important;
        overflow-x: clip !important;
    }}
    [data-testid="stSidebar"] {{
        background-color: {sidebar_bg};
        border-right: 1px solid {btn_border};
        max-width: 85vw !important;
    }}
    [data-testid="stAppViewBlockContainer"], .block-container {{
        padding-top: 2.5rem !important;
        padding-bottom: 5.5rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        width: 100% !important;
        max-width: 100% !important;
        overflow-x: clip !important;
    }}
    @media (min-width: 901px) {{
        [data-testid="stAppViewBlockContainer"], .block-container {{
            max-width: 900px !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }}
    }}
    .aziko-header {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        width: 100%;
        padding-top: 4px;
    }}
    .top-brand {{
        font-size: 1.15rem;
        font-weight: 700;
        color: {text_color};
        display: flex;
        align-items: center;
        gap: 8px;
        white-space: nowrap;
    }}
    .hero-container {{
        text-align: center;
        margin-top: 2rem;
        margin-bottom: 1.5rem;
        padding: 0 0.5rem;
    }}
    .hero-title {{
        font-size: 2.4rem;
        font-weight: 700;
        background: linear-gradient(90deg, #4285F4, #9B72CB, #D96570);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        line-height: 1.25;
    }}
    .hero-sub {{
        font-size: 0.95rem;
        color: {subtext_color};
        margin-top: 0.6rem;
    }}
    .suggestion-wrapper div.stButton > button {{
        background-color: {btn_bg} !important;
        color: {text_color} !important;
        border: 1px solid {btn_border} !important;
        border-radius: 10px !important;
        padding: 0.65rem 1rem !important;
        text-align: start !important;
    }}
    .suggestion-wrapper div.stButton > button:hover {{
        background-color: {btn_hover} !important;
    }}
    .aziko-footer {{
        text-align: center;
        color: {subtext_color};
        font-size: 0.85rem;
        margin-top: 2.5rem;
        padding-top: 1rem;
        border-top: 1px solid {btn_border};
    }}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 7. Sidebar Layout
# ---------------------------------------------------------
with st.sidebar:
    if st.button(ui["new_chat"], use_container_width=True):
        new_id = str(uuid.uuid4())
        st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
        st.session_state.current_chat_id = new_id
        st.session_state.greeting_idx = random.randint(0, 100)
        st.session_state.sug_seed = random.randint(1, 10000)
        st.rerun()

    st.markdown("---")
    st.caption(ui["mode_label"])
    selected_mode_label = st.radio("Mode", ui["modes"], label_visibility="collapsed")
    selected_mode_idx = ui["modes"].index(selected_mode_label)

    st.markdown("---")
    st.session_state.buddy_mode = st.toggle("🤝 أسلوب الصاحب (مصري)", value=st.session_state.buddy_mode)

    with st.expander("⏰ المنبّه والتذكيرات"):
        rem_time = st.text_input("الوقت (HH:MM)", value="22:30", key="rem_time_input")
        rem_text = st.text_input("الكلام اللي أفكرك بيه", placeholder="ذاكر علوم", key="rem_text_input")
        if st.button("إضافة تنبيه", use_container_width=True):
            if add_reminder(rem_time, rem_text):
                st.success("اتسجل التنبيه!")
            else:
                st.warning("اكتب الوقت بصيغة HH:MM والنص.")
        with reminder_store["lock"]:
            active_rems = list(reminder_store["items"])
        for r in active_rems[-5:]:
            status = "✅ رن" if r["fired"] else "⏳ منتظر"
            st.caption(f"{r['time']} — {r['text']} ({status})")

    with st.expander("📡 لحظي (صلاة / طقس / دولار)"):
        col1, col2, col3 = st.columns(3)
        if col1.button("🕌 الصلاة"):
            try:
                st.write(fetch_prayer_times())
            except Exception as e:
                st.error(str(e))
        if col2.button("🌤️ الطقس"):
            try:
                st.write(fetch_weather())
            except Exception as e:
                st.error(str(e))
        if col3.button("💵 الدولار"):
            try:
                rate, src = fetch_usd_egp()
                st.write(f"{rate:.2f} EGP ({src})")
            except Exception as e:
                st.error(str(e))

    with st.expander("🚀 فتح تطبيق"):
        if is_cloud_environment():
            st.caption("على السيرفر السحابي استخدم الروابط السريعة:")
            for label, url in WEB_SHORTCUTS.items():
                st.link_button(f"🌐 {label}", url, use_container_width=True)
        else:
            chosen_app = st.selectbox("اختار تطبيق", list(APP_COMMANDS.keys()))
            if st.button("افتح الآن", use_container_width=True):
                ok, msg = open_local_app(chosen_app)
                (st.success if ok else st.warning)(msg)

    st.markdown("---")
    st.caption(ui["recent"])
    for cid, cdata in list(reversed(list(st.session_state.chats.items())))[:6]:
        if cdata["messages"]:
            if st.button(f"💬 {cdata['title'][:24]}", key=f"hist_{cid}", use_container_width=True):
                st.session_state.current_chat_id = cid
                st.rerun()

    st.markdown("---")
    if st.button(ui["settings"], use_container_width=True):
        st.session_state.show_settings = not st.session_state.show_settings

    if st.session_state.show_settings:
        new_lang = st.selectbox(
            f"🌐 {ui['lang_label']}",
            SUPPORTED_LANGUAGES,
            index=SUPPORTED_LANGUAGES.index(st.session_state.lang)
        )
        if new_lang != st.session_state.lang:
            st.session_state.lang = new_lang
            st.rerun()

        st.session_state.theme = st.radio(f"🎨 {ui['theme']}", ["Light", "Dark"], horizontal=True)

        if st.button(ui["clear"], use_container_width=True):
            st.session_state.chats = {}
            new_id = str(uuid.uuid4())
            st.session_state.chats[new_id] = {"title": "New Chat", "messages": []}
            st.session_state.current_chat_id = new_id
            st.session_state.greeting_idx = random.randint(0, 100)
            st.session_state.sug_seed = random.randint(1, 10000)
            st.rerun()

# ---------------------------------------------------------
# 8. Top Header Row
# ---------------------------------------------------------
st.markdown('<div class="aziko-header"><div class="top-brand">🤖 Aziko AI</div></div>', unsafe_allow_html=True)
if st.button(ui["live_btn"], key="live_toggle_btn"):
    st.session_state.live_mode = not st.session_state.live_mode

st.markdown("<hr style='margin-top:0.5rem; margin-bottom:1rem; opacity:0.15;'>", unsafe_allow_html=True)

if st.session_state.live_mode:
    st.info(ui["live_info"])

# ---------------------------------------------------------
# Helper 1: Multi-Endpoint Image Generation + "Aziko AI" Watermark
# ---------------------------------------------------------
def generate_aziko_image(prompt_text):
    raw_clean = prompt_text.strip(" '\"\n\r")
    eng_prompt = raw_clean
    if client:
        try:
            trans = call_gemini_resilient(
                f"Translate this image prompt to concise English (max 25 words, no quotes): {raw_clean}"
            )
            cleaned = trans.text.strip(" '\"\n\r")
            if cleaned:
                eng_prompt = cleaned
        except Exception:
            eng_prompt = raw_clean

    eng_prompt = eng_prompt[:250]
    encoded_eng = urllib.parse.quote(eng_prompt)
    encoded_raw = urllib.parse.quote(raw_clean[:200])
    seed_val = random.randint(1, 99999)
    base_headers = {"User-Agent": "Mozilla/5.0"}

    attempts = []
    if POLLINATIONS_KEY:
        attempts.append((
            f"[https://gen.pollinations.ai/image/](https://gen.pollinations.ai/image/){encoded_eng}?model=flux&width=1024&height=1024&seed={seed_val}",
            {**base_headers, "Authorization": f"Bearer {POLLINATIONS_KEY}"}
        ))
    attempts.append((
        f"[https://image.pollinations.ai/prompt/](https://image.pollinations.ai/prompt/){encoded_eng}?width=1024&height=1024&nologo=true&seed={seed_val}",
        base_headers
    ))
    attempts.append((
        f"[https://image.pollinations.ai/prompt/](https://image.pollinations.ai/prompt/){encoded_raw}?width=768&height=768&nologo=true",
        base_headers
    ))

    img = None
    last_err = None
    for url, req_headers in attempts:
        try:
            resp = requests.get(url, headers=req_headers, timeout=45)
            resp.raise_for_status()
            img = Image.open(io.BytesIO(resp.content)).convert("RGBA")
            break
        except Exception as e:
            last_err = e
            time.sleep(1)

    if img is None:
        raise Exception(f"Image service temporarily busy. Details: {last_err}")

    overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
    draw = ImageDraw.Draw(overlay)
    font_size = max(24, img.width // 26)
    font = ImageFont.load_default()
    for f_path in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"]:
        if os.path.exists(f_path):
            font = ImageFont.truetype(f_path, font_size)
            break

    watermark_text = "Aziko AI"
    bbox = draw.textbbox((0, 0), watermark_text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x, y = img.width - tw - 24, img.height - th - 24
    draw.rounded_rectangle([x - 12, y - 6, x + tw + 12, y + th + 10], radius=8, fill=(15, 23, 42, 175))
    draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, 245))

    final_img = Image.alpha_composite(img, overlay).convert("RGB")
    buf = io.BytesIO()
    final_img.save(buf, format="PNG")
    return buf.getvalue()

# ---------------------------------------------------------
# Helper 2: Instant PDF Document Generator
# ---------------------------------------------------------
def create_aziko_pdf(topic_prompt):
    sys_prompt = (
        f"Write a well-structured, informative document about the user's request. "
        f"Use clear headings and bullet points. Do not use emojis, markdown asterisks (**), or hashtags (#). "
        f"Write strictly in {st.session_state.lang} (unless the user explicitly requested another language)."
    )
    res = call_gemini_resilient(f"{sys_prompt}\n\nRequest: {topic_prompt}")
    content_text = res.text.strip()

    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    font_loaded = False
    for font_path in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]:
        if os.path.exists(font_path):
            pdf.add_font("CustomFont", "", font_path)
            pdf.set_font("CustomFont", size=12)
            font_loaded = True
            break
    if not font_loaded:
        pdf.set_font("Helvetica", size=12)

    def format_bidi(text_line):
        safe_line = "".join(c for c in text_line if ord(c) <= 0xFFFF)
        if not font_loaded:
            safe_line = safe_line.encode("latin-1", "ignore").decode("latin-1")
        if any("\u0600" <= c <= "\u06FF" or "\u0590" <= c <= "\u05FF" for c in safe_line):
            reshaped = arabic_reshaper.reshape(safe_line)
            return get_display(reshaped), "R"
        return safe_line, "L"

    header_txt, _ = format_bidi("Aziko AI - Document Generator")
    pdf.set_text_color(66, 133, 244)
    pdf.cell(pdf.epw, 10, header_txt, new_x="LMARGIN", new_y="NEXT", align="C")

    copyright_txt, copyright_align = format_bidi(get_copyright_notice())
    pdf.set_font_size(9)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(pdf.epw, 6, copyright_txt, new_x="LMARGIN", new_y="NEXT", align=copyright_align)
    pdf.set_font_size(12)
    pdf.ln(5)
    pdf.set_text_color(30, 30, 30)

    for line in content_text.split("\n"):
        clean_line = line.replace("**", "").replace("##", "").replace("#", "").strip()
        if not clean_line:
            pdf.ln(4)
            continue
        formatted_line, align_dir = format_bidi(clean_line)
        if formatted_line.strip():
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, 8, formatted_line, align=align_dir, wrapmode="CHAR")

    return bytes(pdf.output()), content_text

# ---------------------------------------------------------
# Helper 3: Unified Prompt Execution
# ---------------------------------------------------------
def process_user_prompt(prompt_text, override_mode_idx=None):
    active_mode = override_mode_idx if override_mode_idx is not None else selected_mode_idx

    if len(messages) == 0:
        current_chat["title"] = prompt_text[:30]

    messages.append({"role": "user", "type": "text", "content": prompt_text})

    if active_mode == 0:
        local_reply = handle_buddy_commands(prompt_text)
        if local_reply:
            messages.append({"role": "assistant", "type": "text", "content": local_reply})
            return

    if not client and active_mode != 1:
        messages.append({
            "role": "assistant",
            "type": "text",
            "content": "⚠️ `GEMINI_API_KEY` is missing. Please add it to your `.env` file or Streamlit Secrets."
        })
        return

    if active_mode == 1:
        try:
            img_bytes = generate_aziko_image(prompt_text)
            messages.append({"role": "assistant", "type": "image", "data": img_bytes})
        except Exception as e:
            messages.append({"role": "assistant", "type": "text", "content": f"Error generating image: {e}"})

    elif active_mode == 2:
        try:
            pdf_bytes, preview_text = create_aziko_pdf(prompt_text)
            messages.append({
                "role": "assistant",
                "type": "pdf",
                "content": f"📄 PDF Document ready for: **{prompt_text}**",
                "preview": preview_text,
                "data": pdf_bytes
            })
        except Exception as e:
            messages.append({"role": "assistant", "type": "text", "content": f"Error creating PDF: {e}"})

    else:
        try:
            buddy_rule = (
                "اتكلم مصري طبيعي زي صاحب قريب، خفيف ومباشر من غير مقدمات طويلة. "
                if st.session_state.buddy_mode else ""
            )
            sys_instruction = (
                f"{buddy_rule}Respond strictly in {st.session_state.lang} unless the user explicitly writes in another language. "
                + ("Keep your response concise and conversational." if st.session_state.live_mode else "")
            )
            full_prompt = f"{sys_instruction}\n\n{prompt_text}".strip()
            response = call_gemini_resilient(full_prompt)
            messages.append({"role": "assistant", "type": "text", "content": response.text})
        except Exception as e:
            messages.append({"role": "assistant", "type": "text", "content": f"Error: {e}"})

# ---------------------------------------------------------
# 9. Main View
# ---------------------------------------------------------
if len(messages) == 0:
    greetings_list = ui["greetings"]
    hero_title, hero_sub = greetings_list[st.session_state.greeting_idx % len(greetings_list)]
    st.markdown(f"""
    <div class="hero-container">
        <div class="hero-icon">🤖</div>
        <h1 class="hero-title">{hero_title}</h1>
        <p class="hero-sub">{hero_sub}</p>
    </div>
    """, unsafe_allow_html=True)

    rng = random.Random(st.session_state.sug_seed)
    pool = ui["suggestions"]
    chosen_suggestions = rng.sample(pool, min(4, len(pool)))

    st.markdown('<div class="suggestion-wrapper">', unsafe_allow_html=True)
    for idx, (label, target_mode_idx) in enumerate(chosen_suggestions):
        if st.button(label, key=f"sug_{idx}", use_container_width=True):
            clean_prompt = label.split(" ", 1)[1]
            with st.spinner("Working on it..."):
                process_user_prompt(clean_prompt, override_mode_idx=target_mode_idx)
            st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)

else:
    for idx, msg in enumerate(messages):
        with st.chat_message(msg["role"]):
            if msg.get("type") == "image":
                st.image(msg["data"], caption="Generated by Aziko AI", use_container_width=True)
            elif msg.get("type") == "pdf":
                st.write(msg["content"])
                if msg.get("preview"):
                    with st.expander("👁️ Preview Text"):
                        st.write(msg["preview"])
                st.download_button(
                    "⬇️ Download PDF",
                    data=msg["data"],
                    file_name=f"aziko_{idx}.pdf",
                    mime="application/pdf",
                    key=f"pdf_dl_{idx}"
                )
            else:
                st.markdown(msg.get("content", ""))

user_input = st.chat_input(ui["placeholder"])
if user_input:
    with st.spinner("Working on it..."):
        process_user_prompt(user_input)
    st.rerun()

st.markdown(f'<div class="aziko-footer">{get_copyright_notice()}</div>', unsafe_allow_html=True)
