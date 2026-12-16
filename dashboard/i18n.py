"""English / Urdu text for the dashboard. One entry per string: key -> (English, Urdu).

Urdu was written for this project; please have a native reader check it before the
site goes public. Placeholders like {n} are filled in by t(key, n=...).
"""

from __future__ import annotations

STR: dict[str, tuple[str, str]] = {
    # header and navigation
    "title": ("AirTrace · Pakistan air quality", "ایئر ٹریس · پاکستان کی فضائی کیفیت"),
    "subtitle": (
        "Updated {when} UTC · PM2.5 in µg/m³ · days in Pakistan time · "
        "a student project, not an official advisory",
        "تازہ کاری {when} UTC · PM2.5 مائیکروگرام فی مکعب میٹر میں · دن پاکستانی وقت کے مطابق · "
        "طالب علم کا منصوبہ، سرکاری انتباہ نہیں",
    ),
    "page_overview": ("Overview", "جائزہ"),
    "page_city": ("City detail", "شہر کی تفصیل"),
    "page_health": ("Health advice", "صحت کے مشورے"),
    "page_compare": ("Compare cities", "شہروں کا موازنہ"),
    "page_fires": ("Fires & smoke", "آگ اور دھواں"),
    "page_forecasts": ("Forecasts", "پیش گوئیاں"),
    "page_reliability": ("Data reliability", "ڈیٹا کی ساکھ"),
    "page_alerts": ("Live alerts", "لائیو انتباہات"),
    "page_open": ("Open data", "اوپن ڈیٹا"),
    "footer": (
        "AirTrace · non-commercial student project · Air quality and weather data by "
        "[Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0) · Contains modified Copernicus "
        "Atmosphere Monitoring Service and Climate Change Service information 2026; neither the "
        "European Commission nor ECMWF is responsible for any use of it · Ground sensors via "
        "[OpenAQ](https://openaq.org) (AirGradient, Hawa Nama/PAQI, Clarity, AirNow) · Fires: "
        "NASA FIRMS · Full credits: Open data page · Code: github.com/ZoyaJabeen468/AirTrace",
        "ایئر ٹریس · غیر تجارتی طالب علم منصوبہ · فضائی معیار اور موسم کا ڈیٹا "
        "[Open-Meteo.com](https://open-meteo.com/) سے (CC BY 4.0) · اس میں Copernicus Atmosphere "
        "Monitoring Service اور Climate Change Service کی ترمیم شدہ معلومات 2026 شامل ہیں؛ اس کے "
        "کسی بھی استعمال کی ذمہ داری نہ یورپی کمیشن پر ہے نہ ECMWF پر · زمینی سینسر "
        "[OpenAQ](https://openaq.org) کے ذریعے (AirGradient، Hawa Nama/PAQI، Clarity، AirNow) · "
        "آگ: NASA FIRMS · مکمل حوالہ جات: اوپن ڈیٹا صفحہ · کوڈ: github.com/ZoyaJabeen468/AirTrace",
    ),
    # common words
    "city": ("City", "شہر"),
    "province": ("Province", "صوبہ"),
    "category": ("EPA category", "EPA درجہ"),
    "day": ("Day", "دن"),
    "period": ("Period", "مدت"),
    "days_n": ("{n} days", "{n} دن"),
    "pm25": ("PM2.5", "PM2.5"),
    "pm25_axis": ("PM2.5 (µg/m³)", "PM2.5 (µg/m³)"),
    "no_data": ("No data", "ڈیٹا دستیاب نہیں"),
    "cams_model": ("CAMS model", "CAMS ماڈل"),
    "best_estimate": ("Best estimate", "بہترین اندازہ"),
    "stale": (
        "These numbers are **{hours} hours old**: the data normally updates twice a day, so "
        "an update is overdue. Treat today's values with care.",
        "یہ اعداد **{hours} گھنٹے پرانے** ہیں: ڈیٹا عام طور پر دن میں دو بار تازہ ہوتا ہے، اس لیے "
        "تازہ کاری میں تاخیر ہے۔ آج کی قدروں کو احتیاط سے دیکھیں۔",
    ),
    "source": ("Source", "ذریعہ"),
    "how_title": ("How these numbers are made", "یہ اعداد کیسے بنتے ہیں"),
    "how_text": (
        "Each value is the **best available estimate** of the PM2.5 people breathe, from the "
        "first source available that hour:\n\n"
        "1. a **reference monitor** (regulatory grade), else\n"
        "2. the median of **3+ calibrated low-cost sensors** in the city, else\n"
        "3. the **CAMS model adjusted** to the city's own recent sensor data, else\n"
        "4. CAMS adjusted to **all cities'** sensor data (cities without sensors).\n\n"
        "Calibration against reference monitors cut the error of low-cost sensors by about a "
        "third; adjusting CAMS cut its error by about a fifth in cities it had never seen. "
        "Raw CAMS alone reads far too low in smog. Full method and test results: "
        "docs/CALIBRATION.md on GitHub.",
        "ہر قدر اس PM2.5 کا **بہترین دستیاب اندازہ** ہے جس میں لوگ سانس لیتے ہیں، اس گھنٹے میں "
        "دستیاب پہلے ذریعے سے:\n\n"
        "1. **معیاری مانیٹر**، ورنہ\n"
        "2. شہر کے **3 یا زیادہ کیلیبریٹ شدہ کم لاگت سینسروں** کا درمیانی عدد، ورنہ\n"
        "3. شہر کے اپنے حالیہ سینسر ڈیٹا کے مطابق **درست کیا گیا CAMS ماڈل**، ورنہ\n"
        "4. **تمام شہروں** کے سینسر ڈیٹا کے مطابق درست کیا گیا CAMS (جن شہروں میں سینسر نہیں)۔\n\n"
        "معیاری مانیٹروں سے کیلیبریشن نے کم لاگت سینسروں کی غلطی تقریباً ایک تہائی کم کی؛ CAMS کی "
        "درستی نے ان شہروں میں اس کی غلطی تقریباً پانچواں حصہ کم کی جو اس نے پہلے نہیں دیکھے تھے۔ "
        "اکیلا CAMS اسموگ میں بہت کم پڑھتا ہے۔ مکمل طریقہ اور نتائج: GitHub پر docs/CALIBRATION.md۔",
    ),
    "ground_sensors": ("Ground sensors", "زمینی سینسر"),
    # overview
    "day_shown": ("Day shown", "دکھایا گیا دن"),
    "most_polluted": ("Most polluted", "سب سے آلودہ"),
    "unhealthy_cities": ("Cities Unhealthy or worse", "غیر صحت بخش یا بدتر شہر"),
    "n_of_m": ("{n} of {m}", "{m} میں سے {n}"),
    "who_vs": ("Median city vs WHO guideline", "اوسط شہر بمقابلہ عالمی ادارۂ صحت حد"),
    "who_times": ("{x}× the limit", "حد سے {x} گنا"),
    "who_help": (
        "WHO 2021 guideline: 15 µg/m³ as a 24-hour mean",
        "عالمی ادارۂ صحت (2021) کی حد: 24 گھنٹے کی اوسط 15 مائیکروگرام",
    ),
    "map_title": ("Map: daily average PM2.5", "نقشہ: یومیہ اوسط PM2.5"),
    "map_caption": (
        "Circle colour = EPA category, size = PM2.5. Hover a city for details.",
        "دائرے کا رنگ = EPA درجہ، سائز = PM2.5۔ تفصیل کے لیے شہر پر کرسر رکھیں۔",
    ),
    "ranking": ("City ranking", "شہروں کی درجہ بندی"),
    "pm_day": ("PM2.5 day", "PM2.5 دن"),
    "avg_7d": ("7-day avg", "7 دن کی اوسط"),
    "sensors_7d": ("Sensors 7-day", "سینسر 7 دن"),
    "sensors_7d_help": (
        "Average of ground sensors in the city (blank = none)",
        "شہر کے زمینی سینسروں کی اوسط (خالی = کوئی سینسر نہیں)",
    ),
    "open_city": (
        "Click a row to open that city's page.",
        "کسی شہر کا صفحہ کھولنے کے لیے اس کی قطار پر کلک کریں۔",
    ),
    # city detail
    "choose_city": ("City", "شہر منتخب کریں"),
    "today_in": ("{city} on {day}", "{city}، {day}"),
    "advice": ("What to do", "کیا کریں"),
    "x_who": ("× WHO limit", "× عالمی حد"),
    "sensors_reporting": ("Ground sensors reporting", "رپورٹ کرنے والے سینسر"),
    "trend": ("Trend", "رجحان"),
    "trend_caption": (
        "Best estimate = reference monitors, then calibrated sensors, then the model adjusted "
        "to sensor data. The raw CAMS model is shown for comparison: it often reads far too low.",
        "بہترین اندازہ = معیاری مانیٹر، پھر کیلیبریٹ شدہ سینسر، پھر سینسر ڈیٹا کے مطابق درست کیا گیا "
        "ماڈل۔ موازنے کے لیے خام CAMS ماڈل دکھایا گیا ہے: یہ اکثر بہت کم پڑھتا ہے۔",
    ),
    "next_days": ("Forecast for the next days", "اگلے دنوں کی پیش گوئی"),
    "no_forecast": ("No forecast for this city yet.", "اس شہر کی ابھی کوئی پیش گوئی نہیں۔"),
    "smoke_today": (
        "Upwind smoke risk (last 48 h)",
        "ہوا کے رخ سے دھوئیں کا خطرہ (پچھلے 48 گھنٹے)",
    ),
    "attr_score": ("Smoke risk score", "دھوئیں کے خطرے کا اسکور"),
    "upwind_fires": ("Upwind fires", "ہوا کے رخ پر آگ"),
    "wind_from": ("Wind from", "ہوا کا رخ"),
    "heatmap_title": ("When is the air worst?", "ہوا کب سب سے زیادہ خراب ہوتی ہے؟"),
    "heatmap_caption": (
        "Average PM2.5 by month and hour of the day (Pakistan time), last 12 months. "
        "Darker = dirtier air.",
        "پچھلے 12 ماہ میں مہینے اور دن کے گھنٹے (پاکستانی وقت) کے لحاظ سے اوسط PM2.5۔ "
        "گہرا رنگ = زیادہ آلودہ ہوا۔",
    ),
    "hour": ("Hour of day", "دن کا گھنٹہ"),
    "month": ("Month", "مہینہ"),
    # compare
    "compare_pick": ("Cities (up to 4)", "شہر (زیادہ سے زیادہ 4)"),
    "compare_need": ("Pick at least one city.", "کم از کم ایک شہر منتخب کریں۔"),
    "compare_trend": ("Daily PM2.5", "یومیہ PM2.5"),
    "compare_days": ("Days in each EPA category", "ہر EPA درجے میں دن"),
    "compare_table": ("Summary", "خلاصہ"),
    "mean": ("Average", "اوسط"),
    "worst_day": ("Worst day", "بدترین دن"),
    "days_unhealthy": ("Days Unhealthy or worse", "غیر صحت بخش یا بدتر دن"),
    "days": ("Days", "دن"),
    # fires
    "fires_title": ("Fire hotspots, last 14 days", "آگ کے مقامات، پچھلے 14 دن"),
    "detections": ("Detections", "نشاندہیاں"),
    "high_conf": ("High confidence", "زیادہ یقینی"),
    "fire_power": ("Total fire power", "آگ کی کل طاقت"),
    "fires_caption": (
        "Orange = a satellite fire detection (NASA FIRMS); black = a monitored city.",
        "نارنجی = سیٹلائٹ سے آگ کی نشاندہی (NASA FIRMS)؛ سیاہ = زیرِ نگرانی شہر۔",
    ),
    "attr_title": (
        "Upwind smoke risk: fires upwind in the last 48 hours",
        "ہوا کے رخ سے دھوئیں کا خطرہ: پچھلے 48 گھنٹوں میں ہوا کے رخ پر آگ",
    ),
    "attr_caption": (
        "Score 0-100 = how heavy today's upwind fire smoke is compared with every city-day on "
        "record that had any (100 = the heaviest). It shows smoke that COULD reach the city, "
        "not smoke measured in the air.",
        "اسکور 0 تا 100 = آج ہوا کے رخ پر آگ کا دھواں ریکارڈ کے ان تمام دنوں کے مقابلے میں کتنا "
        "زیادہ ہے جن میں ایسی آگ تھی (100 = سب سے زیادہ)۔ یہ وہ دھواں دکھاتا ہے جو شہر تک پہنچ سکتا "
        "ہے، ہوا میں ناپا گیا دھواں نہیں۔",
    ),
    "score_0_100": ("Score (0-100)", "اسکور (0 تا 100)"),
    "band": ("Band", "درجہ"),
    "all_fires": ("All fires ≤300 km", "300 کلومیٹر تک تمام آگ"),
    "city_history": ("City history", "شہر کی تاریخ"),
    "limits_title": (
        "What this score can and cannot tell you",
        "یہ اسکور کیا بتا سکتا ہے اور کیا نہیں",
    ),
    "limits_text": (
        "**What the data shows.** In rice-stubble season (Oct–Nov), next-day PM2.5 averaged "
        "**{low} µg/m³ after days with no upwind smoke** and **{high} after High or Very high "
        "smoke days** (all cities).\n\n"
        "**But most of that gap was already there:** smoky days are also polluted winter days "
        "with still air. After removing what today's PM2.5 already predicts, the extra link "
        "to tomorrow is small (correlation **{beyond}** in the typical city, positive in "
        "**{pos} of {n}** cities). So the score is a weak but consistent warning sign, not "
        "proof that fires caused a city's pollution.\n\n"
        "**Not modelled:** how smoke actually travels and how high it rises, fires hidden by "
        "cloud or haze (satellites pass about twice a day), and local sources such as traffic, "
        "industry and brick kilns, which dominate most of the year.",
        "**ڈیٹا کیا دکھاتا ہے۔** دھان کی باقیات جلانے کے موسم (اکتوبر–نومبر) میں جن دنوں ہوا کے رخ "
        "پر دھواں نہیں تھا ان کے اگلے دن PM2.5 کی اوسط **{low}** رہی، اور زیادہ یا بہت زیادہ "
        "دھوئیں والے دنوں کے بعد **{high}** (تمام شہر)۔\n\n"
        "**مگر یہ فرق زیادہ تر پہلے سے موجود تھا:** دھوئیں والے دن سردیوں کے آلودہ اور ٹھہری ہوا والے "
        "دن بھی ہوتے ہیں۔ آج کا PM2.5 جو پیش گوئی پہلے ہی کرتا ہے اسے نکالنے کے بعد کل سے اضافی تعلق "
        "کم ہے (عام شہر میں تعلق **{beyond}**، **{n}** میں سے **{pos}** شہروں میں مثبت)۔ یعنی یہ "
        "اسکور ایک کمزور مگر مستقل انتباہی اشارہ ہے، اس بات کا ثبوت نہیں کہ آلودگی آگ کی وجہ سے ہوئی۔"
        "\n\n"
        "**جو شامل نہیں:** دھواں اصل میں کیسے سفر کرتا ہے اور کتنی بلندی تک جاتا ہے، بادل یا دھند "
        "میں چھپی آگ (سیٹلائٹ دن میں تقریباً دو بار گزرتے ہیں)، اور مقامی ذرائع جیسے ٹریفک، صنعت "
        "اور اینٹوں کے بھٹے، جو سال کے زیادہ تر حصے میں غالب رہتے ہیں۔",
    ),
    # forecasts
    "fc_title": ("Latest forecasts: daily mean PM2.5", "تازہ ترین پیش گوئیاں: یومیہ اوسط PM2.5"),
    "for_day": ("For day", "کس دن کے لیے"),
    "fc_caption": (
        "Our models forecast cities with ground sensors (their training truth); CAMS covers "
        "all 20. CAMS reads ~30 µg/m³ below the sensors.",
        "ہمارے ماڈل صرف زمینی سینسر والے شہروں کی پیش گوئی کرتے ہیں؛ CAMS تمام 20 شہروں کی۔ "
        "CAMS سینسروں سے تقریباً 30 کم پڑھتا ہے۔",
    ),
    "scorecard": (
        "Scorecard: how accurate is each forecast?",
        "اسکور کارڈ: ہر پیش گوئی کتنی درست ہے؟",
    ),
    "fc_set": ("Forecasts", "پیش گوئیاں"),
    "backtest": ("Backtest (Nov 2025 → now)", "بیک ٹیسٹ (نومبر 2025 سے اب تک)"),
    "live": ("Live (stored since Dec 2026)", "لائیو (دسمبر 2026 سے محفوظ)"),
    "no_scores": (
        "No scored forecasts in this set yet: the truth for them isn't in.",
        "اس سیٹ میں ابھی کوئی جانچی گئی پیش گوئی نہیں: اصل ڈیٹا ابھی نہیں آیا۔",
    ),
    "mae_axis": ("Mean absolute error (µg/m³), lower is better", "اوسط غلطی (µg/m³)، کم بہتر ہے"),
    "tomorrow": ("Tomorrow", "کل"),
    "day_after": ("Day after", "پرسوں"),
    "skill_caption": (
        "Skill = how much smaller the error is than 'tomorrow = today' on the same days.",
        "مہارت = انہی دنوں میں 'کل = آج' کے مقابلے میں غلطی کتنی کم ہے۔",
    ),
    "by_season": ("By season", "موسم کے لحاظ سے"),
    "by_city": ("By city", "شہر کے لحاظ سے"),
    "days_ahead": ("Days ahead", "کتنے دن آگے"),
    "season": ("Season", "موسم"),
    # reliability
    "rel_title": ("Source reliability, {month}", "ذرائع کی ساکھ، {month}"),
    "rel_caption": (
        "Score 0-100 = 20 % completeness + 20 % validity (not stuck / outlier) + 60 % "
        "agreement with the best ground truth in the city.",
        "اسکور 0 تا 100 = 20٪ مکمل پن + 20٪ درستی (اٹکا ہوا یا غیر معمولی نہیں) + 60٪ شہر کے "
        "بہترین زمینی ڈیٹا سے مطابقت۔",
    ),
    "reference": ("Reference monitors", "معیاری مانیٹر"),
    "low_cost": ("Low-cost sensors", "کم لاگت سینسر"),
    "last_data": ("{label} ({month}, last data)", "{label} ({month}، آخری ڈیٹا)"),
    "n_sources": ("{n} sources scored", "{n} ذرائع جانچے گئے"),
    "bias_title": (
        "How far off is the CAMS model? (mean bias vs ground truth)",
        "CAMS ماڈل کتنا غلط ہے؟ (زمینی ڈیٹا کے مقابلے میں اوسط فرق)",
    ),
    "bias_axis": ("CAMS minus ground truth (µg/m³)", "CAMS منفی زمینی ڈیٹا (µg/m³)"),
    "bias_caption": (
        "Negative = the model reads lower than the sensors (it under-estimates smog).",
        "منفی = ماڈل سینسروں سے کم پڑھتا ہے (یعنی اسموگ کو کم بتاتا ہے)۔",
    ),
    # alerts
    "alerts_title": ("Alerts from the streaming pipeline", "اسٹریمنگ پائپ لائن کے انتباہات"),
    "alerts_note": (
        "These alerts come from **test runs** of the real-time pipeline (Kafka + Spark). "
        "Each run mixes live readings with simulated street sensors, and one city gets a "
        "**simulated smog episode** (marked below). They show how the system works; they "
        "are not warnings about today's air.",
        "یہ انتباہات ریئل ٹائم پائپ لائن (Kafka + Spark) کے **آزمائشی رن** سے ہیں۔ ہر رن میں "
        "لائیو ریڈنگز کے ساتھ فرضی سینسر شامل ہوتے ہیں، اور ایک شہر میں **فرضی اسموگ** چلائی "
        "جاتی ہے (نیچے نشان زد)۔ یہ نظام کا کام دکھاتے ہیں؛ آج کی ہوا کے بارے میں انتباہ نہیں۔",
    ),
    "no_alerts": (
        "No alerts yet. Run the 'Streaming (Kafka + Spark)' workflow on GitHub.",
        "ابھی کوئی انتباہ نہیں۔ GitHub پر 'Streaming (Kafka + Spark)' ورک فلو چلائیں۔",
    ),
    "alerts_n": ("Alerts", "انتباہات"),
    "test_runs": ("Test runs", "آزمائشی رن"),
    "median_latency": ("Median delay", "اوسط تاخیر"),
    "max_latency": ("Slowest delivery", "سب سے سست ترسیل"),
    "latency_help": (
        "From the newest reading entering Kafka to the message being delivered. Target: "
        "under 60 s.",
        "Kafka میں تازہ ترین ریڈنگ آنے سے پیغام پہنچنے تک کا وقت۔ ہدف: 60 سیکنڈ سے کم۔",
    ),
    "hide_sim": ("Hide the simulated smog city", "فرضی اسموگ والا شہر چھپائیں"),
    "simulated": ("simulated smog", "فرضی اسموگ"),
    "all_clear": ("All clear", "فضا بہتر"),
    "latency_s": ("delivered in {s} s", "{s} سیکنڈ میں پہنچا"),
    "show_n": ("Showing the newest {n}", "تازہ ترین {n} دکھائے جا رہے ہیں"),
    # health
    "health_title": (
        "What the air means for your health",
        "ہوا آپ کی صحت کے لیے کیا معنی رکھتی ہے",
    ),
    "health_levels": (
        "The six levels, and cities at each on {day}",
        "چھ درجے، اور {day} کو ہر درجے کے شہر",
    ),
    "health_who": ("Who is at risk", "کس کو خطرہ ہے"),
    "health_do": ("What to do", "کیا کریں"),
    "health_today": ("Cities at this level", "اس درجے پر شہر"),
    "health_none": ("none", "کوئی نہیں"),
    "health_tips": ("Protect yourself", "اپنی حفاظت کریں"),
    # open data
    "download": ("Download the data", "ڈیٹا ڈاؤن لوڈ کریں"),
    "table": ("Table", "ٹیبل"),
    "rows": ("Rows", "قطاریں"),
    "card": (
        "Dataset card: every table and column, sources and licences",
        "ڈیٹا سیٹ کارڈ: ہر ٹیبل اور کالم، ذرائع اور لائسنس",
    ),
    "open_caption": (
        "The same files this website reads. Free to reuse under CC BY 4.0; please credit "
        "AirTrace and the original sources.",
        "یہی فائلیں یہ ویب سائٹ پڑھتی ہے۔ CC BY 4.0 کے تحت دوبارہ استعمال کی اجازت ہے؛ براہ کرم "
        "ایئر ٹریس اور اصل ذرائع کا حوالہ دیں۔",
    ),
}

MONTHS_UR = [
    "جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون",
    "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر",
]  # fmt: skip

# values that come from the data
BANDS_UR = {
    "None": "کوئی نہیں",
    "Low": "کم",
    "Elevated": "بڑھا ہوا",
    "High": "زیادہ",
    "Very high": "بہت زیادہ",
}
SEASONS_UR = {
    "All year": "پورا سال",
    "Spring (Mar-May)": "بہار (مارچ–مئی)",
    "Winter (Dec-Feb)": "سردی (دسمبر–فروری)",
    "Monsoon (Jun-Sep)": "مون سون (جون–ستمبر)",
    "Smog season (Oct-Nov)": "اسموگ کا موسم (اکتوبر–نومبر)",
}

# where a value comes from (fct_city_daily.pm25_best_source)
SOURCES = {
    "reference": ("Reference monitor", "معیاری مانیٹر"),
    "sensors": ("Calibrated ground sensors", "کیلیبریٹ شدہ زمینی سینسر"),
    "cams_city": (
        "Model adjusted to this city's sensors",
        "اس شہر کے سینسروں کے مطابق درست کیا گیا ماڈل",
    ),
    "cams_national": (
        "Model adjusted to national sensor data",
        "ملکی سینسر ڈیٹا کے مطابق درست کیا گیا ماڈل",
    ),
    "mixed": ("Mixed sources", "ملے جلے ذرائع"),
    "cams": ("Model (CAMS), unadjusted", "ماڈل (CAMS)، بغیر درستی"),
}
