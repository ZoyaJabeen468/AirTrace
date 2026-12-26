"""English / Urdu text for the dashboard. One entry per string: key -> (English, Urdu).

Urdu was written for this project; please have a native reader check it before the
site goes public. Placeholders like {n} are filled in by t(key, n=...).
"""

from __future__ import annotations

STR: dict[str, tuple[str, str]] = {
    "title": ("AirTrace · Pakistan air quality", "ایئر ٹریس · پاکستان کی فضائی کیفیت"),
    "updated": (
        "Data updated **{when}** (Pakistan time)",
        "ڈیٹا آخری بار تازہ ہوا: **{when}** (پاکستانی وقت)",
    ),
    "disclaimer": (
        "A student project, not an official warning service",
        "طالب علم کا منصوبہ، سرکاری انتباہی سروس نہیں",
    ),
    # today, the dark page (map, city monitor, alert monitor, forecasts)
    "td_mode_label": ("Which day the map shows", "نقشہ کس دن کا ہے"),
    "td_mode_d": ("Latest full day", "تازہ ترین مکمل دن"),
    "td_mode_t0": ("Outlook today", "آج کا اندازہ"),
    "td_mode_t1": ("Outlook tomorrow", "آنے والے کل کا اندازہ"),
    "td_mode_d_short": ("Latest day", "مکمل دن"),
    "td_bad_d": (
        "cities had unhealthy air or worse on {day}",
        "شہروں میں {day} کو ہوا غیر صحت بخش یا اس سے بھی خراب تھی",
    ),
    "td_bad_next": (
        "cities are expected to have unhealthy air or worse {when}, {day}",
        "شہروں میں {when}، {day} کو ہوا غیر صحت بخش یا اس سے بھی خراب رہنے کا امکان ہے",
    ),
    "td_avg_of": ("Average of {day}", "{day} کی اوسط"),
    "td_for": ("Expected average for {when}, {day}", "{when}، {day} کی متوقع اوسط"),
    "td_newest": (
        "Newest sensor reading: {when} · {fresh}",
        "تازہ ترین سینسر ریڈنگ: {when} · {fresh}",
    ),
    "td_nosensor": (
        "No sensor reading in the last 7 days",
        "پچھلے 7 دنوں میں کوئی سینسر ریڈنگ نہیں",
    ),
    "td_open": ("Open the city page", "شہر کا صفحہ کھولیں"),
    "td_kind_s": ("Measured by sensors", "سینسروں سے ناپا گیا"),
    "td_kind_p": ("Prediction", "پیش گوئی"),
    "td_from": ("Where the numbers come from", "اعداد کہاں سے آتے ہیں"),
    "td_monitor": ("City monitor", "شہروں کی نگرانی"),
    "td_monitor_sub": (
        "Dirtiest first, grouped by air level. Select a city to open its page.",
        "سب سے آلودہ شہر پہلے، ہوا کے درجے کے مطابق۔ شہر کا صفحہ کھولنے کے لیے اسے منتخب کریں۔",
    ),
    "td_bars_note": (
        "Bars: one for each of the last 30 days. Taller means more pollution and the colour is the air level. A filled bar was measured, a half-filled one is partly estimated, an empty one is a computer estimate, and a gap is a day without data.",
        "ستون: پچھلے 30 دنوں میں سے ہر دن کا ایک۔ اونچا ستون زیادہ آلودگی اور رنگ ہوا کا درجہ ہے۔ بھرا ہوا ستون ناپا گیا، آدھا بھرا جزوی اندازہ، خالی ستون کمپیوٹر اندازہ، اور خالی جگہ وہ دن جس کا ڈیٹا نہیں۔",
    ),
    "td_group_n": ("{n} cities", "{n} شہر"),
    "td_group_1": ("1 city", "1 شہر"),
    "td_col_7": ("7-day average", "7 دن کی اوسط"),
    "td_col_30": ("Last 30 days", "پچھلے 30 دن"),
    "td_bars": (
        "{city}, last 30 days: lowest {lo}, highest {hi} µg/m³",
        "{city}، پچھلے 30 دن: کم سے کم {lo}، زیادہ سے زیادہ {hi} µg/m³",
    ),
    "td_show_all": ("Show all {n} cities", "تمام {n} شہر دکھائیں"),
    "td_show_less": ("Show fewer cities", "کم شہر دکھائیں"),
    "td_alerts": ("Alert monitor", "الرٹ کی نگرانی"),
    "td_n_cities": ("{n} of {m} cities", "{m} میں سے {n} شہر"),
    "td_see_monitor": ("See the alert monitor", "الرٹ کی نگرانی دیکھیں"),
    "td_corrected": ("Computer estimate, corrected", "کمپیوٹر اندازہ، درست کیا گیا"),
    "td_fc": ("Forecast overview", "پیش گوئی کا جائزہ"),
    "td_fc_sub": (
        "From the latest full day to {when}, {day}, in the cities that have a forecast of our own.",
        "تازہ ترین مکمل دن سے {when}، {day} تک، ان شہروں میں جن کی ہماری اپنی پیش گوئی ہے۔",
    ),
    "td_fc_pred": ("Our prediction for {day}", "{day} کے لیے ہماری پیش گوئی"),
    "td_fc_range": ("Range from past tests", "پچھلی جانچوں سے بنی حد"),
    "td_fc_norange": (
        "No range is drawn where past tests did not support one. Real forecasts may miss more often than tests.",
        "جہاں پچھلی جانچوں نے حد کی تائید نہیں کی وہاں حد نہیں دکھائی گئی۔ اصل پیش گوئیاں جانچ سے زیادہ غلط ہو سکتی ہیں۔",
    ),
    "td_fc_held": (
        "**Withheld:** {cities}. The latest day with enough sensor data for a forecast is missing or more than two days back, so their numbers are not shown here.",
        "**روکی گئی پیش گوئیاں:** {cities}۔ پیش گوئی کے لیے کافی سینسر ڈیٹا والا آخری دن موجود نہیں یا دو دن سے زیادہ پہلے کا ہے، اس لیے ان کے اعداد یہاں نہیں دکھائے گئے۔",
    ),
    "td_fc_warned": (
        "⚠ Made from incomplete, 2-day-old or unrecorded input data.",
        "⚠ نامکمل، 2 دن پرانے یا ریکارڈ نہ کیے گئے ڈیٹا سے بنی۔",
    ),
    "td_fc_other": (
        "The other {n} cities have no forecast of our own. Their alerts use a corrected computer estimate.",
        "باقی {n} شہروں کی ہماری اپنی پیش گوئی نہیں۔ ان کے الرٹ درست کیے گئے کمپیوٹر اندازے پر چلتے ہیں۔",
    ),
    "td_fc_none": ("No forecast for this day yet.", "اس دن کی ابھی کوئی پیش گوئی نہیں۔"),
    # overview
    "ov_intro": (
        "**PM2.5** is tiny smoke and dust that gets deep into the lungs. Under 9 is good; over 55 is unhealthy for everyone.",
        "**PM2.5** دھوئیں اور گرد کے وہ باریک ذرات ہیں جو پھیپھڑوں میں گہرائی تک جاتے ہیں۔ 9 سے کم اچھا ہے؛ 55 سے زیادہ سب کے لیے نقصان دہ ہے۔",
    ),
    "ov_title": ("Air quality across Pakistan", "پاکستان بھر میں ہوا کا معیار"),
    "ov_when": ("Latest full day: {day}", "تازہ ترین مکمل دن: {day}"),
    "ov_unhealthy": (
        "Unhealthy air in {n} of {m} cities",
        "{m} میں سے {n} شہروں میں غیر صحت بخش ہوا",
    ),
    "ov_none": ("No city had unhealthy air", "کسی شہر میں ہوا غیر صحت بخش نہیں تھی"),
    "ov_cover": (
        "How sure is this? **{s}** cities were measured by sensors, **{x}** partly, and **{e}** have only a computer estimate. Cities not fully measured are striped.",
        "یہ کتنا یقینی ہے؟ **{s}** شہر سینسروں سے ناپے گئے، **{x}** جزوی طور پر، اور **{e}** کا صرف کمپیوٹر اندازہ ہے۔ جو شہر پوری طرح ناپے نہیں گئے وہ دھاری دار ہیں۔",
    ),
    "ov_middle": ("Middle city of all {m}", "تمام {m} شہروں کا درمیانی شہر"),
    "ov_middle_note": (
        "{x} times the WHO daily guideline of 15",
        "عالمی ادارۂ صحت کی یومیہ حد (15) کا {x} گنا",
    ),
    "ov_best": ("Cleanest air (sensor-measured)", "سب سے صاف ہوا (سینسر سے)"),
    "ov_next": ("Unhealthy air expected {when}", "{when} غیر صحت بخش ہوا متوقع"),
    "ov_map_sub": (
        "Average PM2.5 on {day}, in µg/m³. Bigger circle = more pollution. Select a city to open its page.",
        "{day} کی اوسط PM2.5، µg/m³ میں۔ بڑا دائرہ = زیادہ آلودگی۔ شہر کا صفحہ کھولنے کے لیے اسے منتخب کریں۔",
    ),
    "ov_rank_sub": (
        "PM2.5 in µg/m³. Select a city to open its page.",
        "PM2.5، µg/m³ میں۔ شہر کا صفحہ کھولنے کے لیے اسے منتخب کریں۔",
    ),
    "ov_week": ("7-day avg {v}", "7 دن کی اوسط {v}"),
    "ov_table": ("See all cities as a table", "تمام شہر جدول میں دیکھیں"),
    "ov_month": (
        "Cities at each air level, last 30 days",
        "ہوا کے ہر درجے پر کتنے شہر، پچھلے 30 دن",
    ),
    "ov_month_sub": (
        "Each bar is one day. A shorter bar means some cities had no data that day; nothing is filled in. Measured and estimated cities are counted together.",
        "ہر ستون ایک دن ہے۔ چھوٹا ستون یعنی اس دن کچھ شہروں کا ڈیٹا نہیں تھا؛ کچھ بھرا نہیں گیا۔ ناپے گئے اور اندازے والے شہر ساتھ گنے گئے ہیں۔",
    ),
    "ov_cities_axis": ("Number of cities", "شہروں کی تعداد"),
    # city page
    "ct_average": ("Average PM2.5 on {day}", "{day} کی اوسط PM2.5"),
    "ct_about": ("About this number", "اس عدد کے بارے میں"),
    "ct_newest": ("Newest sensor reading", "تازہ ترین سینسر ریڈنگ"),
    "ct_none_week": ("None in the last 7 days", "پچھلے 7 دنوں میں کوئی نہیں"),
    "ct_cams": ("Computer estimate on its own (CAMS)", "صرف کمپیوٹر اندازہ (CAMS)"),
    "ct_cams_note": ("A model, not a measurement", "ایک ماڈل، پیمائش نہیں"),
    "ct_smoke_sub": (
        "Last 2 days. Smoke that could arrive on the wind, not smoke measured in the air.",
        "پچھلے 2 دن۔ وہ دھواں جو ہوا کے ساتھ آ سکتا ہے، ہوا میں ناپا گیا دھواں نہیں۔",
    ),
    "ct_alerts": ("Smog alerts for this city", "اس شہر کے اسموگ الرٹ"),
    "ct_alerts_sub": (
        "What the alerts use for today and tomorrow. An alert is sent when the level is Unhealthy or worse.",
        "الرٹ آج اور کل کے لیے کیا استعمال کرتے ہیں۔ درجہ غیر صحت بخش یا اس سے خراب ہو تو الرٹ بھیجا جاتا ہے۔",
    ),
    "ct_alerts_none": (
        "No alert outlook for this city right now.",
        "اس وقت اس شہر کے لیے الرٹ کا کوئی اندازہ نہیں۔",
    ),
    # get alerts
    "al_our": ("Our forecast", "ہماری پیش گوئی"),
    "al_basis": ("Based on", "بنیاد"),
    "al_about": ("About the forecasts marked ⚠", "⚠ والی پیش گوئیوں کے بارے میں"),
    "al_outlook_sub": (
        "Expected average PM2.5 for the whole day, in µg/m³. These are predictions and estimates, not measurements.",
        "پورے دن کی متوقع اوسط PM2.5، µg/m³ میں۔ یہ پیش گوئیاں اور اندازے ہیں، پیمائش نہیں۔",
    ),
    "al_step_city": ("Your city", "آپ کا شہر"),
    # compare
    "cmp_intro": (
        "Put up to four cities next to each other: daily pollution, days at each air level and a short summary.",
        "چار تک شہر ساتھ ساتھ دیکھیں: روزانہ آلودگی، ہوا کے ہر درجے کے دن اور مختصر خلاصہ۔",
    ),
    "cmp_units": (
        "Average and worst day in µg/m³ of PM2.5. Unhealthy days: 55.5 or more.",
        "اوسط اور بدترین دن PM2.5 کے µg/m³ میں۔ غیر صحت بخش دن: 55.5 یا زیادہ۔",
    ),
    # fires
    "fr_intro": (
        "Where satellites see fires, and which cities the wind could carry their smoke to.",
        "سیٹلائٹ کہاں آگ دیکھتے ہیں، اور ہوا ان کا دھواں کن شہروں تک لا سکتی ہے۔",
    ),
    "fr_period": ("last 14 days", "پچھلے 14 دن"),
    "fr_high_note": ("high-confidence detections", "زیادہ یقین والی نشاندہی"),
    "fr_fire": ("Fire seen by satellite", "سیٹلائٹ سے نظر آنے والی آگ"),
    "fr_conf_low": ("less certain", "کم یقینی"),
    "fr_conf_nominal": ("likely", "غالباً"),
    "fr_conf_high": ("almost certain", "تقریباً یقینی"),
    "fr_history": ("Smoke risk over time", "وقت کے ساتھ دھوئیں کا خطرہ"),
    "fr_history_sub": (
        "One bar per day, last 120 days. No bar = no risk score that day or a score of 0.",
        "ہر دن ایک ستون، پچھلے 120 دن۔ ستون نہیں = اس دن خطرے کا عدد نہیں یا 0۔",
    ),
    # experts' pages
    "fc_units": (
        "Daily average PM2.5 in µg/m³. All numbers here are predictions, not measurements.",
        "یومیہ اوسط PM2.5، µg/m³ میں۔ یہاں تمام اعداد پیش گوئیاں ہیں، پیمائش نہیں۔",
    ),
    "sc_live_note": (
        "Real forecasts began in December 2026 and cover only a short time, so these averages can still change a lot.",
        "اصل پیش گوئیاں دسمبر 2026 میں شروع ہوئیں اور ابھی تھوڑے عرصے کی ہیں، اس لیے یہ اوسط ابھی کافی بدل سکتی ہیں۔",
    ),
    "rel_intro": (
        "How much of each city's data is really measured, how dependable each kind of source is, and how far off the computer estimate is.",
        "ہر شہر کا کتنا ڈیٹا واقعی ناپا گیا، ہر قسم کا ذریعہ کتنا قابلِ اعتماد ہے، اور کمپیوٹر اندازہ کتنا غلط ہوتا ہے۔",
    ),
    "bias_low": ("Reads too low", "کم بتاتا ہے"),
    "bias_high": ("Reads too high", "زیادہ بتاتا ہے"),
    "words_levels": ("The six air levels", "ہوا کے چھ درجے"),
    "words_levels_sub": (
        "PM2.5 in µg/m³, average over a day (US EPA levels).",
        "PM2.5، µg/m³ میں، دن کی اوسط (امریکی EPA کے درجے)۔",
    ),
    "words_terms": ("Terms", "اصطلاحات"),
    "wd_numbers": ("The numbers", "اعداد"),
    "wd_rest": ("Forecasts, smoke and time", "پیش گوئی، دھواں اور وقت"),
    "wd_hair": ("Large circle: a hair, cut across", "بڑا دائرہ: بال کا کٹا ہوا سرا"),
    "wd_dot": ("Dot: PM2.5, to the same scale", "نقطہ: PM2.5، اسی پیمانے پر"),
    "wd_dia": ("Our predictions are drawn like this", "ہماری پیش گوئی یوں دکھائی جاتی ہے"),
    "wd_h": ("{n} h", "{n} گھنٹے"),
    "wd_d": ("{n} d", "{n} دن"),
    "open_tables": ("Tables", "جدول"),
    "open_tables_sub": (
        "{n} tables, updated together with this website.",
        "{n} جدول، جو اس ویب سائٹ کے ساتھ تازہ ہوتے ہیں۔",
    ),
    # P0.3 step 6: which day a forecast is for, when it was made and from which data
    "day_yesterday": ("Yesterday", "گزشتہ کل"),
    "day_today": ("Today", "آج"),
    "day_tomorrow": ("Tomorrow", "کل"),
    "day_after_tomorrow": ("Day after tomorrow", "پرسوں"),
    "fc_made": ("Made {when} (Pakistan time)", "بنی: {when} (پاکستانی وقت)"),
    "fc_data_to": ("qualifying sensor data up to {day}", "قابلِ اعتماد سینسر ڈیٹا {day} تک"),
    "fc_qualifying": (
        "Qualifying sensor data = at least 18 hours of a day measured by an official monitor or at least 3 sensors. Newer readings from fewer sensors are shown above, but our forecast does not use them.",
        "قابلِ اعتماد سینسر ڈیٹا = دن کے کم از کم 18 گھنٹے کسی سرکاری مانیٹر یا کم از کم 3 سینسروں نے ناپے ہوں۔ اس سے کم سینسروں کی تازہ ریڈنگز اوپر دکھائی جاتی ہیں، مگر ہماری پیش گوئی انہیں استعمال نہیں کرتی۔",
    ),
    "fc_when": ("Day", "دن"),
    "fc_made_col": ("Made (Pakistan time)", "کب بنی (پاکستانی وقت)"),
    "fc_data_to_col": ("Qualifying sensor data up to", "قابلِ اعتماد سینسر ڈیٹا کب تک"),
    "tag_forecast": ("Prediction, not a measurement", "پیش گوئی، پیمائش نہیں"),
    "open_city_of": ("Open the page for {city}", "{city} کا صفحہ کھولیں"),
    "page_overview": ("Today", "آج"),
    "page_city": ("My city", "میرا شہر"),
    "page_health": ("Health advice", "صحت کے مشورے"),
    "page_compare": ("Compare cities", "شہروں کا موازنہ"),
    "page_fires": ("Smoke from fires", "آگ کا دھواں"),
    "page_forecasts": ("Forecast accuracy", "پیش گوئی کتنی درست"),
    "page_reliability": ("Which data to trust", "کس ڈیٹا پر بھروسہ"),
    "page_alerts": ("Test alerts", "آزمائشی الرٹ"),
    "page_open": ("Download data", "ڈیٹا ڈاؤن لوڈ"),
    "footer": (
        "AirTrace · non-commercial student project · Air quality and weather data by [Open-Meteo.com](https://open-meteo.com/) (CC BY 4.0) · Contains modified Copernicus Atmosphere Monitoring Service and Climate Change Service information 2026; neither the European Commission nor ECMWF is responsible for any use of it · Ground sensors via [OpenAQ](https://openaq.org) (AirGradient, Hawa Nama/PAQI, Clarity, AirNow) · Fires: NASA FIRMS · Full credits: Open data page · Code: github.com/ZoyaJabeen468/AirTrace",
        "ایئر ٹریس · غیر تجارتی طالب علم منصوبہ · فضائی معیار اور موسم کا ڈیٹا [Open-Meteo.com](https://open-meteo.com/) سے (CC BY 4.0) · اس میں Copernicus Atmosphere Monitoring Service اور Climate Change Service کی ترمیم شدہ معلومات 2026 شامل ہیں؛ اس کے کسی بھی استعمال کی ذمہ داری نہ یورپی کمیشن پر ہے نہ ECMWF پر · زمینی سینسر [OpenAQ](https://openaq.org) کے ذریعے (AirGradient، Hawa Nama/PAQI، Clarity، AirNow) · آگ: NASA FIRMS · مکمل حوالہ جات: اوپن ڈیٹا صفحہ · کوڈ: github.com/ZoyaJabeen468/AirTrace",
    ),
    "city": ("City", "شہر"),
    "category": ("Air level", "ہوا کا درجہ"),
    "day": ("Day", "دن"),
    "period": ("Period", "مدت"),
    "days_n": ("{n} days", "{n} دن"),
    "days_1": ("1 day", "1 دن"),
    "pm25": ("Pollution (PM2.5)", "آلودگی (PM2.5)"),
    "pm25_axis": ("Pollution, PM2.5 (µg/m³)", "آلودگی، PM2.5 (µg/m³)"),
    "no_data": ("No data", "ڈیٹا دستیاب نہیں"),
    "cams_model": ("Computer estimate (CAMS)", "کمپیوٹر کا اندازہ (CAMS)"),
    "best_estimate": ("Our number", "ہمارا عدد"),
    "stale": (
        "These numbers are **{hours} hours old**: the data normally updates twice a day, so an update is overdue. Treat today's values with care.",
        "یہ اعداد **{hours} گھنٹے پرانے** ہیں: ڈیٹا عام طور پر دن میں دو بار تازہ ہوتا ہے، اس لیے تازہ کاری میں تاخیر ہے۔ آج کی قدروں کو احتیاط سے دیکھیں۔",
    ),
    "source": ("Where the number comes from", "یہ عدد کہاں سے"),
    # P0-2: what kind of number it is, and how fresh
    "prov_measured": ("Sensor measured", "سینسر سے ناپا گیا"),
    "prov_calibrated": ("Sensor measured, calibrated", "سینسر سے ناپا گیا، درست کیا گیا"),
    "prov_mixed": ("Partly estimated", "جزوی اندازہ"),
    "prov_estimated": ("Computer estimate", "کمپیوٹر اندازہ"),
    "prov_unavailable": ("No data", "ڈیٹا دستیاب نہیں"),
    "fresh_fresh": ("Fresh", "تازہ"),
    "fresh_delayed": ("Delayed", "تاخیر سے"),
    "fresh_stale": ("Old", "پرانا"),
    "fresh_unavailable": ("No recent reading", "کوئی حالیہ ریڈنگ نہیں"),
    "data_col": ("Data", "ڈیٹا"),
    "rank_show": ("Show", "دکھائیں"),
    "cov_disagree": ("⚠ Sensors disagree", "⚠ سینسر متفق نہیں"),
    "prov_disagree_chip": ("⚠ Sensors disagree", "⚠ سینسر متفق نہیں"),
    "city_disagree_warn": (
        "**The 2 sensors here disagree.** In {h} of {n} sensor hours one read more than twice the other (and more than 30 apart). The number shown is their average: we cannot tell which sensor is right. Smog alerts for this city do not rely on these readings.",
        "**یہاں کے 2 سینسر متفق نہیں۔** {n} میں سے {h} سینسر گھنٹوں میں ایک سینسر نے دوسرے سے دو گنا سے زیادہ (اور 30 سے زیادہ فرق) بتایا۔ دکھایا گیا عدد دونوں کی اوسط ہے: ہم نہیں بتا سکتے کہ کون سا سینسر درست ہے۔ اس شہر کے اسموگ الرٹ ان ریڈنگز پر انحصار نہیں کرتے۔",
    ),
    "fc_cams_raw": ("Computer estimate (CAMS), uncorrected", "کمپیوٹر اندازہ (CAMS)، بغیر درستی"),
    # P0.3 step 2: how the input data behind our forecast is described (forecast_rules.py)
    "fc_line_withheld": ("temporarily withheld", "عارضی طور پر روک دی گئی"),
    "fc_line_unavailable": ("not available", "دستیاب نہیں"),
    "fc_note_complete": (
        "Our forecast was made {when} (Pakistan time) from a complete day of data for {day}, including sensor readings from that day.",
        "ہماری پیش گوئی {when} (پاکستانی وقت) پر {day} کے پورے دن کے ڈیٹا سے بنی، جس میں اسی دن کی سینسر ریڈنگز شامل ہیں۔",
    ),
    "fc_note_partial": (
        "This prediction was generated before a complete day's input data was available (made {when}, Pakistan time; latest sensor data: {truth}). Treat it with extra caution.",
        "یہ پیش گوئی پورے دن کا ڈیٹا آنے سے پہلے بنی ({when} پاکستانی وقت؛ تازہ ترین سینسر ڈیٹا: {truth})۔ اسے زیادہ احتیاط سے دیکھیں۔",
    ),
    "fc_note_dated": (
        "This prediction uses sensor data that is {age} days old (latest: {truth}). Treat it with extra caution.",
        "یہ پیش گوئی {age} دن پرانے سینسر ڈیٹا پر مبنی ہے (آخری: {truth})۔ اسے زیادہ احتیاط سے دیکھیں۔",
    ),
    "fc_note_stale": (
        "Our model forecast is temporarily withheld because the latest qualifying sensor data is more than two days old (latest: {truth}, {age} days before the forecast was made). Forecasts without recent sensor data were clearly less accurate in our tests.",
        "ہماری ماڈل پیش گوئی عارضی طور پر روک دی گئی ہے کیونکہ قابلِ اعتماد سینسر کا تازہ ترین ڈیٹا دو دن سے زیادہ پرانا ہے (آخری: {truth}، پیش گوئی سے {age} دن پہلے)۔ ہمارے جائزوں میں تازہ سینسر ڈیٹا کے بغیر پیش گوئیاں واضح طور پر کم درست نکلیں۔",
    ),
    "fc_note_unavailable": (
        "Our model forecast is unavailable because the required input data was not available.",
        "ہماری ماڈل پیش گوئی دستیاب نہیں کیونکہ اس کے لیے ضروری ڈیٹا موجود نہیں تھا۔",
    ),
    "fc_note_not_recorded": (
        "Input-data freshness was not recorded when this forecast was issued.",
        "جب یہ پیش گوئی بنی، تب یہ ریکارڈ نہیں کیا گیا کہ اس کا ڈیٹا کتنا تازہ تھا۔",
    ),
    "fc_note_unknown": (
        "The freshness of this forecast's input data could not be read.",
        "اس پیش گوئی کے ڈیٹا کی تازگی معلوم نہیں ہو سکی۔",
    ),
    # P0.3 step 5: what past tests say about a forecast made from complete data
    "fc_range": ("Range from past tests: {lo} to {hi}", "ماضی کی جانچ سے حد: {lo} سے {hi} تک"),
    "fc_range_failed": (
        "No range shown: it did not pass our check here",
        "حد نہیں دکھائی گئی: یہ یہاں ہماری جانچ پر پوری نہیں اتری",
    ),
    "fc_range_few": (
        "No range shown: too few past forecasts here",
        "حد نہیں دکھائی گئی: یہاں ماضی کی پیش گوئیاں بہت کم ہیں",
    ),
    "fc_record": (
        "Average miss in past tests: {a} (simply repeating the last sensor day: {b})",
        "ماضی کی جانچ میں اوسط غلطی: {a} (صرف آخری سینسر والا دن دہرانے پر: {b})",
    ),
    "fc_record_better_than_persistence": (
        "our forecast was closer",
        "ہماری پیش گوئی زیادہ قریب رہی",
    ),
    "fc_record_no_clear_difference": ("no clear difference", "کوئی واضح فرق نہیں"),
    "fc_record_worse_than_persistence": ("our forecast was worse", "ہماری پیش گوئی کم درست رہی"),
    "fc_record_insufficient": (
        "Too few past forecasts here to say how close this one may be",
        "یہاں ماضی کی پیش گوئیاں اتنی کم ہیں کہ اس کی درستی کا اندازہ نہیں دیا جا سکتا",
    ),
    "fc_range_note": (
        "Range: in about 8 of 10 past-year tests here, the measured air fell inside a range made this way, often fewer in smog season. The rest fell outside, so it is not a guarantee, and real forecasts may miss more often than tests.",
        "حد: پچھلے سال کی تقریباً 10 میں سے 8 جانچوں میں ناپی گئی ہوا اس طرح بنی حد کے اندر رہی، اسموگ کے موسم میں اکثر اس سے کم۔ باقی اس سے باہر رہیں، اس لیے یہ ضمانت نہیں، اور اصل پیش گوئیاں جانچ سے زیادہ غلط ہو سکتی ہیں۔",
    ),
    "fc_record_not_here": (
        "Past test results are for forecasts made from a complete day of data, so they are not shown for this one.",
        "ماضی کی جانچ کے نتائج پورے دن کے ڈیٹا سے بنی پیش گوئیوں کے ہیں، اس لیے اس کے ساتھ نہیں دکھائے گئے۔",
    ),
    "fc_note_cams": (
        "The computer estimate (CAMS) comes from a global atmospheric model: it is not a sensor measurement and not our forecast.",
        "کمپیوٹر اندازہ (CAMS) ایک عالمی ماحولیاتی ماڈل سے آتا ہے: یہ سینسر کی پیمائش نہیں اور ہماری پیش گوئی بھی نہیں۔",
    ),
    "fc_input": ("Input data", "ان پٹ ڈیٹا"),
    "fc_truth_age": ("Sensor data age (days)", "سینسر ڈیٹا کی عمر (دن)"),
    "fc_public": ("Our forecast on public pages", "عام صفحات پر ہماری پیش گوئی"),
    "fc_state_complete": ("Complete", "مکمل"),
    "fc_state_partial": ("Partial day", "نامکمل دن"),
    "fc_state_dated": ("Sensor data 2 days old", "سینسر ڈیٹا 2 دن پرانا"),
    "fc_state_stale": ("Sensor data too old", "سینسر ڈیٹا بہت پرانا"),
    "fc_state_unavailable": ("Inputs unavailable", "ان پٹ دستیاب نہیں"),
    "fc_state_not_recorded": ("Not recorded (older forecast)", "ریکارڈ نہیں (پرانی پیش گوئی)"),
    "fc_state_unknown": ("Unknown", "نامعلوم"),
    "fc_pub_shown": ("Shown", "دکھائی جاتی ہے"),
    "fc_pub_warned": ("Shown with a warning", "انتباہ کے ساتھ دکھائی جاتی ہے"),
    "fc_pub_noted": (
        "Shown, input freshness not recorded",
        "دکھائی جاتی ہے، ڈیٹا کی تازگی ریکارڈ نہیں",
    ),
    "fc_pub_withheld": ("Withheld", "روک دی گئی"),
    # P0.3 step 3: accuracy by input-data quality (experts' page)
    "fq_title": ("Accuracy by input data quality", "ان پٹ ڈیٹا کے معیار کے لحاظ سے درستگی"),
    "fq_intro": (
        "How close the forecasts were, grouped by how fresh and complete their sensor data "
        "was when they were made. Each group is compared with persistence (the last sensor "
        "day repeated) on exactly the same days. These are averages: fresh data does not make "
        "any single forecast right.",
        "پیش گوئیاں کتنی قریب رہیں، اس لحاظ سے کہ بناتے وقت ان کا سینسر ڈیٹا کتنا تازہ اور "
        "مکمل تھا۔ ہر گروپ کا موازنہ انہی دنوں پر 'آخری سینسر والا دن دہرانے' سے کیا گیا ہے۔ "
        "یہ اوسط ہیں: تازہ ڈیٹا کسی ایک پیش گوئی کے درست ہونے کی ضمانت نہیں۔",
    ),
    "fq_grouping": ("Group by", "گروپ بندی"),
    "fq_model": ("Model", "ماڈل"),
    "fq_g_input_status": ("Input status (pipeline)", "ان پٹ کی حالت (پائپ لائن)"),
    "fq_g_display_state": ("Website rule (2-day limit)", "ویب سائٹ کا اصول (2 دن کی حد)"),
    "fq_g_issue_day_truth": ("Sensor data on the issue day", "پیش گوئی کے دن کا سینسر ڈیٹا"),
    "fq_g_truth_age": ("Age of newest sensor data", "تازہ ترین سینسر ڈیٹا کی عمر"),
    "fq_g_issue_truth_hours": (
        "Sensor hours on the issue day",
        "پیش گوئی کے دن سینسر ڈیٹا کے گھنٹے",
    ),
    "fq_g_weather_source": ("Weather data", "موسمی ڈیٹا"),
    "fq_all": ("All forecasts", "تمام پیش گوئیاں"),
    "fq_in_complete": ("Complete", "مکمل"),
    "fq_in_partial": (
        "Partial (no sensor day of its own, or day not over)",
        "جزوی (اپنے دن کا سینسر ڈیٹا نہیں، یا دن ختم نہیں ہوا)",
    ),
    "fq_in_stale": ("Stale (sensor data 2+ days old)", "پرانا (سینسر ڈیٹا 2 یا زیادہ دن پرانا)"),
    "fq_in_unavailable": ("Unavailable", "دستیاب نہیں"),
    "fq_in_not_recorded": (
        "Not recorded (older forecast)",
        "ریکارڈ نہیں (پرانی پیش گوئی)",
    ),
    "fq_ds_complete": ("Shown: complete", "دکھائی گئی: مکمل"),
    "fq_ds_partial": ("Shown with a warning: partial", "انتباہ کے ساتھ: جزوی"),
    "fq_ds_dated": (
        "Shown with a warning: sensor data 2 days old",
        "انتباہ کے ساتھ: 2 دن پرانا ڈیٹا",
    ),
    "fq_ds_stale": (
        "Withheld: sensor data more than 2 days old",
        "روکی گئی: سینسر ڈیٹا 2 دن سے زیادہ پرانا",
    ),
    "fq_ds_unavailable": ("Withheld: input data unavailable", "روکی گئی: ڈیٹا دستیاب نہیں"),
    "fq_ds_unknown": ("Unknown", "نامعلوم"),
    "fq_idt_own": ("Had its own sensor day", "اپنے دن کا سینسر ڈیٹا تھا"),
    "fq_idt_none": ("No qualifying sensor day", "قابلِ اعتماد سینسر ڈیٹا نہیں"),
    "fq_idt_never": ("No sensor data at all", "کوئی سینسر ڈیٹا نہیں"),
    "fq_days": ("{v} day(s)", "{v} دن"),
    "fq_hours": ("{v} hour(s)", "{v} گھنٹے"),
    "fq_wx_era5": ("ERA5 (reanalysis)", "ERA5 (بعد میں درست کیا گیا)"),
    "fq_wx_forecast_model": ("Weather forecast model", "موسمی پیش گوئی ماڈل"),
    "fq_wx_mixed": ("Mixed", "ملا جلا"),
    "fq_wx_none": ("None", "کوئی نہیں"),
    "fq_view": ("Version", "ورژن"),
    "fq_view_first": ("First issued", "پہلی جاری شدہ"),
    "fq_view_latest": ("Latest issued", "آخری جاری شدہ"),
    "fq_view_only": ("Backtest", "بیک ٹیسٹ"),
    "fq_group": ("Group", "گروپ"),
    "fq_forecasts": ("Forecasts", "پیش گوئیاں"),
    "fq_weeks": ("Weeks", "ہفتے"),
    "fq_pers_mae": ("Persistence MAE", "دہرانے کی اوسط غلطی"),
    "fq_bias": ("Bias", "جھکاؤ"),
    "fq_skill": ("Skill vs persistence %", "دہرانے سے بہتری %"),
    "fq_range": ("95% range", "95% حد"),
    "fq_evidence": ("What it shows", "نتیجہ"),
    "fq_ev_insufficient": ("Too few forecasts to judge", "فیصلے کے لیے بہت کم پیش گوئیاں"),
    "fq_ev_better_than_persistence": ("Better than persistence", "دہرانے سے بہتر"),
    "fq_ev_worse_than_persistence": ("Worse than persistence", "دہرانے سے خراب"),
    "fq_ev_no_clear_difference": ("No clear difference", "واضح فرق نہیں"),
    "fq_caption": (
        "MAE: average miss in µg/m³ (lower is better). Bias: average of forecast minus "
        "measured (negative = forecasts too low). Skill: how much smaller the miss was than "
        "persistence's on the same days (negative = worse). The 95% range resamples whole "
        "weeks; when it includes 0 the difference is not clear. Groups with fewer than 50 "
        "forecasts or 4 weeks get no range. Both forecast days are counted together.",
        "MAE: اوسط غلطی µg/m³ میں (کم بہتر)۔ جھکاؤ: پیش گوئی منفی پیمائش کی اوسط (منفی = "
        "پیش گوئیاں کم)۔ بہتری: انہی دنوں پر دہرانے کے مقابلے میں غلطی کتنی کم رہی (منفی = "
        "خراب)۔ 95% حد پورے ہفتے دوبارہ چن کر نکالی گئی؛ اگر اس میں 0 شامل ہو تو فرق واضح نہیں۔ "
        "50 سے کم پیش گوئیوں یا 4 سے کم ہفتوں والے گروپ کی حد نہیں دی جاتی۔ دونوں دن ساتھ گنے گئے۔",
    ),
    # P0.3 step 4: is each city's forecast better than persistence?
    "cs_title": (
        "City by city: is the forecast worth using?",
        "شہر بہ شہر: کیا پیش گوئی فائدہ مند ہے؟",
    ),
    "cs_intro": (
        "For each city, is our forecast closer than simply repeating the last sensor day "
        "(persistence), on exactly the same days? Weakest cities first.",
        "ہر شہر کے لیے: کیا ہماری پیش گوئی انہی دنوں پر آخری سینسر والا دن دہرانے سے زیادہ قریب "
        "رہی؟ کمزور ترین شہر پہلے۔",
    ),
    "cs_day": ("Forecast for", "پیش گوئی کا دن"),
    "cs_count": (
        "Better than persistence in **{better} of {n}** cities, no clear difference in "
        "**{unclear}**, worse in **{worse}**, too few forecasts to judge in **{few}**.",
        "**{n}** میں سے **{better}** شہروں میں دہرانے سے بہتر، **{unclear}** میں واضح فرق نہیں، "
        "**{worse}** میں خراب، **{few}** میں فیصلے کے لیے بہت کم پیش گوئیاں۔",
    ),
    # the current forecast's inputs, kept apart from the past result
    "cs_past": ("Past result", "ماضی کا نتیجہ"),
    "cs_now": ("Forecast now", "موجودہ پیش گوئی"),
    "cs_now_complete": ("Made from complete data", "مکمل ڈیٹا سے بنی"),
    "cs_now_partial": ("⚠️ Made before a full day's data", "⚠️ پورے دن کے ڈیٹا سے پہلے بنی"),
    "cs_now_dated": ("⚠️ Sensor data 2 days old", "⚠️ سینسر ڈیٹا 2 دن پرانا"),
    "cs_now_stale": (
        "⛔ Withheld: data {age} days old",
        "⛔ روکی گئی: سینسر ڈیٹا {age} دن پرانا",
    ),
    "cs_now_unavailable": ("⛔ Withheld: input data unavailable", "⛔ روکی گئی: ڈیٹا دستیاب نہیں"),
    "cs_now_not_recorded": ("Data freshness not recorded", "ڈیٹا کی تازگی ریکارڈ نہیں"),
    "cs_now_unknown": ("Data freshness unknown", "ڈیٹا کی تازگی نامعلوم"),
    "cs_now_none": ("No forecast of ours now", "ابھی ہماری کوئی پیش گوئی نہیں"),
    "cs_stale_now": (
        "**The past result does not apply to the current forecast in: {names}.** Their sensor "
        "data is missing or too old now, so the public pages withhold our forecast there.",
        "**ماضی کا نتیجہ ان شہروں کی موجودہ پیش گوئی پر لاگو نہیں ہوتا: {names}۔** ان کا سینسر "
        "ڈیٹا ابھی موجود نہیں یا بہت پرانا ہے، اس لیے عام صفحات پر ہماری پیش گوئی روک دی گئی ہے۔",
    ),
    "cs_months": ("Months covered", "شامل مہینے"),
    "cs_unscored": (
        "Not scored here (no sensor data to check a forecast against): {names}.",
        "یہاں جانچ نہیں ہوئی (پیش گوئی پرکھنے کے لیے سینسر ڈیٹا نہیں): {names}۔",
    ),
    "cs_note_backtest": (
        "'No clear difference' does not mean the forecast is wrong, only that it has not been "
        "shown to beat persistence. Nearly all scored days had fresh sensor data, so a good "
        "result does not cover a city whose sensors have since stopped reporting. A city with "
        "few months covered is judged on those months only. With this many cities, a label "
        "or so could be due to chance.",
        "'واضح فرق نہیں' کا مطلب یہ نہیں کہ پیش گوئی غلط ہے، صرف یہ کہ اس کا دہرانے سے بہتر ہونا "
        "ثابت نہیں ہوا۔ جانچے گئے تقریباً تمام دنوں میں سینسر ڈیٹا تازہ تھا، اس لیے اچھا نتیجہ اُس "
        "شہر پر لاگو نہیں ہوتا جس کے سینسر اب ڈیٹا نہیں دے رہے۔ کم مہینوں والے شہر کا نتیجہ صرف "
        "انہی مہینوں کا ہے۔ اتنے شہروں میں تقریباً ایک نتیجہ محض اتفاق ہو سکتا ہے۔",
    ),
    "cs_note_live": (
        "Real forecasts are still too few to judge any city. Do not read the percentages as "
        "results yet.",
        "اصل پیش گوئیاں ابھی کسی بھی شہر کے فیصلے کے لیے بہت کم ہیں۔ ان فیصدوں کو ابھی نتیجہ نہ "
        "سمجھیں۔",
    ),
    "fq_backtest_note": (
        "Past-year test: the input state of each day is reconstructed from today's rebuilt "
        "data (late sensor data, calibration changes and revised weather mean it is not an "
        "exact record of what was known at the time). 'Partial' here means the newest sensor day "
        "was 1 day old. The groups also differ in cities and seasons (Sukkur's winter smog "
        "weighs heavily), so not all of the difference comes from the age of the data.",
        "پچھلے سال کی جانچ: ہر دن کے ان پٹ کی حالت آج کے دوبارہ بنے ڈیٹا سے اخذ کی گئی ہے "
        "(دیر سے آنے والا سینسر ڈیٹا، کیلیبریشن کی تبدیلیاں اور درست کیا گیا موسمی ڈیٹا اسے اُس "
        "وقت کا بالکل درست ریکارڈ نہیں رہنے دیتے)۔ یہاں 'جزوی' کا مطلب ہے کہ سینسر ڈیٹا 1 دن پرانا "
        "تھا۔ گروپوں کے شہر اور موسم بھی مختلف ہیں (سکھر کی سردیوں کی اسموگ کا اثر زیادہ ہے)، "
        "اس لیے سارا فرق ڈیٹا کی عمر کی وجہ سے نہیں۔",
    ),
    "fq_live_note": (
        "Real forecasts: the input state recorded when each forecast was made. Forecasts made "
        "before recording began (22 Dec 2026) have none: they are 'not recorded', not 'stale'. The first "
        "and the latest issued version of each forecast are scored separately.",
        "اصل پیش گوئیاں: ہر پیش گوئی بناتے وقت ریکارڈ کی گئی ان پٹ کی حالت۔ 22 دسمبر 2026 سے "
        "پہلے کی پیش گوئیوں نے یہ ریکارڈ نہیں کی: وہ 'ریکارڈ نہیں' ہیں، 'پرانی' نہیں۔ ہر پیش گوئی "
        "کا پہلا اور آخری جاری شدہ ورژن الگ الگ جانچا گیا ہے۔",
    ),
    "fc_expert_caption": (
        "Every model's number stays in this table for analysis. The public city page withholds our forecast when the newest qualifying sensor data is more than 2 days old, or when inputs were unavailable, and shows a warning for partial days or 2-day-old sensor data. The last columns show what the public sees.",
        "تجزیے کے لیے ہر ماڈل کا عدد اس جدول میں رہتا ہے۔ عام شہر کا صفحہ ہماری پیش گوئی روک دیتا ہے جب قابلِ اعتماد سینسر کا تازہ ترین ڈیٹا 2 دن سے زیادہ پرانا ہو یا ان پٹ دستیاب نہ ہوں، اور نامکمل دن یا 2 دن پرانے سینسر ڈیٹا پر انتباہ دکھاتا ہے۔ آخری کالم بتاتے ہیں کہ عام صارف کیا دیکھتا ہے۔",
    ),
    "fc_alert_est": (
        "Smog-alert estimate: CAMS × {m}",
        "اسموگ الرٹ کا اندازہ: CAMS × {m}",
    ),
    "fc_alert_note_city": (
        "The smog-alert estimate is the computer estimate multiplied by {m}, learned from the last 7 days ({s} of them from cross-checked sensors in this city), because CAMS reads too low in smog. It is a model estimate, not a measurement, and it is what the smog alerts use.",
        "اسموگ الرٹ کا اندازہ کمپیوٹر اندازے کو {m} سے ضرب دے کر بنتا ہے، جو پچھلے 7 دنوں سے سیکھا گیا ({s} دن اس شہر کے جانچے ہوئے سینسروں سے)، کیونکہ CAMS اسموگ میں بہت کم بتاتا ہے۔ یہ ماڈل کا اندازہ ہے، پیمائش نہیں، اور اسموگ الرٹ یہی استعمال کرتے ہیں۔",
    ),
    "fc_alert_note_other": (
        "The smog-alert estimate is the computer estimate multiplied by {m}, learned from other cities' sensors (this city has no cross-checked sensor days this week), because CAMS reads too low in smog. It is a model estimate, not a measurement, and it is what the smog alerts use.",
        "اسموگ الرٹ کا اندازہ کمپیوٹر اندازے کو {m} سے ضرب دے کر بنتا ہے، جو دوسرے شہروں کے سینسروں سے سیکھا گیا (اس ہفتے اس شہر کا کوئی جانچا ہوا سینسر دن نہیں)، کیونکہ CAMS اسموگ میں بہت کم بتاتا ہے۔ یہ ماڈل کا اندازہ ہے، پیمائش نہیں، اور اسموگ الرٹ یہی استعمال کرتے ہیں۔",
    ),
    "banner_est": ("computer estimate, no sensor check", "کمپیوٹر اندازہ، سینسر سے جانچا نہیں گیا"),
    # P0.3: what the forecast behind a smog-alert value could see (same rules as the city page)
    "banner_in_stale": (
        "our forecast, made without recent sensor data",
        "ہماری پیش گوئی، تازہ سینسر ڈیٹا کے بغیر بنی",
    ),
    "banner_in_unavailable": (
        "our forecast, made while input data was unavailable",
        "ہماری پیش گوئی، ضروری ڈیٹا دستیاب نہ ہونے پر بنی",
    ),
    "banner_in_partial": (
        "our forecast, made before a full day's data",
        "ہماری پیش گوئی، پورے دن کے ڈیٹا سے پہلے بنی",
    ),
    "banner_in_dated": (
        "our forecast, from 2-day-old sensor data",
        "ہماری پیش گوئی، 2 دن پرانے سینسر ڈیٹا سے",
    ),
    "banner_limited_n": (
        "For {k} of these cities the outlook uses our forecast made from out-of-date or incomplete input data.",
        "ان میں سے {k} شہروں کا اندازہ ہماری اس پیش گوئی پر مبنی ہے جو پرانے یا نامکمل ان پٹ ڈیٹا سے بنی۔",
    ),
    "alert_note_stale": (
        "Uses our model forecast, made without recent qualifying sensor data (newest: {truth}, {age} days old). It is a model estimate, not a measurement.",
        "ہماری ماڈل پیش گوئی پر مبنی، جو تازہ قابلِ اعتماد سینسر ڈیٹا کے بغیر بنی (آخری: {truth}، {age} دن پرانا)۔ یہ ماڈل کا اندازہ ہے، پیمائش نہیں۔",
    ),
    "alert_note_unavailable": (
        "Uses our model forecast, made while its required input data was unavailable. It is a model estimate, not a measurement.",
        "ہماری ماڈل پیش گوئی پر مبنی، جو ضروری ان پٹ ڈیٹا دستیاب نہ ہونے کے وقت بنی۔ یہ ماڈل کا اندازہ ہے، پیمائش نہیں۔",
    ),
    "alert_note_partial": (
        "Uses our model forecast, made before a complete day's input data was available (newest sensor data: {truth}).",
        "ہماری ماڈل پیش گوئی پر مبنی، جو پورے دن کا ان پٹ ڈیٹا آنے سے پہلے بنی (تازہ ترین سینسر ڈیٹا: {truth})۔",
    ),
    "alert_note_dated": (
        "Uses our model forecast, made from sensor data {age} days old (newest: {truth}).",
        "ہماری ماڈل پیش گوئی پر مبنی، جو {age} دن پرانے سینسر ڈیٹا سے بنی (آخری: {truth})۔",
    ),
    "alert_note_not_recorded": (
        "Input-data freshness was not recorded for the forecast behind this outlook.",
        "اس اندازے کے پیچھے پیش گوئی کے ڈیٹا کی تازگی ریکارڈ نہیں کی گئی۔",
    ),
    "alert_note_unknown": (
        "The input-data freshness of the forecast behind this outlook could not be read.",
        "اس اندازے کے پیچھے پیش گوئی کے ڈیٹا کی تازگی معلوم نہیں ہو سکی۔",
    ),
    "fc_alert_model": (
        "Value used in the smog-alert outlook (our forecast)",
        "اسموگ الرٹ کے اندازے میں استعمال شدہ عدد (ہماری پیش گوئی)",
    ),
    "fc_alert_kept": (
        "The smog alerts still use our forecast here, so a warning is not dropped only because sensor data is late.",
        "یہاں اسموگ الرٹ اب بھی ہماری پیش گوئی استعمال کرتے ہیں، تاکہ صرف سینسر ڈیٹا دیر سے آنے کی وجہ سے انتباہ ختم نہ ہو۔",
    ),
    "fc_alert_uses_this": (
        "The smog-alert outlook for this city uses this forecast.",
        "اس شہر کا اسموگ الرٹ کا اندازہ یہی پیش گوئی استعمال کرتا ہے۔",
    ),
    "rank_all": ("All cities", "تمام شہر"),
    "rank_sensor": ("Sensor-measured only", "صرف سینسر والے"),
    "rank_none": ("No city has sensor data for this day.", "اس دن کسی شہر کا سینسر ڈیٹا نہیں۔"),
    "worst_sensor": ("Worst air (sensor-measured)", "سب سے خراب ہوا (سینسر سے)"),
    "worst_estimate_note": (
        "{city} shows a higher number ({pm}), but it is a computer estimate: no sensor there.",
        "{city} میں عدد زیادہ ({pm}) ہے، لیکن یہ کمپیوٹر اندازہ ہے: وہاں کوئی سینسر نہیں۔",
    ),
    "city_limited": (
        "In {h} of those hours only 1 or 2 sensors reported. One sensor can be off, so treat the number with some care.",
        "ان میں سے {h} گھنٹوں میں صرف 1 یا 2 سینسر کام کر رہے تھے۔ ایک سینسر غلط بھی ہو سکتا ہے، اس لیے عدد کو احتیاط سے دیکھیں۔",
    ),
    "city_estimate_warn": (
        "**This is not a measurement.** No working air sensor reported here, so the number is the CAMS computer model, corrected with sensor readings from other cities. It can be far off, especially in dust or in the mountains.",
        "**یہ پیمائش نہیں ہے۔** یہاں کسی سینسر نے ریڈنگ نہیں دی، اس لیے یہ عدد CAMS کمپیوٹر ماڈل کا ہے، جسے دوسرے شہروں کے سینسروں سے درست کیا گیا۔ یہ کافی غلط ہو سکتا ہے، خاص طور پر گرد یا پہاڑی علاقوں میں۔",
    ),
    "city_mixed_warn": (
        "**Partly estimated:** sensors covered only {h} of {n} hours; the rest is the computer estimate.",
        "**جزوی اندازہ:** سینسروں نے {n} میں سے صرف {h} گھنٹے دیے؛ باقی کمپیوٹر اندازہ ہے۔",
    ),
    "calibrated_note": (
        "Calibrated = low-cost sensors corrected for their brand's known error. They are not official monitors.",
        "درست کیا گیا = سستے سینسر، جن کی کمپنی کی معلوم غلطی درست کی گئی۔ یہ سرکاری مانیٹر نہیں ہیں۔",
    ),
    "kind_sensor": ("Sensors", "سینسر"),
    "kind_mixed": ("Partly estimated", "جزوی اندازہ"),
    "kind_estimated": ("Computer estimate", "کمپیوٹر اندازہ"),
    "compare_note": (
        "○ dashed line = computer estimate (no sensor in this period), ◐ dotted = partly estimated. Compare those with sensor cities with care.",
        "○ ٹوٹی لکیر = کمپیوٹر اندازہ (اس عرصے میں کوئی سینسر نہیں)، ◐ نقطہ دار = جزوی اندازہ۔ انہیں سینسر والے شہروں سے احتیاط سے ملائیں۔",
    ),
    "sensor_days": ("Days from sensors", "سینسر والے دن"),
    "cov_title": ("Sensor coverage, last 7 days", "سینسر کی کوریج، پچھلے 7 دن"),
    "cov_caption": (
        "How many of each city's hours came from sensors. Below 75 % the city counts as partly estimated; at 0 % every number is the computer estimate. Times are when the newest valid sensor reading was taken (Pakistan time).",
        "ہر شہر کے کتنے گھنٹے سینسروں سے آئے۔ 75 فیصد سے کم ہو تو شہر جزوی اندازہ گنا جاتا ہے؛ 0 فیصد پر ہر عدد کمپیوٹر اندازہ ہے۔ وقت وہ ہے جب تازہ ترین درست سینسر ریڈنگ لی گئی (پاکستانی وقت)۔",
    ),
    "cov_sensor": ("● Sensors", "● سینسر"),
    "cov_mixed": ("◐ Partly estimated", "◐ جزوی اندازہ"),
    "cov_estimated": ("○ Computer estimate", "○ کمپیوٹر اندازہ"),
    "cov_unavailable": ("– No data", "– ڈیٹا نہیں"),
    "cov_measured": ("Hours from sensors", "سینسر والے گھنٹے"),
    "cov_calibrated": ("Of which calibrated", "جن میں درست کیے گئے"),
    "cov_active": ("Sensors active (7 days)", "فعال سینسر (7 دن)"),
    "cov_last": ("Newest sensor reading", "تازہ ترین سینسر ریڈنگ"),
    "how_title": ("How do we get these numbers?", "یہ اعداد کیسے بنتے ہیں؟"),
    "how_text": (
        "For each city and hour we use the **best source we have**, in this order:\n\n1. an **official monitor** (an accurate government instrument), if the city has one;\n2. otherwise, **air sensors in the city**, after correcting each brand, because cheap sensors read too high or too low. With 3 or more we take the middle value, so one faulty sensor can't change it; with only 1 or 2 we still use them (tested: even one sensor is about twice as close as the estimate), and say so;\n3. otherwise, a **computer estimate** of the air (the CAMS model), corrected with recent sensor readings, because on its own it reads far too low in smog.\n\nEach city is marked: ● sensors, ◐ partly estimated, ○ computer estimate (not a measurement). We tested every step on past data; the details are on GitHub (docs/CALIBRATION.md). Unsure about a word? See **Words explained**.",
        "ہر شہر اور ہر گھنٹے کے لیے ہم **سب سے اچھا دستیاب ذریعہ** لیتے ہیں، اس ترتیب سے:\n\n1. **سرکاری مانیٹر** (ایک درست سرکاری آلہ)، اگر شہر میں ہو؛\n2. ورنہ **شہر میں لگے سینسر**، ہر کمپنی کے سینسر کو درست کر کے، کیونکہ سستے سینسر زیادہ یا کم پڑھتے ہیں۔ 3 یا زیادہ ہوں تو درمیانی قدر لیتے ہیں تاکہ ایک خراب سینسر اسے نہ بدل سکے؛ صرف 1 یا 2 ہوں تب بھی انہیں استعمال کرتے ہیں (جانچا گیا: ایک سینسر بھی اندازے سے تقریباً دو گنا قریب ہوتا ہے)، اور یہ بتاتے ہیں؛\n3. ورنہ ہوا کا **کمپیوٹر اندازہ** (CAMS ماڈل)، حالیہ سینسر ریڈنگ سے درست کر کے، کیونکہ اکیلا یہ اندازہ اسموگ میں بہت کم بتاتا ہے۔\n\nہر شہر پر نشان ہے: ● سینسر، ◐ جزوی اندازہ، ○ کمپیوٹر اندازہ (پیمائش نہیں)۔ ہم نے ہر قدم پرانے ڈیٹا پر جانچا ہے؛ تفصیل GitHub پر ہے (docs/CALIBRATION.md)۔ کوئی لفظ سمجھ نہ آئے تو **الفاظ کی وضاحت** دیکھیں۔",
    ),
    "ground_sensors": ("Air sensors in the city", "شہر میں لگے سینسر"),
    "most_polluted": ("Worst air", "سب سے خراب ہوا"),
    "n_of_m": ("{n} of {m}", "{m} میں سے {n}"),
    "map_title": ("Air quality map", "ہوا کے معیار کا نقشہ"),
    "map_caption": (
        "Colour = air level, bigger circle = more pollution. Filled = measured by sensors, faded = partly estimated, empty ring = computer estimate (no sensor). Point at a city for details.",
        "رنگ = ہوا کا درجہ، بڑا دائرہ = زیادہ آلودگی۔ بھرا ہوا = سینسر سے ناپا گیا، ہلکا = جزوی اندازہ، خالی دائرہ = کمپیوٹر اندازہ (کوئی سینسر نہیں)۔ تفصیل کے لیے شہر پر جائیں۔",
    ),
    "ranking": ("Cities, worst first", "شہر، سب سے خراب پہلے"),
    "pm_day": ("PM2.5 that day", "اس دن PM2.5"),
    "avg_7d": ("Last 7 days (average)", "پچھلے 7 دن (اوسط)"),
    "sensors_7d": ("Sensors 7-day", "سینسر 7 دن"),
    "sensors_7d_help": (
        "Average of ground sensors in the city (blank = none)",
        "شہر کے زمینی سینسروں کی اوسط (خالی = کوئی سینسر نہیں)",
    ),
    "choose_city": ("City", "شہر منتخب کریں"),
    "advice": ("What to do", "کیا کریں"),
    "sensors_reporting": ("Sensors reporting (24 h)", "کام کرنے والے سینسر (24 گھنٹے)"),
    "cy_trend": ("Past days, then the forecast", "پچھلے دن، پھر پیش گوئی"),
    "cy_trend_sub": (
        "One dot per day, coloured by air level. A gap means no data that day; nothing is filled in. The dashed line is the computer estimate on its own; it often reads far too low in smog.",
        "ہر دن ایک نقطہ، رنگ ہوا کے درجے کا۔ خالی جگہ یعنی اس دن ڈیٹا نہیں؛ کچھ بھرا نہیں گیا۔ نقطوں والی لکیر اکیلا کمپیوٹر اندازہ ہے؛ یہ اسموگ میں اکثر بہت کم بتاتا ہے۔",
    ),
    "ch_past": ("Past days", "پچھلے دن"),
    "ch_ahead": ("Predicted", "پیش گوئی"),
    "cy_key_raw": (
        "In the days ahead: computer estimate only, uncorrected",
        "آنے والے دنوں میں: صرف کمپیوٹر اندازہ، بغیر درستی",
    ),
    "cy_hours": ("Hour by hour", "گھنٹہ بہ گھنٹہ"),
    "cy_hours_sub": (
        "The last {n} hours (Pakistan time). A filled bar was measured by sensors. An outlined bar is a computer estimate: no sensor has reported for that hour.",
        "پچھلے {n} گھنٹے (پاکستانی وقت)۔ بھرا ہوا ستون سینسروں نے ناپا۔ خالی ستون کمپیوٹر اندازہ ہے: اس گھنٹے کی کوئی سینسر ریڈنگ نہیں۔",
    ),
    "cy_who": (
        "**{x} times** the World Health Organization's daily guideline of 15.",
        "عالمی ادارۂ صحت کی روزانہ کی حد 15 کا **{x} گنا**۔",
    ),
    "cy_who_over": (
        "**Above** the World Health Organization's daily guideline of 15.",
        "عالمی ادارۂ صحت کی روزانہ کی حد 15 سے **زیادہ**۔",
    ),
    "cy_who_under": (
        "**Within** the World Health Organization's daily guideline of 15.",
        "عالمی ادارۂ صحت کی روزانہ کی حد 15 کے **اندر**۔",
    ),
    "cy_health": ("More health advice", "صحت کے مزید مشورے"),
    "cy_fc_sub": (
        "Average PM2.5 expected for the whole day, in µg/m³.",
        "پورے دن کی متوقع اوسط PM2.5، µg/m³ میں۔",
    ),
    "cy_no_own": (
        "We make no forecast of our own for this day.",
        "اس دن کے لیے ہماری اپنی کوئی پیش گوئی نہیں۔",
    ),
    "next_days": ("Forecast for the next days", "اگلے دنوں کی پیش گوئی"),
    "no_forecast": ("No forecast for this city yet.", "اس شہر کی ابھی کوئی پیش گوئی نہیں۔"),
    "smoke_today": (
        "Smoke from fires blowing this way",
        "اس طرف آنے والا آگ کا دھواں",
    ),
    "attr_score": ("Smoke risk (0 to 100)", "دھوئیں کا خطرہ (0 سے 100)"),
    "upwind_fires": ("Fires in the wind's path", "ہوا کے راستے میں آگ"),
    "wind_from": ("Wind coming from", "ہوا کس طرف سے"),
    "heatmap_title": ("When is the air worst?", "ہوا کب سب سے خراب ہوتی ہے؟"),
    "heatmap_caption": (
        "Average pollution for each month and hour of the day, last 12 months (Pakistan time). Brighter = dirtier air.",
        "پچھلے 12 مہینوں میں ہر مہینے اور دن کے ہر گھنٹے کی اوسط آلودگی (پاکستانی وقت)۔ جتنا روشن رنگ، اتنی آلودہ ہوا۔",
    ),
    "hour": ("Hour of the day", "دن کا گھنٹہ"),
    "month": ("Month", "مہینہ"),
    "compare_pick": ("Cities (up to 4)", "شہر (زیادہ سے زیادہ 4)"),
    "cmp_add": ("Add a city", "شہر شامل کریں"),
    "cmp_full": (
        "Remove a city to add another",
        "نیا شہر شامل کرنے کے لیے ایک ہٹائیں",
    ),
    "cmp_drop": ("Remove {city}", "{city} ہٹائیں"),
    "compare_need": ("Pick at least one city.", "کم از کم ایک شہر منتخب کریں۔"),
    "compare_trend": ("Pollution each day", "ہر دن کی آلودگی"),
    "compare_days": ("How many days at each air level", "ہر درجے پر کتنے دن"),
    "compare_table": ("In short", "خلاصہ"),
    "mean": ("Average", "اوسط"),
    "worst_day": ("Worst day", "بدترین دن"),
    "days_unhealthy": ("Unhealthy days", "خراب ہوا کے دن"),
    "days": ("Days", "دن"),
    "fires_title": (
        "Fires seen by satellite (last 14 days)",
        "سیٹلائٹ سے نظر آنے والی آگ (پچھلے 14 دن)",
    ),
    "detections": ("Fires seen", "نظر آنے والی آگ"),
    "high_conf": ("Almost certainly fires", "تقریباً یقینی آگ"),
    "fire_power": ("Total heat of the fires", "آگ کی کل حرارت"),
    "fires_caption": (
        "Each pale dot is a fire seen by a NASA satellite: point at it for details. Circles are cities with their smoke risk: press one to see more.",
        "ہر ہلکا نقطہ NASA سیٹلائٹ سے نظر آنے والی ایک آگ ہے: تفصیل کے لیے اس پر جائیں۔ دائرے شہر ہیں، اندر دھوئیں کا خطرہ لکھا ہے: مزید دیکھنے کے لیے کسی کو دبائیں۔",
    ),
    "sm_risk": ("Risk: {band}", "خطرہ: {band}"),
    "sm_near": ("Within 300 km", "300 کلومیٹر کے اندر"),
    "sm_no_smoke": ("Day after no smoke", "بغیر دھوئیں والے دن کے بعد"),
    "sm_smoky": ("Day after a smoky day", "دھوئیں والے دن کے بعد"),
    "sm_avg_note": (
        "PM2.5, average of all cities, October and November",
        "PM2.5، تمام شہروں کی اوسط، اکتوبر اور نومبر",
    ),
    "sm_adds": (
        "Smoke adds something in {pos} of {n} cities",
        "{n} میں سے {pos} شہروں میں دھواں کچھ اضافہ کرتا ہے",
    ),
    "attr_title": (
        "Is fire smoke blowing toward each city? (last 2 days)",
        "کیا آگ کا دھواں شہروں کی طرف آ رہا ہے؟ (پچھلے 2 دن)",
    ),
    "attr_caption": (
        "0 = no fires in the wind's path. 100 = the most smoke risk we have ever recorded. It shows smoke that could arrive, not smoke measured in the air.",
        "0 = ہوا کے راستے میں کوئی آگ نہیں۔ 100 = اب تک ریکارڈ کیا گیا سب سے زیادہ خطرہ۔ یہ وہ دھواں بتاتا ہے جو آ سکتا ہے، ہوا میں ناپا گیا دھواں نہیں۔",
    ),
    "score_0_100": ("Smoke risk (0 to 100)", "دھوئیں کا خطرہ (0 سے 100)"),
    "band": ("Risk", "خطرہ"),
    "all_fires": ("All fires within 300 km", "300 کلومیٹر کے اندر تمام آگ"),
    "city_history": ("Past months for", "پچھلے مہینے، شہر"),
    "limits_title": ("How much does this tell you?", "یہ کتنا بتاتا ہے؟"),
    "limits_text": (
        "**What we saw.** In the rice-burning season (October and November), the day after a smoky day was much dirtier: **{high}** on average, against **{low}** after a day without smoke (all cities).\n\n**But fires are not the whole story.** Smoky days are also cold winter days, when the air is still and already dirty. When we compare like with like, smoke adds only a little to tomorrow's pollution, but it does add some in **{pos} of {n}** cities. So treat this as a small warning sign, not proof that fires caused the smog.\n\n**What it cannot see:** where smoke really travels and how high it rises, fires hidden by cloud (satellites pass only about twice a day), and local pollution from traffic, factories and brick kilns, which is the main cause most of the year.",
        "**ہم نے کیا دیکھا۔** دھان کی باقیات جلانے کے موسم (اکتوبر اور نومبر) میں دھوئیں والے دن کے بعد اگلا دن کہیں زیادہ آلودہ تھا: اوسطاً **{high}**، جبکہ بغیر دھوئیں والے دن کے بعد **{low}** (تمام شہر)۔\n\n**مگر صرف آگ وجہ نہیں۔** دھوئیں والے دن سردی کے دن بھی ہوتے ہیں، جب ہوا ٹھہری ہوئی اور پہلے سے آلودہ ہوتی ہے۔ برابر حالات کا موازنہ کریں تو دھواں کل کی آلودگی میں تھوڑا سا ہی اضافہ کرتا ہے، مگر **{n}** میں سے **{pos}** شہروں میں کچھ نہ کچھ ضرور۔ اس لیے اسے ایک چھوٹا انتباہی اشارہ سمجھیں، اس بات کا ثبوت نہیں کہ اسموگ آگ کی وجہ سے ہے۔\n\n**یہ کیا نہیں دیکھ سکتا:** دھواں اصل میں کہاں اور کتنی بلندی تک جاتا ہے، بادلوں میں چھپی آگ (سیٹلائٹ دن میں تقریباً دو بار گزرتے ہیں)، اور ٹریفک، کارخانوں اور اینٹوں کے بھٹوں کی مقامی آلودگی، جو سال کے زیادہ تر حصے میں اصل وجہ ہے۔",
    ),
    "fc_title": ("Forecasts for the next 2 days", "اگلے 2 دنوں کی پیش گوئی"),
    "for_day": ("For", "کس دن کے لیے"),
    "fc_caption": (
        "Our forecasts cover cities with air sensors. The computer estimate covers all 20 cities but usually reads about 30 too low.",
        "ہماری پیش گوئیاں سینسر والے شہروں کی ہیں۔ کمپیوٹر اندازہ تمام 20 شہروں کا ہے مگر عموماً تقریباً 30 کم بتاتا ہے۔",
    ),
    "scorecard": ("How close were the forecasts?", "پیش گوئیاں کتنی قریب رہیں؟"),
    "fc_set": ("Which forecasts", "کون سی پیش گوئیاں"),
    "backtest": ("Tested on the past year", "پچھلے سال پر آزمائی گئی"),
    "live": ("Real forecasts since Dec 2026", "دسمبر 2026 سے اصل پیش گوئیاں"),
    "no_scores": (
        "Not enough results yet to check these forecasts.",
        "ان پیش گوئیوں کو جانچنے کے لیے ابھی کافی نتائج نہیں۔",
    ),
    "skill_caption": (
        "The % shows how much smaller each forecast's average miss was than simply guessing 'tomorrow will be like today'.",
        "فیصد بتاتا ہے کہ ہر پیش گوئی کی اوسط غلطی سادہ اندازے 'کل آج جیسا ہوگا' سے کتنی کم رہی۔",
    ),
    "by_season": ("By season", "موسم کے لحاظ سے"),
    "by_city": ("By city", "شہر کے لحاظ سے"),
    "days_ahead": ("How far ahead", "کتنا آگے"),
    "season": ("Season", "موسم"),
    "rel_title": ("Which data can you trust? ({month})", "کس ڈیٹا پر بھروسہ کریں؟ ({month})"),
    "rel_caption": (
        "100 = always working, readings look normal, and agrees with the other sensors in the city. (Agreement counts most: 60 of the 100 points.)",
        "100 = ہمیشہ کام کرتا ہے، ریڈنگ معمول کی لگتی ہیں، اور شہر کے دوسرے سینسروں سے ملتا ہے۔ (اتفاق سب سے اہم ہے: 100 میں سے 60 نمبر۔)",
    ),
    "reference": ("Official monitors", "سرکاری مانیٹر"),
    "low_cost": ("Low-cost sensors", "سستے سینسر"),
    "last_data": ("{label} ({month}, last data)", "{label} ({month}، آخری ڈیٹا)"),
    "n_sources": ("{n} sources checked", "{n} ذرائع جانچے گئے"),
    "bias_title": ("How far off is the computer estimate?", "کمپیوٹر اندازہ کتنا غلط ہے؟"),
    "bias_axis": ("Computer estimate minus sensors", "کمپیوٹر اندازہ منفی سینسر"),
    "bias_caption": (
        "Below zero = the computer estimate reads lower than the sensors, so it makes smog look milder than it is.",
        "صفر سے کم = کمپیوٹر اندازہ سینسروں سے کم بتاتا ہے، یعنی اسموگ کو اصل سے ہلکا دکھاتا ہے۔",
    ),
    "alerts_title": ("Test alerts", "آزمائشی الرٹ"),
    "alerts_note": (
        "These are **test messages** from our instant-alert system. Each test mixes real readings with pretend street sensors, and one city gets **pretend smog** (marked below). They show how the system works; **they are not warnings about today's air.**",
        "یہ ہمارے فوری الرٹ نظام کے **آزمائشی پیغامات** ہیں۔ ہر آزمائش میں اصل ریڈنگ کے ساتھ فرضی سینسر شامل ہوتے ہیں، اور ایک شہر کو **فرضی اسموگ** دی جاتی ہے (نیچے نشان زدہ)۔ یہ دکھاتے ہیں کہ نظام کیسے کام کرتا ہے؛ **یہ آج کی ہوا کے بارے میں انتباہ نہیں۔**",
    ),
    "no_alerts": (
        "No alerts yet. Run the 'Streaming (Kafka + Spark)' workflow on GitHub.",
        "ابھی کوئی انتباہ نہیں۔ GitHub پر 'Streaming (Kafka + Spark)' ورک فلو چلائیں۔",
    ),
    "alerts_n": ("Alerts", "انتباہات"),
    "test_runs": ("Tests", "آزمائشیں"),
    "median_latency": ("Usual time to deliver", "پہنچنے کا عام وقت"),
    "max_latency": ("Slowest delivery", "سب سے سست"),
    "latency_help": (
        "Time from a new reading arriving to the message being sent. Goal: under 1 minute.",
        "نئی ریڈنگ آنے سے پیغام بھیجے جانے تک کا وقت۔ ہدف: 1 منٹ سے کم۔",
    ),
    "hide_sim": ("Hide the pretend-smog city", "فرضی اسموگ والا شہر چھپائیں"),
    "simulated": ("pretend smog", "فرضی اسموگ"),
    "all_clear": ("All clear", "فضا بہتر"),
    "latency_s": ("delivered in {s} s", "{s} سیکنڈ میں پہنچا"),
    "show_n": ("Showing the newest {n}", "تازہ ترین {n} دکھائے جا رہے ہیں"),
    "health_title": (
        "What the air means for your health",
        "ہوا آپ کی صحت کے لیے کیا معنی رکھتی ہے",
    ),
    "health_levels": (
        "The six air levels, and which cities are at each on {day}",
        "ہوا کے چھ درجے، اور {day} کو کون سا شہر کس درجے پر",
    ),
    "health_who": ("Who is at risk", "کس کو خطرہ ہے"),
    "health_today": ("Cities at this level", "اس درجے پر شہر"),
    "health_none": ("none", "کوئی نہیں"),
    "hl_city": ("city", "شہر"),
    "hl_cities": ("cities", "شہر"),
    "health_tips": ("Protect yourself", "اپنی حفاظت کریں"),
    "download": ("Download the data", "ڈیٹا ڈاؤن لوڈ کریں"),
    "table": ("Table", "ٹیبل"),
    "rows": ("Rows", "قطاریں"),
    "card": (
        "Full description: every table and column, sources and licences",
        "مکمل تفصیل: ہر ٹیبل اور کالم، ذرائع اور لائسنس",
    ),
    "open_caption": (
        "The same files this website reads. Free to reuse under CC BY 4.0; please credit AirTrace and the original sources.",
        "یہی فائلیں یہ ویب سائٹ پڑھتی ہے۔ CC BY 4.0 کے تحت دوبارہ استعمال کی اجازت ہے؛ براہ کرم ایئر ٹریس اور اصل ذرائع کا حوالہ دیں۔",
    ),
    "fc_intro": (
        "We make two forecasts of our own (A and B) and publish their average, which in tests "
        "was closer than either one. Below, all of them are compared with the computer "
        "estimate and with the simplest guess, 'tomorrow will be like today'.",
        "ہم اپنی دو پیش گوئیاں (الف اور ب) بناتے ہیں اور ان کی اوسط شائع کرتے ہیں، جو آزمائش میں "
        "دونوں سے زیادہ درست نکلی۔ نیچے سب کا موازنہ کمپیوٹر اندازے اور سب سے سادہ اندازے، یعنی "
        "'کل آج جیسا ہوگا'، سے کیا گیا ہے۔",
    ),
    "section_all": ("For everyone", "سب کے لیے"),
    # the experts' pages in the dark design
    "ex_day1": (
        "Next day",
        "اگلا دن",
    ),
    "ex_day2": (
        "Day after",
        "اس کے بعد کا دن",
    ),
    "ex_strip_backtest": (
        "{n} past-year test forecasts, {c} cities. PM2.5 in µg/m³. A lower miss is better.",
        "پچھلے سال کی {n} آزمائشی پیش گوئیاں، {c} شہر۔ PM2.5، µg/m³ میں۔ غلطی جتنی کم، اتنا بہتر۔",
    ),
    "ex_strip_live": (
        "{n} real forecasts checked, {c} cities. PM2.5 in µg/m³. A lower miss is better.",
        "{n} اصل پیش گوئیاں جانچی گئیں، {c} شہر۔ PM2.5، µg/m³ میں۔ غلطی جتنی کم، اتنا بہتر۔",
    ),
    "ex_miss": (
        "Average miss, our forecast",
        "اوسط غلطی، ہماری پیش گوئی",
    ),
    "ex_miss_note": (
        "Repeating the last sensor day, on the same days: {p}",
        "انہی دنوں پر آخری سینسر والا دن دہرانے سے: {p}",
    ),
    "ex_smaller": (
        "Smaller miss than repeating",
        "دہرانے سے کتنی کم غلطی",
    ),
    "ex_smaller_note": (
        "Our forecast, all cities together",
        "ہماری پیش گوئی، تمام شہر ملا کر",
    ),
    "ex_smaller_few": (
        "Too few forecasts to judge yet",
        "فیصلے کے لیے پیش گوئیاں ابھی بہت کم",
    ),
    "ex_better": (
        "Cities clearly better",
        "واضح طور پر بہتر شہر",
    ),
    "ex_better_note": (
        "{unclear} no clear difference, {worse} clearly worse, {few} too little data",
        "{unclear} میں واضح فرق نہیں، {worse} واضح طور پر خراب، {few} میں ڈیٹا بہت کم",
    ),
    "ex_real": (
        "Real forecasts checked",
        "جانچی گئی اصل پیش گوئیاں",
    ),
    "ex_real_few": (
        "Both days together, from {c} cities. Too few to judge yet",
        "دونوں دن ملا کر، {c} شہروں سے۔ فیصلے کے لیے ابھی بہت کم",
    ),
    "ex_real_from": (
        "Both days together, from {c} cities",
        "دونوں دن ملا کر، {c} شہروں سے",
    ),
    "ex_city_title": (
        "Better or worse than repeating, by city",
        "دہرانے سے بہتر یا خراب، شہر کے لحاظ سے",
    ),
    "ex_city_sub": (
        "Difference is how much smaller the forecast's miss is than simply repeating the last sensor day. The dot marks it and the line is its 95% range. If the line crosses zero, the difference is not clear.",
        "فرق بتاتا ہے کہ پیش گوئی کی غلطی آخری سینسر والا دن دہرانے سے کتنی کم ہے۔ نقطہ یہی فرق ہے اور لکیر اس کی 95% حد۔ لکیر صفر کو پار کرے تو فرق واضح نہیں۔",
    ),
    "ex_g_better": (
        "Clearly better",
        "واضح طور پر بہتر",
    ),
    "ex_g_unclear": (
        "No clear difference",
        "واضح فرق نہیں",
    ),
    "ex_g_worse": (
        "Clearly worse",
        "واضح طور پر خراب",
    ),
    "ex_g_few": (
        "Too little data",
        "ڈیٹا بہت کم",
    ),
    "ex_cities": (
        "{n} cities",
        "{n} شہر",
    ),
    "ex_city1": (
        "1 city",
        "1 شہر",
    ),
    "ex_diff": (
        "Difference",
        "فرق",
    ),
    "ex_col_miss": (
        "Average miss",
        "اوسط غلطی",
    ),
    "ex_col_rep": (
        "Repeating",
        "دہرانا",
    ),
    "ex_no_range": (
        "Not worked out",
        "نہیں نکالی گئی",
    ),
    "ex_latest_only": (
        "The latest issued version of each forecast. The full table below also has the first one.",
        "ہر پیش گوئی کا آخری جاری شدہ ورژن۔ نیچے مکمل جدول میں پہلا ورژن بھی ہے۔",
    ),
    "ex_model_title": (
        "Average miss by model",
        "ہر ماڈل کی اوسط غلطی",
    ),
    "ex_model_sub": (
        "Our forecast is the average of models A and B. Difference compares each model with repeating on the same days. RMSE counts big misses more heavily.",
        "ہماری پیش گوئی ماڈل الف اور ب کی اوسط ہے۔ فرق ہر ماڈل کا انہی دنوں پر دہرانے سے موازنہ ہے۔ RMSE میں بڑی غلطیاں زیادہ گنی جاتی ہیں۔",
    ),
    "ex_real_title": (
        "Real forecasts so far",
        "اب تک کی اصل پیش گوئیاں",
    ),
    "ex_real_n": (
        "Checked against sensors",
        "سینسروں سے جانچی گئیں",
    ),
    "ex_real_text": (
        "That is too few to say whether the forecast is better in real use.",
        "یہ اتنی کم ہیں کہ ابھی نہیں کہا جا سکتا کہ اصل استعمال میں پیش گوئی بہتر ہے یا نہیں۔",
    ),
    "ex_need_title": (
        "Too few real forecasts to judge yet",
        "اصل پیش گوئیاں ابھی فیصلے کے لیے بہت کم ہیں",
    ),
    "ex_need_text": (
        "The figures below can still change a lot. We call a result better or worse only after at least {n} forecasts from {w} different weeks. We do not move this limit because of the results.",
        "نیچے کے اعداد ابھی کافی بدل سکتے ہیں۔ ہم کسی نتیجے کو بہتر یا خراب تبھی کہتے ہیں جب کم از کم {w} مختلف ہفتوں کی {n} پیش گوئیاں ہوں۔ ہم نتائج کی وجہ سے یہ حد نہیں بدلتے۔",
    ),
    "ex_need_n": (
        "Checked for this day",
        "اس دن کے لیے جانچی گئیں",
    ),
    "ex_need_weeks": (
        "Weeks covered",
        "شامل ہفتے",
    ),
    "ex_need_min": (
        "at least {n} needed",
        "کم از کم {n} درکار",
    ),
    "ex_since_title": (
        "Test period since 21 December 2026",
        "21 دسمبر 2026 سے جانچ کا دور",
    ),
    "ex_since_text": (
        "The forecast method was fixed before this period, and we do not adjust it because of these results. That makes it our fairest check of real use.",
        "پیش گوئی کا طریقہ اس دور سے پہلے طے ہو چکا تھا، اور ہم ان نتائج کی وجہ سے اسے نہیں بدلتے۔ اس لیے یہ اصل استعمال کی سب سے منصفانہ جانچ ہے۔",
    ),
    "ex_q_title": (
        "How much the input data matters",
        "ان پٹ ڈیٹا سے کتنا فرق پڑتا ہے",
    ),
    "ex_now_title": (
        "Our forecasts for {day}",
        "ہماری پیش گوئیاں: {day}",
    ),
    "ex_now_sub": (
        "Predictions, not measurements. Made {when} (Pakistan time).",
        "یہ پیش گوئیاں ہیں، پیمائش نہیں۔ بنی: {when} (پاکستانی وقت)۔",
    ),
    "ex_now_sub_only": (
        "Predictions, not measurements.",
        "یہ پیش گوئیاں ہیں، پیمائش نہیں۔",
    ),
    "ex_now_rest": (
        "The other {n} cities have no forecast of our own.",
        "باقی {n} شہروں کے لیے ہماری اپنی پیش گوئی نہیں۔",
    ),
    "ex_pub_shown": (
        "Shown on the public pages",
        "عام صفحات پر دکھائی جاتی ہیں",
    ),
    "ex_pub_withheld": (
        "Withheld from the public pages",
        "عام صفحات پر روکی گئیں",
    ),
    "ex_pub_shown_sub": (
        "Made from a complete day of data.",
        "پورے دن کے ڈیٹا سے بنی۔",
    ),
    "ex_pub_withheld_sub": (
        "Their sensor data is more than two days old, or missing.",
        "ان کا سینسر ڈیٹا دو دن سے زیادہ پرانا ہے یا موجود نہیں۔",
    ),
    "ex_range": (
        "Range from past tests",
        "ماضی کی جانچ سے حد",
    ),
    "ex_rng": (
        "{lo} to {hi}",
        "{lo} سے {hi}",
    ),
    "ex_rng_failed": (
        "None: failed its check",
        "نہیں: جانچ پر پوری نہیں اتری",
    ),
    "ex_rng_few": (
        "None: too few tests",
        "نہیں: جانچیں بہت کم",
    ),
    "ex_rng_off": (
        "Not shown",
        "نہیں دکھائی گئی",
    ),
    "ex_upto": (
        "Sensor data up to",
        "سینسر ڈیٹا کب تک",
    ),
    "ex_upto_age": (
        "{day}, {n} days before",
        "{day}، {n} دن پہلے",
    ),
    "ex_full": (
        "Full tables",
        "مکمل جدول",
    ),
    "ex_full_sub": (
        "Every number behind this page. In a table, press a column name to sort; the buttons above it search and download.",
        "اس صفحے کے پیچھے ہر عدد۔ جدول میں ترتیب کے لیے کالم کا نام دبائیں؛ اوپر کے بٹن تلاش اور ڈاؤن لوڈ کے لیے ہیں۔",
    ),
    "ex_open": (
        "Open the full table",
        "مکمل جدول کھولیں",
    ),
    "ex_files": (
        "Download",
        "ڈاؤن لوڈ",
    ),
    "ex_bias_col": (
        "Difference, µg/m³",
        "فرق، µg/m³",
    ),
    "section_expert": ("For experts", "ماہرین کے لیے"),
    "page_notify": ("Get alerts", "الرٹ حاصل کریں"),
    "notify_title": ("Get smog alerts on your phone", "اسموگ کے الرٹ اپنے فون پر حاصل کریں"),
    "notify_intro": (
        "Twice a day AirTrace checks every city. When the air is expected to be **Unhealthy "
        "or worse today or tomorrow**, it sends one short message in English and Urdu with "
        "what to do. Free, no account, no phone number needed.",
        "AirTrace دن میں دو بار ہر شہر کو دیکھتا ہے۔ جب **آج یا کل ہوا غیر صحت بخش یا اس سے بدتر** "
        "ہونے کا امکان ہو تو انگریزی اور اردو میں ایک مختصر پیغام بھیجتا ہے کہ کیا کرنا ہے۔ مفت، "
        "کوئی اکاؤنٹ یا فون نمبر درکار نہیں۔",
    ),
    "notify_outlook": (
        "Outlook for today and tomorrow, worst first",
        "آج اور کل کا اندازہ، سب سے خراب پہلے",
    ),
    "notify_star": (
        "○ Computer estimate: the city has few or no air sensors, so we have no forecast of "
        "our own there.",
        "○ کمپیوٹر اندازہ: اس شہر میں سینسر کم یا نہیں ہیں، اس لیے وہاں ہماری اپنی پیش گوئی نہیں۔",
    ),
    "notify_how": ("How to get the alerts", "الرٹ کیسے حاصل کریں"),
    "notify_steps": (
        "1. Install the free **ntfy** app (Play Store or App Store), or simply open the link "
        "below in your browser.\n"
        "2. In the app tap **+** and type the topic **`{topic}`** (your city), or **`{all}`** "
        "for one daily message about all cities.\n"
        "3. That's it. You'll get a notification when the air turns unhealthy.",
        "1. مفت **ntfy** ایپ انسٹال کریں (Play Store یا App Store)، یا نیچے دیا گیا لنک براؤزر میں "
        "کھولیں۔\n"
        "2. ایپ میں **+** دبائیں اور موضوع **`{topic}`** (آپ کا شہر) لکھیں، یا تمام شہروں کے بارے "
        "میں ایک روزانہ پیغام کے لیے **`{all}`**۔\n"
        "3. بس۔ ہوا خراب ہونے پر آپ کو اطلاع مل جائے گی۔",
    ),
    "notify_open_city": ("Open alerts for {city}", "{city} کے الرٹ کھولیں"),
    "notify_open_all": ("Open alerts for all cities", "تمام شہروں کے الرٹ کھولیں"),
    "notify_rss": (
        "News reader or app developer? The same alerts as an RSS feed: {url}",
        "نیوز ریڈر یا ایپ بنانے والے؟ یہی الرٹ RSS فیڈ کے طور پر: {url}",
    ),
    "notify_note": (
        "ntfy is a free, open-source notification service (ntfy.sh). Its free topics are open: "
        "anyone who knows the name can read them, and anyone can also post to them. So every "
        "real AirTrace alert ends with a code and a link to this page, where you can check "
        "it. AirTrace never asks for money, personal details or app installs. A student "
        "project, not an official government warning.",
        "ntfy ایک مفت، اوپن سورس اطلاعاتی سروس ہے (ntfy.sh)۔ اس کے مفت موضوعات کھلے ہیں: نام "
        "جاننے والا کوئی بھی انہیں پڑھ سکتا ہے اور ان پر پیغام بھی بھیج سکتا ہے۔ اس لیے AirTrace کے "
        "ہر اصلی الرٹ کے آخر میں ایک کوڈ اور اس صفحے کا لنک ہوتا ہے جہاں آپ اس کی تصدیق کر سکتے ہیں۔ "
        "AirTrace کبھی پیسے، ذاتی معلومات یا کوئی ایپ انسٹال کرنے کا نہیں کہتا۔ طالب علم کا منصوبہ، "
        "سرکاری انتباہ نہیں۔",
    ),
    "verify_title": ("Is this alert real?", "کیا یہ الرٹ اصلی ہے؟"),
    "verify_intro": (
        "Every real AirTrace alert ends with a code such as LHE-2612200815. Type it here, or "
        "tap the link in the message.",
        "AirTrace کے ہر اصلی الرٹ کے آخر میں LHE-2612200815 جیسا کوڈ ہوتا ہے۔ اسے یہاں لکھیں، یا "
        "پیغام میں دیا گیا لنک دبائیں۔",
    ),
    "verify_go": ("Check", "جانچیں"),
    "verify_input": ("Alert code", "الرٹ کوڈ"),
    "verify_ok": (
        "Genuine: AirTrace sent this alert. Below is the official text; if your message "
        "says something different, it was changed.",
        "اصلی: یہ الرٹ AirTrace نے بھیجا۔ نیچے اصل متن ہے؛ اگر آپ کا پیغام اس سے مختلف ہے تو "
        "اسے بدلا گیا ہے۔",
    ),
    "verify_none": (
        "AirTrace has not sent an alert with this code in the last 30 days. Treat the message "
        "as fake and do not follow its links.",
        "AirTrace نے پچھلے 30 دنوں میں اس کوڈ کے ساتھ کوئی الرٹ نہیں بھیجا۔ اس پیغام کو جعلی سمجھیں "
        "اور اس کے لنک نہ کھولیں۔",
    ),
    "banner": (
        "**Smog alert:** unhealthy air expected {when} in **{n} of {m} cities**, worst in {worst}.",
        "**اسموگ الرٹ:** {when} **{m} میں سے {n} شہروں** میں غیر صحت بخش ہوا متوقع، سب سے خراب {worst}۔",
    ),
    "banner_today": ("today", "آج"),
    "banner_tomorrow": ("tomorrow", "کل"),
    "banner_link": ("Get these alerts on your phone", "یہ الرٹ اپنے فون پر حاصل کریں"),
    "page_words": ("Words explained", "الفاظ کی وضاحت"),
    "expert_note": (
        "This page is for people who work with data. For today's air in your city, see **Today** or **My city**.",
        "یہ صفحہ ڈیٹا پر کام کرنے والوں کے لیے ہے۔ اپنے شہر کی آج کی ہوا کے لیے **آج** یا **میرا شہر** دیکھیں۔",
    ),
    "words_title": ("Words explained", "الفاظ کی وضاحت"),
    "words_intro": (
        "The words used on this website, in plain language.",
        "اس ویب سائٹ پر استعمال ہونے والے الفاظ، آسان زبان میں۔",
    ),
}

WEEKDAYS_EN = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
WEEKDAYS_UR = ["پیر", "منگل", "بدھ", "جمعرات", "جمعہ", "ہفتہ", "اتوار"]
PROVINCES_UR = {
    "Punjab": "پنجاب", "Sindh": "سندھ", "KP": "خیبر پختونخوا", "Balochistan": "بلوچستان",
    "ICT": "وفاقی دارالحکومت",
}  # fmt: skip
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
    "reference": ("Official monitor", "سرکاری مانیٹر"),
    "sensors": ("Air sensors in the city", "شہر میں لگے سینسر"),
    "sensors_limited": ("1 or 2 air sensors in the city", "شہر میں لگے 1 یا 2 سینسر"),
    "cams_city": (
        "Computer estimate, corrected with this city's sensors",
        "کمپیوٹر اندازہ، اس شہر کے سینسروں سے درست کیا گیا",
    ),
    "cams_national": (
        "Computer estimate, corrected with other cities' sensors",
        "کمپیوٹر اندازہ، دوسرے شہروں کے سینسروں سے درست کیا گیا",
    ),
    "mixed": ("Mixed sources", "ملے جلے ذرائع"),
    "cams": ("Computer estimate", "کمپیوٹر اندازہ"),
}

# Words explained page: (term, meaning) in English, then in Urdu. Plain words only.
WORDS = [
    (
        "PM2.5",
        "Tiny bits of smoke and dust in the air, about 30 times thinner than a hair. They get deep into the lungs and blood, so they are the most harmful part of smog.",
        "PM2.5",
        "ہوا میں دھوئیں اور گرد کے بہت باریک ذرات، بال سے تقریباً 30 گنا باریک۔ یہ پھیپھڑوں اور خون تک پہنچتے ہیں، اس لیے اسموگ کا سب سے نقصان دہ حصہ یہی ہیں۔",
    ),
    (
        "µg/m³",
        "The unit of the numbers: micrograms of PM2.5 in one cubic metre of air. You don't need the unit: just remember that higher is worse.",
        "µg/m³",
        "اعداد کی اکائی: ایک مکعب میٹر ہوا میں PM2.5 کے مائیکروگرام۔ اکائی یاد رکھنا ضروری نہیں: بس یہ کہ عدد جتنا زیادہ، ہوا اتنی خراب۔",
    ),
    (
        "Air level",
        "Six levels from Good to Hazardous, each with its own colour, used by the US Environmental Protection Agency (EPA). The Health advice page says what to do at each level.",
        "ہوا کا درجہ",
        "اچھی سے خطرناک تک چھ درجے، ہر ایک کا اپنا رنگ، جو امریکی ماحولیاتی ادارہ (EPA) استعمال کرتا ہے۔ صحت کے مشورے والے صفحے پر ہر درجے کے لیے ہدایات ہیں۔",
    ),
    (
        "Safe limit",
        "The World Health Organization says a day's average should stay under 15. '6 times the safe limit' means 90.",
        "محفوظ حد",
        "عالمی ادارۂ صحت کے مطابق دن کی اوسط 15 سے کم رہنی چاہیے۔ 'محفوظ حد سے 6 گنا' کا مطلب ہے 90۔",
    ),
    (
        "Official monitor",
        "An accurate, expensive instrument run by a government (for example the US Embassy). Very few Pakistani cities have one.",
        "سرکاری مانیٹر",
        "حکومت کا چلایا ہوا درست اور مہنگا آلہ (مثلاً امریکی سفارت خانہ)۔ پاکستان کے بہت کم شہروں میں یہ موجود ہے۔",
    ),
    (
        "Air sensors",
        "Cheaper devices put up by citizens, schools and groups. Each brand reads a bit too high or too low, so we correct them using times when they stood next to official monitors.",
        "سینسر",
        "شہریوں، اسکولوں اور تنظیموں کے لگائے ہوئے سستے آلات۔ ہر کمپنی کا سینسر کچھ زیادہ یا کم پڑھتا ہے، اس لیے ہم انہیں اُن دنوں کی مدد سے درست کرتے ہیں جب وہ سرکاری مانیٹر کے ساتھ لگے تھے۔",
    ),
    (
        "Computer estimate (CAMS)",
        "A European computer model that estimates the air everywhere, even where there are no sensors. It covers every city but reads far too low in Pakistan's smog, so we correct it.",
        "کمپیوٹر اندازہ (CAMS)",
        "ایک یورپی کمپیوٹر ماڈل جو ہر جگہ کی ہوا کا اندازہ لگاتا ہے، وہاں بھی جہاں سینسر نہیں۔ یہ ہر شہر کا احاطہ کرتا ہے مگر پاکستان کی اسموگ میں بہت کم بتاتا ہے، اس لیے ہم اسے درست کرتے ہیں۔",
    ),
    (
        "Measured, calibrated, estimated",
        "● Sensor measured: real sensor readings. ● Calibrated: sensor readings corrected for their brand's known error (still low-cost sensors, not official monitors). ◐ Partly estimated: sensors covered only some hours of the day. ○ Computer estimate: no sensor reported, so the number comes from the CAMS model; it is not a measurement and can be far off.",
        "ناپا گیا، درست کیا گیا، اندازہ",
        "● سینسر سے ناپا گیا: اصل سینسر ریڈنگ۔ ● درست کیا گیا: سینسر ریڈنگ جن میں کمپنی کی معلوم غلطی درست کی گئی (پھر بھی سستے سینسر، سرکاری مانیٹر نہیں)۔ ◐ جزوی اندازہ: سینسروں نے دن کے صرف کچھ گھنٹے دیے۔ ○ کمپیوٹر اندازہ: کسی سینسر نے ریڈنگ نہیں دی، اس لیے عدد CAMS ماڈل کا ہے؛ یہ پیمائش نہیں اور کافی غلط ہو سکتا ہے۔",
    ),
    (
        "Fresh, delayed, old",
        "How long ago the newest sensor reading was taken. Fresh: within 16 hours (the data updates twice a day). Delayed: up to 28 hours, one update was missed. Old: up to 7 days. After that we say there is no recent reading.",
        "تازہ، تاخیر سے، پرانا",
        "تازہ ترین سینسر ریڈنگ کتنی دیر پہلے لی گئی۔ تازہ: 16 گھنٹوں کے اندر (ڈیٹا دن میں دو بار آتا ہے)۔ تاخیر سے: 28 گھنٹے تک، ایک تازہ کاری رہ گئی۔ پرانا: 7 دن تک۔ اس کے بعد ہم کہتے ہیں کہ کوئی حالیہ ریڈنگ نہیں۔",
    ),
    (
        "Our number",
        "The best number we can give for each city: from an official monitor if there is one, then corrected sensors, then the corrected computer estimate.",
        "ہمارا عدد",
        "ہر شہر کے لیے ہمارا بہترین عدد: سرکاری مانیٹر ہو تو اس سے، ورنہ درست کیے گئے سینسروں سے، ورنہ درست کیے گئے کمپیوٹر اندازے سے۔",
    ),
    (
        "Forecast",
        "Our guess of tomorrow's and the next day's pollution, made by two computer programs that learned from past years of weather and pollution.",
        "پیش گوئی",
        "کل اور پرسوں کی آلودگی کا ہمارا اندازہ، جو دو کمپیوٹر پروگرام بناتے ہیں جنہوں نے پچھلے برسوں کے موسم اور آلودگی سے سیکھا ہے۔",
    ),
    (
        "Smoke risk",
        "How many fires seen by satellite lie in the path of the wind blowing toward a city, and how big they are. It shows smoke that could arrive, not smoke that has been measured.",
        "دھوئیں کا خطرہ",
        "شہر کی طرف آنے والی ہوا کے راستے میں سیٹلائٹ سے نظر آنے والی کتنی اور کتنی بڑی آگ ہے۔ یہ وہ دھواں بتاتا ہے جو آ سکتا ہے، ناپا گیا دھواں نہیں۔",
    ),
    (
        "Pakistan time",
        "All days and hours on this site are in Pakistan time (PKT).",
        "پاکستانی وقت",
        "اس ویب سائٹ پر تمام دن اور گھنٹے پاکستانی وقت کے مطابق ہیں۔",
    ),
]
