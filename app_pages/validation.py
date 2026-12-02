"""Validation page: how the automatic labels compare with the manual labels."""
import altair as alt
import pandas as pd
import streamlit as st

from app_common import colours, load, style

new = load('validation_relation.csv', index_col=0)
first = load('relation_set1_v1.csv', index_col=0)
practice = load('relation_practice_v2.csv', index_col=0)
confusion = load('validation_confusion.csv', index_col=0)
nli = load('relation_nli_comparison.csv', index_col=0).loc['transformer (NLI)']
palette = colours()
old_new, v1, v2, base = (practice.loc['version 2'], new.loc['version 1'], new.loc['version 2'],
                         new.loc['co-occurrence baseline'])

st.title('How reliable is it?')
st.markdown('The sentence rules were compared with human labels. **The revised rules did not improve on new '
            'abstracts.**')

with st.container(horizontal=True):
    st.metric('On examples used to write them', f'{old_new.F1:.2f}', border=True,
              help='F1 of version 2 on round 1 items. Practice fit only, not evidence of accuracy.')
    st.metric('On new abstracts', f'{v2.F1:.2f}', border=True, help='F1 of version 2 in round 2.')
    st.metric('Old rules, same new abstracts', f'{v1.F1:.2f}', border=True, help='F1 of version 1 in round 2.')
    st.metric('Count every mention as support', f'{base.F1:.2f}', border=True,
              help='The co-occurrence baseline: the simplest possible method.')
st.caption('F1 combines how often "supports" calls were right and how many supporting mentions were found. '
           'Higher is better.')

st.subheader('Compare the methods')
choice = st.segmented_control('Test', ['Round 2: new abstracts', 'Round 1: first test'],
                              default='Round 2: new abstracts')
if choice == 'Round 1: first test':
    table = first
    st.caption('Version 1 on 120 mentions, labelled before its predictions were seen. Round 1 and round 2 use '
               'different samples, so do not compare their scores directly.')
else:
    table = new[['precision', 'recall', 'F1']].copy()
    table.loc['transformer (NLI)'] = nli[['precision', 'recall', 'F1']]
    st.caption('100 mentions from new abstracts. The rules were locked before these were downloaded. **Blind '
               'labelling is not confirmed for this round**, and it covers only the discovery search.')
st.caption('**Precision:** how often a "supports" call was right. **Recall:** how many supporting mentions were '
           'found. **F1:** both combined.')
names = {'co-occurrence baseline': 'Count every mention', 'version 1': 'Old rules (v1)', 'version 2': 'New rules (v2)',
         'transformer (NLI)': 'Transformer (exploratory)'}
metrics = {'precision': 'Precision', 'recall': 'Recall', 'F1': 'F1'}
long = pd.DataFrame([{'Method': names[i], 'Measure': label, 'Score': row[column]}
                     for i, row in table.iterrows() for column, label in metrics.items()])
methods = [names[i] for i in table.index]
measure_order = list(metrics.values())
base_chart = alt.Chart(long).encode(
    y=alt.Y('Measure:N', sort=measure_order, title=None, axis=alt.Axis(ticks=False, domain=False)),
    x=alt.X('Score:Q', scale=alt.Scale(domain=[0, 1.1]), title='Score (0 to 1)'),
    yOffset=alt.YOffset('Method:N', sort=methods), tooltip=['Method', 'Measure', alt.Tooltip('Score:Q', format='.2f')])
method_colour = {'Old rules (v1)': palette['series'][0], 'New rules (v2)': palette['series'][1],
                 'Count every mention': palette['series'][2],
                 'Transformer (exploratory)': palette['series'][3]}
bars = base_chart.mark_bar().encode(color=alt.Color('Method:N', scale=alt.Scale(
    domain=methods, range=[method_colour[m] for m in methods])))
values = base_chart.mark_text(align='left', dx=4, color=palette['ink']).encode(text=alt.Text('Score:Q', format='.2f'))
st.altair_chart(style((bars + values).properties(height=170 + 3 * (22 * len(methods) + 14))),
                alt='Precision, recall and F1 for each method in the selected test')

if choice != 'Round 1: first test':
    st.info(f'**Transformer comparison:** a general language-inference model reached F1 {nli.F1:.2f}. It was added '
            'after the rule results were known, was not tuned, and does not change the ranking.',
            icon=':material/science:')

st.subheader('Where did the new rules go wrong?')
st.caption('Round 2. Each number is a count of mentions. Rows are the human label; columns are what the new rules said.')
order = ['supports', 'negates', 'uncertain', 'other']
cells = pd.DataFrame([{'Human label': a, 'Rules said': b,
                       'Mentions': int(confusion.loc[a, b]) if a in confusion.index and b in confusion.columns else 0}
                      for a in order for b in order])
cells['Result'] = ['Agreed' if a == b else 'Disagreed' for a, b in zip(cells['Human label'], cells['Rules said'])]
grid = alt.Chart(cells).encode(x=alt.X('Rules said:N', sort=order, axis=alt.Axis(orient='top', labelAngle=0, labelOverlap=False, labelFontSize=11)),
                               y=alt.Y('Human label:N', sort=order),
                               tooltip=['Human label', 'Rules said', 'Mentions', 'Result'])
shade = grid.mark_rect(stroke=palette['muted']).encode(
    color=alt.Color('Mentions:Q', scale=alt.Scale(range=['rgba(57,135,229,0.04)', 'rgba(57,135,229,0.30)']),
                    legend=None))
count = grid.mark_text(fontSize=15, fontWeight='bold', color=palette['ink']).encode(text='Mentions:Q')
st.altair_chart((shade + count).properties(height=250).configure_view(strokeWidth=0),
                alt='Counts of human labels against rule labels in round 2')
st.markdown(f'- The rules found **{int(v2.TP)}** supporting mentions and missed **{int(v2.FN)}**.\n'
            f'- **{int(v2.FP)}** of their "supports" calls did not match the human label.\n'
            '- The big gap between practice and new-data scores suggests the revision mostly fitted the earlier '
            'examples.')

st.subheader('Finding reaction names')
ner = load('validation_ner.csv', index_col=0).rename_axis('Method').reset_index().rename(columns={
    'precision': 'Precision', 'recall': 'Recall', 'gold_mentions': 'Marked by person',
    'predicted': 'Picked by method'})
st.dataframe(ner, hide_index=True, alt='Reaction name recognition scores in round 2', column_config={
    'Method': st.column_config.TextColumn(width='large'),
    **{c: st.column_config.NumberColumn(format='%.2f') for c in ['Precision', 'Recall', 'F1']},
    **{c: st.column_config.NumberColumn(format='%d') for c in ['Marked by person', 'Picked by method']}})
st.caption('One person labelled both rounds, and the samples are small.')
