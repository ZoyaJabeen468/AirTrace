"""A shared HTTP session with timeouts, automatic retries and secret redaction.

Public APIs fail now and then: timeouts, "429 Too Many Requests", "503 Service
Unavailable". Retrying with **exponential backoff** (wait 2 s, 4 s, 8 s…)
handles most of these without anyone having to re-run the job by hand.
"""

from __future__ import annotations

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

DEFAULT_TIMEOUT = (10, 30)  # (connect, read) seconds; never wait forever on a hung connection


def make_session(total_retries: int = 4, backoff: float = 2.0) -> requests.Session:
    retry = Retry(
        total=total_retries,
        backoff_factor=backoff,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
        backoff_max=30,
        # Don't obey the server's Retry-After: a large value (e.g. one hour) would
        # silently freeze the run. Our own capped backoff is predictable.
        respect_retry_after_header=False,
        raise_on_status=False,
    )
    session = requests.Session()
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def redact(text: str, secrets: list[str | None]) -> str:
    """Replace every secret value in `text` with ***.

    Error messages can contain the request URL, and the FIRMS key is part of
    its URL. Everything that is logged or saved passes through here first.
    """
    for secret in secrets:
        if secret:
            text = text.replace(secret, "***")
    return text
