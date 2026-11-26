"""Tab 4, How this works: assets/how_this_works.md (generated) with the factor table drawn live from factors.py."""
import re

import streamlit as st

import app_common as AC
import site_lib as SL


def render():
    text = (AC.ASSETS_DIR / "how_this_works.md").read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- FACTOR TABLE START -->.*?<!-- FACTOR TABLE END -->", re.S)
    before, after = pattern.split(text, maxsplit=1)
    st.markdown(before)
    st.markdown(SL.factor_table_markdown())          # live from factors.py, so it can never disagree with the other tabs
    st.markdown(after)
