"""The Game of Rent: where should a finance graduate live?  Entry point (run: streamlit run app.py).

One page, three screens kept in st.session_state["screen"]: the welcome, the questions (one at a time), and the
results (a summary, the weights panel, and three tabs). No sidebar and no page navigation. theme.py draws the medieval look.
"""
import streamlit as st

import app_common as AC
import theme
from views import questions, results, welcome

st.set_page_config(page_title="The Game of Rent", layout="wide", initial_sidebar_state="collapsed")
theme.inject()
AC.init_state()
ss = st.session_state
if ss["screen"] == "questions" and "quiz" not in ss:
    AC.go("welcome")
theme.music(ss["music_on"])
{"welcome": welcome.render, "questions": questions.render, "results": results.render}[ss["screen"]]()
