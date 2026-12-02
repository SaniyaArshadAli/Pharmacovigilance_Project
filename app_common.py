"""Shared data loading, scoring and chart helpers for the Streamlit app.

The app only reads the files the notebook saved. It does not download anything or run a model.
"""
import re
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent
RESULTS = ROOT / 'results'

COMPONENTS = ['faers_score', 'literature_score', 'design_score', 'seriousness']
COMPONENT_LABELS = ['FAERS strength', 'Literature support', 'Study design', 'Seriousness']
DEFAULT_WEIGHTS = (40, 30, 15, 15)  # the weights used in the notebook and report

# Label shown in the app and the badge colour for each automatic sentence label
LABELS = {'supports': 'blue', 'negates': 'orange', 'uncertain': 'yellow', 'other': 'gray'}


@st.cache_data(max_entries=20)
def _read(path, modified, **options):
    return pd.read_csv(path, **options)


def load(name, **options):
    """Read a result file. The cache refreshes when the file changes."""
    path = RESULTS / name
    if not path.exists():
        st.error(f'Missing file: results/{name}. Run the notebook first.', icon=':material/error:')
        st.stop()
    return _read(str(path), path.stat().st_mtime, **options)


def score(rank, weights):
    """Recompute the priority score for any set of weights, using the notebook's formula."""
    w = np.array(weights, dtype=float)
    w = w / w.sum()
    out = rank.copy()
    out['score'] = out[COMPONENTS].to_numpy() @ w
    out = out.sort_values(['score', 'faers_score'], ascending=False).reset_index(drop=True)
    out['position'] = np.arange(1, len(out) + 1)
    return out


def colours():
    """Colour-blind-checked chart colours, stepped separately for light and dark mode."""
    dark = st.context.theme.type == 'dark'
    return {'series': ['#3987e5', '#d95926', '#199e70', '#c98500'] if dark
            else ['#2a78d6', '#eb6834', '#1baf7a', '#eda100'],
            'muted': '#4a5563' if dark else '#d3d6db',
            'ink': '#7b8794'}  # readable on both backgrounds


def style(chart):
    return chart.configure_view(strokeWidth=0).configure_axis(labelLimit=190).configure_legend(
        orient='bottom', title=None, labelLimit=200, columns=1)


def reaction_axis(order):
    return alt.Y('Reaction:N', sort=list(order), title=None, axis=alt.Axis(ticks=False, domain=False))


def component_chart(table, weights):
    """Stacked bars showing what each score is made of."""
    w = np.array(weights, dtype=float) / sum(weights)
    rows = [{'Reaction': r.adr, 'Component': label, 'Points': getattr(r, column) * share, 'Order': i}
            for r in table.itertuples()
            for i, (column, label, share) in enumerate(zip(COMPONENTS, COMPONENT_LABELS, w))]
    chart = alt.Chart(pd.DataFrame(rows)).mark_bar(height=18, stroke='transparent', strokeWidth=1).encode(
        y=reaction_axis(table.adr),
        x=alt.X('Points:Q', title='Priority score'),
        color=alt.Color('Component:N', scale=alt.Scale(domain=COMPONENT_LABELS, range=colours()['series'])),
        order=alt.Order('Order:Q'),
        tooltip=['Reaction', 'Component', alt.Tooltip('Points:Q', format='.2f')])
    return style(chart.properties(height=165 + 34 * len(table)))  # height includes axis and legend


def escape(text):
    """Stop characters in abstract text from being read as Markdown."""
    return re.sub(r'([\\`*_{}\[\]()#+\-.!$<>:|~])', r'\\\1', str(text))


DRUG_WORDS = r'warfarin|coumadin|vitamin[- ]k antagonists?|\bvkas?\b'


def highlight(sentence, term):
    """Mark the reaction (orange) and the drug (blue) inside a sentence."""
    pattern = f'({re.escape(term)}|{DRUG_WORDS})'
    pieces = re.split(pattern, sentence, flags=re.IGNORECASE)
    out = []
    for i, piece in enumerate(pieces):
        if i % 2 == 0:
            out.append(escape(piece))
        else:
            colour = 'orange' if piece.lower() == term.lower() else 'blue'
            out.append(f':{colour}-background[{escape(piece)}]')
    return ''.join(out)
