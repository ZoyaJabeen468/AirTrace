"""Words explained: every term on the site in plain language, plus the six air levels."""

from __future__ import annotations

import html

from components import legend, page_header, section, write
from i18n import WORDS
from ui import t, ur


def render() -> None:
    page_header(t("words_title"), t("words_intro"))
    section(t("words_levels"), t("words_levels_sub"))
    legend()
    section(t("words_terms"))
    rows = "".join(
        f"<div class='aq-term'><b>{html.escape(ur_term if ur() else en_term)}</b>"
        f"<span>{html.escape(ur_text if ur() else en_text)}</span></div>"
        for en_term, en_text, ur_term, ur_text in WORDS
    )
    write(f"<div class='aq-card'>{rows}</div>")
