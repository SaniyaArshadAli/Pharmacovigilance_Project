"""Build the short presentation (Presentation.pptx) from the saved results.

Run from the MiniProject folder after the notebook:  python make_slides.py
"""
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

NAME, ROLL = 'Saniya Arshad Ali', 'SE25MBDS010'
R, F = Path('results'), Path('figures')
rank = pd.read_csv(R / 'ranked_signals.csv')
log = pd.read_csv(R / 'search_log.csv').set_index('set')
rel = pd.read_csv(R / 'validation_relation.csv', index_col=0)
sentences = pd.read_csv(R / 'clean_text.csv')
row = rank.set_index('adr')
cal = row.loc['Calciphylaxis']
v2 = rel.loc['version 2']
base_f1 = rel.loc['co-occurrence baseline'].F1
assert max(v2.F1, rel.loc['version 1'].F1) <= base_f1, 'Results changed: rewrite the reliability slide'

NAVY, INK = RGBColor(0x1F, 0x4E, 0x79), RGBColor(0x1A, 0x1A, 0x1A)
deck = Presentation()
deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)


def text_box(page, y, h, lines, size=20, colour=INK, bold=False):
    frame = page.shapes.add_textbox(Inches(0.6), Inches(y), Inches(12.1), Inches(h)).text_frame
    frame.word_wrap = True
    for i, line in enumerate(lines):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.text, para.space_after = line, Pt(14)
        para.font.size, para.font.bold, para.font.color.rgb = Pt(size), bold, colour


def slide(title, notes, top=0.35, height=0.9):
    page = deck.slides.add_slide(deck.slide_layouts[5])  # "Title only", so each slide has a real title
    heading = page.shapes.title
    heading.left, heading.top, heading.width, heading.height = (Inches(0.6), Inches(top), Inches(12.1),
                                                                Inches(height))
    heading.text = title
    para = heading.text_frame.paragraphs[0]
    para.font.size, para.font.bold, para.font.color.rgb = Pt(30), True, NAVY
    page.notes_slide.notes_text_frame.text = notes
    return page


def table(page, data, widths):
    shape = page.shapes.add_table(len(data), len(data[0]), Inches(0.6), Inches(1.6), Inches(sum(widths)),
                                  Inches(0.45 * len(data)))
    for j, width in enumerate(widths):
        shape.table.columns[j].width = Inches(width)
    for i, line in enumerate(data):
        for j, value in enumerate(line):
            cell = shape.table.cell(i, j)
            cell.text = str(value)
            cell.text_frame.paragraphs[0].font.size = Pt(18)


page = slide('AI-Driven Adverse Event Signal Detection from Biomedical Literature using NLP',
             'Introduce the drug and reaction. The output is a list for review, not proof of cause.', 1.5, 1.7)
text_box(page, 3.6, 2.5, ['Warfarin safety signals, with a focus on calciphylaxis', f'{NAME}  |  {ROLL}',
                          'CB4020 AI in Pharmacovigilance, Mini-Project'], 24)

page = slide('Question and pipeline',
             'Warfarin comes from the Assignment 2 drugs. Two separate PubMed samples stop the search from deciding '
             'the answer.')
text_box(page, 1.5, 5.5, [
    f'FAERS 2019 Q2: warfarin and calciphylaxis are strongly disproportionate ({int(cal.faers_reports)} reports, '
    f'EBGM {cal.EBGM:.0f}). Does the literature support it?',
    f'Two PubMed samples: discovery ({int(log.sampled["discovery"])} abstracts, no reaction named) and focus '
    f'({int(log.sampled["focus"])}, warfarin + calciphylaxis)',
    f'Preprocessing: {len(sentences):,} sentences, stopword removal, lemmatisation',
    'Entity recognition: biomedical transformer plus a term list',
    'Relation extraction: rules label each drug-reaction mention supports, negates, uncertain or other',
    'Ranking: 40% FAERS, 30% literature support, 15% study design, 15% seriousness'])

page = slide('The search design changes the answer',
             'Calciphylaxis looks like the top literature signal only because we searched for it. Zero in a sample '
             'does not mean there is no literature.')
page.shapes.add_picture(str(F / 'fig1_circular_retrieval.png'), Inches(0.9), Inches(1.35), width=Inches(11.5))
text_box(page, 6.25, 0.8, [f'Calciphylaxis: {int(cal.cooc_abstracts_all200)} of 200 abstracts, but '
                           f'{int(cal.cooc_abstracts_discovery)} of the 100 discovery abstracts'], 22, NAVY, True)

page = slide('Ranked signals: top five',
             'Raised INR is a laboratory effect of warfarin, not a new finding. Calciphylaxis moves a lot when the '
             'weights change.')
data = [['Rank', 'Reaction', 'FAERS reports', 'EB05', 'Score', 'Rank range']]
for x in rank.head(5).itertuples():
    data.append([x.rank, x.adr, int(x.faers_reports), f'{x.EB05:.1f}', f'{x.priority_score:.2f}',
                 f'{x.rank_p05:.0f}-{x.rank_p95:.0f}'])
table(page, data, [1.0, 4.6, 2.2, 1.4, 1.2, 1.7])
text_box(page, 4.7, 2.4, [
    'Rank range: 5th to 95th percentile over 5,000 random weight sets',
    'Raised INR is a lab measure of how warfarin works, not a new safety finding',
    f'Calciphylaxis: very high FAERS strength, no discovery support, rank {int(cal["rank"])} '
    f'(range {cal.rank_p05:.0f}-{cal.rank_p95:.0f})'])

page = slide('How reliable are the automatic labels?',
             'Be direct: the rules are weak on new data. Round two had one annotator and was not confirmed as blind.')
data = [['Finding "supports" on new abstracts', 'Precision', 'Recall', 'F1']]
for name, label in [('co-occurrence baseline', 'Count every mention as support'), ('version 1', 'Rules, version 1'),
                    ('version 2', 'Rules, version 2')]:
    x = rel.loc[name]
    data.append([label, f'{x.precision:.2f}', f'{x.recall:.2f}', f'{x.F1:.2f}'])
x = pd.read_csv(R / 'relation_nli_comparison.csv', index_col=0).loc['transformer (NLI)']
data.append(['Transformer (NLI), exploratory', f'{x.precision:.2f}', f'{x.recall:.2f}', f'{x.F1:.2f}'])
table(page, data, [6.1, 2.0, 2.0, 2.0])
text_box(page, 4.2, 3.0, [
    f'Version 2 found {int(v2.TP)} of {int(v2.TP + v2.FN)} supporting mentions',
    'Neither version beat the simple baseline on F1, although the rules were more precise',
    'One annotator, small sample, blind labelling not confirmed for this round',
    'A person must read the sentences before relying on a label'])

page = slide('Conclusions and next steps',
             'State what the project can and cannot say, then offer the dashboard or app as a demonstration.')
text_box(page, 1.5, 5.6, [
    'Calciphylaxis: strong FAERS signal, discussed in targeted literature, not named in the general sample',
    'No causal conclusion: kidney disease and the reason for anticoagulation are other explanations',
    'Limits: one FAERS quarter, 200 abstracts without full text, one FAERS term per reaction, weak rules',
    'Next: more quarters, a comparator anticoagulant, full-text case review, a second annotator, a trained classifier',
    'Outputs: notebook, ranked CSV, report, dashboard and Streamlit app'], 22)

deck.save('Presentation.pptx')
print('Saved Presentation.pptx:', len(deck.slides), 'slides')
