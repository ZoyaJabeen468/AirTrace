"""Health advice per EPA PM2.5 category, in English and Urdu.

Based on US EPA AirNow guidance for PM2.5 ("Air Quality Guide for Particle Pollution")
and WHO advice. General information, not medical advice. Each entry: (English, Urdu).
Please have a doctor and a native Urdu reader review this before the site goes public.
"""

from __future__ import annotations

# per level: who is at risk, and what to do
LEVELS: dict[int, dict] = {
    0: {
        "who": ("No one.", "کسی کو خطرہ نہیں۔"),
        "do": [
            ("Enjoy normal outdoor activities.", "باہر کی معمول کی سرگرمیاں جاری رکھیں۔"),
            ("A good time to air out your home.", "گھر کو ہوا دینے کا اچھا وقت ہے۔"),
        ],
    },
    1: {
        "who": ("A few unusually sensitive people.", "صرف چند بہت حساس افراد۔"),
        "do": [
            (
                "Most people can be active outdoors as usual.",
                "زیادہ تر لوگ معمول کے مطابق باہر سرگرم رہ سکتے ہیں۔",
            ),
            (
                "If you are unusually sensitive, choose shorter or lighter outdoor exercise.",
                "اگر آپ بہت حساس ہیں تو باہر کم دیر یا ہلکی ورزش کریں۔",
            ),
        ],
    },
    2: {
        "who": (
            "Children and teenagers, older adults, pregnant women, people with asthma, lung or "
            "heart disease, and people who work outdoors.",
            "بچے اور نوعمر، بزرگ، حاملہ خواتین، دمہ، پھیپھڑوں یا دل کے مریض، اور باہر کام کرنے والے۔",
        ),
        "do": [
            (
                "Sensitive groups: make outdoor exercise shorter or lighter and take more breaks.",
                "حساس افراد: باہر ورزش کم یا ہلکی کریں اور زیادہ وقفے لیں۔",
            ),
            (
                "People with asthma: keep your reliever inhaler with you.",
                "دمہ کے مریض: اپنا ریلیور انہیلر ساتھ رکھیں۔",
            ),
            ("Everyone else: normal activity is fine.", "باقی سب: معمول کی سرگرمی ٹھیک ہے۔"),
        ],
    },
    3: {
        "who": (
            "Everyone may begin to feel effects; sensitive groups more seriously.",
            "ہر کوئی اثر محسوس کر سکتا ہے؛ حساس افراد زیادہ شدت سے۔",
        ),
        "do": [
            (
                "Sensitive groups: avoid long or hard outdoor activity; exercise indoors.",
                "حساس افراد: باہر لمبی یا سخت سرگرمی سے گریز کریں؛ ورزش گھر کے اندر کریں۔",
            ),
            (
                "Everyone: cut down long or hard outdoor activity.",
                "سب لوگ: باہر لمبی یا سخت سرگرمی کم کریں۔",
            ),
            (
                "Wear a well-fitted N95 or KN95 mask outdoors.",
                "باہر اچھی طرح فٹ N95 یا KN95 ماسک پہنیں۔",
            ),
            (
                "Keep windows and doors closed; run an air purifier if you have one.",
                "کھڑکیاں اور دروازے بند رکھیں؛ ایئر پیوریفائر ہو تو چلائیں۔",
            ),
        ],
    },
    4: {
        "who": (
            "Everyone; a serious risk for sensitive groups.",
            "سب لوگ؛ حساس افراد کے لیے سنگین خطرہ۔",
        ),
        "do": [
            (
                "Sensitive groups: avoid all outdoor physical activity and stay indoors.",
                "حساس افراد: باہر ہر جسمانی سرگرمی سے گریز کریں اور گھر کے اندر رہیں۔",
            ),
            (
                "Everyone: avoid long or hard outdoor activity.",
                "سب لوگ: باہر لمبی یا سخت سرگرمی سے گریز کریں۔",
            ),
            (
                "Schools and employers: move sport and outdoor work indoors or reschedule.",
                "اسکول اور ادارے: کھیل اور باہر کا کام اندر منتقل کریں یا وقت بدلیں۔",
            ),
            (
                "Wear an N95 or KN95 mask if you must go out.",
                "باہر جانا ضروری ہو تو N95 یا KN95 ماسک پہنیں۔",
            ),
        ],
    },
    5: {
        "who": ("Everyone: this is a health emergency level.", "سب لوگ: یہ صحت کی ہنگامی سطح ہے۔"),
        "do": [
            (
                "Everyone: avoid all outdoor physical activity.",
                "سب لوگ: باہر ہر جسمانی سرگرمی سے گریز کریں۔",
            ),
            (
                "Sensitive groups: stay indoors and keep activity low.",
                "حساس افراد: گھر کے اندر رہیں اور سرگرمی کم رکھیں۔",
            ),
            (
                "Make one clean-air room: windows closed, purifier on, no smoking or burning.",
                "ایک صاف ہوا والا کمرہ بنائیں: کھڑکیاں بند، پیوریفائر چالو، سگریٹ یا کچھ جلانا منع۔",
            ),
            (
                "Check on elderly relatives and neighbours.",
                "بزرگ رشتہ داروں اور پڑوسیوں کی خیریت معلوم کریں۔",
            ),
        ],
    },
}

# general advice: (title, [points])
TIPS: list[tuple[tuple[str, str], list[tuple[str, str]]]] = [
    (
        ("😷 Masks", "😷 ماسک"),
        [
            (
                "Use an N95 or KN95 mask that seals around your nose and chin.",
                "N95 یا KN95 ماسک استعمال کریں جو ناک اور ٹھوڑی کے گرد اچھی طرح بند ہو۔",
            ),
            (
                "Cloth and surgical masks stop little of the fine PM2.5 particles.",
                "کپڑے اور سرجیکل ماسک باریک PM2.5 ذرات کو بہت کم روکتے ہیں۔",
            ),
            (
                "Replace it when it gets dirty or hard to breathe through.",
                "گندا ہونے یا سانس لینے میں دشواری ہونے پر ماسک بدل دیں۔",
            ),
            (
                "Masks are hard for young children; keeping them indoors works better.",
                "چھوٹے بچوں کے لیے ماسک مشکل ہے؛ انہیں گھر کے اندر رکھنا بہتر ہے۔",
            ),
        ],
    ),
    (
        ("🏠 At home", "🏠 گھر میں"),
        [
            (
                "Keep windows closed while the air is bad; open them when it improves.",
                "ہوا خراب ہو تو کھڑکیاں بند رکھیں؛ بہتر ہونے پر کھولیں۔",
            ),
            (
                "A HEPA air purifier sized for the room helps most. Keep one room the cleanest.",
                "کمرے کے سائز کا HEPA ایئر پیوریفائر سب سے زیادہ مدد دیتا ہے۔ ایک کمرہ سب سے صاف رکھیں۔",
            ),
            (
                "Don't smoke or burn wood, rubbish or incense indoors.",
                "گھر کے اندر سگریٹ نہ پئیں اور لکڑی، کوڑا یا اگربتی نہ جلائیں۔",
            ),
            (
                "Use the kitchen exhaust fan when cooking. In a car, use air recirculation.",
                "کھانا پکاتے وقت ایگزاسٹ فین چلائیں۔ گاڑی میں ہوا کو ری سرکولیشن پر رکھیں۔",
            ),
        ],
    ),
    (
        ("🚑 Get medical help if", "🚑 فوراً طبی مدد لیں اگر"),
        [
            (
                "You have chest pain or tightness.",
                "سینے میں درد یا جکڑن ہو۔",
            ),
            (
                "Shortness of breath or wheezing doesn't settle with rest or your inhaler.",
                "سانس پھولنا یا سیٹی کی آواز آرام یا انہیلر سے ٹھیک نہ ہو۔",
            ),
            (
                "A cough won't stop, or you feel dizzy or unusually tired.",
                "کھانسی نہ رکے، یا چکر یا غیر معمولی تھکن محسوس ہو۔",
            ),
            (
                "Call Rescue 1122 or go to the nearest hospital. People with asthma: follow "
                "your asthma action plan.",
                "ریسکیو 1122 پر کال کریں یا قریبی ہسپتال جائیں۔ دمہ کے مریض اپنے ڈاکٹر کے بتائے "
                "ہوئے منصوبے پر عمل کریں۔",
            ),
        ],
    ),
]

SOURCE = (
    "Based on US EPA AirNow guidance for particle pollution (PM2.5) and WHO advice. "
    "General information, not medical advice: ask your doctor about your own health.",
    "یہ معلومات امریکی EPA (AirNow) کی PM2.5 رہنمائی اور عالمی ادارۂ صحت کے مشوروں پر مبنی ہیں۔ "
    "یہ عمومی معلومات ہیں، طبی مشورہ نہیں: اپنی صحت کے بارے میں اپنے ڈاکٹر سے پوچھیں۔",
)
