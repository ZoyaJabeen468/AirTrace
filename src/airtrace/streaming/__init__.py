"""Module 2: real-time streaming and alerts (Kafka + Spark Structured Streaming).

producer.py    live + simulated readings  -> Kafka topics airtrace.readings.*
stream_job.py  Spark: rolling 15-min / 1-hour averages, threshold breaches
               -> topics airtrace.rolling and airtrace.alerts
alert_bot.py   airtrace.alerts -> Urdu + English messages (Telegram)
alerts.py      the alert rules and message texts (plain Python, unit-tested)
"""
