import os
import random
import tempfile
import streamlit as st
from gtts import gTTS

st.set_page_config(page_title="Nox AI Bot", page_icon="🤖")
st.title("Nox AI Bot")

lang_mode = st.selectbox("ቋንቋ / Language", ["Auto", "አማርኛ", "English"])
user_input = st.text_input("መልእክት ያስገቡ / Type a message:")

en_greetings = [
    "Hi there! How can I help you today?",
    "Hello! Great to see you.",
    "Hey! What's on your mind?",
    "Hi! Ready when you are.",
    "Greetings! How can I assist?",
]

am_greetings = [
    "ሰላም! ዛሬ እንዴት ልረዳህ እችላለሁ?",
    "ሃይ! በማየትህ ደስ ብሎኛል።",
    "ሰላም ና! ምን ላድርግልህ?",
    "ሃይ! ዝግጁ ነኝ፤ ቀጥል።",
    "ሰላምታዬ ይድረስህ! እንዴት ልርዳህ?",
]

def speak(text: str, lang: str):
    tts = gTTS(text=text, lang=lang)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        tts.save(tmp.name)
        audio_path = tmp.name
    st.audio(audio_path, format="audio/mp3")
    if os.path.exists(audio_path):
        try:
            os.remove(audio_path)
        except OSError:
            pass

if user_input:
    cleaned = user_input.strip().lower()
    is_greeting = cleaned in {"hi", "hello", "hey", "ሰላም", "ሃይ", "ሀይ"}

    if lang_mode == "አማርኛ" or (
        lang_mode == "Auto" and any("\u1200" <= ch <= "\u137F" for ch in user_input)
    ):
        reply = random.choice(am_greetings) if is_greeting else "እባክህ 'ሃይ' ወይም 'ሰላም' ብለህ ሞክር።"
        audio_lang = "am"
    else:
        reply = random.choice(en_greetings) if is_greeting else "Try saying 'Hi' or 'Hello'."
        audio_lang = "en"

    st.write(reply)
    speak(reply, audio_lang)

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
