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
    initial_sidebar_state="collapsed",
)

NOX_CRYSTAL_LOGO_SVG = """
<svg viewBox="0 0 120 120" width="76" height="76" xmlns="http://www.w3.org/2000/svg">
  <g fill="none" stroke="#9ea3b0" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="60" cy="60" r="38" stroke-dasharray="165 75" transform="rotate(-35 60 60)"/>
    <path d="M44 76 L44 44 L76 76 L76 44" stroke="#b5bac7" stroke-width="7"/>
    <line x1="22" y1="98" x2="98" y2="22" stroke="#d0d4de" stroke-width="4.5"/>
  </g>
</svg>
"""

CRYSTAL_CSS = """
<style>
  .stApp {
    background-color: #000000 !important;
    color: #f4f5f8 !important;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    overflow-x: hidden !important;
  }
  .block-container {
    max-width: 100% !important;
    padding-left: 12px !important;
    padding-right: 12px !important;
    padding-top: 10px !important;
  }
  #MainMenu, footer { visibility: hidden; }
  section[data-testid="stSidebar"] {
    background-color: #0a0a0c !important;
    border-right: 1px solid #1f1f24 !important;
  }
  /* إبقاء الأعمدة في سطر واحد داخل حدود الهاتف */
  div[data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
    align-items: center !important;
    gap: 6px !important;
    width: 100% !important;
    max-width: 100% !important;
    overflow: hidden !important;
  }
  div[data-testid="column"] {
    min-width: 0 !important;
    flex: 1 1 auto !important;
  }
  /* شريط تثبيت التطبيق العلوي مثل Jano Market */
  .nox-install-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #141418;
    border: 1px solid #2a2a32;
    border-radius: 14px;
    padding: 8px 12px;
    margin-bottom: 10px;
    font-size: 0.78rem;
    color: #e4e4e7;
    gap: 8px;
    max-width: 100%;
    box-sizing: border-box;
  }
  .nox-install-badge {
    background: #e4e4e7;
    color: #000000;
    font-weight: 700;
    font-size: 0.74rem;
    padding: 4px 10px;
    border-radius: 999px;
    white-space: nowrap;
    flex-shrink: 0;
  }
  .nox-header-divider {
    border-bottom: 1px solid #1c1c21;
    margin: 6px 0 14px 0;
  }
  .nox-status-pill {
    text-align: center;
    color: #a1a1aa;
    font-size: 0.85rem;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .nox-avatar-slot div.stButton > button {
    width: 36px !important;
    height: 36px !important;
    min-width: 36px !important;
    max-width: 36px !important;
    border-radius: 999px !important;
    padding: 0 !important;
    margin-left: auto !important;
    background: #18181b !important;
    border: 1px solid #2e2e35 !important;
    color: #ffffff !important;
    font-weight: 700 !important;
  }
  .nox-newchat-slot div.stButton > button {
    border-radius: 10px !important;
    padding: 6px 10px !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    background: #141418 !important;
    border: 1px solid #27272a !important;
    white-space: nowrap !important;
    width: auto !important;
  }
  .nox-hero-wrap {
    text-align: center;
    max-width: 680px;
    margin: 4vh auto 2vh auto;
  }
  .nox-wordmark {
    font-size: 1.9rem;
    font-weight: 700;
    letter-spacing: 6px;
    margin-top: 8px;
    color: #e4e4e7;
  }
  .nox-submark {
    font-size: 0.68rem;
    letter-spacing: 2px;
    color: #71717a;
    text-transform: uppercase;
    margin-bottom: 14px;
  }
  .nox-main-title {
    font-size: 1.35rem;
    font-weight: 500;
    color: #f4f4f5;
    margin-bottom: 4px;
  }
  .nox-sub-title {
    font-size: 0.85rem;
    color: #71717a;
    margin-bottom: 18px;
  }
  div.stButton > button {
    background: #141418 !important;
    color: #e4e4e7 !important;
    border: 1px solid #27272a !important;
    border-radius: 12px !important;
    padding: 8px 12px !important;
    box-shadow: none !important;
    max-width: 100% !important;
  }
  div.stButton > button:hover {
    border-color: #52525b !important;
    background: #1c1c21 !important;
  }
  /* صندوق إدخال نظيف ومسطح مثل Grok */
  div[data-testid="stForm"] {
    background: #121215 !important;
    border-radius: 26px !important;
    border: 1px solid #27272a !important;
    padding: 2px 8px !important;
    box-shadow: none !important;
    max-width: 100% !important;
    box-sizing: border-box !important;
  }
  div[data-testid="stTextInput"] {
    min-width: 0 !important;
    width: 100% !important;
  }
  div[data-testid="stTextInput"] input {
    background: transparent !important;
    color: #ffffff !important;
    border: none !important;
    box-shadow: none !important;
    font-size: 0.92rem !important;
    width: 100% !important;
  }
  div[data-testid="stFormSubmitButton"] > button {
    background: #ffffff !important;
    color: #000000 !important;
    font-weight: 800 !important;
    border: none !important;
    border-radius: 50% !important;
    width: 34px !important;
    height: 34px !important;
    min-width: 34px !important;
    max-width: 34px !important;
    padding: 0 !important;
    margin-left: auto !important;
  }
  #MainMenu, footer { visibility: hidden; }
  section[data-testid="stSidebar"] {
    background-color: #0a0a0c !important;
    border-right: 1px solid #1f1f24 !important;
  }
  /* إبقاء الأعمدة في سطر واحد على الهاتف */
  div[data-testid="stHorizontalBlock"] {
    flex-wrap: nowrap !important;
    align-items: center !important;
    gap: 6px !important;
  }
  div[data-testid="column"] {
    min-width: 0 !important;
  }
  /* شريط تثبيت التطبيق العلوي مثل Jano Market */
  .nox-install-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #141418;
    border: 1px solid #2a2a32;
    border-radius: 14px;
    padding: 8px 12px;
    margin-bottom: 10px;
    font-size: 0.78rem;
    color: #e4e4e7;
    gap: 8px;
  }
  .nox-install-badge {
    background: #e4e4e7;
    color: #000000;
    font-weight: 700;
    font-size: 0.74rem;
    padding: 4px 10px;
    border-radius: 999px;
    white-space: nowrap;
  }
  .nox-header-divider {
    border-bottom: 1px solid #1c1c21;
    margin: 6px 0 14px 0;
  }
  .nox-status-pill {
    text-align: center;
    color: #a1a1aa;
    font-size: 0.85rem;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .nox-avatar-slot div.stButton > button {
    width: 36px !important;
    height: 36px !important;
    min-width: 36px !important;
    border-radius: 999px !important;
    padding: 0 !important;
    margin-left: auto !important;
    background: #18181b !important;
    border: 1px solid #2e2e35 !important;
    color: #ffffff !important;
    font-weight: 700 !important;
  }
  .nox-newchat-slot div.stButton > button {
    border-radius: 10px !important;
    padding: 6px 10px !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    background: #141418 !important;
    border: 1px solid #27272a !important;
    white-space: nowrap !important;
  }
  .nox-hero-wrap {
    text-align: center;
    max-width: 680px;
    margin: 4vh auto 2vh auto;
  }
  .nox-wordmark {
    font-size: 1.9rem;
    font-weight: 700;
    letter-spacing: 6px;
    margin-top: 8px;
    color: #e4e4e7;
  }
  .nox-submark {
    font-size: 0.68rem;
    letter-spacing: 2px;
    color: #71717a;
    text-transform: uppercase;
    margin-bottom: 14px;
  }
  .nox-main-title {
    font-size: 1.35rem;
    font-weight: 500;
    color: #f4f4f5;
    margin-bottom: 4px;
  }
  .nox-sub-title {
    font-size: 0.85rem;
    color: #71717a;
    margin-bottom: 18px;
  }
  div.stButton > button {
    background: #141418 !important;
    color: #e4e4e7 !important;
    border: 1px solid #27272a !important;
    border-radius: 12px !important;
    padding: 8px 12px !important;
    box-shadow: none !important;
  }
  div.stButton > button:hover {
    border-color: #52525b !important;
    background: #1c1c21 !important;
  }
  /* صندوق إدخال نظيف ومسطح مثل Grok */
  div[data-testid="stForm"] {
    background: #121215 !important;
    border-radius: 26px !important;
    border: 1px solid #27272a !important;
    padding: 2px 6px !important;
    box-shadow: none !important;
  }
  div[data-testid="stTextInput"] input {
    background: transparent !important;
    color: #ffffff !important;
    border: none !important;
    box-shadow: none !important;
    font-size: 0.92rem !important;
  }
  div[data-testid="stFormSubmitButton"] > button {
    background: #ffffff !important;
    color: #000000 !important;
    font-weight: 800 !important;
    border: none !important;
    border-radius: 50% !important;
    width: 34px !important;
    height: 34px !important;
    min-width: 34px !important;
    padding: 0 !important;
  }
  .nox-msg-row-user {
    display: flex;
    justify-content: flex-end;
    align-items: flex-start;
    gap: 8px;
    margin: 10px 0;
  }
  .nox-msg-row-bot {
    display: flex;
    justify-content: flex-start;
    align-items: flex-start;
    gap: 8px;
    margin: 12px 0;
  }
  .nox-avatar-human, .nox-avatar-bot-n {
    width: 28px;
    height: 28px;
    border-radius: 999px;
    background: #18181b;
    border: 1px solid #27272a;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.85rem;
    flex-shrink: 0;
    color: #e4e4e7;
    font-weight: 800;
  }
  .nox-bubble-user {
    max-width: 82%;
    background: #1f1f24;
    border: 1px solid #2c2c33;
    border-radius: 18px 18px 4px 18px;
    padding: 10px 14px;
    color: #f4f4f5;
    font-size: 0.94rem;
    line-height: 1.55;
    text-align: right;
  }
  .nox-bubble-bot {
    max-width: 86%;
    background: #0c0c0e;
    border: 1px solid #1f1f24;
    border-radius: 18px 18px 18px 4px;
    padding: 12px 14px;
    color: #e4e4e7;
    font-size: 0.95rem;
    line-height: 1.65;
    text-align: left;
  }
</style>
"""
st.markdown(CRYSTAL_CSS, unsafe_allow_html=True)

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


def get_developer_reply(prompt: str, lang: str = "ar") -> str | None:
    q = (prompt or "").strip().lower()
    keywords = [
        "من صنعك", "مين صنعك", "من برمجك", "من طورك", "كيف صنعت", "عرف عن نفسك",
        "who made you", "who created you", "who developed you", "introduce yourself",
        "ማን ሰራህ", "ማን ፈጠረህ", "ማን አዘጋጀህ", "ራስህን አስተዋውቅ",
    ]
    if not any(k in q for k in keywords):
        return None
    replies = {
        "ar": ["تم تطويري وبرمجتي بواسطة عبد الحميد، بالتعاون مع ماهر، وبمساعدة جيميناي."],
        "en": ["I was developed and programmed by Abdulhamid, in collaboration with Maher, with assistance from Gemini."],
        "am": ["እኔን ያዘጋጀኝ እና ፕሮግራም ያደረገኝ አብዱልሃሚድ ከማህር ጋር በመተባበር እና በGemini እገዛ ነው።"],
    }
    return random.choice(replies.get(lang, replies["en"]))


def resolve_gemini_key() -> str:
    try:
        if "GEMINI_API_KEY" in st.secrets and st.secrets["GEMINI_API_KEY"]:
            return str(st.secrets["GEMINI_API_KEY"]).strip()
    except Exception:
        pass
    return os.environ.get("GEMINI_API_KEY", "").strip()


def generate_gemini_reply(prompt: str, lang: str, uploaded_media=None) -> str | None:
    api_key = resolve_gemini_key()
    if not api_key or not HAS_GENAI:
        return None
    try:
        genai.configure(api_key=api_key)
        for model_name in ["gemini-2.5-flash", "gemini-2.0-flash"]:
            try:
                model = genai.GenerativeModel(
                    model_name=model_name,
                    system_instruction=(
                        "You are NOX AI, an intelligent educational assistant programmed by Abdulhamid "
                        "in collaboration with Maher, with assistance from Gemini. "
                        "Never use the word 'creator' or 'ፈጣሪ' in Amharic—use 'developer/programmer (አዘጋጅ/ፕሮግራመር)'. "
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
            except Exception:
                continue
    except Exception as exc:
        return f"⚠️ API error: `{exc}`"
    return None


def synthesize_speech(text: str, lang: str = "en") -> bytes | None:
    if not HAS_GTTS or not text:
        return None
    try:
        clean = re.sub(r"```.*?```", "", str(text), flags=re.DOTALL)
        clean = re.sub(r"[`*_#$\\\[\]()]+", " ", clean)
        clean = re.sub(r"\s+", " ", clean).strip()[:650]
        if not clean:
            return None
        detected = detect_language(clean, "Auto") if lang == "Auto" else lang
        tts_lang = detected if detected in ("ar", "en") else "en"
        tts = gTTS(text=clean, lang=tts_lang, slow=False)
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        return fp.read()
    except Exception:
        return None


for key, default in {
    "auth": False,
    "email": "",
    "username": "",
    "chats": {"Chat 1": []},
    "current_chat": "Chat 1",
    "lang": "Auto",
    "show_login": False,
    "pending_prompt": "",
    "auto_tts": False,
    "tts_audio_idx": None,
    "show_uploader": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if st.session_state.current_chat not in st.session_state.chats:
    st.session_state.current_chat = next(iter(st.session_state.chats.keys()), "Chat 1")

st.markdown(
    """
    <div class='nox-install-banner'>
      <span><b>NOX AI App</b> • Add to Home Screen (⋮)</span>
      <span class='nox-install-badge'>⬇ Install</span>
    </div>
    """,
    unsafe_allow_html=True,
)

avatar = get_avatar_initial(st.session_state.auth, st.session_state.username)
h1, h2, h3 = st.columns([2.4, 5.8, 1.8], vertical_alignment="center")
with h1:
    st.markdown("<div class='nox-newchat-slot'>", unsafe_allow_html=True)
    if st.button("+ New", key="nox_top_new_chat"):
        name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[name] = []
        st.session_state.current_chat = name
        if st.session_state.auth:
            save_user_chats(st.session_state.email, st.session_state.chats)
        st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
with h2:
    conn_label = f"NOX • {st.session_state.username}" if st.session_state.auth else "NOX AI"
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
    st.session_state.auto_tts = st.toggle(
        "Auto Voice Reply (TTS)",
        value=st.session_state.auto_tts,
    )
    st.divider()
    with st.expander("📝 Exam Generator (مولّد الامتحانات)", expanded=False):
        exam_topic = st.text_input("Topic / Subject", placeholder="e.g., Physics, Algebra", key="nox_exam_topic")
        exam_level = st.selectbox("Level", ["Easy", "Medium", "Hard"], index=1, key="nox_exam_level")
        exam_count = st.slider("Questions", 3, 15, 5, key="nox_exam_count")
        exam_type = st.selectbox(
            "Type",
            ["Multiple Choice", "True / False", "Mixed"],
            key="nox_exam_type",
        )
        if st.button("Generate Exam 🚀", use_container_width=True, key="nox_gen_exam_btn"):
            if exam_topic.strip():
                lang_note = (
                    "in Arabic" if st.session_state.lang == "العربية"
                    else "in Amharic" if st.session_state.lang == "አማርኛ"
                    else "in English" if st.session_state.lang == "English"
                    else "matching the topic language"
                )
                st.session_state.pending_prompt = (
                    f"Create a {exam_level} level exam {lang_note} about '{exam_topic.strip()}'. "
                    f"Include {exam_count} questions ({exam_type}), numbered clearly, with an Answer Key and explanations at the end."
                )
                st.rerun()
            else:
                st.warning("Enter a topic first.")

msgs = st.session_state.chats[st.session_state.current_chat]

if not msgs:
    st.markdown(
        f"<div class='nox-hero-wrap'>{NOX_CRYSTAL_LOGO_SVG}<div class='nox-wordmark'>NOX</div><div class='nox-submark'>INTELLIGENT STUDY ASSISTANT</div><div class='nox-main-title'>What can I help you with?</div><div class='nox-sub-title'>Ask anything, solve math, or generate exams</div></div>",
        unsafe_allow_html=True,
    )
    c_a, c_b = st.columns(2)
    with c_a:
        if st.button("🖼️ Analyze image", use_container_width=True):
            st.session_state.show_uploader = True
            st.rerun()
    with c_b:
        if st.button("</> Solve math", use_container_width=True):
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
            if st.button("🔊 Listen", key=f"nox_tts_{st.session_state.current_chat}_{idx}"):
                st.session_state.tts_audio_idx = idx
                st.rerun()
            if st.session_state.tts_audio_idx == idx:
                audio_bytes = synthesize_speech(m["content"], st.session_state.lang)
                if audio_bytes:
                    st.audio(audio_bytes, format="audio/mp3")

uploaded_media = None
if st.session_state.show_uploader:
    uploaded_media = st.file_uploader(
        "Attach image or file",
        type=["png", "jpg", "jpeg", "webp", "txt", "md", "py", "json", "csv"],
        key="nox_media_uploader",
        label_visibility="collapsed",
    )

col_plus, col_form = st.columns([1.4, 8.6], vertical_alignment="center")
with col_plus:
    if st.button("＋", key="nox_plus_attach_btn"):
        st.session_state.show_uploader = not st.session_state.show_uploader
        st.rerun()
with col_form:
    with st.form("nox_composer_form", clear_on_submit=True):
        f_mid, f_right = st.columns([8.0, 2.0], vertical_alignment="center")
        with f_mid:
            typed_prompt = st.text_input(
                "Message",
                placeholder="Ask NOX...",
                label_visibility="collapsed",
            )
        with f_right:
            submitted = st.form_submit_button("↑")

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

    reply = (
        solve_with_steps(prompt, lang)
        or get_developer_reply(prompt, lang)
        or generate_gemini_reply(prompt, lang, uploaded_media)
        or {
            "ar": f"تم استلام طلبك: «{prompt}». تأكد من إضافة GEMINI_API_KEY في Secrets.",
            "en": f"Received: “{prompt}”. Make sure GEMINI_API_KEY is set in Secrets.",
            "am": f"ጥያቄዎ ደርሶኛል፦ «{prompt}»።",
        }.get(lang, f"Received: {prompt}")
    )

    msgs.append({"role": "assistant", "content": reply})
    if st.session_state.auto_tts:
        st.session_state.tts_audio_idx = len(msgs) - 1

    if st.session_state.auth:
        save_user_chats(st.session_state.email, st.session_state.chats)
    st.rerun()
