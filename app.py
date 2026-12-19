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
