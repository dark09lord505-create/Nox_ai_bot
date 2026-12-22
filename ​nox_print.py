import re

SUPPORTED_LANGUAGES = ["Auto", "العربية", "English", "አማርኛ"]

SYSTEM_PROMPT = (
    "You are NOX, a serious, accurate, and concise cognitive assistant. "
    "Respond only in Arabic, English, or Amharic."
)


def normalize_text(text: str) -> str:
    text = (text or "").strip().lower()
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"ى", "ي", text)
    return text


def detect_language(text: str, selected_lang: str = "Auto") -> str:
    if selected_lang == "English":
        return "en"
    if selected_lang == "አማርኛ":
        return "am"
    if selected_lang == "العربية":
        return "ar"
    if any("\u1200" <= ch <= "\u137f" for ch in text):
        return "am"
    if any("\u0600" <= ch <= "\u06ff" for ch in text):
        return "ar"
    return "en"


def get_avatar_initial(is_authenticated: bool, username: str = "") -> str:
    if is_authenticated and username and username.strip():
        return username.strip()[0].upper()
    return "D"


def get_system_reply(prompt: str, lang: str = "ar") -> str:
    return {
        "ar": f"تم استلام طلبك: «{prompt}». أضف GEMINI_API_KEY في Secrets لتفعيل التحليل الكامل والصور.",
        "en": f"Received: “{prompt}”. Add GEMINI_API_KEY in Secrets for full AI and Vision.",
        "am": f"ጥያቄዎ ደርሶኛል፦ «{prompt}»። ለሙሉ ትንተና GEMINI_API_KEY በ Secrets ያስገቡ።",
    }.get(lang, f"Received: {prompt}")
