import os
import streamlit as st
import nox_storage
import nox_print
import nox_creator
import nox_calculator

st.set_page_config(page_title="NOX AI", page_icon="✨", layout="wide")

if os.path.exists("style.css"):
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

if "auth" not in st.session_state:
    st.session_state.auth = False
if "email" not in st.session_state:
    st.session_state.email = ""
if "username" not in st.session_state:
    st.session_state.username = ""
if "chats" not in st.session_state:
    st.session_state.chats = {"Chat 1": []}
if "current_chat" not in st.session_state:
    st.session_state.current_chat = "Chat 1"
if "lang" not in st.session_state:
    st.session_state.lang = "Auto"

avatar = nox_print.get_avatar_initial(st.session_state.auth, st.session_state.username)
c_left, c_mid, c_right = st.columns([1, 7, 2])
with c_left:
    if st.button(avatar, use_container_width=True):
        st.session_state.show_login = not st.session_state.get("show_login", False)
with c_mid:
    st.markdown("<div style='text-align:center;opacity:0.75;'>NOX AI</div>", unsafe_allow_html=True)
with c_right:
    if st.button("+ New Chat", use_container_width=True):
        name = f"Chat {len(st.session_state.chats) + 1}"
        st.session_state.chats[name] = []
        st.session_state.current_chat = name
        if st.session_state.auth:
            nox_storage.save_user_chats(st.session_state.email, st.session_state.chats)

if st.session_state.get("show_login", False) and not st.session_state.auth:
    with st.form("nox_login"):
        em = st.text_input("Email")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Sign In"):
            ok, name = nox_storage.verify_user(em, pw)
            if ok:
                st.session_state.auth = True
                st.session_state.email = em.strip().lower()
                st.session_state.username = name
                st.session_state.chats = nox_storage.load_user_chats(em)
                st.session_state.show_login = False
                st.rerun()
            else:
                st.error(name)

with st.sidebar:
    st.session_state.lang = st.selectbox("Language", nox_print.SUPPORTED_LANGUAGES)
    st.session_state.current_chat = st.selectbox("Chats", list(st.session_state.chats.keys()))

msgs = st.session_state.chats[st.session_state.current_chat]
for m in msgs:
    st.chat_message(m["role"]).write(m["content"])

prompt = st.chat_input("Message NOX...")
if prompt:
    lang = nox_print.detect_language(prompt, st.session_state.lang)
    msgs.append({"role": "user", "content": prompt})

    reply = (
        nox_calculator.solve_with_steps(prompt, lang)
        or nox_creator.get_creator_reply(prompt, lang)
        or nox_print.get_system_reply(prompt, lang)
    )
    msgs.append({"role": "assistant", "content": reply})

    if st.session_state.auth:
        nox_storage.save_user_chats(st.session_state.email, st.session_state.chats)
    st.rerun()
