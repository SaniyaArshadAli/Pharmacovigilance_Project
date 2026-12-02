"""Search design page: how the two PubMed samples differ and why that matters."""
import altair as alt
import pandas as pd
import streamlit as st

from app_common import colours, load, reaction_axis, style

rank = load('ranked_signals.csv')
log = load('search_log.csv').set_index('set')
cases = load('focus_abstract_context.csv')
cal = rank.set_index('adr').loc['Calciphylaxis']
palette = colours()

st.title('Search design')
st.markdown('If you search PubMed **for** a reaction, it will naturally appear often. This project keeps two separate '
            'samples so that the ranking does not reward its own search.')

for column, name, title, text in zip(
        st.columns(2, border=True), ['discovery', 'focus'], ['Discovery set', 'Focus set'],
        ['Warfarin adverse effects, with **no reaction named**. Only this set counts towards the score.',
         'Warfarin **plus calciphylaxis** terms. Used to read about this one pair.']):
    with column:
        st.markdown(f'#### {title}')
        st.markdown(text)
        st.metric('Abstracts sampled', f'{int(log.sampled[name])} of {int(log.matches[name]):,} matches')
        with st.expander('Exact PubMed query', icon=':material/code:'):
            st.code(log['query'][name], language=None, wrap_lines=True)

st.subheader('See the difference')
view = st.segmented_control('Count abstracts from', ['Compare both', 'Discovery only', 'All 200'],
                            default='Compare both')
top = rank.sort_values('cooc_abstracts_all200', ascending=False).head(8)
series = {'Discovery only': ('cooc_abstracts_discovery', 'Discovery 100'),
          'All 200': ('cooc_abstracts_all200', 'All 200')}
use = list(series.values()) if view in (None, 'Compare both') else [series[view]]
data = pd.concat([top.assign(Reaction=top.adr, Sample=label, Abstracts=top[column]) for column, label in use])
domain, shades = ['Discovery 100', 'All 200'], palette['series'][:2]
base = alt.Chart(data[['Reaction', 'Sample', 'Abstracts']]).encode(
    y=reaction_axis(top.adr), x=alt.X('Abstracts:Q', title='Abstracts naming the pair',
                                      scale=alt.Scale(domain=[0, 100])),
    yOffset=alt.YOffset('Sample:N', sort=domain), tooltip=['Reaction', 'Sample', 'Abstracts'])
bars = base.mark_bar().encode(color=alt.Color('Sample:N', scale=alt.Scale(domain=domain, range=shades)))
numbers = base.mark_text(align='left', dx=4, color=palette['ink']).encode(text='Abstracts:Q')
st.altair_chart(style((bars + numbers).properties(height=130 + len(top) * (22 * len(use) + 14))),
                alt='Calciphylaxis is common in all 200 abstracts but absent from the discovery sample')
st.markdown(f'Calciphylaxis goes from **{int(cal.cooc_abstracts_all200)}** abstracts to '
            f'**{int(cal.cooc_abstracts_discovery)}**. Zero in a sample does **not** mean there is no literature: '
            f'{int(log.matches["focus"])} records matched the focus search.')

st.subheader('What else do the focus abstracts mention?')
st.caption('Automatic text matches over whole abstracts in a selected sample. They are not patient proportions, they '
           'have not been checked by a person, and a missing mention does not mean the factor was absent.')
kidney = cases.kidney_context.value_counts()
flags = ['Warfarin stopped or switched', 'Sodium thiosulfate mentioned', 'Death or mortality mentioned',
         'Healing or improvement mentioned']
left, right = st.columns(2)
for column, title, values in [(left, 'Kidney function', kidney), (right, 'Other mentions', cases[flags].sum())]:
    with column.container(border=True, height='stretch'):
        st.markdown(f'**{title}**')
        st.dataframe(pd.DataFrame({'What the text mentions': values.index, 'Abstracts': values.to_numpy()}),
                     hide_index=True, alt=f'{title} mentioned in focus abstracts', column_config={
                         'What the text mentions': st.column_config.TextColumn(width='large'),
                         'Abstracts': st.column_config.ProgressColumn(min_value=0, max_value=len(cases),
                                                                      format='%d')})

st.subheader('When were the focus abstracts published?')
years = pd.to_numeric(cases.year, errors='coerce').dropna().astype(int).value_counts().sort_index()
chart = alt.Chart(pd.DataFrame({'Year': years.index, 'Abstracts': years.to_numpy()})).mark_bar(
    color=palette['series'][0]).encode(x=alt.X('Year:O', title='Publication year'),
                                       y=alt.Y('Abstracts:Q', title='Abstracts'), tooltip=['Year', 'Abstracts'])
st.altair_chart(style(chart.properties(height=260)), alt='Publication years of the sampled focus abstracts')
st.caption('The FAERS data are from April–June 2019. Published cases may also have been reported to FAERS, so the two '
           'sources are not fully independent.')
