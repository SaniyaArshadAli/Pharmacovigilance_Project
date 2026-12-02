"""Evidence page: filter and read the sentences behind each count, with PubMed links."""
import streamlit as st

from app_common import LABELS, escape, highlight, load

STEP = 10

st.title('Evidence')
st.caption('Read the sentences behind the counts. The reaction is marked in orange and the drug in blue.')
test = load('validation_relation.csv', index_col=0).loc['version 2']
st.warning(f'The labels are automatic. In the latest test, {int(test.TP)} of {int(test.TP + test.FP)} "supports" calls '
           f'matched the human label, and the rules missed {int(test.FN)} of {int(test.TP + test.FN)} supporting '
           'mentions. Read the sentence before relying on a label.', icon=':material/warning:')

pairs = load('drug_adr_pairs.csv', dtype={'pmid': str})
abstracts = load('raw_data.csv', dtype={'pmid': str}).set_index('pmid').abstract

reactions = ['All reactions'] + list(pairs.adr.value_counts().index)
st.session_state.setdefault('ev_reaction', 'All reactions')
st.session_state.setdefault('ev_labels', [])
st.session_state.setdefault('ev_set', 'Both')
st.session_state.setdefault('ev_words', '')
if st.session_state.ev_reaction not in reactions:
    st.toast(f'No abstract mentions were found for {st.session_state.ev_reaction}.')
    st.session_state.ev_reaction = 'All reactions'


def clear_filters():
    st.session_state.update(ev_reaction='All reactions', ev_labels=[], ev_set='Both', ev_words='')


with st.container(border=True):
    left, right = st.columns(2)
    reaction = left.selectbox('Reaction', reactions, key='ev_reaction')
    words = right.text_input('Words in the sentence or title', key='ev_words', placeholder='e.g. dialysis')
    labels = st.pills('Automatic label (none selected = all)', list(LABELS), selection_mode='multi', key='ev_labels')
    which = st.segmented_control('Search set', ['Both', 'Discovery', 'Focus'], key='ev_set',
                                 help='Focus abstracts were found by searching for calciphylaxis. Discovery '
                                      'abstracts were found without naming any reaction.')
    st.button('Clear filters', icon=':material/filter_alt_off:', on_click=clear_filters)

hits = pairs
if reaction != 'All reactions':
    hits = hits[hits.adr == reaction]
if labels:
    hits = hits[hits.predicted_context.isin(labels)]
if which and which != 'Both':
    hits = hits[hits['set'] == which.lower()]
if words.strip():
    text = hits.sentence + ' ' + hits.title
    hits = hits[text.str.contains(words.strip(), case=False, regex=False)]
order = {name: i for i, name in enumerate(LABELS)}
hits = hits.assign(_order=hits.predicted_context.map(order)).sort_values(['_order', 'year'], ascending=[True, False])

# Start again from the first results whenever the filters change
signature = (reaction, tuple(labels or []), which, words)
if st.session_state.get('ev_signature') != signature:
    st.session_state.ev_signature = signature
    st.session_state.ev_shown = STEP

if hits.empty:
    st.info('No sentences match these filters. Clear a filter and try again.', icon=':material/search_off:')
    st.stop()

with st.container(horizontal=True, vertical_alignment='center'):
    st.markdown(f'**{len(hits)} mentions** in **{hits.pmid.nunique()} abstracts**')
    counts = hits.predicted_context.value_counts()
    for name, colour in LABELS.items():
        if name in counts:
            st.badge(f'{name} {counts[name]}', color=colour)
st.download_button('Download these results (CSV)',
                   hits.drop(columns=['_order']).to_csv(index=False).encode('utf-8-sig'),
                   'evidence_filtered.csv', 'text/csv', icon=':material/download:')

shown = hits.head(st.session_state.ev_shown)
for i, r in enumerate(shown.itertuples()):
    with st.container(border=True):
        with st.container(horizontal=True):
            st.badge(f'Rule: {r.predicted_context}', color=LABELS[r.predicted_context])
            st.badge(r.adr, color='gray')
            if r.link_level != 'sentence':
                st.badge('Drug named elsewhere in the abstract', color='gray', icon=':material/link:')
        st.markdown(highlight(r.sentence, r.adr_text))
        st.caption(f'{escape(r.title)}  \n{r.year} · {r.set} set · '
                   f'[PMID {r.pmid}](https://pubmed.ncbi.nlm.nih.gov/{r.pmid}/)')
        if st.toggle('Show full abstract', key=f'abstract_{r.pmid}_{r.sent_id}_{r.adr}_{i}'):
            st.markdown(escape(abstracts.get(r.pmid, 'Abstract not available.')))

st.caption(f'Showing {len(shown)} of {len(hits)}')
if len(shown) < len(hits):
    st.button('Show more', icon=':material/expand_more:',
              on_click=lambda: st.session_state.update(ev_shown=st.session_state.ev_shown + STEP))
