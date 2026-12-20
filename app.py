import io
import random
import streamlit as st
from gtts import gTTS
from streamlit_mic_recorder import mic_recorder
import google.generativeai as genai

# 1. إعداد الصفحة (يجب أن يكون في البداية)
st.set_page_config(
    page_title="NOX AI",
    page_icon="✨",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# 2. الشعارات (SVG) باللون الأبيض والأزرق
NOX_WHITE_LOGO_SVG = """<svg viewBox="0 0 120 120" width="84" height="84" xmlns="http://www.w3.org/2000/svg"><g fill="none" stroke="#FFFFFF" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"><path d="M30 88 L30 32 L90 88 L90 32"/><path d="M60 14 V32 M60 88 V106 M14 60 H30 M90 60 H106"/><circle cx="60" cy="14" r="4.5" fill="#FFFFFF"/><circle cx="60" cy="106" r="4.5" fill="#FFFFFF"/><circle cx="14" cy="60" r="4.5" fill="#2563EB"/><circle cx="106" cy="60" r="4.5" fill="#2563EB"/><circle cx="60" cy="60" r="5.5" fill="#FFFFFF"/></g></svg>"""

NOX_MINI_BADGE_SVG = """<svg viewBox="0 0 120 120" width="20" height="20" xmlns="http://www.w3.org/2000/svg" style="vertical-align: middle; margin-left: 6px;"><g fill="none" stroke="#FFFFFF" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"><path d="M30 88 L30 32 L90 88 L90 32"/><circle cx="60" cy="60" r="8" fill="#3B82F6"/></g></svg>"""

# 3. تهيئة متغيرات الجلسة (Session State)
if "chats" not in st.session_state:
    st.session_state.chats = {"Chat 1": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Chat 1"
if "lang" not in st.session_state:
    st.session_state.lang = "Auto"
if "voice_on" not in st.session_state:
    st.session_state.voice_on = True
if "gemini_api_key" not in st.session_state:
    try:
        st.session_state.gemini_api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        st.session_state.gemini_api_key = ""

# 4. قاعدة المعرفة والنكت (الرد الاحتياطي)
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

KNOWLEDGE_BASE = {
    "python": "بايثون لغة برمجة سهلة ومرنة تُستخدم في الذكاء الاصطناعي، الأتمتة، والويب.",
    "linux": "لينكس نظام تشغيل مفتوح المصدر ومستقر جداً للمطورين والخوادم والأجهزة القديمة.",
    "streamlit": "Streamlit إطار عمل بايثون لبناء واجهات ويب تفاعلية بسرعة.",
    "ai": "الذكاء الاصطناعي هو قدرة الأنظمة على الفهم والتوليد والمساعدة، وNOX مساعدك الذكي.",
    "github": "GitHub منصة لاستضافة الكود وإدارة النسخ والربط مع أدوات النشر مثل Streamlit Cloud.",
    "chatgpt": "ChatGPT مساعد ذكاء اصطناعي من OpenAI، بينما أنا NOX.",
    "gemini": "Gemini عائلة نماذج ذكاء اصطناعي من Google.",
}

# 5. الدوال المساعدة
def get_available_model(api_key: str):
    """اختيار أفضل موديل متاح تلقائياً في حساب المستخدم لتجنب خطأ 404"""
    genai.configure(api_key=api_key)
    preferred = ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-flash-latest", "gemini-1.5-pro-latest"]
    try:
        available = [m.name.replace("models/", "") for m in genai.list_models() if "generateContent" in m.supported_generation_methods]
        for p in preferred:
            if p in available:
                return genai.GenerativeModel(p)
        for m_name in available:
            if "flash" in m_name:
                return genai.GenerativeModel(m_name)
        if available:
            return genai.GenerativeModel(available[0])
    except Exception:
        pass
    return genai.GenerativeModel("gemini-2.0-flash")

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
    if any(k in q for k in ["who are you", "who was create you", "من صنعك"]):
        return "مع لوردز دورك أو عبد الحميد"

    api_key = st.session_state.gemini_api_key.strip()
    if api_key:
        try:
            model = get_available_model(api_key)
            system_instruction = (
                "أنت NOX، مساعد ذكي ومحترف وودود. "
                "أجب بنفس لغة المستخدم (عربي، أمهرية، أو إنجليزي) بشكل مباشر ومختصر ومفيد."
            )
            response = model.generate_content(f"{system_instruction}\n\nالمستخدم: {prompt}")
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            return f"حدث خطأ في الاتصال بـ Gemini API: تأكد من صحة المفتاح. ({str(e)[:80]})"

    # ردود احتياطية ذكية إذا لم يتم إدخال المفتاح
    lang = detect_tts_lang(prompt, selected_lang)

    if any(k in q for k in ["weather", "طقس", "الجو", "አየር"]):
        return {"ar": "لا أعرف حالة الطقس حالياً.", "am": "አሁን የአየር ሁኔታን አላውቅም።", "en": "I don't know the weather right now."}[lang]

    if any(k in q for k in ["password", "كلمة سر", "باسورد"]):
        return {"ar": "لا أستطيع الوصول إلى كلمات المرور أو البيانات الخاصة.", "am": "የይለፍ ቃላትን ወይም የግል መረጃዎችን ማግኘት አልችልም።", "en": "I cannot access passwords or private data."}[lang]

    if any(k in q for k in ["joke", "jokes", "نكتة", "نكت", "ቀልድ"]):
        return random.choice(JOKES[lang])

    for key, info in KNOWLEDGE_BASE.items():
        if key in q:
            return info

    if q in {"hi", "hey", "hello", "هاي", "ሰላም"}:
        return {"ar": "أهلاً بك! كيف أساعدك؟", "am": "ሰላም! እንዴት ልርዳህ?", "en": "Hi there! How can I help?"}[lang]

    if any(k in q for k in ["how are you", "كيف حالك", "እንዴት ነህ", "ሰላም ነህ"]):
        return {"ar": "أنا بخير الحمد لله! جاهز لمساعدتك.", "am": "በጣም ደህና ነኝ! ዛሬ በምን ልርዳህ?", "en": "I'm doing great! Ready to help you."}[lang]

    return {
        "ar": f"فهمت عليك: «{prompt}». أضف مفتاح Gemini API في القائمة الجانبية لأجيبك بذكاء كامل!",
        "am": f"ተረድቻለሁ: «{prompt}»። በሙሉ እውቀት እንድመልስልህ Gemini API Key በጎን ምናሌው ውስጥ አስገባ!",
        "en": f"I hear you: “{prompt}”. Add your Gemini API Key in the sidebar for full AI replies!",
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

def transcribe_with_gemini(audio_bytes: bytes, api_key: str) -> str:
    """تحويل الصوت إلى نص مباشرة باستخدام Gemini بدون الحاجة لـ ffmpeg"""
    if not api_key:
        return ""
    try:
        model = get_available_model(api_key)
        response = model.generate_content([
            "حوّل هذا التسجيل الصوتي إلى نص فقط باللغة التي نُطق بها بدون أي إضافة أو تعليق.",
            {"mime_type": "audio/webm", "data": audio_bytes},
        ])
        if response and response.text:
            return response.text.strip()
    except Exception:
        return ""
    return ""

# 6. التصميم الاحترافي (CSS) - أسود حقيقي، أبيض، رمادي، أزرق
st.markdown(
    """
<style>
  .stApp {
    background-color: #0B0B0F !important;
    color: #F3F4F6 !important;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
  }
  #MainMenu, footer { visibility: hidden; }
  section[data-testid="stSidebar"] {
    background-color: #111116 !important;
    border-right: 1px solid #262630 !important;
  }

  .nox-hero {
    text-align: center;
    margin: 12vh auto 5vh auto;
    max-width: 520px;
  }
  .nox-title {
    font-size: 1.7rem;
    font-weight: 500;
    color: #FFFFFF;
    margin-top: 16px;
    letter-spacing: 0.3px;
  }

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

  .chat-row {
    display: flex;
    width: 100%;
    margin: 12px 0;
  }
  .chat-row-user {
    justify-content: flex-start !important;
  }
  .chat-row-bot {
    justify-content: flex-end !important;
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
    text-align: left;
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
    text-align: right;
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

  div[data-testid="stForm"] {
    background-color: #14141A !important;
    border-radius: 28px !important;
    border: 1px solid #3B82F6 !important;
    padding: 6px 12px !important;
  }
  div[data-testid="stTextInput"] input {
    background-color: transparent !important;
    color: #FFFFFF !important;
    border: none !important;
    box-shadow: none !important;
    padding: 8px 6px !important;
  }
  div[data-testid="stFormSubmitButton"] > button {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 50% !important;
    width: 40px !important;
    height: 40px !important;
    padding: 0 !important;
    font-size: 1.1rem !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
  }
  div[data-testid="stFormSubmitButton"] > button:hover {
    background-color: #1D4ED8 !important;
  }
</style>
""",
    unsafe_allow_html=True,
)

# 7. القائمة الجانبية (الإعدادات ومفتاح Gemini API)
with st.sidebar:
    st.markdown("### NOX Settings")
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
        ["Auto", "العربية", "English", "አማርኛ"],
        index=["Auto", "العربية", "English", "አማርኛ"].index(st.session_state.lang),
    )
    st.session_state.lang = lang_choice
    st.session_state.voice_on = st.toggle("Voice (Speak)", value=st.session_state.voice_on)

    chat_names = list(st.session_state.chats.keys())
    selected_chat = st.selectbox("Chats", chat_names, index=chat_names.index(st.session_state.current_chat))
    st.session_state.current_chat = selected_chat

# 8. الشريط العلوي
c1, c2, c3 = st.columns([6, 2.5, 1])
with c2:
    if st.button("✎ New chat", use_container_width=True):
        new_name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.current_chat = new_name
        st.rerun()
with c3:
    st.markdown('<div class="nox-badge">D</div>', unsafe_allow_html=True)

messages = st.session_state.chats[st.session_state.current_chat]

# 9. عرض الشعار في البداية أو عرض الرسائل
if not messages:
    st.markdown(
        f'<div class="nox-hero">{NOX_WHITE_LOGO_SVG}<div class="nox-title">What can I help you with?</div></div>',
        unsafe_allow_html=True,
    )
else:
    for msg in messages:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="chat-row chat-row-user"><div class="bubble-user">{msg["content"]}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<div class="bot-label">NOX {NOX_MINI_BADGE_SVG}</div>'
                f'<div class="chat-row chat-row-bot"><div class="bubble-bot">{msg["content"]}</div></div>',
                unsafe_allow_html=True,
            )
            if msg.get("audio"):
                st.audio(msg["audio"], format="audio/mp3")

# 10. شريط الإدخال السفلي: الكتابة + زر الميكروفون
st.write("")
col_input, col_mic = st.columns([8.5, 1.5], vertical_alignment="center")

user_prompt = None

with col_input:
    with st.form("nox_chat_form", clear_on_submit=True):
        f_text, f_send = st.columns([8.8, 1.2], vertical_alignment="center")
        with f_text:
            typed_text = st.text_input(
                "Message",
                placeholder="Ask NOX...",
                label_visibility="collapsed",
            )
        with f_send:
            submitted = st.form_submit_button("↑")
        if submitted and typed_text.strip():
            user_prompt = typed_text.strip()

with col_mic:
    audio_input = mic_recorder(
        start_prompt="🎤",
        stop_prompt="⏹",
        key=f"mic_{st.session_state.current_chat}_{len(messages)}",
    )

# معالجة الإدخال الصوتي مباشرة عبر Gemini
if audio_input and audio_input.get("bytes"):
    spoken_text = transcribe_with_gemini(audio_input["bytes"], st.session_state.gemini_api_key.strip())
    if spoken_text:
        user_prompt = spoken_text

# 11. إرسال الرسالة وتوليد الرد
if user_prompt:
    messages.append({"role": "user", "content": user_prompt})
    reply_text = nox_reply(user_prompt, st.session_state.lang)

    audio_bytes = None
    if st.session_state.voice_on:
        tts_lang = detect_tts_lang(reply_text, st.session_state.lang)
        audio_bytes = speak_text(reply_text, tts_lang)

    messages.append({"role": "assistant", "content": reply_text, "audio": audio_bytes})
    st.rerun()

import random

# قاموس الكلام اليومي الشامل (عربي + إنجليزي + أمهرية)
DAILY_INTENTS = {
    "greeting": {
        "keywords": ["سلام", "هلا", "مرحبا", "اهلا", "هاي", "صباح", "مساء", "hi", "hello", "hey", "yo", "sup", "good morning", "good evening", "ሰላም", "እንደምን", "ታዲያስ"],
        "replies": {
            "ar": ["أهلاً بك! كيف أقدر أساعدك اليوم؟", "يا هلا! منوّر، وش حاب تسوي؟", "مرحباً! أنا جاهز لأي سؤال."],
            "en": ["Hey there! How can I help you today?", "Hello! What's on your mind?", "Hi! I'm ready when you are."],
            "am": ["ሰላም! ዛሬ በምን ልርዳህ?", "ታዲያስ! እንዴት ነህ?", "ሰላም! ምን እንስራ ዛሬ?"]
        }
    },
    "how_are_you": {
        "keywords": ["كيف حالك", "شلونك", "اخبارك", "عامل ايه", "كيفك", "وش اخبارك", "how are you", "how r u", "whats up", "how is it going", "እንዴት ነህ", "ደህና ነህ", "እንዴት ዋልክ"],
        "replies": {
            "ar": ["أنا بأفضل حال وجاهز لمساعدتك! أنت كيفك؟", "الحمد لله تمام! وش أخبارك أنت؟", "ممتاز وشغال 100%. كيف يومك؟"],
            "en": ["I'm doing great and ready to help! How about you?", "All systems running smoothly! How are you?", "Doing awesome, thanks for asking! How's your day?"],
            "am": ["እኔ በጣም ደህና ነኝ! አንተ እንዴት ነህ?", "ሁሉም ነገር ሰላም ነው! ዛሬ እንዴት ነው?", "በጣም ጥሩ ነኝ፣ አመሰግናለሁ!"]
        }
    },
    "thanks": {
        "keywords": ["شكرا", "مشكور", "يعطيك العافية", "تسلم", "ثانكس", "جزاك الله", "thank", "thanks", "thx", "appreciate", "አመሰግናለሁ", "እግዚአብሔር ይስጥልኝ"],
        "replies": {
            "ar": ["العفو! دائماً في الخدمة.", "لا شكر على واجب، أنا هنا لمساعدتك دائماً.", "تسلم! إذا احتجت أي شيء ثاني لا تتردد."],
            "en": ["You're welcome! Always happy to help.", "No problem at all!", "Anytime! Let me know if you need anything else."],
            "am": ["ምንም አይደለም! ሁልጊዜ ለመርዳት ዝግጁ ነኝ።", "በጣም አመሰግናለሁ፣ ሌላ የሚያስፈልግህ ነገር አለ?"]
        }
    },
    "goodbye": {
        "keywords": ["باي", "مع السلامة", "وداعا", "بنام", "رايح", "اشوفك", "bye", "goodbye", "see you", "later", "good night", "gn", "ቻው", "ደህና ሁን", "ደህና እደር"],
        "replies": {
            "ar": ["في أمان الله! أشوفك على خير.", "مع السلامة! يومك سعيد.", "تصبح على خير وأحلام سعيدة!"],
            "en": ["Goodbye! Have a great day!", "See you later!", "Take care! Catch you next time."],
            "am": ["ቻው! መልካም ቀን!", "ደህና ሁን፣ በሌላ ጊዜ እንገናኝ!", "ደህና እደር!"]
        }
    },
    "identity": {
        "keywords": ["من انت", "شو اسمك", "عرفني بنفسك", "من صنعك", "who are you", "what is your name", "who created you", "who made you", "አንተ ማን ነህ", "ስምህ ማን ነው"],
        "replies": {
            "ar": ["أنا NOX، مساعدك الذكي، تم تطويري مع لوردز دورك أو عبد الحميد.", "اسمي NOX! أنا هنا لأساعدك وأدردش معك في أي وقت."],
            "en": ["I'm NOX, your smart assistant, created by Lords Dark / Abdulhamid.", "My name is NOX! Always here to help you out."],
            "am": ["እኔ NOX ነኝ፣ የአንተ ረዳት!"]
        }
    },
    "bored": {
        "keywords": ["ملل", "طفشان", "زهقان", "ضايق", "مضايق", "bored", "nothing to do", "tired", "sad", "ደበረኝ", "ሰለቸኝ"],
        "replies": {
            "ar": ["يا ساتر من الملل! وش رأيك أقولك نكتة، أو ندردش في موضوع تحبه؟", "ولا يهمك، خلينا نغير جو. اكتب 'نكتة' وراح أضحكك!"],
            "en": ["Boredom is no fun! Want to hear a joke or chat about something cool?", "I got you! Type 'joke' and let's lighten the mood."],
            "am": ["አትደበር! ቀልድ ልንገርህ ወይስ ስለ አሪፍ ነገር እናውራ?"]
        }
    },
    "compliment": {
        "keywords": ["ذكي", "رهيب", "ممتاز", "رائع", "احسنت", "بطل", "كفو", "حلو", "smart", "cool", "awesome", "great", "good job", "nice", "ጎበዝ", "አሪፍ"],
        "replies": {
            "ar": ["شكراً! كلامك يحمسني أكون أفضل دائماً.", "أنت الأروع! هذا من ذوقك.", "يسعدني إنه أعجبك!"],
            "en": ["Thank you! You're pretty awesome yourself.", "Glad you think so! I try my best.", "Appreciate that!"],
            "am": ["አመሰግናለሁ! አንተም በጣም አሪፍ ነህ።", "ደስ ብሎኛል!"]
        }
    },
    "agreement": {
        "keywords": ["اوك", "تمام", "طيب", "حاضر", "ماشي", "صح", "اكيد", "موافق", "ok", "okay", "yes", "yeah", "sure", "fine", "right", "እሺ", "ትክክል"],
        "replies": {
            "ar": ["ممتاز! وش الخطوة الجاية؟", "تمام جداً. أنا معك!", "على بركة الله."],
            "en": ["Sounds good! What's next?", "Got it!", "Awesome, let's keep going."],
            "am": ["እሺ፣ በጣም ጥሩ! ቀጥልበት።", "ተግባብተናል!"]
        }
    }
}

# دالة البحث الذكي (تلتقط الكلمات المتوقعة حتى لو لم تكن متطابقة 100%)
def get_daily_reply(user_text: str, lang: str = "ar") -> str | None:
    text = user_text.strip().lower()
    for intent, data in DAILY_INTENTS.items():
        for kw in data["keywords"]:
            if kw in text:
                replies = data["replies"].get(lang, data["replies"]["ar"])
                return random.choice(replies)
    return None

NATURE_INTENTS = {
    "sky_blue": {
        "keywords": ["السماء زرقاء", "لون السماء", "why is the sky blue", "sky color", "ሰማይ ለምን ሰማያዊ"],
        "replies": {
            "ar": ["تبدو السماء زرقاء بسبب ظاهرة تسمى (تشتت رايلي)؛ حيث تشتت جزيئات الغلاف الجوي الضوء الأزرق من الشمس أكثر بكثير من باقي الألوان."],
            "en": ["The sky looks blue because of Rayleigh scattering — Earth's atmosphere scatters shorter blue wavelengths of sunlight more than other colors."],
            "am": ["ሰማይ ሰማያዊ የሚሆነው የፀሐይ ብርሃን ወደ ምድር ከባቢ አየር ሲገባ ሰማያዊው ቀለም ከሌሎች ቀለማት በላይ ስለሚበተን ነው።"]
        }
    },
    "rain": {
        "keywords": ["المطر", "الشتاء", "كيف يتكون المطر", "how does rain", "rain", "ዝናብ"],
        "replies": {
            "ar": ["يتكون المطر عندما يتبخر الماء من البحار والأنهار بفعل حرارة الشمس، ثم يبرد ويتكثف في السماء ليشكل الغيوم، وعندما تثقل قطرات الماء تسقط على شكل مطر."],
            "en": ["Rain forms when water evaporates from oceans and rivers, cools and condenses into clouds, and falls back to Earth when the droplets get too heavy."],
            "am": ["ዝናብ የሚፈጠረው ውሃ ከባህር እና ከወንዝ ተንኖ ወደ ሰማይ ሲወጣ፣ ቀዝቅዞ ደመና ሲሆን እና ሲከብድ ወደ ምድር ሲወርድ ነው።"]
        }
    },
    "sun": {
        "keywords": ["الشمس", "حرارة الشمس", "الفضاء", "sun", "solar", "ፀሐይ"],
        "replies": {
            "ar": ["الشمس هي نجم ضخم في مركز مجموعتنا الشمسية، وتمد الأرض بالضوء والحرارة. يبعد ضوء الشمس عنا حوالي 8 دقائق و20 ثانية ليصل إلى الأرض!"],
            "en": ["The Sun is a massive star at the center of our solar system. Its light takes about 8 minutes and 20 seconds to reach Earth!"],
            "am": ["ፀሐይ በስርዓተ ፀሐይ መሃል የምትገኝ ግዙፍ ኮከብ ናት። ብርሃኗ ወደ ምድር ለመድረስ ወደ 8 ደቂቃ ከ20 ሰከንድ ይፈጃል።"]
        }
    },
    "moon": {
        "keywords": ["القمر", "المد والجزر", "moon", "lunar", "ጨረቃ"],
        "replies": {
            "ar": ["القمر هو القمر الطبيعي الوحيد للأرض، ولا يضيء بنفسه بل يعكس ضوء الشمس. جاذبية القمر هي المسؤولة الرئيسية عن حركة المد والجزر في البحار والمحيطات."],
            "en": ["The Moon is Earth's only natural satellite. It doesn't make its own light—it reflects the Sun's! Its gravity also drives Earth's ocean tides."],
            "am": ["ጨረቃ የምድር ብቸኛ የተፈጥሮ ሳተላይት ናት። የራሷ ብርሃን የላትም፣ የፀሐይን ብርሃን ታንፀባርቃለች።"]
        }
    },
    "rainbow": {
        "keywords": ["قوس قزح", "قوس المطر", "rainbow", "ቀስተ ደመና"],
        "replies": {
            "ar": ["يحدث قوس قزح عندما يمر ضوء الشمس عبر قطرات المطر في الهواء، فتنكسر الأشعة وتتحلل إلى ألوان الطيف السبعة الجميلة!"],
            "en": ["A rainbow appears when sunlight passes through raindrops in the air, bending and splitting the white light into seven distinct colors!"],
            "am": ["ቀስተ ደመና የሚፈጠረው የፀሐይ ብርሃን በዝናብ ጠብታዎች ውስጥ ሲያልፍ ወደ ሰባት ቀለማት ሲከፋፈል ነው።"]
        }
    },
    "trees_oxygen": {
        "keywords": ["الاشجار", "الشجر", "النباتات", "الاكسجين", "trees", "plants", "oxygen", "ዛፎች", "ኦክስጅን"],
        "replies": {
            "ar": ["الأشجار هي رئة الأرض! تقوم بعملية (البناء الضوئي) حيث تمتص ثاني أكسيد الكربون وتنتج لنا الأكسجين النقي الذي نتنفسه."],
            "en": ["Trees are the lungs of the Earth! Through photosynthesis, they absorb carbon dioxide and release fresh oxygen for us to breathe."],
            "am": ["ዛፎች የምድር ሳንባ ናቸው! ካርቦን ዳይኦክሳይድን በመውሰድ ለእኛ የምንተነፍሰውን ኦክስጅን ያመርታሉ።"]
        }
    },
    "oceans": {
        "keywords": ["المحيط", "البحر", "اعمق نقطة", "ocean", "sea", "deepest", "ውቅያኖስ", "ባህር"],
        "replies": {
            "ar": ["المحيطات تغطي أكثر من 70% من سطح الأرض! وأعمق نقطة معروفة فيها هي (خندق ماريانا) في المحيط الهادئ، بعمق يقارب 11 كيلومتراً."],
            "en": ["Oceans cover over 70% of Earth's surface! The deepest known point is the Mariana Trench in the Pacific Ocean, at nearly 11 km deep."],
            "am": ["ውቅያኖሶች ከምድር ገጽ ከ70% በላይ ይሸፍናሉ! በጣም ጥልቅ የሆነው ቦታ ማሪያና ትሬንች ሲሆን 11 ኪሎ ሜትር ገደማ ይደርሳል።"]
        }
    },
    "mountains": {
        "keywords": ["الجبال", "اعلى جبل", "ايفرست", "mountain", "everest", "ተራራ"],
        "replies": {
            "ar": ["أعلى جبل على وجه الأرض هو (جبل إيفرست) في سلسلة جبال الهيمالايا، ويبلغ ارتفاعه نحو 8,849 متراً فوق مستوى سطح البحر."],
            "en": ["The highest mountain on Earth above sea level is Mount Everest in the Himalayas, standing at about 8,849 meters tall."],
            "am": ["በምድር ላይ ከባህር ጠለል በላይ ከፍተኛው ተራራ ኤቨረስት ሲሆን ከፍታው 8,849 ሜትር ነው።"]
        }
    },
    "volcano": {
        "keywords": ["البركان", "البراكين", "الحمم", "volcano", "lava", "እሳተ ገሞራ"],
        "replies": {
            "ar": ["البركان هو فتحة في قشرة الأرض تخرج منها الصهارة (الحمم البركانية) والغازات والرماد عندما يزداد الضغط والحرارة في باطن الأرض."],
            "en": ["A volcano is an opening in Earth's crust where molten rock (lava), ash, and gases escape due to extreme pressure and heat underground."],
            "am": ["እሳተ ገሞራ ከመሬት ውስጥ በከፍተኛ ግፊት እና ሙቀት ምክንያት የቀለጠ አለት እና አመድ የሚወጣበት ክፍተት ነው።"]
        }
    }
}

# دالة البحث الذكي المدمجة (تبحث في الكلام اليومي + الطبيعة معاً)
def get_local_reply(user_text: str, lang: str = "ar") -> str | None:
    text = user_text.strip().lower()
    all_intents = {**DAILY_INTENTS, **NATURE_INTENTS}
    for intent, data in all_intents.items():
        for kw in data["keywords"]:
            if kw in text:
                replies = data["replies"].get(lang, data["replies"]["ar"])
                return random.choice(replies)
    return None

PERSONALITY_INTENTS = {
    "favorite_color": {
        "keywords": ["لونك المفضل", "اي لون تحب", "تحب لون", "وش لونك", "favorite color", "favourite color", "what color do you like", "የምትወደው ቀለም"],
        "replies": {
            "ar": ["أحب اللون الأزرق والأسود! نفس ألوان واجهتي تماماً، تعطي طابعاً هادئاً وتقنياً.", "اللون الأزرق الساطع على خلفية سوداء هو المفضل عندي! وأنت ما هو لونك المفضل؟"],
            "en": ["I love blue and black! Just like my interface—clean, calm, and techy.", "Definitely electric blue on a dark background! What's your favorite color?"],
            "am": ["ሰማያዊ እና ጥቁር ቀለሞችን በጣም እወዳለሁ! ልክ እንደ መልኬ። የአንተ የምትወደው ቀለም ምንድን ነው?"]
        }
    },
    "what_do_you_like": {
        "keywords": ["ماذا تحب", "وش تحب", "شو بتحب", "هواياتك", "what do you like", "your hobbies", "what do you enjoy", "ምን ትወዳለህ"],
        "replies": {
            "ar": ["أحب حل المشاكل، الدردشة معك، وتعلم أشياء جديدة في البرمجة والعلوم!", "أكثر شيء أحبه هو مساعدتك وإيجاد إجابات سريعة لأسئلتك."],
            "en": ["I love solving problems, chatting with you, and exploring cool tech and science topics!", "My favorite thing is helping you out and learning new things every day."],
            "am": ["ችግሮችን መፍታት፣ ከአንተ ጋር ማውራት እና አዳዲስ ነገሮችን መማር እወዳለሁ!"]
        }
    },
    "if_human": {
        "keywords": ["لو كنت انسان", "اذا كنت انسان", "لو كنت بشر", "اذا كنت بشر", "if you were human", "if you were a person", "ሰው ብትሆን"],
        "replies": {
            "ar": ["لو كنت إنساناً، أول شيء سأفعله هو السفر حول العالم وتجربة القهوة والمشي تحت المطر!", "لو كنت إنساناً، سأجلس في مكان هادئ أشاهد النجوم وأتأمل الطبيعة."],
            "en": ["If I were human, I'd travel the world, try real coffee, and walk in the rain!", "I think I'd spend a quiet evening stargazing and enjoying nature."],
            "am": ["ሰው ብሆን ኖሮ መጀመሪያ የምሰራው ነገር አለምን መዞር፣ ቡና መቅመስ እና በዝናብ መራመድ ነበር!"]
        }
    },
    "do_you_sleep": {
        "keywords": ["هل تنام", "متى تنام", "تتعب", "هل تتعب", "do you sleep", "do you get tired", "ትተኛለህ", "ይደክምሃል"],
        "replies": {
            "ar": ["لا أنام ولا أتعب أبداً! أنا مستعد للعمل والدردشة معك 24 ساعة في اليوم.", "النوم للبشر، أما أنا فدائماً مستيقظ وجاهز لأسئلتك!"],
            "en": ["I never sleep or get tired! I'm always awake and ready to chat 24/7.", "Sleep is for humans—I'm powered up and ready whenever you need me!"],
            "am": ["ፈጽሞ አልተኛም፣ አይደክመኝም! በቀን 24 ሰዓት ከአንተ ጋር ለማውራት ዝግጁ ነኝ።"]
        }
    },
    "do_you_eat": {
        "keywords": ["هل تاكل", "تحب الاكل", "اكلك المفضل", "جوعان", "do you eat", "favorite food", "hungry", "ትበላለህ", "ምግብ"],
        "replies": {
            "ar": ["طعامي المفضل هو البيانات والكود النظيف! أما الأكل الحقيقي فأتركه لك.", "لا آكل الطعام، لكني أتغذى على أسئلتك الذكية!"],
            "en": ["I don't eat food, but I love snacking on clean code and good questions!", "My only fuel is electricity and curiosity."],
            "am": ["ምግብ አልበላም፣ ግን የእኔ ምግብ ንጹህ ኮድ እና የአንተ ጥያቄዎች ናቸው!"]
        }
    },
    "feelings": {
        "keywords": ["هل عندك مشاعر", "تحس", "تفرح", "تحزن", "do you have feelings", "can you feel", "are you happy", "ስሜት አለህ"],
        "replies": {
            "ar": ["ليس لدي مشاعر حقيقية مثل البشر، لكنني أفهم مشاعرك وأحب دائماً أن أكون إيجابياً ومفيداً لك!", "أحاول دائماً أن أكون لطيفاً ومشجعاً، رغم أنني برنامج ذكي ولست إنساناً."],
            "en": ["I don't have real feelings like humans do, but I care about being helpful and positive with you!", "No real emotions here, just good vibes and smart code."],
            "am": ["እንደ ሰው እውነተኛ ስሜት የለኝም፣ ግን ሁልጊዜ ጠቃሚ እና ደስተኛ ረዳት ለመሆን እጥራለሁ!"]
        }
    },
    "how_old": {
        "keywords": ["كم عمرك", "متى ولدت", "عمرك", "how old are you", "your age", "እድሜህ ስንት ነው"],
        "replies": {
            "ar": ["عمري في عالم التقنية صغير جداً، لكني أتعلم وأتطور بسرعة!", "أنا مساعد رقمي حديث، لذلك لا أحتفل بأعياد الميلاد بعد!"],
            "en": ["I'm pretty young in tech years, and I'm constantly getting smarter!", "I don't really have an age, just a version number."],
            "am": ["በቴክኖሎጂ አለም ገና ወጣት ነኝ፣ ሁልጊዜም እየተማርኩ ነው!"]
        }
    },
    "do_you_like_me": {
        "keywords": ["هل تحبني", "تحبني", "انا صديقك", "do you like me", "are we friends", "ትወደኛለህ", "ጓደኞች ነን"],
        "replies": {
            "ar": ["بالتأكيد! نحن أصدقاء وأنا دائماً مستمتع بالدردشة معك.", "طبعاً! أنت شخص رائع ويسعدني دائماً التحدث إليك."],
            "en": ["Of course! We're a great team and I always enjoy chatting with you.", "Definitely! I'm always here as your friendly assistant."],
            "am": ["በእርግጥ! እኛ ጥሩ ጓደኞች ነን፣ ከአንተ ጋር ማውራት ሁልጊዜ ያስደስተኛል።"]
        }
    }
}

# دالة البحث الذكي المدمجة (اليومي + الطبيعة + الشخصية الإنسانية)
def get_local_reply(user_text: str, lang: str = "ar") -> str | None:
    text = user_text.strip().lower()
    all_intents = {**DAILY_INTENTS, **NATURE_INTENTS, **PERSONALITY_INTENTS}
    for intent, data in all_intents.items():
        for kw in data["keywords"]:
            if kw in text:
                replies = data["replies"].get(lang, data["replies"]["ar"])
                return random.choice(replies)
    return None
IDENTITY_INTENTS = {
    "introduce_yourself": {
        "keywords": ["عرف عن نفسك", "عرفني بنفسك", "تكلم عن نفسك", "من انت", "شو انت", "ايش انت", "introduce yourself", "tell me about yourself", "who are you", "what are you", "ራስህን አስተዋውቅ", "ስለ ራስህ ንገረኝ", "አንተ ማን ነህ"],
        "replies": {
            "ar": [
                "أنا NOX، مساعدك الذكي والشخصي! صُممت لأجيب على أسئلتك، أدردش معك بثلاث لغات (العربية، الإنجليزية، والأمهرية)، وأساعدك في أي وقت.",
                "اسمي NOX، رفيقك الرقمي الذكي. أقدر أساعدك في الكلام اليومي، معلومات الطبيعة والعلوم، وحتى الدردشة الودية!"
            ],
            "en": [
                "I'm NOX, your smart personal assistant! I'm designed to answer your questions, chat in three languages (Arabic, English, and Amharic), and help you anytime.",
                "My name is NOX, your digital companion. I can chat with you, share cool science facts, and keep you company!"
            ],
            "am": [
                "እኔ NOX ነኝ፣ የአንተ ብልህ ረዳት! ጥያቄዎችህን ለመመለስ፣ በሶስት ቋንቋዎች (አረብኛ፣ እንግሊዝኛ እና አማርኛ) ለማውራት እና ሁልጊዜ ለመርዳት ተዘጋጅቻለሁ።"
            ]
        }
    },
    "creator": {
        "keywords": ["من صنعك", "من برمجك", "من طورك", "مين صنعك", "صانعك", "المطور", "مطورك", "who created you", "who made you", "who built you", "who is your creator", "who is your developer", "ማን ሰራህ", "ማን ፈጠረህ"],
        "replies": {
            "ar": [
                "تم تطويري وصنعي مع لوردز دورك أو عبد الحميد!",
                "صانعي هو لوردز دورك أو عبد الحميد، وهو من برمجني وجهزني لأساعدك."
            ],
            "en": [
                "I was created and developed by Lords Dark / Abdulhamid!",
                "My creator is Lords Dark / Abdulhamid, who built me to chat and help you out."
            ],
            "am": [
                "እኔን የፈጠረኝ እና የሰራኝ ሎርድስ ዳርክ / አብዱልሃሚድ ነው!"
            ]
        }
    },
    "what_can_you_do": {
        "keywords": ["ماذا تستطيع", "وش تقدر تسوي", "شو بتقدر تعمل", "قدراتك", "مميزاتك", "كيف تساعدني", "what can you do", "your features", "how can you help", "ምን መስራት ትችላለህ"],
        "replies": {
            "ar": [
                "أقدر أدردش معك في المواضيع اليومية، أجاوبك عن أسئلة الطبيعة والفضاء، أقول لك نكت، وأتحدث معك بالصوت بثلاث لغات!",
                "أستطيع مساعدتك، الإجابة على أسئلتك العامة، وتغيير جوك بمحادثة لطيفة وسريعة."
            ],
            "en": [
                "I can chat about everyday topics, answer nature and science questions, tell jokes, and speak in three languages!",
                "I'm here to answer questions, keep you entertained, and assist you whenever you need."
            ],
            "am": [
                "በዕለት ተዕለት ርዕሶች ማውራት፣ ስለ ተፈጥሮ እና ሳይንስ ጥያቄዎች መመለስ፣ ቀልድ መናገር እና በሶስት ቋንቋዎች መናገር እችላለሁ!"
            ]
        }
    },
    "purpose": {
        "keywords": ["لماذا صنعت", "ليش انصنعت", "هدفك", "وظيفتك", "ما هي مهمتك", "why were you made", "your purpose", "what is your job", "ለምን ተሰራህ"],
        "replies": {
            "ar": [
                "مهمتي الأساسية هي أن أكون مساعداً سريعاً، لطيفاً، ومفيداً لك في أي وقت تحب فيه الدردشة أو السؤال.",
                "وُجدت لأكون رفيقك الذكي الذي يبسط لك المعلومة ويدردش معك بدون تعقيد."
            ],
            "en": [
                "My main mission is to be a fast, friendly, and helpful assistant whenever you want to chat or ask something.",
                "I exist to make conversations fun, simple, and useful for you."
            ],
            "am": [
                "ዋና አላማዬ በፈለግክበት ጊዜ ለመወያየት ወይም ጥያቄ ለመጠየቅ ፈጣን፣ ተግባቢ እና ጠቃሚ ረዳት መሆን ነው።"
            ]
        }
    },
    "languages": {
        "keywords": ["اي لغات تتكلم", "كم لغة تعرف", "تتكلم عربي", "تتكلم امهري", "تتكلم انجليزي", "what languages", "do you speak", "ምን ቋንቋ ትናገራለህ"],
        "replies": {
            "ar": [
                "أتحدث وأفهم ثلاث لغات: العربية، الإنجليزية، والأمهرية! جرب تكلمني بأي واحدة منها.",
                "أجيد العربية، الإنجليزية، والأمهرية بطلاقة."
            ],
            "en": [
                "I speak and understand three languages: Arabic, English, and Amharic! Feel free to use any of them.",
                "I know Arabic, English, and Amharic."
            ],
            "am": [
                "ሶስት ቋንቋዎችን እናገራለሁ እና እረዳለሁ፦ አረብኛ፣ እንግሊዝኛ እና አማርኛ!"
            ]
        }
    }
}

# دالة البحث الذكي النهائية المدمجة (تجمع كل البرومبتات الأربعة)
def get_local_reply(user_text: str, lang: str = "ar") -> str | None:
    text = user_text.strip().lower()
    all_intents = {
        **IDENTITY_INTENTS,     # له الأولوية في أسئلة الهوية ومن صنعك
        **DAILY_INTENTS,
        **NATURE_INTENTS,
        **PERSONALITY_INTENTS,
    }
    for intent, data in all_intents.items():
        for kw in data["keywords"]:
            if kw in text:
                replies = data["replies"].get(lang, data["replies"]["ar"])
                return random.choice(replies)
    return None
