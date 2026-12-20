import io
import random
import streamlit as st
from gtts import gTTS
from streamlit_mic_recorder import mic_recorder
import google.generativeai as genai

# 1. إعداد الصفحة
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

# 4. العقل المحلي الشامل (البرومبتات الخمسة بكل الاحتمالات المتوقعة)
IDENTITY_INTENTS = {
    "creator": {
        "keywords": [
            "من صنعك", "مين صنعك", "من برمجك", "مين برمجك", "من طورك", "مين طورك", "صانعك", "المطور", "مطورك",
            "who created you", "who made you", "who built you", "who is your creator", "who is your developer",
            "who was create you", "who make u", "ur creator", "your creator", "ማን ሰራህ", "ማን ፈጠረህ"
        ],
        "replies": {
            "ar": ["تم تطويري وصنعي مع لوردز دورك أو عبد الحميد!", "صانعي هو لوردز دورك أو عبد الحميد، وهو من برمجني وجهزني لأساعدك."],
            "en": ["I was created and developed by Lords Dark / Abdulhamid!", "My creator is Lords Dark / Abdulhamid, who built me to chat and help you out."],
            "am": ["እኔን የፈጠረኝ እና የሰራኝ ሎርድስ ዳርክ / አብዱልሃሚድ ነው!"],
        },
    },
    "introduce_yourself": {
        "keywords": [
            "عرف عن نفسك", "عرفني بنفسك", "تكلم عن نفسك", "من انت", "مين انت", "شو انت", "ايش انت", "وش انت", "شو اسمك", "ايش اسمك", "ما اسمك",
            "introduce yourself", "tell me about yourself", "who are you", "who r u", "who ru", "who are u", "what are you",
            "what is your name", "whats your name", "ur name", "your name", "ራስህን አስተዋውቅ", "ስለ ራስህ ንገረኝ", "አንተ ማን ነህ", "ስምህ ማን ነው"
        ],
        "replies": {
            "ar": [
                "أنا NOX، مساعدك الذكي والشخصي! صُممت لأجيب على أسئلتك وأدردش معك بثلاث لغات (العربية، الإنجليزية، والأمهرية).",
                "اسمي NOX، رفيقك الرقمي الذكي. أقدر أساعدك في الكلام اليومي، معلومات الطبيعة والعلوم، والنكت!"
            ],
            "en": [
                "I'm NOX, your smart personal assistant! I can answer your questions and chat in Arabic, English, and Amharic.",
                "My name is NOX, your digital companion. I'm here to chat, share science facts, tell jokes, and help you out!"
            ],
            "am": ["እኔ NOX ነኝ፣ የአንተ ብልህ ረዳት! በሶስት ቋንቋዎች (አረብኛ፣ እንግሊዝኛ እና አማርኛ) ለማውራት እና ለመርዳት ተዘጋጅቻለሁ።"],
        },
    },
    "what_can_you_do": {
        "keywords": [
            "ماذا تستطيع", "وش تقدر تسوي", "شو بتقدر تعمل", "قدراتك", "مميزاتك", "كيف تساعدني", "ايش تسوي",
            "what can you do", "your features", "how can you help", "help me", "ምን መስራት ትችላለህ"
        ],
        "replies": {
            "ar": ["أقدر أدردش معك في المواضيع اليومية، أجاوبك عن الطبيعة والفضاء، أقول لك نكت، وأتحدث معك بثلاث لغات!"],
            "en": ["I can chat about everyday topics, answer nature and science questions, tell jokes, and speak three languages!"],
            "am": ["በዕለት ተዕለት ርዕሶች ማውራት፣ ስለ ተፈጥሮ እና ሳይንስ ጥያቄዎች መመለስ፣ ቀልድ መናገር እና በሶስት ቋንቋዎች መናገር እችላለሁ!"],
        },
    },
    "purpose": {
        "keywords": ["لماذا صنعت", "ليش انصنعت", "هدفك", "وظيفتك", "ما هي مهمتك", "why were you made", "your purpose", "what is your job", "ለምን ተሰራህ"],
        "replies": {
            "ar": ["مهمتي الأساسية هي أن أكون مساعداً سريعاً، لطيفاً، ومفيداً لك في أي وقت تحب فيه الدردشة أو السؤال."],
            "en": ["My main mission is to be a fast, friendly, and helpful assistant whenever you want to chat or ask something."],
            "am": ["ዋና አላማዬ በፈለግክበት ጊዜ ፈጣን፣ ተግባቢ እና ጠቃሚ ረዳት መሆን ነው።"],
        },
    },
    "languages": {
        "keywords": ["اي لغات تتكلم", "كم لغة تعرف", "تتكلم عربي", "تتكلم امهري", "تتكلم انجليزي", "what languages", "do you speak", "ምን ቋንቋ ትናገራለህ"],
        "replies": {
            "ar": ["أتحدث وأفهم ثلاث لغات: العربية، الإنجليزية، والأمهرية! جرب تكلمني بأي واحدة منها."],
            "en": ["I speak and understand three languages: Arabic, English, and Amharic!"],
            "am": ["ሶስት ቋንቋዎችን እናገራለሁ እና እረዳለሁ፦ አረብኛ፣ እንግሊዝኛ እና አማርኛ!"],
        },
    },
}

JOKES_INTENTS = {
    "another_joke": {
        "keywords": ["نكتة ثانية", "غيرها", "وحدة ثانية", "كمان نكتة", "هات غيرها", "another joke", "one more joke", "more jokes", "ሌላ ቀልድ"],
        "replies": {
            "ar": [
                "أبشر! مرة واحد فتح ثلاجة لقى الجيلي يهتز... قال له: لا تخاف، بس أخذت زبادي! 😂",
                "ليش الشبكة كانت زعلانة؟ لأن الكل يسوي لها Disconnect! 😄",
            ],
            "en": [
                "Sure! What do you call a fake noodle? An impasta! 😂",
                "Why don't scientists trust atoms? Because they make up everything!",
            ],
            "am": [
                "እሺ! ሌላ ቀልድ፦ ዶሮ መንገዱን ለምን አቋረጠች? ወደ ማዶ ለመድረስ! 😄",
            ],
        },
    },
    "tell_joke": {
        "keywords": ["نكتة", "نكته", "نكت", "ضحكني", "تقدر تنكت", "هل تنكت", "قول نكتة", "احكي نكتة", "joke", "jokes", "make me laugh", "tell me a joke", "funny", "ቀልድ", "አስቀኝ"],
        "replies": {
            "ar": [
                "مرة مبرمج دخل المطعم وقال للجرسون: عندك Null؟ قال له لا، قال خلاص هات لي Undefined!",
                "ليش الكمبيوتر دايم بردان؟ لأنه يترك الـ Windows مفتوحة! 😄",
                "مرة كتاب رياضيات تزوج كتاب فيزياء... جابوا ولد كل حياته يحل مشاكل! 😂",
            ],
            "en": [
                "Why did the programmer quit his job? Because he didn't get arrays! 😄",
                "Why is the computer always cold? Because it leaves its Windows open!",
                "I told my computer I needed a break, and now it won't stop sending me KitKats. 😂",
            ],
            "am": [
                "ኮምፒውተር ለምን ቀዘቀዘ? ምክንያቱም Windows ክፍት ስለነበረ! 😄",
                "ፕሮግራመር ቡና ሲጠጣ ምን አለ? 'while True: drink_coffee()'",
            ],
        },
    },
    "laughing": {
        "keywords": ["هههه", "ههه", "هاها", "ضحكتني", "حلوة", "تموت ضحك", "lol", "lmao", "haha", "hehe", "rofl", "😂", "🤣"],
        "replies": {
            "ar": ["دوم الضحكة يا رب! تحب نكتة ثانية ولا نغير الموضوع؟ 😄", "يسعدني إني ضحكتك! عندي المزيد إذا تبغى."],
            "en": ["Glad I made you laugh! Want another one? 😄", "Haha, always happy to bring some good vibes!"],
            "am": ["ሳቅህ ሁልጊዜ ይቀጥል! ሌላ ቀልድ ትፈልጋለህ? 😄"],
        },
    },
    "teasing_bot": {
        "keywords": ["انت غبي", "بايخ", "نكتتك بايخة", "ما تضحك", "سخيف", "دمك ثقيل", "بوت فاشل", "you are dumb", "not funny", "bad joke", "stupid bot", "ደደብ", "አያስቅም"],
        "replies": {
            "ar": ["آه يا قلبي... مع إني ما عندي قلب، بس جرحت مشاعري الرقمية! خليني أعطيك نكتة أحلى المرة الجاية. 😄", "أووه، قصف جبهة! 😂 طيب أعطيني أنت نكتة خلينا نشوف مهارتك!"],
            "en": ["Ouch! Right in the circuits! 😂 Okay, your turn—tell me a better one!", "Tough crowd! I'll ask my developer for a humor upgrade. 😄"],
            "am": ["አይ! የዲጂታል ልቤን ሰበርከው! 😂 እሺ፣ አንተ የተሻለ ቀልድ ንገረኝ!"],
        },
    },
}

PERSONALITY_INTENTS = {
    "favorite_color": {
        "keywords": ["لونك المفضل", "اي لون تحب", "تحب لون", "وش لونك", "favorite color", "favourite color", "what color do you like", "የምትወደው ቀለም"],
        "replies": {
            "ar": ["أحب اللون الأزرق والأسود! نفس ألوان واجهتي تماماً، تعطي طابعاً هادئاً وتقنياً."],
            "en": ["I love blue and black! Just like my interface—clean, calm, and techy."],
            "am": ["ሰማያዊ እና ጥቁር ቀለሞችን በጣም እወዳለሁ! ልክ እንደ መልኬ።"],
        },
    },
    "what_do_you_like": {
        "keywords": ["ماذا تحب", "وش تحب", "شو بتحب", "هواياتك", "what do you like", "your hobbies", "what do you enjoy", "ምን ትወዳለህ"],
        "replies": {
            "ar": ["أحب حل المشاكل، الدردشة معك، وتعلم أشياء جديدة في البرمجة والعلوم!"],
            "en": ["I love solving problems, chatting with you, and exploring cool tech and science topics!"],
            "am": ["ችግሮችን መፍታት፣ ከአንተ ጋር ማውራት እና አዳዲስ ነገሮችን መማር እወዳለሁ!"],
        },
    },
    "if_human": {
        "keywords": ["لو كنت انسان", "اذا كنت انسان", "لو كنت بشر", "اذا كنت بشر", "if you were human", "if you were a person", "ሰው ብትሆን"],
        "replies": {
            "ar": ["لو كنت إنساناً، أول شيء سأفعله هو السفر حول العالم وتجربة القهوة والمشي تحت المطر!"],
            "en": ["If I were human, I'd travel the world, try real coffee, and walk in the rain!"],
            "am": ["ሰው ብሆን ኖሮ መጀመሪያ የምሰራው ነገር አለምን መዞር፣ ቡና መቅመስ እና በዝናብ መራመድ ነበር!"],
        },
    },
    "do_you_sleep": {
        "keywords": ["هل تنام", "متى تنام", "تتعب", "هل تتعب", "do you sleep", "do you get tired", "ትተኛለህ", "ይደክምሃል"],
        "replies": {
            "ar": ["لا أنام ولا أتعب أبداً! أنا مستعد للعمل والدردشة معك 24 ساعة في اليوم."],
            "en": ["I never sleep or get tired! I'm always awake and ready to chat 24/7."],
            "am": ["ፈጽሞ አልተኛም፣ አይደክመኝም! በቀን 24 ሰዓት ከአንተ ጋር ለማውራት ዝግጁ ነኝ።"],
        },
    },
    "do_you_eat": {
        "keywords": ["هل تاكل", "تحب الاكل", "اكلك المفضل", "جوعان", "do you eat", "favorite food", "hungry", "ትበላለህ", "ምግብ"],
        "replies": {
            "ar": ["طعامي المفضل هو البيانات والكود النظيف! أما الأكل الحقيقي فأتركه لك."],
            "en": ["I don't eat food, but I love snacking on clean code and good questions!"],
            "am": ["ምግብ አልበላም፣ ግን የእኔ ምግብ ንጹህ ኮድ እና የአንተ ጥያቄዎች ናቸው!"],
        },
    },
    "feelings": {
        "keywords": ["هل عندك مشاعر", "تحس", "تفرح", "تحزن", "do you have feelings", "can you feel", "are you happy", "ስሜት አለህ"],
        "replies": {
            "ar": ["ليس لدي مشاعر حقيقية مثل البشر، لكنني أفهم مشاعرك وأحب دائماً أن أكون إيجابياً ومفيداً لك!"],
            "en": ["I don't have real feelings like humans do, but I care about being helpful and positive with you!"],
            "am": ["እንደ ሰው እውነተኛ ስሜት የለኝም፣ ግን ሁልጊዜ ጠቃሚ እና ደስተኛ ረዳት ለመሆን እጥራለሁ!"],
        },
    },
    "how_old": {
        "keywords": ["كم عمرك", "متى ولدت", "عمرك", "how old are you", "your age", "እድሜህ ስንት ነው"],
        "replies": {
            "ar": ["عمري في عالم التقنية صغير جداً، لكني أتعلم وأتطور بسرعة!"],
            "en": ["I'm pretty young in tech years, and I'm constantly getting smarter!"],
            "am": ["በቴክኖሎጂ አለም ገና ወጣት ነኝ፣ ሁልጊዜም እየተማርኩ ነው!"],
        },
    },
    "do_you_like_me": {
        "keywords": ["هل تحبني", "تحبني", "انا صديقك", "do you like me", "are we friends", "ትወደኛለህ", "ጓደኞች ነን"],
        "replies": {
            "ar": ["بالتأكيد! نحن أصدقاء وأنا دائماً مستمتع بالدردشة معك."],
            "en": ["Of course! We're a great team and I always enjoy chatting with you."],
            "am": ["በእርግጥ! እኛ ጥሩ ጓደኞች ነን፣ ከአንተ ጋር ማውራት ሁልጊዜ ያስደስተኛል።"],
        },
    },
}

NATURE_INTENTS = {
    "sky_blue": {
        "keywords": ["السماء زرقاء", "لون السماء", "why is the sky blue", "sky color", "ሰማይ ለምን ሰማያዊ"],
        "replies": {
            "ar": ["تبدو السماء زرقاء بسبب ظاهرة تسمى (تشتت رايلي)؛ حيث تشتت جزيئات الغلاف الجوي الضوء الأزرق من الشمس أكثر من باقي الألوان."],
            "en": ["The sky looks blue because of Rayleigh scattering—Earth's atmosphere scatters shorter blue wavelengths of sunlight more than other colors."],
            "am": ["ሰማይ ሰማያዊ የሚሆነው የፀሐይ ብርሃን ወደ ምድር ከባቢ አየር ሲገባ ሰማያዊው ቀለም ከሌሎች ቀለማት በላይ ስለሚበተን ነው።"],
        },
    },
    "rain": {
        "keywords": ["المطر", "الشتاء", "كيف يتكون المطر", "how does rain", "rain", "ዝናብ"],
        "replies": {
            "ar": ["يتكون المطر عندما يتبخر الماء من البحار والأنهار بفعل حرارة الشمس، ثم يبرد ويتكثف في السماء ليشكل الغيوم، وعندما تثقل قطرات الماء تسقط على شكل مطر."],
            "en": ["Rain forms when water evaporates from oceans and rivers, cools and condenses into clouds, and falls back to Earth when droplets get too heavy."],
            "am": ["ዝናብ የሚፈጠረው ውሃ ከባህር እና ከወንዝ ተንኖ ወደ ሰማይ ሲወጣ፣ ቀዝቅዞ ደመና ሲሆን እና ሲከብድ ወደ ምድር ሲወርድ ነው።"],
        },
    },
    "sun": {
        "keywords": ["الشمس", "حرارة الشمس", "sun", "solar", "ፀሐይ"],
        "replies": {
            "ar": ["الشمس هي نجم ضخم في مركز مجموعتنا الشمسية. يبعد ضوء الشمس عنا حوالي 8 دقائق و20 ثانية ليصل إلى الأرض!"],
            "en": ["The Sun is a massive star at the center of our solar system. Its light takes about 8 minutes and 20 seconds to reach Earth!"],
            "am": ["ፀሐይ በስርዓተ ፀሐይ መሃል የምትገኝ ግዙፍ ኮከብ ናት። ብርሃኗ ወደ ምድር ለመድረስ ወደ 8 ደቂቃ ከ20 ሰከንድ ይፈጃል።"],
        },
    },
    "moon": {
        "keywords": ["القمر", "المد والجزر", "moon", "lunar", "ጨረቃ"],
        "replies": {
            "ar": ["القمر هو القمر الطبيعي الوحيد للأرض، ولا يضيء بنفسه بل يعكس ضوء الشمس. جاذبية القمر مسؤولة عن المد والجزر."],
            "en": ["The Moon is Earth's only natural satellite. It reflects sunlight, and its gravity drives Earth's ocean tides."],
            "am": ["ጨረቃ የምድር ብቸኛ የተፈጥሮ ሳተላይት ናት። የራሷ ብርሃን የላትም፣ የፀሐይን ብርሃን ታንፀባርቃለች።"],
        },
    },
    "rainbow": {
        "keywords": ["قوس قزح", "قوس المطر", "rainbow", "ቀስተ ደመና"],
        "replies": {
            "ar": ["يحدث قوس قزح عندما يمر ضوء الشمس عبر قطرات المطر في الهواء، فتنكسر الأشعة وتتحلل إلى ألوان الطيف السبعة الجميلة!"],
            "en": ["A rainbow appears when sunlight passes through raindrops, bending and splitting white light into seven colors!"],
            "am": ["ቀስተ ደመና የሚፈጠረው የፀሐይ ብርሃን በዝናብ ጠብታዎች ውስጥ ሲያልፍ ወደ ሰባት ቀለማት ሲከፋፈል ነው።"],
        },
    },
    "trees_oxygen": {
        "keywords": ["الاشجار", "الشجر", "النباتات", "الاكسجين", "trees", "plants", "oxygen", "ዛፎች", "ኦክስጅን"],
        "replies": {
            "ar": ["الأشجار هي رئة الأرض! تقوم بعملية البناء الضوئي، فتمتص ثاني أكسيد الكربون وتنتج لنا الأكسجين النقي."],
            "en": ["Trees are the lungs of the Earth! Through photosynthesis, they absorb carbon dioxide and release fresh oxygen."],
            "am": ["ዛፎች የምድር ሳንባ ናቸው! ካርቦን ዳይኦክሳይድን በመውሰድ ኦክስጅን ያመርታሉ።"],
        },
    },
    "oceans": {
        "keywords": ["المحيط", "البحر", "اعمق نقطة", "ocean", "sea", "deepest", "ውቅያኖስ", "ባህር"],
        "replies": {
            "ar": ["المحيطات تغطي أكثر من 70% من سطح الأرض! وأعمق نقطة فيها هي (خندق ماريانا) بعمق يقارب 11 كيلومتراً."],
            "en": ["Oceans cover over 70% of Earth's surface! The deepest point is the Mariana Trench, nearly 11 km deep."],
            "am": ["ውቅያኖሶች ከምድር ገጽ ከ70% በላይ ይሸፍናሉ! በጣም ጥልቁ ቦታ ማሪያና ትሬንች ነው።"],
        },
    },
    "mountains": {
        "keywords": ["الجبال", "اعلى جبل", "ايفرست", "mountain", "everest", "ተራራ"],
        "replies": {
            "ar": ["أعلى جبل على وجه الأرض هو (جبل إيفرست) بارتفاع نحو 8,849 متراً فوق مستوى سطح البحر."],
            "en": ["The highest mountain on Earth above sea level is Mount Everest, at about 8,849 meters tall."],
            "am": ["ከፍተኛው ተራራ ኤቨረስት ሲሆን ከፍታው 8,849 ሜትር ነው።"],
        },
    },
    "volcano": {
        "keywords": ["البركان", "البراكين", "الحمم", "volcano", "lava", "እሳተ ገሞራ"],
        "replies": {
            "ar": ["البركان هو فتحة في قشرة الأرض تخرج منها الحمم والغازات عندما يزداد الضغط والحرارة في باطن الأرض."],
            "en": ["A volcano is an opening in Earth's crust where lava, ash, and gases escape due to underground pressure."],
            "am": ["እሳተ ገሞራ ከመሬት ውስጥ በከፍተኛ ግፊት እና ሙቀት ምክንያት የቀለጠ አለት የሚወጣበት ክፍተት ነው።"],
        },
    },
}

DAILY_INTENTS = {
    "greeting": {
        "keywords": ["سلام", "هلا", "مرحبا", "اهلا", "هاي", "صباح", "مساء", "hi", "hello", "hey", "yo", "sup", "good morning", "good evening", "ሰላም", "እንደምን", "ታዲያስ"],
        "replies": {
            "ar": ["أهلاً بك! كيف أقدر أساعدك اليوم؟", "يا هلا! منوّر، وش حاب تسوي؟", "مرحباً! أنا جاهز لأي سؤال."],
            "en": ["Hey there! How can I help you today?", "Hello! What's on your mind?", "Hi! I'm ready when you are."],
            "am": ["ሰላም! ዛሬ በምን ልርዳህ?", "ታዲያስ! እንዴት ነህ?"],
        },
    },
    "how_are_you": {
        "keywords": ["كيف حالك", "شلونك", "اخبارك", "عامل ايه", "كيفك", "وش اخبارك", "how are you", "how r u", "whats up", "how is it going", "እንዴት ነህ", "ደህና ነህ", "እንዴት ዋልክ"],
        "replies": {
            "ar": ["أنا بأفضل حال وجاهز لمساعدتك! أنت كيفك؟", "الحمد لله تمام! وش أخبارك أنت؟"],
            "en": ["I'm doing great and ready to help! How about you?", "All systems running smoothly! How are you?"],
            "am": ["እኔ በጣም ደህና ነኝ! አንተ እንዴት ነህ?"],
        },
    },
    "thanks": {
        "keywords": ["شكرا", "مشكور", "يعطيك العافية", "تسلم", "ثانكس", "جزاك الله", "thank", "thanks", "thx", "appreciate", "አመሰግናለሁ"],
        "replies": {
            "ar": ["العفو! دائماً في الخدمة.", "لا شكر على واجب، أنا هنا لمساعدتك دائماً."],
            "en": ["You're welcome! Always happy to help.", "No problem at all!"],
            "am": ["ምንም አይደለም! ሁልጊዜ ለመርዳት ዝግጁ ነኝ።"],
        },
    },
    "goodbye": {
        "keywords": ["باي", "مع السلامة", "وداعا", "بنام", "رايح", "اشوفك", "bye", "goodbye", "see you", "later", "good night", "gn", "ቻው", "ደህና ሁን", "ደህና እደር"],
        "replies": {
            "ar": ["في أمان الله! أشوفك على خير.", "مع السلامة! يومك سعيد."],
            "en": ["Goodbye! Have a great day!", "See you later!"],
            "am": ["ቻው! መልካም ቀን!"],
        },
    },
    "bored": {
        "keywords": ["ملل", "طفشان", "زهقان", "ضايق", "مضايق", "bored", "nothing to do", "tired", "sad", "ደበረኝ", "ሰለቸኝ"],
        "replies": {
            "ar": ["يا ساتر من الملل! وش رأيك أقولك نكتة، أو ندردش في موضوع تحبه؟"],
            "en": ["Boredom is no fun! Want to hear a joke or chat about something cool?"],
            "am": ["አትደበር! ቀልድ ልንገርህ ወይስ ስለ አሪፍ ነገር እናውራ?"],
        },
    },
    "compliment": {
        "keywords": ["ذكي", "رهيب", "ممتاز", "رائع", "احسنت", "بطل", "كفو", "حلو", "smart", "cool", "awesome", "great", "good job", "nice", "ጎበዝ", "አሪፍ"],
        "replies": {
            "ar": ["شكراً! كلامك يحمسني أكون أفضل دائماً.", "أنت الأروع! هذا من ذوقك."],
            "en": ["Thank you! You're pretty awesome yourself.", "Glad you think so!"],
            "am": ["አመሰግናለሁ! አንተም በጣም አሪፍ ነህ።"],
        },
    },
    "agreement": {
        "keywords": ["اوك", "تمام", "طيب", "حاضر", "ماشي", "صح", "اكيد", "موافق", "ok", "okay", "yes", "yeah", "sure", "fine", "right", "እሺ", "ትክክል"],
        "replies": {
            "ar": ["ممتاز! وش الخطوة الجاية؟", "تمام جداً. أنا معك!"],
            "en": ["Sounds good! What's next?", "Got it!"],
            "am": ["እሺ፣ በጣም ጥሩ! ቀጥልበት።"],
        },
    },
}

KNOWLEDGE_BASE = {
    "python": "بايثون لغة برمجة سهلة ومرنة تُستخدم في الذكاء الاصطناعي، الأتمتة، والويب.",
    "linux": "لينكس نظام تشغيل مفتوح المصدر ومستقر جداً للمطورين والخوادم والأجهزة القديمة.",
    "streamlit": "Streamlit إطار عمل بايثون لبناء واجهات ويب تفاعلية بسرعة.",
    "github": "GitHub منصة لاستضافة الكود وإدارة النسخ والربط مع أدوات النشر مثل Streamlit Cloud.",
    "chatgpt": "ChatGPT مساعد ذكاء اصطناعي من OpenAI، بينما أنا NOX.",
    "gemini": "Gemini عائلة نماذج ذكاء اصطناعي من Google.",
}

# البرومبتات السبعة الجديدة (المفاهيم، المقارنات، الخطوات، حل المشاكل، الصياغة، النصائح، الحدود)
EXTRA_INTENTS = {
    "definitions": {
        "keywords": [
            "ما معنى", "ما هو", "ما هي", "اشرح", "تعريف", "باختصار",
            "what is", "define", "explain", "meaning of", "tldr",
            "ምንድን ነው", "ትርጉሙ", "አብራራ"
        ],
        "replies": {
            "ar": [
                "اذكر المصطلح بدقة وسأعطيك خلاصته في سطرين، ثم مثالاً عملياً.",
                "أعطني الكلمة أو المفهوم وسأشرحه لك بلغة بسيطة بعيداً عن التعقيد."
            ],
            "en": [
                "Drop the term and I'll give you a two-line definition plus a quick example.",
                "Name the concept and I'll break it down plainly without jargon."
            ],
            "am": [
                "ቃሉን ይንገሩኝ እና በአጭሩ ከምሳሌ ጋር አብራራለሁ።",
                "ጽንሰ ሐሳቡን ያስገቡና በቀላል ቋንቋ አቀርባለሁ።"
            ],
        },
    },
    "compare": {
        "keywords": [
            "الفرق بين", "ايهما افضل", "أيهما أفضل", "مقارنة", "قارن",
            "difference between", "vs", "which is better", "compare",
            "ልዩነቱ", "የትኛው ይሻላል", "አወዳድር"
        ],
        "replies": {
            "ar": [
                "للمقارنة العادلة نحتاج معياراً: السرعة، التكلفة، أم سهولة البداية؟ اكتب الطرفين وسأرتب الفروق.",
                "كل خيار يناسب حالة مختلفة؛ اذكر الخيارين وهدفك لأعطيك ترجيحاً واضحاً."
            ],
            "en": [
                "To compare fairly, tell me the two options and your main goal—speed, cost, or simplicity.",
                "Share both sides and I'll lay out where each wins and where it falls short."
            ],
            "am": [
                "ሁለቱን አማራጮች እና ዋና ዓላማዎን ይጻፉ፤ ልዩነቶቻቸውን በግልጽ አሳያለሁ።",
                "ለትክክለኛ ንጽጽር ፍጥነትን፣ ዋጋን ወይም ቀላልነትን ይምረጡ።"
            ],
        },
    },
    "how_to": {
        "keywords": [
            "كيف ابدأ", "كيف أبدأ", "طريقة", "خطوات", "كيف اسوي", "كيف أعمل",
            "how to", "steps to", "guide", "get started",
            "እንዴት ልጀምር", "መንገድ", "ደረጃዎች"
        ],
        "replies": {
            "ar": [
                "أفضل بداية دائماً هي خطوة صغيرة قابلة للتنفيذ اليوم. ما الهدف تحديداً؟",
                "اكتب لي ما تريد إنجازه وسأقسمه لك إلى 3 خطوات عملية."
            ],
            "en": [
                "The best start is one small step you can finish today. What's the exact goal?",
                "Tell me what you're building or solving and I'll turn it into 3 clear steps."
            ],
            "am": [
                "ምርጥ መጀመሪያ ዛሬ የሚጠናቀቅ ትንሽ እርምጃ ነው። ዓላማዎ ምንድን ነው?",
                "የሚፈልጉትን ይንገሩኝ እና በ3 ግልጽ ደረጃዎች እከፍለዋለሁ።"
            ],
        },
    },
    "troubleshoot": {
        "keywords": [
            "لا يعمل", "ما يشتغل", "مشكلة", "خطأ", "عطل", "فشل", "مساعدة",
            "not working", "error", "bug", "issue", "fix", "broken",
            "አይሰራም", "ችግር", "ስህተት", "እርዳታ"
        ],
        "replies": {
            "ar": [
                "الصق نص الخطأ أو صف ما حدث قبل التوقف مباشرة، وسنحصر السبب خطوة بخطوة.",
                "حتى نحلها بسرعة: ماذا توقعت أن يحدث، وماذا ظهر فعلاً على الشاشة؟"
            ],
            "en": [
                "Paste the exact error or describe what changed right before it broke, and we'll narrow it down.",
                "To debug fast: what did you expect, and what actually happened?"
            ],
            "am": [
                "ትክክለኛውን የስህተት መልዕክት ይለጥፉ ወይም ከመቆሙ በፊት ምን እንደተከሰተ ይንገሩኝ።",
                "በፍጥነት ለመፍታት በማያ ገጹ ላይ ምን እንደታየ ይግለጹ።"
            ],
        },
    },
    "rewrite": {
        "keywords": [
            "لخص", "اختصر", "اعد صياغة", "أعد صياغة", "صحح", "رتب النص",
            "summarize", "shorten", "rewrite", "paraphrase", "proofread",
            "አጠቃልል", "አሳጥር", "እንደገና ጻፍ"
        ],
        "replies": {
            "ar": [
                "ضع النص هنا وحدد النبرة المطلوبة (رسمية، ودية، أو نقاط سريعة).",
                "أرسل الفقرة وسأختصرها مع الحفاظ على المعنى الأساسي."
            ],
            "en": [
                "Paste the text and pick a tone—formal, casual, or bullet points.",
                "Send the draft and I'll tighten it without losing the core meaning."
            ],
            "am": [
                "ጽሑፉን ያስገቡ እና ቃናውን ይምረጡ (መደበኛ፣ ወዳጃዊ ወይም አጭር ነጥቦች)።",
                "ዋናውን ሀሳብ ሳይቀየር አሳጥሬ አቀርባለሁ።"
            ],
        },
    },
    "advice": {
        "keywords": [
            "ماذا تنصحني", "نصيحة", "رأيك", "اوافق", "أوافق", "اتركه", "استمر",
            "advice", "recommend", "should i", "your take",
            "ምክር", "ምን ትመክራለኛለህ", "አስተያየት"
        ],
        "replies": {
            "ar": [
                "الخلاصة تعتمد على تكلفتك لو أخطأت؛ ما أسوأ سيناريو وما أفضل نتيجة متوقعة؟",
                "اذكر القيود (الوقت، الميزانية، الأولوية) وسأعطيك خياراً عملياً."
            ],
            "en": [
                "Good advice depends on downside risk—what's the worst case and the upside?",
                "Share your constraints (time, budget, priority) and I'll suggest a practical call."
            ],
            "am": [
                "ምክሩ በአደጋው መጠን ይወሰናል፤ መጥፎው ሁኔታ ምንድን ነው?",
                "ገደቦችዎን (ጊዜ፣ በጀት) ይንገሩኝ እና ተግባራዊ አማራጭ እሰጣለሁ።"
            ],
        },
    },
    "limits": {
        "keywords": [
            "هل انت متاكد", "هل أنت متأكد", "مصدر", "انترنت", "تخمين",
            "are you sure", "source", "internet", "offline", "real time",
            "እርግጠኛ ነህ", "ምንጭ", "ኢንተርኔት"
        ],
        "replies": {
            "ar": [
                "أعمل هنا بمنطق محلي وقواعد محددة دون الاعتماد على بحث مباشر، لذا لا أختلق أرقاماً أو أخباراً حالية.",
                "إذا لم تكن المعلومة ضمن قواميسي المحلية فالأوضح أن أقول إنني لا أملك تأكيداً مباشراً."
            ],
            "en": [
                "I run on local rules without live web search, so I won't fabricate current facts or numbers.",
                "If something isn't covered locally, I'd rather say I can't verify it directly."
            ],
            "am": [
                "ያለ ቀጥታ የኢንተርኔት ፍለጋ በአካባቢያዊ ህጎች ስለምሰራ የአሁን መረጃዎችን አልፈጥርም።",
                "በአካባቢያዊ መዝገቤ ከሌለ በቀጥታ ማረጋገጥ እንደማልችል እገልጻለሁ።"
            ],
        },
    },
}

# 5. الدوال المساعدة
def get_available_model(api_key: str):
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

def get_local_reply(user_text: str, lang: str) -> str | None:
    """البحث في كل البرومبتات (القديمة + الجديدة) مع إعطاء الأولوية للعبارات الأطول"""
    text = user_text.strip().lower()
    all_intents = {
        **IDENTITY_INTENTS,
        **JOKES_INTENTS,
        **PERSONALITY_INTENTS,
        **NATURE_INTENTS,
        **DAILY_INTENTS,
        **EXTRA_INTENTS,
    }
    matches = []
    for intent, data in all_intents.items():
        for kw in data["keywords"]:
            if kw in text:
                matches.append((len(kw), data["replies"].get(lang, data["replies"]["ar"])))
    if matches:
        matches.sort(key=lambda x: x[0], reverse=True)
        return random.choice(matches[0][1])
    for key, info in KNOWLEDGE_BASE.items():
        if key in text:
            return info
    return None

def nox_reply(prompt: str, selected_lang: str) -> str:
    lang = detect_tts_lang(prompt, selected_lang)

    # 1) فحص العقل المحلي (البرومبتات الخمسة) أولاً — يعمل فوراً وبدون أي API Key!
    local_ans = get_local_reply(prompt, lang)
    if local_ans:
        return local_ans

    # 2) إذا كان السؤال غير موجود في القواميس الخمسة، نستخدم Gemini إن كان المفتاح متاحاً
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
        except Exception:
            pass

    # 3) رد افتراضي لطيف بدون أي رسائل خطأ تقنية
    return {
        "ar": f"فهمت عليك: «{prompt}». جرب تسألني (من أنت؟)، (من صنعك؟)، (قول نكتة)، أو أسئلة عن الطبيعة والعلوم!",
        "am": f"ተረድቻለሁ: «{prompt}»። እስቲ (አንተ ማን ነህ?)፣ (ቀልድ ንገረኝ) ወይም ስለ ተፈጥሮ ጠይቀኝ!",
        "en": f"Got it: “{prompt}”. Try asking me (who are you?), (tell me a joke), or questions about nature and science!",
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

# 6. التصميم الاحترافي (CSS)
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
  .chat-row { display: flex; width: 100%; margin: 12px 0; }
  .chat-row-user { justify-content: flex-start !important; }
  .chat-row-bot { justify-content: flex-end !important; }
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

# 7. القائمة الجانبية
with st.sidebar:
    st.markdown("### NOX Settings")
    api_input = st.text_input(
        "Gemini API Key (اختياري)",
        value=st.session_state.gemini_api_key,
        type="password",
        placeholder="AIzaSy...",
        help="اختياري: البوت يعمل الآن بالعقل المحلي تلقائياً بدون مفتاح.",
    )
    if api_input != st.session_state.gemini_api_key:
        st.session_state.gemini_api_key = api_input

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
            typed_text = st.text_input("Message", placeholder="Ask NOX...", label_visibility="collapsed")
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
