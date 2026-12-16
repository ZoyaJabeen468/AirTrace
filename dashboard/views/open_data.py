"""Open data (FE-4): every table of the open dataset, with download links and the card."""

from __future__ import annotations

import pandas as pd
import streamlit as st
from loader import download_link, metadata, readme
from ui import t


def render() -> None:
    st.info(t("expert_note"), icon="ℹ️")
    meta = metadata()
    st.subheader(t("download"))
    st.caption(t("open_caption"))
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
    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        column_config={
            "table": t("table"),
            "rows": st.column_config.NumberColumn(t("rows"), format="%d"),
            "parquet": st.column_config.LinkColumn("Parquet", display_text="Parquet"),
            "csv": st.column_config.LinkColumn("CSV", display_text="CSV"),
        },
    )
    with st.expander(t("card")):
        st.markdown(readme().split("---", 2)[-1])
