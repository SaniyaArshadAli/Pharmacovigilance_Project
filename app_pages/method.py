"""Method page: the pipeline steps, limitations and file downloads."""
import streamlit as st

from app_common import ROOT, load

sentences = load('clean_text.csv')
pairs = load('drug_adr_pairs.csv')
pooled = load('faers_pooling_comparison.csv')

st.title('Method and limits')

steps = [
    (':material/database:', 'FAERS rescoring', 'Six warfarin names pooled, then PRR, ROR and a simplified EBGM.'),
    (':material/search:', 'PubMed retrieval', 'Two samples of 100 abstracts: discovery and focus.'),
    (':material/cleaning_services:', 'Preprocessing', f'{len(sentences):,} sentences. Rules read the original text, '
     'because removing stopwords would delete words such as "not".'),
    (':material/sell:', 'Entity recognition', 'A biomedical transformer plus a hand-made term list. Only term-list '
     'reactions are ranked.'),
    (':material/hub:', 'Relation extraction', f'{len(pairs)} drug–reaction mentions, each labelled supports, negates, '
     'uncertain or other by readable rules.'),
    (':material/leaderboard:', 'Prioritisation', '40% FAERS strength, 30% literature support, 15% study design, 15% '
     'seriousness.'),
]
for number, (icon, title, text) in enumerate(steps, 1):
    with st.container(border=True):
        st.markdown(f'{icon} **{number}. {title}**  \n{text}')

st.subheader('Why pool the drug names?')
st.caption('The same medicine appears in FAERS under different names. Counting only one name changes the numbers.')
st.dataframe(pooled, hide_index=True, alt='FAERS counts before and after pooling warfarin names', column_config={
    'adr': 'Reaction', 'a_single': 'Reports: one name', 'a_pooled': 'Reports: pooled',
    'PRR_single': st.column_config.NumberColumn('PRR: one name', format='%.1f'),
    'PRR_pooled': st.column_config.NumberColumn('PRR: pooled', format='%.1f'),
    'EBGM_single': st.column_config.NumberColumn('EBGM: one name', format='%.1f'),
    'EBGM_pooled': st.column_config.NumberColumn('EBGM: pooled', format='%.1f')})

st.subheader('What this cannot tell you')
st.markdown("""
- **Cause or risk.** FAERS shows disproportionate reporting, not how often a reaction happens or why.
- **The whole picture.** One FAERS quarter and 200 sampled abstracts, with no full text.
- **Reliable sentence labels.** The rules missed most supporting mentions in the latest test.
- **Independence.** Published cases may also be in FAERS.
- **Confounding.** Kidney disease and the reason for anticoagulation are other possible explanations.
- **Reactions outside the term list.** They are not ranked.
""")

st.subheader('Downloads')
files = [('Ranked signals (CSV)', 'results/ranked_signals.csv', 'text/csv'),
         ('Abstracts (CSV)', 'results/raw_data.csv', 'text/csv'),
         ('Cleaned sentences (CSV)', 'results/clean_text.csv', 'text/csv'),
         ('Report (PDF)', 'Report.pdf', 'application/pdf'),
         ('Presentation', 'Presentation.pptx', 'application/vnd.openxmlformats-officedocument.presentationml.presentation'),
         ('Notebook', 'Warfarin_Signal_MiniProject.ipynb', 'application/x-ipynb+json')]
with st.container(horizontal=True):
    for label, name, kind in files:
        path = ROOT / name
        if path.exists():
            st.download_button(label, path.read_bytes(), path.name, kind, icon=':material/download:')
