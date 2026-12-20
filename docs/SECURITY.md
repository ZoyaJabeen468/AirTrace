# Security of the public alerts (P0-1)

**In short:** anyone can post a message to AirTrace's ntfy topics, and on the free ntfy.sh
plan nothing in our code can stop that. What we can do is make every real alert
**checkable**: it carries a code, and the site says whether AirTrace issued that code.
Our own publishing uses a token as soon as protected topics exist.

## The problem

Alerts go out as phone notifications through [ntfy.sh](https://ntfy.sh): one topic per city
(`airtrace-pk-lahore`, ...) and `airtrace-pk` for a nationwide summary. The topic names are
printed on the website so people can subscribe.

On ntfy.sh, a topic that nobody has **reserved** is open: anyone can read it and anyone
can publish to it. Checked on 20 Dec 2026, against a throwaway topic, not ours:

| Request to an unreserved topic | Result |
|---|---|
| Publish with no credentials | HTTP 200: delivered |
| Publish with a wrong token or password | HTTP 401: refused, nothing delivered |

So a stranger could send a fake "Hazardous air" message to every AirTrace subscriber.
Keeping the topic names secret is not an option: subscribers need the names.

## Why it can't be fully blocked for free

Only a reserved topic can be set to "everyone may read, only the owner may write". ntfy.sh's
own plan list (`https://ntfy.sh/v1/tiers`, read 20 Dec 2026):

| Plan | Reserved topics | Price |
|---|---|---|
| Free (no account) | 0 | free |
| Supporter | 3 | $6 / month |
| Pro | 10 | $12 / month |
| Business | 50 | $25 / month |

AirTrace uses 21 topics. Running our own ntfy server with access control needs a server
that is always on, which the free stack doesn't have. Both options cost money, so they
need the owner's approval. A paying stranger could also reserve one of our topic names
first; our sender would then get HTTP 403 and report it (see below).

## What AirTrace does instead

1. **The official record is write-protected.** Every alert is written to
   `alerts_daily.json` (and `alerts.xml`) in the open dataset
   [ZoyaJabeen/airtrace-open](https://huggingface.co/datasets/ZoyaJabeen/airtrace-open).
   Only the pipeline, holding the `HF_TOKEN` secret, can write there. An anonymous write
   attempt returned HTTP 401 on 20 Dec 2026.
2. **Every message carries a code.** It looks like `LHE-2612200815`: city code plus the
   Pakistan date and time of the run. The nationwide summary uses `PK-...`. The message ends
   with the code and a link: `https://airtrace-pakistan.streamlit.app/notify?verify=<code>`.
3. **The site checks codes.** The "Get alerts" page has an "Is this alert real?" box,
   filled in automatically when the link is tapped. It looks the code up in the official
   record (last 30 days) and shows the official text, or says the message is fake. A forger
   can copy a real code but not change the official text the site shows next to it.
4. **Authenticated publishing is built in** for when topics are protected. See the
   settings below.
5. **Failures are visible, secrets are not.**
   * A rejected credential (HTTP 401/403) publishes nothing and marks the `send_alerts`
     task as failed, so it shows in the run record.
   * Other delivery errors are logged as topic + HTTP status or error type only. Request
     URLs, headers and exception texts are never logged; the Telegram URL contains the bot
     token, so it is never printed either.
   * `NTFY_URL` must be `https://`, so a token never travels in clear.
6. **No duplicates on retry.** A local ledger (`data/state/alerts_sent.json`, not
   published) records each delivered message. If the task is retried, it sends only what
   failed. Deduplication across runs is unchanged: once per city and day, again only if
   the level gets worse.

The dashboard holds no publishing credentials and has no endpoint that publishes. It only
reads the public files.

## Settings

All optional. With none set, AirTrace publishes anonymously to ntfy.sh, exactly as before.

| Name | Kind | Meaning |
|---|---|---|
| `NTFY_TOKEN` | GitHub **secret** | ntfy access token (starts with `tk_`), sent as `Authorization: Bearer`. Needed once the topics are reserved or self-hosted. |
| `NTFY_URL` | GitHub **variable** | ntfy server, default `https://ntfy.sh`. Must start with `https://`. |
| `NTFY_REQUIRE_AUTH` | GitHub **variable** | `1` = never publish without a token (fail closed). Set it as soon as `NTFY_TOKEN` exists. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | secrets | Optional Telegram channel. Only channel admins can post there, so it is protected by Telegram itself. |

### Turning on protected topics (if approved)

1. Create an ntfy.sh account and choose a plan with enough reserved topics. At least
   reserve `airtrace-pk` (the summary); with 50 you can reserve every city topic.
2. Reserve each topic with access **"Everyone can read, only I can write"**
   (ntfy calls this *read-only for everyone*).
3. In ntfy's account settings, create an **access token**.
4. Save it as a GitHub secret yourself. In PowerShell, from the project folder:

   ```powershell
   gh secret set NTFY_TOKEN
   ```

   ```powershell
   gh variable set NTFY_REQUIRE_AUTH --body 1
   ```

5. Run **Actions → Pipeline → Run workflow**. The log line should say
   `Publishing to https://ntfy.sh (authenticated)`.
6. Check from any computer that a stranger is refused (`airtrace-pk` stands for a reserved
   topic):

   ```powershell
   curl.exe -s -o NUL -w "%{http_code}" -d "test" https://ntfy.sh/airtrace-pk
   ```

   Only after this prints `401` or `403` (not `200`) is public publishing really blocked
   for that topic.

Never paste a token into chat, an issue, a commit or `.env.example`. GitHub hides secrets
in workflow logs.

## Subscribers

* Subscribe in the free ntfy app or browser: topic `airtrace-pk` or `airtrace-pk-<city>`.
  No account is needed and no publishing rights are given.
* A real AirTrace message always ends with "AirTrace code ..." and a link to
  `airtrace-pakistan.streamlit.app`. If in doubt, open the site's "Get alerts" page and
  type the code.
* AirTrace never asks for money, personal details or app installs.

## Tests

`tests/test_daily_alerts.py` covers:

* the token sent as a Bearer header to the configured server;
* no token sent when none is set;
* refusal to send without a token when `NTFY_REQUIRE_AUTH=1`;
* 401 and 403 publishing nothing, failing the run and never logging the token;
* `http://` servers refused;
* service errors (500, connection error) logged without secrets;
* Telegram errors logged without the bot token;
* retry after a partial failure sending only what failed;
* every message carrying a code the site recognises, and fake codes rejected;
* a scan of every tracked file for committed tokens or keys.

Run them with:

```powershell
.venv\Scripts\python -m pytest tests/test_daily_alerts.py
```

## Remaining limits

* Until topics are reserved or self-hosted, fake messages **can still be sent**. Users are
  protected only if they check the code. This is detection, not prevention.
* The check page trusts the Hugging Face account. Anyone holding `HF_TOKEN` can write
  official alerts, so keep that token as a GitHub secret only and rotate it if exposed.
* Alert codes are not secret and not signed. They identify an official alert; they do not
  prove that a copy of its text is unchanged. The site shows the official text for that.
* A stranger could reserve one of our topic names on a paid plan. Our sends to it would
  then fail with 403 and the run is marked failed.
