"""Alert rules and bilingual messages (Module 2 FE-3, FE-4). Plain Python, no Kafka.

Levels follow the US EPA PM2.5 categories (24-hour breakpoints, Feb 2024), applied to the
rolling 15-minute average. That is stricter than the official 24-hour rule, on purpose:
an early warning should fire while a smog episode is building, not a day later.

To avoid spamming subscribers, a city is alerted when its level RISES. The same level is
repeated only after a cool-down, and an "all clear" is sent when the air falls back below
the alert levels.

Hysteresis: a level only counts as "dropped" once PM2.5 is 10 % below that level's lower
bound. Without it, a value hovering at 55-56 µg/m³ flips between "alert" and "all clear"
every few seconds (seen in the first streaming run: Abbottabad, 56 then 55).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

# (level, lower bound in µg/m³, English name, Urdu name)
LEVELS = [
    (0, 0.0, "Good", "اچھی"),
    (1, 9.1, "Moderate", "معتدل"),
    (2, 35.5, "Unhealthy for sensitive groups", "حساس افراد کے لیے غیر صحت بخش"),
    (3, 55.5, "Unhealthy", "غیر صحت بخش"),
    (4, 125.5, "Very unhealthy", "انتہائی غیر صحت بخش"),
    (5, 225.5, "Hazardous", "خطرناک"),
]
ALERT_FROM = 3  # alerts start at "Unhealthy"
COOLDOWN = timedelta(hours=3)
HYSTERESIS = 0.9  # must fall 10 % below a level's lower bound to leave it

ADVICE_EN = {
    3: "Limit time outdoors. Wear an N95 mask outside. Keep windows closed.",
    4: "Children, older people and anyone with asthma or heart disease should stay indoors. "
    "Avoid outdoor exercise. Wear an N95 mask if you must go out.",
    5: "Everyone should stay indoors. Avoid all outdoor activity. Run an air purifier if you "
    "have one, and seek medical help for breathing difficulty.",
}
ADVICE_UR = {
    3: "باہر کم وقت گزاریں۔ باہر جائیں تو N95 ماسک پہنیں۔ کھڑکیاں بند رکھیں۔",
    4: "بچے، بزرگ اور دمہ یا دل کے مریض گھر کے اندر رہیں۔ باہر ورزش نہ کریں۔ "
    "باہر جانا ضروری ہو تو N95 ماسک پہنیں۔",
    5: "سب لوگ گھر کے اندر رہیں اور باہر کی ہر سرگرمی سے گریز کریں۔ ایئر پیوریفائر ہو تو چلائیں، "
    "اور سانس میں دشواری ہو تو فوراً ڈاکٹر سے رجوع کریں۔",
}


def level_of(pm25: float) -> int:
    """EPA category index (0 = Good ... 5 = Hazardous) for a PM2.5 value."""
    level = 0
    for idx, lower, _, _ in LEVELS:
        if pm25 >= lower:
            level = idx
    return level


@dataclass
class AlertState:
    """Remembers the last alert per city, so the same news isn't sent every minute."""

    last_level: dict[str, int] = field(default_factory=dict)
    last_sent: dict[str, datetime] = field(default_factory=dict)

    def decide(self, city: str, pm25: float, now: datetime) -> str | None:
        """'alert', 'all_clear' or None (nothing new to say)."""
        level = level_of(pm25)
        previous = self.last_level.get(city, 0)
        if level < previous and pm25 >= LEVELS[previous][1] * HYSTERESIS:
            level = previous  # just under the line: not a real improvement yet
        kind = None
        if level >= ALERT_FROM:
            stale = now - self.last_sent.get(city, datetime.min.replace(tzinfo=now.tzinfo))
            if level > previous or (level == previous and stale >= COOLDOWN):
                kind = "alert"
        elif previous >= ALERT_FROM:
            kind = "all_clear"
        if kind:
            self.last_sent[city] = now
        if kind or level < previous:  # remember drops too, so a new rise alerts again
            self.last_level[city] = level if level >= ALERT_FROM else 0
        return kind

    def to_dict(self) -> dict:
        return {
            "last_level": self.last_level,
            "last_sent": {k: v.isoformat() for k, v in self.last_sent.items()},
        }

    @classmethod
    def from_dict(cls, data: dict) -> AlertState:
        return cls(
            last_level={k: int(v) for k, v in data.get("last_level", {}).items()},
            last_sent={k: datetime.fromisoformat(v) for k, v in data.get("last_sent", {}).items()},
        )


def format_message(alert: dict, city_en: str, city_ur: str) -> str:
    """One Telegram message: Urdu first, then English."""
    pm = alert["pm25_15min"]
    if alert["kind"] == "all_clear":
        return (
            f"✅ {city_ur}: فضا بہتر ہو گئی ہے (PM2.5 {pm:.0f})۔ "
            "باہر کی معمول کی سرگرمیاں دوبارہ شروع کی جا سکتی ہیں۔\n\n"
            f"✅ {city_en}: air quality has improved (PM2.5 {pm:.0f} µg/m³). "
            "Normal outdoor activity can resume."
        )
    level = alert["level"]
    _, _, name_en, name_ur = LEVELS[level]
    icon = {3: "🟠", 4: "🔴", 5: "🟣"}[level]
    return (
        f"{icon} {city_ur} میں فضائی آلودگی: {name_ur}\n"
        f"PM2.5 (پچھلے 15 منٹ کی اوسط): {pm:.0f}\n"
        f"{ADVICE_UR[level]}\n\n"
        f"{icon} {city_en} air quality: {name_en}\n"
        f"PM2.5 (last 15 min average): {pm:.0f} µg/m³\n"
        f"{ADVICE_EN[level]}\n\n"
        "AirTrace · early warning from ground sensors; not an official advisory."
    )
