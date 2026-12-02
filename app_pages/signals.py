"""Ranked signals page: sortable ranking, what-if weights, score breakdown and rank stability."""
import altair as alt
import pandas as pd
import streamlit as st

from app_common import (COMPONENT_LABELS, COMPONENTS, DEFAULT_WEIGHTS, colours, component_chart, load, reaction_axis,
                        score, style)

KEYS = ['w_faers', 'w_literature', 'w_design', 'w_serious']

st.title('Ranked signals')
st.caption('Which reactions should be reviewed first, and why.')


def reset_weights():
    for key, value in zip(KEYS, DEFAULT_WEIGHTS):
        st.session_state[key] = value


for key, value in zip(KEYS, DEFAULT_WEIGHTS):
    st.session_state.setdefault(key, value)

with st.expander('What if the weights were different?', icon=':material/tune:'):
    st.caption('Move a slider to see how much the ranking depends on a judgement call. Weights are rescaled to add '
               'up to 100%. The report uses 40, 30, 15 and 15.')
    for column, key, label in zip(st.columns(4), KEYS, COMPONENT_LABELS):
        column.slider(label, 0, 100, step=5, key=key)
    st.button('Use report weights', icon=':material/restart_alt:', on_click=reset_weights)

weights = tuple(st.session_state[k] for k in KEYS)
if sum(weights) == 0:
    st.warning('Give at least one part a weight above zero.', icon=':material/warning:')
    st.stop()

rank = score(load('ranked_signals.csv'), weights)
report_order = score(load('ranked_signals.csv'), DEFAULT_WEIGHTS).set_index('adr').position
custom = weights != DEFAULT_WEIGHTS
if custom:
    st.info('You are viewing **your own weights**, not the report ranking. "Change" compares with the report.',
            icon=':material/tune:')

table = pd.DataFrame({
    'Rank': rank.position, 'Reaction': rank.adr,
    'Score': rank.score,
    'FAERS reports': rank.faers_reports.astype('Int64'), 'EB05': rank.EB05,
    'Abstracts naming it': rank.cooc_abstracts_discovery, 'Rule: supporting': rank.supports_discovery})
if custom:
    moved = rank.adr.map(report_order).to_numpy() - rank.position.to_numpy()
    table.insert(2, 'Change', [f'▲ {m}' if m > 0 else f'▼ {-m}' if m < 0 else '–' for m in moved])

st.caption('Select a row to see its details below.')
event = st.dataframe(
    table, hide_index=True, on_select='rerun', selection_mode='single-row', placeholder='–',
    key='table_' + '_'.join(map(str, weights)),  # a new ranking clears the old row selection
    column_config={
        'Rank': st.column_config.NumberColumn(width='small'),
        'Reaction': st.column_config.TextColumn(width='medium'),
        'Score': st.column_config.ProgressColumn(min_value=0.0, max_value=1.0, format='%.2f'),
        'EB05': st.column_config.NumberColumn(format='%.1f',
                                              help='Cautious (lower) estimate of FAERS signal strength.'),
        'Abstracts naming it': st.column_config.NumberColumn(help='Discovery set only (no reaction searched).'),
        'Rule: supporting': st.column_config.NumberColumn(
            help='Discovery abstracts where the automatic rules found a supporting sentence. Often wrong.')},
    alt='Reactions ranked by priority score')
st.download_button('Download this table (CSV)', table.to_csv(index=False).encode('utf-8-sig'),
                   'ranking_custom_weights.csv' if custom else 'ranking_report_weights.csv', 'text/csv',
                   icon=':material/download:')

selected = event.selection.rows
chosen = rank.iloc[selected[0] if selected else 0]

with st.container(border=True):
    st.subheader(chosen.adr)
    with st.container(horizontal=True):
        st.badge(f'Rank {chosen.position}', color='blue')
        st.badge('Meets FAERS signal criteria' if chosen.faers_signal is True or str(chosen.faers_signal) == 'True'
                 else 'No FAERS signal', color='orange' if str(chosen.faers_signal) == 'True' else 'gray')
        if chosen.supports_discovery == 0:
            st.badge('No supporting sentence found by rules', color='gray', icon=':material/search_off:')
    number = lambda x, f: '–' if pd.isna(x) else f.format(x)
    with st.container(horizontal=True):
        st.metric('FAERS reports', number(chosen.faers_reports, '{:.0f}'))
        st.metric('PRR', number(chosen.PRR, '{:.1f}'), help='Proportional reporting ratio.')
        st.metric('EB05', number(chosen.EB05, '{:.1f}'))
        st.metric('Abstracts naming it', int(chosen.cooc_abstracts_discovery))
        st.metric('Rule: supporting', int(chosen.supports_discovery))
    st.markdown('**What the score is made of**')
    parts = pd.DataFrame({'Part': COMPONENT_LABELS,
                          'Value (0 to 1)': [chosen[c] for c in COMPONENTS],
                          'Weight': [w / sum(weights) for w in weights]})
    parts['Points'] = parts['Value (0 to 1)'] * parts['Weight']
    st.dataframe(parts, hide_index=True, alt=f'Score components for {chosen.adr}', column_config={
        'Value (0 to 1)': st.column_config.NumberColumn(format='%.2f'),
        'Weight': st.column_config.NumberColumn(format='percent'),
        'Points': st.column_config.NumberColumn(format='%.2f')})
    if st.button(f'Read the evidence for {chosen.adr}', type='primary', icon=':material/find_in_page:'):
        st.session_state.update(ev_reaction=chosen.adr, ev_labels=[], ev_set='Both', ev_words='')
        st.switch_page('app_pages/evidence.py')

st.subheader('Top 10 compared')
st.altair_chart(component_chart(rank.head(10), weights),
                alt='Top ten reactions with priority score split into four components')

st.subheader('How stable is each rank?')
st.caption('From the report analysis: 5,000 random weight sets. A long bar means the rank depends heavily on the '
           'weights. These bars do not change with the sliders.')
stable = load('ranked_signals.csv').head(10).rename(columns={'adr': 'Reaction'})
palette = colours()
base = alt.Chart(stable).encode(y=reaction_axis(stable.Reaction))
tooltip = ['Reaction', alt.Tooltip('rank:Q', title='Report rank'), alt.Tooltip('rank_median:Q', title='Median rank'),
           alt.Tooltip('rank_p05:Q', title='5th percentile'), alt.Tooltip('rank_p95:Q', title='95th percentile')]
span = base.mark_rule(strokeWidth=9, color=palette['muted'], strokeCap='round').encode(
    x=alt.X('rank_p05:Q', title='Rank (1 = highest priority)', scale=alt.Scale(zero=False),
            axis=alt.Axis(tickMinStep=1, format='d')), x2='rank_p95:Q',
    tooltip=tooltip)
points = alt.Chart(pd.concat([
    stable.assign(Mark='Median rank', value=stable.rank_median),
    stable.assign(Mark='Report weights', value=stable['rank'])])).mark_point(filled=True, size=110, opacity=1).encode(
    y=reaction_axis(stable.Reaction), x='value:Q', tooltip=tooltip,
    color=alt.Color('Mark:N', scale=alt.Scale(domain=['Median rank', 'Report weights'],
                                              range=palette['series'][:2])),
    shape=alt.Shape('Mark:N', scale=alt.Scale(domain=['Median rank', 'Report weights'], range=['circle', 'diamond'])))
st.altair_chart(style((span + points).properties(height=480)),
                alt='Range of each top reaction rank across random weights')
