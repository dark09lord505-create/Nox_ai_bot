import os
import io
import re
import random
import hashlib
import json
from datetime import datetime
import streamlit as st

try:
    from gtts import gTTS
    HAS_GTTS = True
except Exception:
    HAS_GTTS = False

try:
    import google.generativeai as genai
    HAS_GENAI = True
except Exception:
    HAS_GENAI = False

st.set_page_config(
    page_title="NOX AI",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="auto",
)

NOX_CRYSTAL_LOGO_SVG = """
<svg viewBox="0 0 180 140" width="128" height="100" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="noxMetal" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="45%" stop-color="#c9cbe8"/>
      <stop offset="100%" stop-color="#7c7fa8"/>
    </linearGradient>
    <filter id="noxGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>
  <g filter="url(#noxGlow)">
    <polygon points="56,22 76,22 118,86 118,22 134,22 134,116 114,116 72,52 72,116 56,116"
             fill="url(#noxMetal)" stroke="#eef0ff" stroke-width="1.5"/>
    <ellipse cx="94" cy="70" rx="64" ry="20" transform="rotate(-24 94 70)"
             fill="none" stroke="url(#noxMetal)" stroke-width="3.2" opacity="0.9"/>
  </g>
</svg>
"""

CRYSTAL_CSS = """
<style>
  .stApp {
    background: radial-gradient(circle at 50% 24%, #252631 0%, #121319 52%, #0b0c10 100%) !important;
    color: #f4f5f8 !important;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
  }
  #MainMenu, footer { visibility: hidden; }
  section[data-testid="stSidebar"] {
    background-color: #0e0f14 !important;
    border-right: 1px solid rgba(255,255,255,0.08) !important;
  }
  .nox-header-divider {
    border-bottom: 1px solid rgba(255,255,255,0.12);
    margin: 6px 0 18px 0;
  }
  .nox-status-pill {
    text-align: center;
    color: rgba(244,245,248,0.72);
    font-size: 0.9rem;
    padding-top: 8px;
  }
  .nox-avatar-circle {
    width: 42px; height: 42px; border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, #3a3c4d, #171820);
    border: 1.5px solid rgba(220,224,255,0.55);
    box-shadow: 0 0 14px rgba(190,196,255,0.22);
    color: #ffffff; font-weight: 700; font-size: 1rem;
    display: flex; align-items: center; justify-content: center;
    margin-left: auto;
  }
  /* إجبار زر الأفاتار العلوي على أن يكون دائرياً حقيقياً في مكانه */
  button[data-testid="stBaseButton-secondary"][aria-label],
  .nox-avatar-slot div.stButton > button {
    width: 42px !important;
    height: 42px !important;
    min-width: 42px !important;
    border-radius: 999px !important;
    padding: 0 !important;
    margin-left: auto !important;
    background: radial-gradient(circle at 30% 30%, #3b3d4f, #16171f) !important;
    border: 1.5px solid rgba(225, 228, 255, 0.55) !important;
    box-shadow: 0 0 16px rgba(190, 196, 255, 0.22) !important;
    font-weight: 700 !important;
  }
  /* زر + New Chat واقعي ومتناسق في الشريط العلوي */
  .nox-newchat-slot div.stButton > button {
    border-radius: 12px !important;
    padding: 8px 14px !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    background: rgba(32, 34, 44, 0.92) !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    white-space: nowrap !important;
  }
  .nox-hero-wrap {
    text-align: center;
    max-width: 780px;
    margin: 2.5vh auto 2vh auto;
  }
  .nox-wordmark {
    font-size: 2.6rem;
    font-weight: 800;
    letter-spacing: 8px;
    margin-top: -6px;
    background: linear-gradient(180deg, #ffffff 0%, #cfd2f0 55%, #8d91b8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .nox-submark {
    font-size: 0.78rem;
    letter-spacing: 3px;
    color: rgba(255,255,255,0.55);
    text-transform: uppercase;
    margin-bottom: 22px;
  }
  .nox-main-title {
    font-size: 1.85rem;
    font-weight: 600;
    color: #ffffff;
    margin-bottom: 6px;
  }
  .nox-sub-title {
    font-size: 0.98rem;
    color: rgba(255,255,255,0.62);
    margin-bottom: 26px;
  }
  div.stButton > button {
    background: linear-gradient(180deg, rgba(44,46,58,0.88) 0%, rgba(24,25,33,0.95) 100%) !important;
    color: #f3f4f8 !important;
    border: 1px solid rgba(255,255,255,0.16) !important;
    border-radius: 14px !important;
    padding: 10px 16px !important;
    box-shadow: 0 6px 18px rgba(0,0,0,0.35) !important;
  }
  div.stButton > button:hover {
    border-color: rgba(215,220,255,0.55) !important;
  }
  /* شريط رفع الصور والملفات الموحد فوق خانة الكتابة */
  .nox-upload-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin: 0 auto 8px auto;
    padding: 4px 10px;
    border-radius: 14px;
    background: rgba(24, 25, 33, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.09);
  }
  /* صندوق إدخال واقعي يشبه التطبيقات الحديثة */
  div[data-testid="stForm"] {
    background: linear-gradient(180deg, rgba(34,36,46,0.95), rgba(19,20,27,0.98)) !important;
    border-radius: 22px !important;
    border: 1px solid rgba(255,255,255,0.16) !important;
    padding: 8px 14px !important;
    box-shadow: 0 12px 34px rgba(0,0,0,0.5) !important;
  }
  div[data-testid="stTextInput"] input {
    background: transparent !important;
    color: #ffffff !important;
    border: none !important;
    box-shadow: none !important;
    font-size: 0.98rem !important;
  }
  div[data-testid="stFormSubmitButton"] > button {
    background: linear-gradient(135deg, #d8dcf8 0%, #8e93ba 100%) !important;
    color: #101117 !important;
    font-weight: 800 !important;
    border: none !important;
    border-radius: 50% !important;
    width: 40px !important;
    height: 40px !important;
    padding: 0 !important;
  }

  /* تنسيق المحادثات: الإنسان في اليمين والروبوت في اليسار */
  .nox-msg-row-user {
    display: flex;
    justify-content: flex-end;
    align-items: flex-start;
    gap: 10px;
    margin: 12px 0;
  }
  .nox-msg-row-bot {
    display: flex;
    justify-content: flex-start;
    align-items: flex-start;
    gap: 10px;
    margin: 14px 0;
  }
  .nox-avatar-human {
    width: 34px;
    height: 34px;
    border-radius: 999px;
    background: linear-gradient(145deg, #2b2e3b, #171922);
    border: 1px solid rgba(255, 255, 255, 0.22);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    flex-shrink: 0;
  }
  .nox-avatar-bot-n {
    width: 36px;
    height: 36px;
    border-radius: 999px;
    background: linear-gradient(145deg, #ff9d42, #c95b10);
    border: 1.5px solid rgba(255, 224, 185, 0.75);
    box-shadow: 0 0 16px rgba(255, 145, 55, 0.35);
    color: #ffffff;
    font-weight: 900;
    font-size: 1.05rem;
    letter-spacing: 0.5px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .nox-bubble-user {
    max-width: 78%;
    background: linear-gradient(160deg, rgba(44, 47, 62, 0.92), rgba(26, 28, 38, 0.96));
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 18px 18px 4px 18px;
    padding: 12px 16px;
    color: #eef0f7;
    font-size: 0.98rem;
    line-height: 1.65;
    text-align: right;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
  }
  .nox-bubble-bot {
    max-width: 82%;
    background: linear-gradient(155deg, rgba(35, 34, 48, 0.95), rgba(17, 18, 26, 0.98));
    border: 1px solid rgba(255, 166, 92, 0.35);
    border-radius: 18px 18px 18px 4px;
    padding: 15px 18px;
    color: #ffffff;
    font-size: 1.02rem;
    line-height: 1.75;
    text-align: left;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.42), inset 0 0 18px rgba(255, 150, 60, 0.08);
  }
</style>
"""
st.markdown(CRYSTAL_CSS, unsafe_allow_html=True)

if os.path.exists("style.css"):
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

SUPPORTED_LANGUAGES = ["Auto", "العربية", "English", "አማርኛ"]
DB_FILE = "nox_store.json"


def _hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def load_db() -> dict:
    if not os.path.exists(DB_FILE):
        return {"users": {}, "chats": {}}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            data.setdefault("users", {})
            data.setdefault("chats", {})
            return data
    except Exception:
        return {"users": {}, "chats": {}}


def save_db(data: dict) -> None:
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def verify_user(email: str, password: str) -> tuple[bool, str]:
    email = (email or "").strip().lower()
    db = load_db()
    user = db["users"].get(email)
    if not user or user.get("password_hash") != _hash_pw(password or ""):
        return False, "Invalid credentials."
    return True, user.get("username", "User")


def register_user(username: str, email: str, password: str) -> tuple[bool, str]:
    email = (email or "").strip().lower()
    username = (username or "").strip()
    if not username or not email or not password:
        return False, "Please fill all fields."
    db = load_db()
    if email in db["users"]:
        return False, "Account already exists."
    db["users"][email] = {
        "username": username,
        "password_hash": _hash_pw(password),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    db["chats"][email] = {"Chat 1": []}
    save_db(db)
    return True, "Account created."


def load_user_chats(email: str) -> dict:
    return load_db()["chats"].get((email or "").strip().lower(), {"Chat 1": []})


def save_user_chats(email: str, chats: dict) -> None:
    db = load_db()
    db["chats"][(email or "").strip().lower()] = chats
    save_db(db)


def detect_language(text: str, selected_lang: str = "Auto") -> str:
    if selected_lang == "English":
        return "en"
    if selected_lang == "አማርኛ":
        return "am"
    if selected_lang == "العربية":
        return "ar"
    if any("\u1200" <= ch <= "\u137f" for ch in (text or "")):
        return "am"
    if any("\u0600" <= ch <= "\u06ff" for ch in (text or "")):
        return "ar"
    return "en"


def get_avatar_initial(is_authenticated: bool, username: str = "") -> str:
    if is_authenticated and username and username.strip():
        return username.strip()[0].upper()
    return "D"


def _fmt(num: float) -> str:
    return str(int(num)) if float(num).is_integer() else f"{num:.4f}".rstrip("0").rstrip(".")


def solve_with_steps(prompt: str, lang: str = "ar") -> str | None:
    text = (prompt or "").strip().lower()
    replacements = {
        "×": "*", "÷": "/", "x": "*",
        "زائد": "+", "ناقص": "-", "ضرب": "*", "على": "/", "قسمة": "/",
        "plus": "+", "minus": "-", "times": "*", "divided by": "/",
    }
    for k, v in replacements.items():
        text = text.replace(k, f" {v} ")

    match = re.search(r"(\d+(?:\.\d+)?(?:\s*[\+\-\*/]\s*\d+(?:\.\d+)?)+)", text)
    if not match:
        return None

    tokens = match.group(1).split()
    steps = []
    step = 1
    try:
        i = 0
        while i < len(tokens):
            if tokens[i] in ("*", "/"):
                a, op, b = float(tokens[i - 1]), tokens[i], float(tokens[i + 1])
                if op == "/" and b == 0:
                    return "⚠️ Division by zero is not allowed."
                res = a * b if op == "*" else a / b
                op_tex = r"\times" if op == "*" else r"\div"
                steps.append(f"- Step {step}: ${_fmt(a)} {op_tex} {_fmt(b)} = {_fmt(res)}$")
                step += 1
                tokens[i - 1 : i + 2] = [_fmt(res)]
                i = 0
            else:
                i += 1

        i = 0
        while i < len(tokens):
            if tokens[i] in ("+", "-"):
                a, op, b = float(tokens[i - 1]), tokens[i], float(tokens[i + 1])
                res = a + b if op == "+" else a - b
                steps.append(f"- Step {step}: ${_fmt(a)} {op} {_fmt(b)} = {_fmt(res)}$")
                step += 1
                tokens[i - 1 : i + 2] = [_fmt(res)]
                i = 0
            else:
                i += 1

        final_val = tokens[0]
        labels = {
            "ar": f"🧮 **الحل بالخطوات:**\n" + "\n".join(steps) + f"\n✅ **الناتج:** `{final_val}`",
            "en": f"🧮 **Step-by-step:**\n" + "\n".join(steps) + f"\n✅ **Result:** `{final_val}`",
            "am": f"🧮 **አፈታት በደረጃ፦**\n" + "\n".join(steps) + f"\n✅ **ውጤት፦** `{final_val}`",
        }
        return labels.get(lang, labels["en"])
    except Exception:
        return None


def get_creator_reply(prompt: str, lang: str = "ar") -> str | None:
    q = (prompt or "").strip().lower()
    keywords = [
        "من صنعك", "مين صنعك", "من برمجك", "من طورك", "كيف صنعت", "عرف عن نفسك",
        "who made you", "who created you", "how were you made", "introduce yourself",
        "ማን ሰራህ", "ማን ፈጠረህ", "እንዴት ተሰራህ", "ራስህን አስተዋውቅ",
    ]
    if not any(k in q for k in keywords):
        return None
    replies = {
        "ar": ["تم تطويري وصنعي بواسطة لوردز دورك أو عبد الحميد."],
        "en": ["I was created and developed by Lords Dark / Abdulhamid."],
        "am": ["እኔን የፈጠረኝ እና የሰራኝ ሎርድስ ዳርክ / አብዱልሃሚድ ነው።"],
    }
    return random.choice(replies.get(lang, replies["en"]))


def resolve_gemini_key(user_key: str = "") -> str:
    """قراءة مفتاح Gemini API من إدخال المستخدم أو st.secrets أو متغير البيئة."""
    if user_key and user_key.strip():
        return user_key.strip()
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


def generate_gemini_reply(prompt: str, lang: str, uploaded_media=None, user_key: str = "") -> str | None:
    """استدعاء Gemini API للرد الذكي وتحليل الصور."""
    api_key = resolve_gemini_key(user_key)
    if not api_key or not HAS_GENAI:
        return None
    try:
        genai.configure(api_key=api_key)
        model_candidates = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]
        resp = None
        last_exc = None
        for model_name in model_candidates:
            try:
                model = genai.GenerativeModel(
                    model_name=model_name,
                    system_instruction=(
                        "You are NOX AI, a sharp, elegant cognitive assistant created by Lords Dark / Abdulhamid. "
                        "Reply clearly, concisely, and match the user's language."
                    ),
                )
                content = [prompt if prompt else "Analyze the attached file."]
                if uploaded_media is not None:
                    mime = (uploaded_media.type or "").lower()
                    if mime.startswith("image/"):
                        from PIL import Image
                        uploaded_media.seek(0)
                        content.append(Image.open(uploaded_media))
                    else:
                        uploaded_media.seek(0)
                        raw = uploaded_media.read(8000).decode("utf-8", errors="ignore")
                        if raw.strip():
                            content.append(f"Attached file ({uploaded_media.name}):\n{raw}")
                resp = model.generate_content(content)
                if resp and getattr(resp, "text", None):
                    return resp.text
            except Exception as exc:
                last_exc = exc
        if last_exc is not None:
            return f"⚠️ Gemini API error: `{last_exc}`"
    except Exception as exc:
        return f"⚠️ Gemini API error: `{exc}`"
    return None


def synthesize_speech(text: str, lang: str = "en") -> bytes | None:
    """تحويل رد NOX إلى ملف صوتي MP3 عبر gTTS بعد تنظيف الرموز."""
    if not HAS_GTTS or not text:
        return None
    try:
        clean = re.sub(r"```.*?```", "", str(text), flags=re.DOTALL)
        clean = re.sub(r"[`*_#$\\\[\]()]+", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        if not clean:
            return None
        clean = clean[:650]
        detected = detect_language(clean, "Auto") if lang == "Auto" else lang
        tts_lang = detected if detected in ("ar", "en") else "en"
        tts = gTTS(text=clean, lang=tts_lang, slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        return None


def stream_gemini_reply(prompt: str, lang: str, uploaded_media=None, user_key: str = ""):
    """مولّد بث مباشر (Streaming) لردود Gemini API."""
    api_key = resolve_gemini_key(user_key)
    if not api_key or not HAS_GENAI:
        return None
    try:
        genai.configure(api_key=api_key)
        model_candidates = ["gemini-3.5-flash-lite", "gemini-2.5-flash"]
        last_exc = None
        for model_name in model_candidates:
            try:
                model = genai.GenerativeModel(
                    model_name=model_name,
                    system_instruction=(
                        "You are NOX AI in Live Stream mode, created by Lords Dark / Abdulhamid. "
                        "Respond naturally, clearly, and match the user's language."
                    ),
                )
                content = [prompt if prompt else "Analyze the attached file."]
                if uploaded_media is not None:
                    mime = (uploaded_media.type or "").lower()
                    if mime.startswith("image/"):
                        from PIL import Image
                        uploaded_media.seek(0)
                        content.append(Image.open(uploaded_media))
                    else:
                        uploaded_media.seek(0)
                        raw = uploaded_media.read(8000).decode("utf-8", errors="ignore")
                        if raw.strip():
                            content.append(f"Attached file ({uploaded_media.name}):\n{raw}")
                stream = model.generate_content(content, stream=True)
                for chunk in stream:
                    piece = getattr(chunk, "text", None)
                    if piece:
                        yield piece
                return
            except Exception as exc:
                last_exc = exc
        if last_exc is not None:
            yield f"⚠️ Gemini Live error: `{last_exc}`"
    except Exception as exc:
        yield f"⚠️ Gemini Live error: `{exc}`"


for key, default in {
    "auth": False,
    "email": "",
    "username": "",
    "chats": {"Chat 1": []},
    "current_chat": "Chat 1",
    "lang": "Auto",
    "show_login": False,
    "pending_prompt": "",
    "gemini_key": "",
    "auto_tts": False,
    "tts_audio_idx": None,
    "live_stream": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if st.session_state.current_chat not in st.session_state.chats:
    st.session_state.current_chat = next(iter(st.session_state.chats.keys()), "Chat 1")

avatar = get_avatar_initial(st.session_state.auth, st.session_state.username)
h1, h2, h3 = st.columns([2.4, 5.8, 1.2], vertical_alignment="center")
with h1:
    st.markdown("<div class='nox-newchat-slot'>", unsafe_allow_html=True)
    if st.button("+ New Chat", key="nox_top_new_chat"):
        name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[name] = []
        st.session_state.current_chat = name
        if st.session_state.auth:
            save_user_chats(st.session_state.email, st.session_state.chats)
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
with h2:
    conn_label = f"NOX AI • {st.session_state.username}" if st.session_state.auth else "NOX AI • Connected"
    st.markdown(f"<div class='nox-status-pill'>{conn_label}</div>", unsafe_allow_html=True)
with h3:
    st.markdown("<div class='nox-avatar-slot'>", unsafe_allow_html=True)
    if st.button(avatar, key="nox_top_avatar"):
        st.session_state.show_login = not st.session_state.show_login
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
st.markdown("<div class='nox-header-divider'></div>", unsafe_allow_html=True)

if st.session_state.show_login:
    if st.session_state.auth:
        st.info(f"Signed in as {st.session_state.username}")
        if st.button("Sign Out"):
            st.session_state.auth = False
            st.session_state.email = ""
            st.session_state.username = ""
            st.session_state.show_login = False
            st.session_state.chats = {"Chat 1": []}
            st.session_state.current_chat = "Chat 1"
            st.rerun()
    else:
        tab_in, tab_up = st.tabs(["Sign In", "Sign Up"])
        with tab_in:
            with st.form("nox_login"):
                em = st.text_input("Email")
                pw = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In", use_container_width=True):
                    ok, name = verify_user(em, pw)
                    if ok:
                        st.session_state.auth = True
                        st.session_state.email = em.strip().lower()
                        st.session_state.username = name
                        st.session_state.chats = load_user_chats(em) or {"Chat 1": []}
                        st.session_state.current_chat = next(iter(st.session_state.chats.keys()), "Chat 1")
                        st.session_state.show_login = False
                        st.rerun()
                    else:
                        st.error(name)
        with tab_up:
            with st.form("nox_register"):
                un = st.text_input("Username")
                em2 = st.text_input("Email")
                pw2 = st.text_input("Password", type="password")
                if st.form_submit_button("Create Account", use_container_width=True):
                    ok, msg = register_user(un, em2, pw2)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

with st.sidebar:
    st.session_state.lang = st.selectbox(
        "Language",
        SUPPORTED_LANGUAGES,
        index=SUPPORTED_LANGUAGES.index(st.session_state.lang),
    )
    chat_keys = list(st.session_state.chats.keys())
    st.session_state.current_chat = st.selectbox(
        "Chats",
        chat_keys,
        index=chat_keys.index(st.session_state.current_chat),
    )
    st.session_state.gemini_key = st.text_input(
        "Gemini API Key (optional)",
        value=st.session_state.gemini_key,
        type="password",
        help="Or add GEMINI_API_KEY in Streamlit Cloud Secrets.",
    )
    st.session_state.auto_tts = st.toggle(
        "Auto Voice Reply (TTS)",
        value=st.session_state.auto_tts,
    )
    st.session_state.live_stream = st.toggle(
        "Live Stream Mode (🔴)",
        value=st.session_state.live_stream,
        help="Stream Gemini replies live and auto-speak when enabled.",
    )

msgs = st.session_state.chats[st.session_state.current_chat]

if not msgs:
    st.markdown(
        f"<div class='nox-hero-wrap'>{NOX_CRYSTAL_LOGO_SVG}<div class='nox-wordmark'>NOX</div><div class='nox-submark'>INTELLIGENT COGNITIVE ASSISTANT</div><div class='nox-main-title'>What can I help you with today?</div><div class='nox-sub-title'>Ask anything, analyze data, or upload an image to discuss</div></div>",
        unsafe_allow_html=True,
    )
    c_a, c_b, c_c = st.columns(3)
    with c_a:
        if st.button("🖼️ Analyze image & visuals", use_container_width=True):
            st.session_state.pending_prompt = "Analyze this image in detail"
            st.rerun()
    with c_b:
        if st.button("💡 Brainstorm & plan ideas", use_container_width=True):
            st.session_state.pending_prompt = "Brainstorm 3 creative project ideas"
            st.rerun()
    with c_c:
        if st.button("</> Code, math & problem solving", use_container_width=True):
            st.session_state.pending_prompt = "25 * 4 + 10"
            st.rerun()
else:
    for idx, m in enumerate(msgs):
        safe_text = (
            str(m["content"])
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace("\n", "<br>")
        )
        if m["role"] == "user":
            st.markdown(
                f"<div class='nox-msg-row-user'><div class='nox-bubble-user'>{safe_text}</div><div class='nox-avatar-human'>🧑</div></div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"<div class='nox-msg-row-bot'><div class='nox-avatar-bot-n'>N</div><div class='nox-bubble-bot'>{safe_text}</div></div>",
                unsafe_allow_html=True,
            )
            col_sp, col_btn = st.columns([1.2, 8.8])
            with col_btn:
                if st.button("🔊 Listen", key=f"nox_tts_{st.session_state.current_chat}_{idx}"):
                    st.session_state.tts_audio_idx = idx
                    st.rerun()
            if st.session_state.tts_audio_idx == idx:
                audio_bytes = synthesize_speech(m["content"], st.session_state.lang)
                if audio_bytes:
                    st.audio(audio_bytes, format="audio/mp3")
                else:
                    st.caption("⚠️ Voice synthesis unavailable for this message.")

uploaded_media = None
with st.expander("🖼️ Upload image or file", expanded=False):
    uploaded_media = st.file_uploader(
        "Attach an image or text file",
        type=["png", "jpg", "jpeg", "webp", "txt", "md", "py", "json", "csv"],
        key="nox_media_uploader",
    )

with st.form("nox_composer_form", clear_on_submit=True):
    f_mid, f_right = st.columns([9, 1.2], vertical_alignment="center")
    with f_mid:
        typed_prompt = st.text_input(
            "Message",
            placeholder="Message NOX...",
            label_visibility="collapsed",
        )
    with f_right:
        submitted = st.form_submit_button("➤")

prompt = typed_prompt.strip() if typed_prompt else ""
if not prompt and st.session_state.pending_prompt:
    prompt = st.session_state.pending_prompt
    st.session_state.pending_prompt = ""
    submitted = True

if submitted and (prompt or uploaded_media is not None):
    if not prompt and uploaded_media is not None:
        prompt = f"Analyze attached file: {uploaded_media.name}"
    lang = detect_language(prompt, st.session_state.lang)
    display_content = f"🖼️ `{uploaded_media.name}`\n\n{prompt}" if uploaded_media is not None else prompt
    msgs.append({"role": "user", "content": display_content})

    math_reply = solve_with_steps(prompt, lang)
    creator_reply = get_creator_reply(prompt, lang)

    if math_reply or creator_reply:
        reply = math_reply or creator_reply
    elif st.session_state.live_stream and resolve_gemini_key(st.session_state.gemini_key) and HAS_GENAI:
        st.markdown(
            "<div class='nox-msg-row-bot'><div class='nox-avatar-bot-n'>N</div><div class='nox-bubble-bot'>🔴 <b>Live Stream</b></div></div>",
            unsafe_allow_html=True,
        )
        reply = st.write_stream(stream_gemini_reply(prompt, lang, uploaded_media, st.session_state.gemini_key))
        reply = str(reply or "").strip() or "⚠️ Empty live stream response."
    else:
        reply = (
            generate_gemini_reply(prompt, lang, uploaded_media, st.session_state.gemini_key)
            or {
                "ar": f"تم استلام طلبك: «{prompt}». أضف GEMINI_API_KEY في Secrets لتفعيل التحليل الكامل والصور.",
                "en": f"Received: “{prompt}”. Add GEMINI_API_KEY in Secrets for full AI & Vision.",
                "am": f"ጥያቄዎ ደርሶኛል፦ «{prompt}»።",
            }.get(lang, f"Received: {prompt}")
        )

    msgs.append({"role": "assistant", "content": reply})
    if st.session_state.auto_tts:
        st.session_state.tts_audio_idx = len(msgs) - 1

    if st.session_state.auth:
        save_user_chats(st.session_state.email, st.session_state.chats)
    st.rerun()
