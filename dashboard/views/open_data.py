"""Download data (experts): every table of the open dataset, with download links and the card."""

from __future__ import annotations

import expert as ex
import pandas as pd
import streamlit as st
from components import write
from dark import esc, title
from loader import download_link, metadata, readme
from ui import ltr, t


def page_top(updated: str) -> None:
    ex.head(t("page_open"), updated)


def render() -> None:
    meta = metadata()
    ex.intro(t("open_caption"))
    rows = [
        {
            "table": name,
            "rows": info["rows"],
            "parquet": download_link(f"{name}.parquet") or f"data/open/{name}.parquet",
            "csv": (download_link(f"{name}.csv") or f"data/open/{name}.csv")
            if info["csv"]
            else None,
        }
        for name, info in meta["tables"].items()
    ]
    with st.container(key="ex_files"):
        title(t("open_tables"), t("open_tables_sub", n=len(meta["tables"])))

        def link(url: str | None, kind: str) -> str:
            return f"<a href='{esc(url)}'>{kind}</a>" if url else "–"

        cols = [(esc(t("table")), ""), (esc(t("rows")), "n"), ("Parquet", "quiet"),
                ("CSV", "quiet")]  # fmt: skip
        body = [
            [
                f"<bdi dir='ltr'>{esc(r['table'])}</bdi>",
                ltr(f"{r['rows']:,}"),
                link(r["parquet"], "Parquet"),
                link(r["csv"], "CSV"),
            ]
            for r in rows
        ]
        write(ex.grid(cols, body, "ex-files"))
        with ex.full_table(t("open_tables")):
            st.dataframe(
                pd.DataFrame(rows),
                hide_index=True,
                height="content",
                column_config={
                    "table": t("table"),
                    "rows": st.column_config.NumberColumn(t("rows"), format="%d"),
                    "parquet": st.column_config.LinkColumn("Parquet", display_text="Parquet"),
                    "csv": st.column_config.LinkColumn("CSV", display_text="CSV"),
                },
            )
        with st.expander(t("card")):
            st.markdown(readme().split("---", 2)[-1])
