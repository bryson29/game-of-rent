"""Screen 1, the welcome: the banner with the castle, a short text, Begin, and the skip button."""
import streamlit as st

import app_common as AC


def render():
    q = AC.load_questions()["welcome"]
    with st.container(key="banner_welcome"):
        st.title(q["title"])
        st.subheader(q["subtitle"])
    _, mid, _ = st.columns([1, 6, 1])
    with mid:
        st.write(q["text"])
        st.button(q["begin"], type="primary", key="begin", on_click=AC.begin_quiz)
        st.button(q["skip"], key="skip", on_click=AC.skip_quiz)
