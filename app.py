import os
import re
import random
import hashlib
import json
from datetime import datetime
import streamlit as st

st.set_page_config(
    page_title="NOX AI",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="auto",
)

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


for key, default in {
    "auth": False,
    "email": "",
    "username": "",
    "chats": {"Chat 1": []},
    "current_chat": "Chat 1",
    "lang": "Auto",
    "show_login": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if st.session_state.current_chat not in st.session_state.chats:
    st.session_state.current_chat = next(iter(st.session_state.chats.keys()), "Chat 1")

avatar = get_avatar_initial(st.session_state.auth, st.session_state.username)
c_left, c_mid, c_right = st.columns([1, 7, 2], vertical_alignment="center")
with c_left:
    if st.button(avatar, key="nox_avatar_btn", use_container_width=True):
        st.session_state.show_login = not st.session_state.show_login
        st.rerun()
with c_mid:
    label = f"NOX AI • {st.session_state.username}" if st.session_state.auth else "NOX AI"
    st.markdown(f"<div style='text-align:center;opacity:0.8;'>{label}</div>", unsafe_allow_html=True)
with c_right:
    if st.button("+ New Chat", key="nox_new_chat_btn", use_container_width=True):
        name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[name] = []
        st.session_state.current_chat = name
        if st.session_state.auth:
            save_user_chats(st.session_state.email, st.session_state.chats)
        st.rerun()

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

msgs = st.session_state.chats[st.session_state.current_chat]
for m in msgs:
    st.chat_message(m["role"]).write(m["content"])

prompt = st.chat_input("Message NOX...")
if prompt:
    lang = detect_language(prompt, st.session_state.lang)
    msgs.append({"role": "user", "content": prompt})

    reply = (
        solve_with_steps(prompt, lang)
        or get_creator_reply(prompt, lang)
        or {
            "ar": f"تم استلام طلبك: «{prompt}». أضف GEMINI_API_KEY في Secrets لتفعيل التحليل الكامل.",
            "en": f"Received: “{prompt}”. Add GEMINI_API_KEY in Secrets for full AI.",
            "am": f"ጥያቄዎ ደርሶኛል፦ «{prompt}»።",
        }.get(lang, f"Received: {prompt}")
    )
    msgs.append({"role": "assistant", "content": reply})

    if st.session_state.auth:
        save_user_chats(st.session_state.email, st.session_state.chats)
    st.rerun()
