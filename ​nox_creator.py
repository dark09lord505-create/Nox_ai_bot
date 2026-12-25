import random

CREATOR_NAME = {
    "ar": "لوردز دورك أو عبد الحميد و ماهر",
    "en": "Lords Dark / Abdulhamid and mahir",
    "am": "ሎርድስ ዳርክ / አብዱልሃሚድ እና ማሂር",
}

CREATOR_KEYWORDS = [
    "من صنعك", "مين صنعك", "من برمجك", "من طورك", "كيف صنعت", "عرف عن نفسك",
    "who made you", "who created you", "how were you made", "introduce yourself",
    "ማን ሰራህ", "ማን ፈጠረህ", "እንዴት ተሰራህ", "ራስህን አስተዋውቅ",
]


def get_creator_reply(prompt: str, lang: str = "ar") -> str | None:
    q = (prompt or "").strip().lower()
    if not any(k in q for k in CREATOR_KEYWORDS):
        return None

    replies = {
        "ar": [
            f"تم تطويري وصنعي بواسطة {CREATOR_NAME['ar']} بهندسة ملفات منفصلة ومنظمة.",
            "بُنيت بلغة Python و Streamlit مع فصل الحفظ والواجهة والآلة الحاسبة والصانع.",
        ],
        "en": [
            f"I was built by {CREATOR_NAME['en']} with a modular, clean architecture.",
            "Created with Python and Streamlit, separating storage, UI, creator info, and math.",
        ],
        "am": [
            f"በ {CREATOR_NAME['am']} የተሰራሁ ብልህ ረዳት ነኝ።",
            "በ Python እና Streamlit የተዋቀርኩ ሲሆን እያንዳንዱ ክፍል በራሱ ፋይል ተደራጅቷል።",
        ],
    }
    return random.choice(replies.get(lang, replies["en"]))
