import io
import random
import streamlit as st
from gtts import gTTS
from streamlit_mic_recorder import mic_recorder
import speech_recognition as sr

st.set_page_config(
    page_title="NOX AI",
    page_icon="✨",
    layout="centered",
    initial_sidebar_state="collapsed",
)

NOX_BLUE_LOGO_SVG = """
<svg viewBox="0 0 120 120" width="90" height="90" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="noxGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00E5FF"/>
      <stop offset="100%" stop-color="#1E6CFF"/>
    </linearGradient>
  </defs>
  <g fill="none" stroke="url(#noxGrad)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
    <path d="M30 88 L30 32 L90 88 L90 32"/>
    <path d="M60 14 V32 M60 88 V106 M14 60 H30 M90 60 H106"/>
    <circle cx="60" cy="14" r="5" fill="#00E5FF"/>
    <circle cx="60" cy="106" r="5" fill="#00E5FF"/>
    <circle cx="14" cy="60" r="5" fill="#1E6CFF"/>
    <circle cx="106" cy="60" r="5" fill="#1E6CFF"/>
    <circle cx="60" cy="60" r="6" fill="#00E5FF"/>
  </g>
</svg>
"""

if "chats" not in st.session_state:
    st.session_state.chats = {"Chat 1": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Chat 1"
if "lang" not in st.session_state:
    st.session_state.lang = "Auto"
if "voice_on" not in st.session_state:
    st.session_state.voice_on = True

JOKES = {
    "ar": [
        "مرة مبرمج دخل المطعم وقال للجرسون: لو سمحت، عندك Null؟ قال له لا، قال له خلاص هات لي Undefined.",
        "ليش الكمبيوتر دايم بردان؟ لأنه يترك الـ Windows مفتوحة!",
    ],
    "en": [
        "Why did the programmer quit his job? Because he didn't get arrays.",
        "I told my computer I needed a break, and now it won't stop sending me KitKats.",
    ],
    "am": [
        "ኮምፒውተር ለምን ቀዘቀዘ? ምክንያቱም Windows ክፍት ስለነበረ!",
        "ፕሮግራመር ቡና ሲጠጣ ምን አለ? 'while True: drink_coffee()'",
    ],
}

KNOWLEDGE_BASE_1 = {
    "python": "بايثون لغة برمجة سهلة ومرنة تُستخدم في الذكاء الاصطناعي، الأتمتة، والويب.",
    "linux": "لينكس نظام تشغيل مفتوح المصدر ومستقر جداً للمطورين والخوادم والأجهزة القديمة.",
    "streamlit": "Streamlit إطار عمل بايثون لبناء واجهات ويب تفاعلية بسرعة.",
    "ai": "الذكاء الاصطناعي هو قدرة الأنظمة على الفهم والتوليد والمساعدة، وNOX مساعدك التجريبي.",
}

KNOWLEDGE_BASE_2 = {
    "github": "GitHub منصة لاستضافة الكود وإدارة النسخ والربط مع أدوات النشر مثل Streamlit Cloud.",
    "chatgpt": "ChatGPT مساعد ذكاء اصطناعي من OpenAI، بينما أنا NOX.",
    "gemini": "Gemini عائلة نماذج ذكاء اصطناعي من Google.",
}

KNOWLEDGE_BASE_3 = {
    "weather_fallback": {
        "ar": "لا أعرف حالة الطقس حالياً.",
        "am": "አሁን የአየር ሁኔታን አላውቅም።",
        "en": "I don't know the weather right now.",
    },
    "privacy_rule": {
        "ar": "لا أستطيع الوصول إلى كلمات المرور أو البيانات الخاصة.",
        "am": "የይለፍ ቃላትን ወይም የግል መረጃዎችን ማግኘት አልችልም።",
        "en": "I cannot access passwords or private data.",
    },
}

def detect_tts_lang(text: str, selected: str) -> str:
    if selected == "English":
        return "en"
    if selected == "አማርኛ":
        return "am"
    if selected == "العربية":
        return "ar"
    if any("\u1200" <= ch <= "\u137f" for ch in text):
        return "am"
    if any("\u0600" <= ch <= "\u06ff" for ch in text):
        return "ar"
    return "en"

def nox_reply(prompt: str, selected_lang: str) -> str:
    q = prompt.strip().lower()
    lang = detect_tts_lang(prompt, selected_lang)

    if any(k in q for k in ["weather", "طقس", "الجو", "አየር"]):
        return KNOWLEDGE_BASE_3["weather_fallback"][lang]

    if any(k in q for k in ["password", "كلمة سر", "باسورد"]):
        return KNOWLEDGE_BASE_3["privacy_rule"][lang]

    if any(k in q for k in ["joke", "jokes", "نكتة", "نكت", "ቀልድ"]):
        return random.choice(JOKES[lang])

    merged_kb = {**KNOWLEDGE_BASE_1, **KNOWLEDGE_BASE_2}
    for key, info in merged_kb.items():
        if key in q:
            return info

    if q in {"hi", "hey", "hello", "هاي", "ሰላም"}:
        return {
            "ar": "هاي باك يا DARK! كيف أساعدك؟",
            "am": "ሃይ ባክ DARK! እንዴት ልርዳህ?",
            "en": "Hi back, DARK! How can I help?",
        }[lang]

    return {
        "ar": f"سمعتك يا DARK: «{prompt}» — جرّب أن تسألني عن python أو linux أو github.",
        "am": f"ሰምቻለሁ DARK: «{prompt}» — ስለ python፣ linux ወይም github ጠይቀኝ።",
        "en": f"Got it, DARK: “{prompt}” — try asking about python, linux, or github.",
    }[lang]

def speak_text(text: str, lang_code: str) -> bytes | None:
    try:
        tts = gTTS(text=text, lang=lang_code)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception:
        return None

st.markdown(
    """
<style>
  .stApp {
    background: linear-gradient(180deg, #0E0E10 0%, #05070d 62%, #0b193d 100%);
    color: #F9FAFB;
    font-family: 'Segoe UI', sans-serif;
  }
  header, #MainMenu, footer { visibility: hidden; }
  section[data-testid="stSidebar"] {
    background: #0b0e16;
    border-right: 1px solid #1f2937;
  }
  .nox-hero {
    text-align: center;
    margin: 12vh auto 5vh auto;
    max-width: 520px;
  }
  .nox-title {
    font-size: 1.8rem;
    font-weight: 500;
    color: #F9FAFB;
    margin-top: 12px;
  }
  .nox-badge {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: #8e24aa;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    margin-left: auto;
  }
  div[data-testid="stChatInput"] {
    background-color: #1E1E24 !important;
    border-radius: 30px !important;
    border: 1px solid #33333E !important;
    padding: 4px 16px !important;
  }
  div[data-testid="stChatInput"] textarea {
    color: #FFFFFF !important;
  }
</style>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### NOX Settings")
    lang_choice = st.selectbox(
        "Language / ቋንቋ",
        ["Auto", "العربية", "English", "አማርኛ"],
        index=["Auto", "العربية", "English", "አማርኛ"].index(st.session_state.lang),
    )
    st.session_state.lang = lang_choice
    st.session_state.voice_on = st.toggle("Voice (Speak)", value=st.session_state.voice_on)

    chat_names = list(st.session_state.chats.keys())
    selected_chat = st.selectbox("Chats", chat_names, index=chat_names.index(st.session_state.current_chat))
    st.session_state.current_chat = selected_chat

c1, c2, c3 = st.columns([6, 2, 1])
with c2:
    if st.button("✎ New chat", use_container_width=True):
        new_name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.current_chat = new_name
        st.rerun()
with c3:
    st.markdown('<div class="nox-badge">D</div>', unsafe_allow_html=True)

messages = st.session_state.chats[st.session_state.current_chat]

if not messages:
    st.markdown(
        f"""
        <div class="nox-hero">
            <div>{NOX_BLUE_LOGO_SVG}</div>
            <div class="nox-title">What can I help with,<br>DARK?</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

for msg in messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("audio"):
            st.audio(msg["audio"], format="audio/mp3")

# የማይክሮፎን መቅረጫ (Voice-to-Text)
audio_data = mic_recorder(
    start_prompt="🎤 Speak",
    stop_prompt="⏹ Stop",
    just_once=True,
    use_container_width=False,
    key="nox_mic"
)

voice_prompt = None
if audio_data and "bytes" in audio_data:
    r = sr.Recognizer()
    try:
        audio_bytes_io = io.BytesIO(audio_data["bytes"])
        with sr.AudioFile(audio_bytes_io) as source:
            audio = r.record(source)
        lang_map = {"አማርኛ": "am-ET", "العربية": "ar-SA", "English": "en-US", "Auto": "am-ET"}
        rec_lang = lang_map.get(st.session_state.lang, "en-US")
        voice_prompt = r.recognize_google(audio, language=rec_lang)
    except Exception:
        st.warning("ድምፁን መረዳት አልተቻለም፣ እባክህ እንደገና ሞክር።")

text_prompt = st.chat_input("Ask NOX...")
prompt = voice_prompt or text_prompt

if prompt:
    messages.append({"role": "user", "content": prompt})
    answer = nox_reply(prompt, st.session_state.lang)
    audio_bytes = speak_text(answer, detect_tts_lang(answer, st.session_state.lang)) if st.session_state.voice_on else None
    messages.append({"role": "assistant", "content": answer, "audio": audio_bytes})
    st.rerun()

import io
import random
import streamlit as st
from gtts import gTTS
from streamlit_mic_recorder import mic_recorder
import speech_recognition as sr
import google.generativeai as genai

st.set_page_config(
    page_title="NOX AI",
    page_icon="✨",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# شعار NOX باللون الأبيض النقي (مع توهج خفيف)
NOX_WHITE_LOGO_SVG = """
<svg viewBox="0 0 120 120" width="84" height="84" xmlns="http://www.w3.org/2000/svg">
  <g fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round">
    <path d="M30 88 L30 32 L90 88 L90 32"/>
    <path d="M60 14 V32 M60 88 V106 M14 60 H30 M90 60 H106"/>
    <circle cx="60" cy="14" r="4.5" fill="#FFFFFF"/>
    <circle cx="60" cy="106" r="4.5" fill="#FFFFFF"/>
    <circle cx="14" cy="60" r="4.5" fill="#2563EB"/>
    <circle cx="106" cy="60" r="4.5" fill="#2563EB"/>
    <circle cx="60" cy="60" r="5.5" fill="#FFFFFF"/>
  </g>
</svg>
"""

# ملصق صغير للبوت بجانب رسائله فقط
NOX_MINI_BADGE_SVG = """
<svg viewBox="0 0 120 120" width="22" height="22" xmlns="http://www.w3.org/2000/svg" style="vertical-align: middle; margin-left: 6px;">
  <g fill="none" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" stroke-linejoin="round">
    <path d="M30 88 L30 32 L90 88 L90 32"/>
    <circle cx="60" cy="60" r="8" fill="#3B82F6"/>
  </g>
</svg>
"""

if "chats" not in st.session_state:
    st.session_state.chats = {"Chat 1": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Chat 1"
if "lang" not in st.session_state:
    st.session_state.lang = "Auto"
if "voice_on" not in st.session_state:
    st.session_state.voice_on = True
if "gemini_api_key" not in st.session_state:
    # يحاول قراءة المفتاح تلقائياً من Streamlit Secrets إن وجد
    st.session_state.gemini_api_key = st.secrets.get("GEMINI_API_KEY", "")

<svg viewBox="0 0 120 120" width="90" height="90" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="noxGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00E5FF"/>
      <stop offset="100%" stop-color="#1E6CFF"/>
    </linearGradient>
  </defs>
  <g fill="none" stroke="url(#noxGrad)" stroke-width="5" stroke-linecap="round" stroke-linejoin="round">
    <path d="M30 88 L30 32 L90 88 L90 32"/>
    <path d="M60 14 V32 M60 88 V106 M14 60 H30 M90 60 H106"/>
    <circle cx="60" cy="14" r="5" fill="#00E5FF"/>
    <circle cx="60" cy="106" r="5" fill="#00E5FF"/>
    <circle cx="14" cy="60" r="5" fill="#1E6CFF"/>
    <circle cx="106" cy="60" r="5" fill="#1E6CFF"/>
    <circle cx="60" cy="60" r="6" fill="#00E5FF"/>
  </g>
</svg>
"""

if "chats" not in st.session_state:
    st.session_state.chats = {"Chat 1": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Chat 1"
if "lang" not in st.session_state:
    st.session_state.lang = "Auto"
if "voice_on" not in st.session_state:
    st.session_state.voice_on = True

JOKES = {
    "ar": [
        "مرة مبرمج دخل المطعم وقال للجرسون: لو سمحت، عندك Null؟ قال له لا، قال له خلاص هات لي Undefined.",
        "ليش الكمبيوتر دايم بردان؟ لأنه يترك الـ Windows مفتوحة!",
    ],
    "en": [
        "Why did the programmer quit his job? Because he didn't get arrays.",
        "I told my computer I needed a break, and now it won't stop sending me KitKats.",
    ],
    "am": [
        "ኮምፒውተር ለምን ቀዘቀዘ? ምክንያቱም Windows ክፍት ስለነበረ!",
        "ፕሮግራመር ቡና ሲጠጣ ምን አለ? 'while True: drink_coffee()'",
    ],
}

KNOWLEDGE_BASE_1 = {
    "python": "بايثون لغة برمجة سهلة ومرنة تُستخدم في الذكاء الاصطناعي، الأتمتة، والويب.",
    "linux": "لينكس نظام تشغيل مفتوح المصدر ومستقر جداً للمطورين والخوادم والأجهزة القديمة.",
    "streamlit": "Streamlit إطار عمل بايثون لبناء واجهات ويب تفاعلية بسرعة.",
    "ai": "الذكاء الاصطناعي هو قدرة الأنظمة على الفهم والتوليد والمساعدة، وNOX مساعدك التجريبي.",
}

KNOWLEDGE_BASE_2 = {
    "github": "GitHub منصة لاستضافة الكود وإدارة النسخ والربط مع أدوات النشر مثل Streamlit Cloud.",
    "chatgpt": "ChatGPT مساعد ذكاء اصطناعي من OpenAI، بينما أنا NOX.",
    "gemini": "Gemini عائلة نماذج ذكاء اصطناعي من Google.",
}

KNOWLEDGE_BASE_3 = {
    "weather_fallback": {
        "ar": "لا أعرف حالة الطقس حالياً.",
        "am": "አሁን የአየር ሁኔታን አላውቅም።",
        "en": "I don't know the weather right now.",
    },
    "privacy_rule": {
        "ar": "لا أستطيع الوصول إلى كلمات المرور أو البيانات الخاصة.",
        "am": "የይለፍ ቃላትን ወይም የግል መረጃዎችን ማግኘት አልችልም።",
        "en": "I cannot access passwords or private data.",
    },
}

def detect_tts_lang(text: str, selected: str) -> str:
    if selected == "English":
        return "en"
    if selected == "አማርኛ":
        return "am"
    if selected == "العربية":
        return "ar"
    if any("\u1200" <= ch <= "\u137f" for ch in text):
        return "am"
    if any("\u0600" <= ch <= "\u06ff" for ch in text):
        return "ar"
    return "en"

def nox_reply(prompt: str, selected_lang: str) -> str:
    # إذا تم إدخال مفتاح Gemini API، نستخدم الذكاء الاصطناعي الحقيقي للرد
    api_key = st.session_state.gemini_api_key.strip()
    if api_key:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            system_instruction = (
                "أنت NOX، مساعد ذكي ومحترف وودود لصديقك DARK. "
                "أجب بنفس لغة المستخدم (عربي، أمهرية، أو إنجليزي) بشكل مباشر ومختصر ومفيد."
            )
            response = model.generate_content(f"{system_instruction}\n\nالمستخدم: {prompt}")
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            return f"حدث خطأ في الاتصال بـ Gemini API: تأكد من صحة المفتاح أو اتصالك. ({str(e)[:60]})"

    # الرد الاحتياطي في حال لم يتم إدخال المفتاح بعد
    q = prompt.strip().lower()
    lang = detect_tts_lang(prompt, selected_lang)

    if any(k in q for k in ["weather", "طقس", "الجو", "አየር"]):
        return KNOWLEDGE_BASE_3["weather_fallback"][lang]

    if any(k in q for k in ["password", "كلمة سر", "باسورد"]):
        return KNOWLEDGE_BASE_3["privacy_rule"][lang]

    if any(k in q for k in ["joke", "jokes", "نكتة", "نكت", "ቀልድ"]):
        return random.choice(JOKES[lang])

    merged_kb = {**KNOWLEDGE_BASE_1, **KNOWLEDGE_BASE_2}
    for key, info in merged_kb.items():
        if key in q:
            return info

    if q in {"hi", "hey", "hello", "هاي", "ሰላም"}:
        return {
            "ar": "هاي باك يا DARK! كيف أساعدك؟",
            "am": "ሃይ ባክ DARK! እንዴት ልርዳህ?",
            "en": "Hi back, DARK! How can I help?",
        }[lang]

    # አጠቃላይ እና ተፈጥሯዊ ምላሾች (ለተለመዱ ጥያቄዎች)
    if any(k in q for k in ["how are you", "كيف حالك", "እንዴት ነህ", "ሰላም ነህ"]):
        return {
            "ar": "أنا بخير الحمد لله! جاهز لمساعدتك يا DARK. ماذا تريد أن نفعل اليوم؟",
            "am": "በጣም ደህና ነኝ! DARK፣ ዛሬ በምን ልርዳህ?",
            "en": "I'm doing great! Ready to help you, DARK. What's on your mind?",
        }[lang]

    if any(k in q for k in ["who are you", "من انت", "ማን ነህ"]):
        return {
            "ar": "أنا NOX، مساعدك الشخصي بالذكاء الاصطناعي.",
            "am": "እኔ NOX ነኝ፣ የአንተ የግል AI ረዳት!",
            "en": "I am NOX, your personal AI assistant.",
        }[lang]

    # "try asking about python..." የሚለውን በይበልጥ ተፈጥሯዊ በሆነ መልስ መቀየር
    return {
        "ar": f"فهمت عليك يا DARK: «{prompt}». أخبرني أكثر أو اسألني أي شيء آخر!",
        "am": f"ተረድቻለሁ DARK! ስለ «{prompt}» የምትፈልገውን ሌላ ነገር ጠይቀኝ ወይም እስቲ አብረን እንየው።",
        "en": f"I hear you, DARK: “{prompt}”. Tell me more or ask me anything else!",
    }[lang]

def speak_text(text: str, lang_code: str) -> bytes | None:
    try:
        tts = gTTS(text=text, lang=lang_code)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception:
        return None

st.markdown(
    """
<style>
  .stApp {
    background: linear-gradient(180deg, #0E0E10 0%, #05070d 62%, #0b193d 100%);
    color: #F9FAFB;
    font-family: 'Segoe UI', sans-serif;
  }
  header, #MainMenu, footer { visibility: hidden; }
  section[data-testid="stSidebar"] {
    background: #0b0e16;
    border-right: 1px solid #1f2937;
  }
  .nox-hero {
    text-align: center;
    margin: 12vh auto 5vh auto;
    max-width: 520px;
  }
  .nox-title {
    font-size: 1.8rem;
    font-weight: 500;
    color: #F9FAFB;
    margin-top: 12px;
  }
  .nox-badge {
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: #8e24aa;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    margin-left: auto;
  }
  div[data-testid="stChatInput"] {
    background-color: #1E1E24 !important;
    border-radius: 30px !important;
    border: 1px solid #33333E !important;
    padding: 4px 16px !important;
  }
  div[data-testid="stChatInput"] textarea {
    color: #FFFFFF !important;
  }
</style>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### NOX Settings")
    lang_choice = st.selectbox(
        "Language / ቋንቋ",
        ["Auto", "العربية", "English", "አማርኛ"],
        index=["Auto", "العربية", "English", "አማርኛ"].index(st.session_state.lang),
    )
    st.session_state.lang = lang_choice
    st.session_state.voice_on = st.toggle("Voice (Speak)", value=st.session_state.voice_on)

    chat_names = list(st.session_state.chats.keys())
    selected_chat = st.selectbox("Chats", chat_names, index=chat_names.index(st.session_state.current_chat))
    st.session_state.current_chat = selected_chat

c1, c2, c3 = st.columns([6, 2, 1])
with c2:
    if st.button("✎ New chat", use_container_width=True):
        new_name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.current_chat = new_name
        st.rerun()
with c3:
    st.markdown('<div class="nox-badge">D</div>', unsafe_allow_html=True)

messages = st.session_state.chats[st.session_state.current_chat]

if not messages:
    st.markdown(
    """
<style>
  /* خلفية سوداء حقيقية وهادئة */
  .stApp {
    background-color: #0B0B0F !important;
    color: #F3F4F6 !important;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
  }
  header, #MainMenu, footer { visibility: hidden; }
  section[data-testid="stSidebar"] {
    background-color: #111116 !important;
    border-right: 1px solid #262630 !important;
  }

  /* الواجهة الرئيسية */
  .nox-hero {
    text-align: center;
    margin: 14vh auto 6vh auto;
    max-width: 520px;
  }
  .nox-title {
    font-size: 1.7rem;
    font-weight: 500;
    color: #FFFFFF;
    margin-top: 16px;
    letter-spacing: 0.3px;
  }

  /* الأزرار العلوية بلون أبيض وأزرق ورمادي متناسق */
  div.stButton > button {
    background-color: #1A1A22 !important;
    color: #FFFFFF !important;
    border: 1px solid #2563EB !important;
    border-radius: 999px !important;
    font-weight: 500 !important;
    transition: all 0.2s ease !important;
  }
  div.stButton > button:hover {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border-color: #FFFFFF !important;
  }

  /* أيقونة المستخدم الصغيرة */
  .nox-badge {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: #1A1A22;
    border: 1.5px solid #3B82F6;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    margin-left: auto;
  }

  /* حاوية الرسائل: بدون صور طفولية، المستخدم يسار والبوت يمين */
  .chat-row {
    display: flex;
    width: 100%;
    margin: 12px 0;
  }
  .chat-row-user {
    justify-content: flex-start; /* كلام الشخصية في الجهة اليسرى */
  }
  .chat-row-bot {
    justify-content: flex-end; /* كلام البوت في الجهة اليمنى */
  }
  .bubble-user {
    background-color: #1E1E26;
    color: #F9FAFB;
    border: 1px solid #32323E;
    padding: 12px 16px;
    border-radius: 18px 18px 18px 4px;
    max-width: 78%;
    line-height: 1.55;
    word-wrap: break-word;
  }
  .bubble-bot {
    background-color: #141926;
    color: #FFFFFF;
    border: 1px solid #2563EB;
    padding: 12px 16px;
    border-radius: 18px 18px 4px 18px;
    max-width: 78%;
    line-height: 1.55;
    word-wrap: break-word;
  }
  .bot-label {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    font-size: 0.78rem;
    color: #9CA3AF;
    margin-bottom: 4px;
    font-weight: 600;
  }

  /* صندوق الكتابة السفلي */
  div[data-testid="stChatInput"] {
    background-color: #14141A !important;
    border-radius: 28px !important;
    border: 1px solid #3B82F6 !important;
    padding: 4px 16px !important;
  }
  div[data-testid="stChatInput"] textarea {
    color: #FFFFFF !important;
  }
</style>
""",
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### NOX Settings")
    # خانة إدخال مفتاح Gemini API
    api_input = st.text_input(
        "Gemini API Key",
        value=st.session_state.gemini_api_key,
        type="password",
        placeholder="AIzaSy...",
        help="ضع مفتاح Gemini API الخاص بك هنا ليتحدث معك البوت بذكاء حقيقي.",
    )
    if api_input != st.session_state.gemini_api_key:
        st.session_state.gemini_api_key = api_input

    if st.session_state.gemini_api_key:
        st.success("Gemini متصل وجاهز!")
    else:
        st.info("أضف مفتاح API لتفعيل الذكاء الكامل.")

    lang_choice = st.selectbox(
        "Language / ቋንቋ",
