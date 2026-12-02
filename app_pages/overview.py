"""Overview page: headline numbers, the reactions to review first and the main findings."""
import streamlit as st

from app_common import DEFAULT_WEIGHTS, component_chart, load, score

rank = score(load('ranked_signals.csv'), DEFAULT_WEIGHTS)
test = load('validation_relation.csv', index_col=0)
raw = load('raw_data.csv')
cal = rank.set_index('adr').loc['Calciphylaxis']
new = test.loc['version 2']

st.title('Warfarin safety signals')
st.markdown('Does published literature back up what **FDA adverse event reports** (FAERS, April–June 2019) show about '
            'warfarin, especially the rare skin condition **calciphylaxis**?')

with st.container(horizontal=True):
    st.metric('PubMed abstracts', f'{len(raw)}', border=True,
              help='Two separate samples of 100: one searched by reaction name, one not.')
    st.metric('FAERS signal strength (EBGM)', f'{cal.EBGM:.0f}', border=True,
              help=f'Calciphylaxis, {int(cal.faers_reports)} reports. Higher means reported more often than expected. '
                   'It is not a measure of risk. Simplified estimate.')
    st.metric('Calciphylaxis rank', f'{int(cal.position)} of {len(rank)}', border=True,
              help='Position with the report weights. It moves a lot when the weights change.')
    st.metric('Support sentences found', f'{int(new.TP)} of {int(new.TP + new.FN)}', border=True,
              help='Latest test of the automatic sentence rules on new abstracts. Blind labelling is not confirmed.')

st.subheader('Review these first')
for column, r in zip(st.columns(3, border=True), rank.head(3).itertuples()):
    with column:
        st.badge(f'Rank {r.position}', color='blue')
        st.markdown(f'#### {r.adr}')
        st.progress(float(r.score), text=f'Priority score {r.score:.2f}')
        st.caption(f'{r.faers_reports:.0f} FAERS reports · named in {r.cooc_abstracts_discovery} discovery abstracts')

st.subheader('Three things to take away')
findings = [
    (':material/trending_up:', 'Strong in FAERS',
     f'Calciphylaxis is reported with warfarin far more often than expected in this quarter '
     f'({int(cal.faers_reports)} reports).'),
    (':material/manage_search:', 'The search changes the answer',
     f'It appears in {int(cal.cooc_abstracts_all200)} of all {len(raw)} abstracts, but in '
     f'{int(cal.cooc_abstracts_discovery)} of the 100 found without naming a reaction.'),
    (':material/rule:', 'Automatic reading is weak',
     f'On new abstracts the sentence rules found {int(new.TP)} of {int(new.TP + new.FN)} supporting mentions. '
     'A person needs to read the evidence.'),
]
for column, (icon, title, text) in zip(st.columns(3, border=True), findings):
    with column:
        st.markdown(f'#### {icon} {title}')
        st.markdown(text)

st.subheader('What drives the top five')
st.caption('Top five by priority score. Raised INR is a lab measure of how warfarin works, not a new safety finding.')
st.altair_chart(component_chart(rank.head(5), DEFAULT_WEIGHTS),
                alt='Top five reactions by priority score, split into four score components')

with st.container(horizontal=True):
    if st.button('Explore the ranking', type='primary', icon=':material/leaderboard:'):
        st.switch_page('app_pages/signals.py')
    if st.button('Read the evidence', icon=':material/find_in_page:'):
        st.switch_page('app_pages/evidence.py')
    if st.button('Check how reliable it is', icon=':material/fact_check:'):
        st.switch_page('app_pages/validation.py')
