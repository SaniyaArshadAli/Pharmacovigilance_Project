"""Warfarin safety signals: Streamlit app.

Run from the MiniProject folder:  streamlit run streamlit_app.py
"""
import streamlit as st

st.set_page_config(page_title='Warfarin safety signals', page_icon=':material/monitor_heart:', layout='wide')

page = st.navigation(
    [st.Page('app_pages/overview.py', title='Overview', icon=':material/home:', default=True),
     st.Page('app_pages/signals.py', title='Ranked signals', icon=':material/leaderboard:'),
     st.Page('app_pages/evidence.py', title='Evidence', icon=':material/find_in_page:'),
     st.Page('app_pages/search_design.py', title='Search design', icon=':material/manage_search:'),
     st.Page('app_pages/validation.py', title='Validation', icon=':material/fact_check:'),
     st.Page('app_pages/method.py', title='Method', icon=':material/schema:')],
    position='top')

page.run()

st.space('medium')
st.caption(':material/info: A list of what to review first. It does not show that warfarin causes a reaction or how '
           'often it happens. Automatic sentence labels are often wrong; see the Validation page. '
           'CB4020 mini-project | Saniya Arshad Ali | SE25MBDS010')
