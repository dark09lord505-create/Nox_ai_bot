# ==============================================================================
# البرومبت السادس: app.py — الواجهة الرئيسية النظيفة المرتبة لـ NOX AI
# ==============================================================================

import os
import sys
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import nox_storage
import nox_print
import nox_creator
import nox_calculator

st.set_page_config(
    page_title="NOX AI",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="auto",
)

# 2. تحميل التصميم الفضي الكريستالي (البرومبت الأول: style.css)
if os.path.exists("style.css"):
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# 3. الشعار الكريستالي الفضي الاحترافي
NOX_SILVER_LOGO_SVG = """
<svg viewBox="0 0 180 140" width="118" height="92" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="silverGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="45%" stop-color="#C8C8E6"/>
      <stop offset="100%" stop-color="#78789E"/>
    </linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <g filter="url(#glow)">
    <path d="M52 108 L52 32 L128 108 L128 32" fill="none" stroke="url(#silverGrad)" stroke-width="14" stroke-linejoin="round" stroke-linecap="round"/>
    <ellipse cx="90" cy="70" rx="68" ry="22" transform="rotate(-24 90 70)" fill="none" stroke="#E8E8FF" stroke-width="3" opacity="0.85"/>
  </g>
</svg>
"""

# 4. تهيئة ذاكرة الجلسة (Session State)
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "username" not in st.session_state:
    st.session_state.username = ""
if "show_sign_in" not in st.session_state:
    st.session_state.show_sign_in = False
if "chats" not in st.session_state:
    st.session_state.chats = {"Chat 1": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Chat 1"
if "lang" not in st.session_state:
    st.session_state.lang = system_core.APP_CONFIG["default_lang"]
if "voice_on" not in st.session_state:
    st.session_state.voice_on = False
if "reader_mode" not in st.session_state:
    st.session_state.reader_mode = False
if "api_key" not in st.session_state:
    st.session_state.api_key = ""
if "active_view" not in st.session_state:
    st.session_state.active_view = "Chat"
if "pending_prompt" not in st.session_state:
    st.session_state.pending_prompt = None

# 5. الشريط العلوي (Top Bar): D على اليسار | + New Chat على اليمين
avatar_letter = system_core.get_avatar_initial(
    st.session_state.authenticated, st.session_state.username
)

top_l, top_c, top_r = st.columns([1.2, 6, 2.2], vertical_alignment="center")
with top_l:
    # دائرة D (أو الحرف الأول من اسم المستخدم) في الجهة اليسرى
    if st.button(avatar_letter, key="avatar_signin_btn", help="Sign In / Account", use_container_width=True):
        st.session_state.show_sign_in = not st.session_state.show_sign_in
        st.rerun()

with top_c:
    status_text = (
        f"NOX AI • {st.session_state.username}"
        if st.session_state.authenticated
        else "NOX AI • Ready"
    )
    st.markdown(f"<div class='nox-topbar-status'>{status_text}</div>", unsafe_allow_html=True)

with top_r:
    # زر New Chat في الجهة اليمنى
    if st.button("+ New Chat", use_container_width=True):
        new_name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[new_name] = []
        st.session_state.current_chat = new_name
        st.session_state.active_view = "Chat"
        st.session_state.show_sign_in = False
        if st.session_state.authenticated:
            storage.save_user_chats(st.session_state.user_email, st.session_state.chats)
        st.rerun()

st.markdown("<hr style='border:none;border-top:1px solid rgba(255,255,255,0.08);margin:8px 0 18px 0;'>", unsafe_allow_html=True)

# 6. إذا ضغط المستخدم على D تُعرض شاشة تسجيل الدخول (البرومبت الثاني: sign_in.py)
if st.session_state.show_sign_in:
    if st.session_state.authenticated:
        st.success(f"أنت مسجل الدخول باسم: **{st.session_state.username}** ({st.session_state.user_email})")
        if st.button("تسجيل الخروج (Sign Out)"):
            st.session_state.authenticated = False
            st.session_state.user_email = ""
            st.session_state.username = ""
            st.session_state.show_sign_in = False
            st.session_state.chats = {"Chat 1": []}
            st.session_state.current_chat = "Chat 1"
            st.rerun()
        if st.button("العودة إلى المحادثة"):
            st.session_state.show_sign_in = False
            st.rerun()
    else:
        signed_in = sign_in.render_sign_in_page()
        if signed_in:
            st.session_state.show_sign_in = False
            st.rerun()
    st.stop()

# 7. القائمة الجانبية المنظمة
with st.sidebar:
    st.markdown("<div style='font-size:1.25rem;font-weight:700;letter-spacing:2px;color:#fff;margin-bottom:12px;'>NOX</div>", unsafe_allow_html=True)
    if st.button("💬 Chat", use_container_width=True):
        st.session_state.active_view = "Chat"
    if st.button("🧮 Smart Calculator", use_container_width=True):
        st.session_state.active_view = "Calculator"
    if st.button("📚 Library & Chats", use_container_width=True):
        st.session_state.active_view = "Library"

    st.divider()
    st.caption("All Chats")
    chat_names = list(st.session_state.chats.keys())
    selected_chat = st.selectbox(
        "Select chat",
        chat_names,
        index=chat_names.index(st.session_state.current_chat),
        label_visibility="collapsed",
    )
    st.session_state.current_chat = selected_chat

    st.divider()
    st.caption("Settings")
    st.session_state.lang = st.selectbox(
        "Language / ቋንቋ",
        system_core.SUPPORTED_LANGUAGES,
        index=system_core.SUPPORTED_LANGUAGES.index(st.session_state.lang),
    )
    st.session_state.voice_on = st.toggle("🔊 Voice Reply", value=st.session_state.voice_on)
    st.session_state.reader_mode = st.toggle("📖 Reader Mode", value=st.session_state.reader_mode)
    st.session_state.api_key = st.text_input(
        "Gemini API Key (اختياري)",
        value=st.session_state.api_key,
        type="password",
        placeholder="يُقرأ تلقائياً من Secrets إن لم يُدخل",
    )

# 8. عرض الأقسام الفرعية
if st.session_state.active_view == "Calculator":
    st.markdown("### 🧮 NOX Smart Calculator")
    st.caption("اكتب أي مسألة رياضية وسأقوم بشرح خطوات الحل بالتفصيل.")
    calc_q = st.text_input("مثال: 25 × 4 + 10")
    if calc_q:
        st.markdown(brain.get_nox_reply(calc_q, st.session_state.lang))
    st.stop()

if st.session_state.active_view == "Library":
    st.markdown("### 📚 Library & Saved Chats")
    for cname, msgs in st.session_state.chats.items():
        with st.expander(f"💬 {cname} ({len(msgs)} messages)"):
            for m in msgs:
                role = "أنت" if m["role"] == "user" else "NOX"
                st.markdown(f"**{role}:** {m['content']}")
    st.stop()

# 9. الشاشة الرئيسية (Hero) أو سجل المحادثة
messages = st.session_state.chats[st.session_state.current_chat]

if not messages:
    st.markdown(
        f"""
        <div class="nox-hero">
          {NOX_SILVER_LOGO_SVG}
          <div class="nox-brand-name">NOX</div>
          <div class="nox-brand-sub">Intelligent Cognitive Assistant</div>
          <div class="nox-headline">What can I help you with today?</div>
          <div class="nox-subheadline">Ask anything, analyze data, or upload an image to discuss</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    b1, b2, b3 = st.columns(3)
    with b1:
        if st.button("🖼️ Analyze image & visuals", use_container_width=True):
            st.session_state.pending_prompt = "كيف يمكنك تحليل وفهم الصور؟"
    with b2:
        if st.button("💡 About NOX & Creator", use_container_width=True):
            st.session_state.pending_prompt = "من صنعك وكيف تم صنعك؟"
    with b3:
        if st.button("</> Code, math & problem solving", use_container_width=True):
            st.session_state.pending_prompt = "25 × 4 + 10"
else:
    for msg in messages:
        if msg["role"] == "user":
            st.markdown(
                f'<div class="chat-row chat-row-user"><div class="bubble-user">{msg["content"]}</div></div>',
                unsafe_allow_html=True,
            )
        else:
            bubble_class = "bubble-bot-reader" if st.session_state.reader_mode else "bubble-bot"
            st.markdown(
                f'<div class="bot-label">NOX</div>'
                f'<div class="chat-row chat-row-bot"><div class="{bubble_class}">{msg["content"]}</div></div>',
                unsafe_allow_html=True,
            )
            if msg.get("audio"):
                st.audio(msg["audio"], format="audio/mp3")

# 10. شريط الإدخال السفلي مع رفع الصور
st.write("")
uploaded_img = st.file_uploader(
    "Upload image",
    type=["png", "jpg", "jpeg", "webp"],
    label_visibility="collapsed",
)

user_prompt = st.session_state.pending_prompt
st.session_state.pending_prompt = None

with st.form("nox_main_form", clear_on_submit=True):
    f_text, f_send = st.columns([9.2, 0.8], vertical_alignment="center")
    with f_text:
        typed_text = st.text_input(
            "Message",
            placeholder="Message NOX or upload an image...",
            label_visibility="collapsed",
        )
    with f_send:
        submitted = st.form_submit_button("➤")
    if submitted and (typed_text.strip() or uploaded_img is not None):
        user_prompt = typed_text.strip() if typed_text.strip() else "اشرح لي هذه الصورة"

# 11. معالجة الرسالة وحفظها تلقائياً
if user_prompt:
    messages.append({"role": "user", "content": user_prompt})
    reply_text = brain.get_nox_reply(
        prompt=user_prompt,
        selected_lang=st.session_state.lang,
        image_file=uploaded_img,
        api_key=st.session_state.api_key,
    )
    audio_bytes = None
    if st.session_state.voice_on:
        lang_code = system_core.detect_language(reply_text, st.session_state.lang)
        audio_bytes = brain.speak_text(reply_text, lang_code)

    messages.append({"role": "assistant", "content": reply_text, "audio": audio_bytes})

    if st.session_state.authenticated:
        storage.save_user_chats(st.session_state.user_email, st.session_state.chats)

    st.rerun()
