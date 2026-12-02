"""Build the 2-3 page PDF report from the notebook's result files.

Run from the MiniProject folder after the notebook:  python make_report.py
While the manual labels are missing the output is Report_DRAFT.pdf; afterwards it is Report.pdf.
"""
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAME = 'Saniya Arshad Ali'
ROLL = 'SE25MBDS010'
# Set to True only if you finished the SECOND labelling set before seeing any program predictions for its items.
SET2_LABELLED_BLIND = False

R, F = Path('results'), Path('figures')
rank = pd.read_csv(R / 'ranked_signals.csv')
pool = pd.read_csv(R / 'faers_pooling_comparison.csv').set_index('adr')
log = pd.read_csv(R / 'search_log.csv').set_index('set')
pairs = pd.read_csv(R / 'drug_adr_pairs.csv')
entities = pd.read_csv(R / 'entities.csv', low_memory=False)
sentences = pd.read_csv(R / 'clean_text.csv')
cases = pd.read_csv(R / 'focus_abstract_context.csv')
rel_file, ner_file = R / 'validation_relation.csv', R / 'validation_ner.csv'
complete = rel_file.exists() and ner_file.exists()

row = rank.set_index('adr')
cal = row.loc['Calciphylaxis']
adr = entities[entities.entity_type == 'ADR']
shared = (adr.ner_source == 'both').mean()
focus_cal = pairs[(pairs['set'] == 'focus') & (pairs.adr == 'Calciphylaxis')]
stance = focus_cal.groupby('predicted_context').pmid.nunique()
kidney = cases.kidney_context.value_counts()

base = getSampleStyleSheet()
body = ParagraphStyle('body', parent=base['Normal'], fontName='Helvetica', fontSize=9.2, leading=11.8, spaceAfter=4)
h1 = ParagraphStyle('h1', parent=base['Title'], fontSize=14, leading=17, spaceAfter=3)
h2 = ParagraphStyle('h2', parent=base['Heading2'], fontSize=11, leading=13, spaceBefore=5, spaceAfter=3,
                    textColor=colors.HexColor('#1f4e79'))
small = ParagraphStyle('small', parent=body, fontSize=7.6, leading=9.4)
cell = ParagraphStyle('cell', parent=body, fontSize=7.8, leading=9.4, spaceAfter=0)
warn = ParagraphStyle('warn', parent=body, backColor=colors.HexColor('#fff0d9'), borderPadding=5,
                      spaceBefore=4, spaceAfter=8)


def P(text, style=body):
    return Paragraph(text, style)


def table(data, widths):
    t = Table([[P(str(v), cell) for v in line] for line in data], colWidths=[w * cm for w in widths])
    t.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#c9c9c9')),
                           ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8eef6')),
                           ('VALIGN', (0, 0), (-1, -1), 'TOP')]))
    return t


def figure(name, width):
    w, h = ImageReader(str(F / name)).getSize()
    return Image(str(F / name), width=width * cm, height=width * cm * h / w)


h3 = ParagraphStyle('h3', parent=body, fontName='Helvetica-Bold', fontSize=9.4, spaceBefore=3, spaceAfter=2)
v1_rel = pd.read_csv(R / 'relation_set1_v1.csv', index_col=0)
v1_ner = pd.read_csv(R / 'ner_set1_v1.csv', index_col=0)
dev = pd.read_csv(R / 'relation_practice_v2.csv', index_col=0).loc['version 2']
rel = pd.read_csv(rel_file, index_col=0)
ner = pd.read_csv(ner_file, index_col=0)
nli = pd.read_csv(R / 'relation_nli_comparison.csv', index_col=0)
first, old, new = v1_rel.loc['version 1'], rel.loc['version 1'], rel.loc['version 2']
base_row, tn = rel.loc['co-occurrence baseline'], nli.loc['transformer (NLI)']
assert max(old.F1, new.F1) <= base_row.F1 < tn.F1 and new.F1 <= old.F1, 'Results changed: rewrite the text'
n_new = pd.read_csv('validation/test_abstracts.csv').dropna(subset=['abstract']).pmid.nunique()
n2 = len(pd.read_csv('validation/relation_labels_v2.csv', encoding_errors='replace'))
m2 = len(pd.read_csv('validation/ner_labels_v2.csv', encoding_errors='replace'))
blind = ('' if SET2_LABELLED_BLIND else ' I cannot confirm that this labelling was finished before any program '
         'predictions for these items were seen, so I do not claim it as a blind test.')

s = [P('AI-Driven Adverse Event Signal Detection from Biomedical Literature using NLP', h1),
     P('<b>Warfarin safety signals, with a focus on calciphylaxis</b>', body),
     P(f'CB4020 AI in Pharmacovigilance, Mini-Project | {NAME} | {ROLL}', small),

     P('1. Introduction', h2),
     P('Warfarin was one of the drugs I studied in Assignment 2. In the FAERS data for April to June 2019, its pairing '
       'with calciphylaxis, a rare and serious condition in which calcium builds up in small blood vessels of the skin '
       'and fat, stood out as strongly disproportionate. Assignment 1 had also shown a weakness: different spellings '
       'and brands of a drug were counted separately. I therefore pooled six warfarin names. Calciphylaxis reports '
       f'rose from {int(pool.a_single["Calciphylaxis"])} to {int(pool.a_pooled["Calciphylaxis"])}, while PRR changed '
       f'from {pool.PRR_single["Calciphylaxis"]:.0f} to {pool.PRR_pooled["Calciphylaxis"]:.0f} and EBGM from '
       f'{pool.EBGM_single["Calciphylaxis"]:.0f} to {pool.EBGM_pooled["Calciphylaxis"]:.0f}.'),
     P('My question was: <b>does published literature support this signal, how does it compare with warfarin\'s '
       'better-known reactions, and what other explanations do the abstracts mention?</b>'),

     P('2. Methodology', h2),
     P('2.1 Data', h3),
     P(f'I took two seeded random samples of English PubMed abstracts on {log.retrieved_on.iloc[0]}. The '
       f'<i>discovery</i> set ({int(log.sampled["discovery"])} of {int(log.matches["discovery"]):,} records) used the '
       'warfarin adverse-effects MeSH heading and named no reaction. The <i>focus</i> set '
       f'({int(log.sampled["focus"])} of {int(log.matches["focus"])}) searched for warfarin with calciphylaxis. Only '
       'the discovery set counts towards the ranking; otherwise the search itself would decide the answer.'),
     P('2.2 Text processing and entity recognition', h3),
     P(f'NLTK split the text into {len(sentences):,} sentences, removed stopwords and lemmatised words. Entity '
       'recognition and context rules read the original sentences, because stopword removal deletes words such as '
       '"not". I used the pretrained d4data/biomedical-ner-all model with a hand-made term list mapped to FAERS '
       f'Preferred Terms. The model also found {shared:.0%} of the term-list reaction mentions (agreement, not '
       'accuracy). Only term-list reactions are ranked, since the model\'s disorders include the illnesses being '
       'treated.'),
     P('2.3 Relation extraction', h3),
     P(f'A drug and reaction were paired when they appeared in the same sentence or abstract, giving {len(pairs)} '
       'candidate mentions, including mentions of the vitamin K antagonist class. Written rules, with negation '
       'handling similar in idea to NegEx [3], labelled each as <i>supports, negates, uncertain</i> or <i>other</i>. '
       'About 30% of abstracts were set aside for developing these rules. Two abbreviations (CUA, ICH) were added '
       'after viewing entity counts across all abstracts.'),
     P('2.4 Signal prioritisation', h3),
     P('Each reaction received a score: 40% FAERS strength (scaled log of EB05), 30% number of discovery abstracts '
       'with a supporting sentence (log scale), 15% strongest study design and 15% seriousness, which I assigned. '
       'EBGM is a simplified single-prior estimate using the Assignment 2 prior, and EB05 is its lower 5th '
       'percentile. I repeated the ranking with 5,000 random weight sets. I did not train a ranking model because I '
       'had no independent outcome labels. TF-IDF similarity to a causal-wording query was also computed '
       f'({rank.tfidf_similarity.min():.2f}-{rank.tfidf_similarity.max():.2f}) but is not part of the score.'),

     P('3. Results', h2),
     P('3.1 Validation', h3),
     P('One person labelled both rounds. In round 1 (120 mentions, 60 sentences, labelled before seeing predictions) '
       f'the first rules reached F1 {first.F1:.2f} for finding supporting mentions. I used the errors to write version '
       f'2, which scored {dev.F1:.2f} on those same items. That is only practice fit. I then locked the rules and '
       f'tested them on {n2} mentions and {m2} sentences from {n_new} new discovery abstracts.{blind}')]

data = [['Test', 'Precision', 'Recall', 'F1']]
for label, x in [('Round 1: co-occurrence', v1_rel.loc['co-occurrence baseline']), ('Round 1: rules, version 1', first),
                 ('Round 2: co-occurrence', base_row), ('Round 2: rules, version 1', old),
                 ('Round 2: rules, version 2', new), ('Round 2: transformer (exploratory)', tn)]:
    data.append([label, f'{x.precision:.2f}', f'{x.recall:.2f}', f'{x.F1:.2f}'])
for name, x in v1_ner.iterrows():
    data.append([f'Round 1 entity recognition, {name}', f'{x.precision:.2f}', f'{x.recall:.2f}', f'{x.F1:.2f}'])
for name, x in ner.iterrows():
    if name.startswith('version 2') and 'term list' in name:
        data.append([f'Round 2 entity recognition, {name}', f'{x.precision:.2f}', f'{x.recall:.2f}', f'{x.F1:.2f}'])
s += [table(data, [9.5, 2.2, 2.2, 2.2]),
      P('<i>Table 1. Relation extraction (detecting "supports") and entity recognition (relaxed phrase match).</i>',
        small),
      P(f'The revision did not carry over to new text: version 2 found {int(new.TP)} of {int(new.TP + new.FN)} '
        f'supporting mentions, made {int(new.FP)} false calls, and did not beat co-occurrence on F1. The rules were '
        'more precise than co-occurrence but missed most supporting statements. Afterwards, as an exploratory check, I '
        'asked a general language-inference model (typeform/distilbert-base-uncased-mnli) whether each sentence '
        f'entails a warfarin link. It reached F1 {tn.F1:.2f}, finding {int(tn.TP)} supporting mentions with '
        f'{int(tn.FP)} false calls. It was not tuned and does not affect the ranking.'),
      P('3.2 Effect of the search design', h3),
      P(f'Calciphylaxis appeared in {int(cal.cooc_abstracts_all200)} of all 200 abstracts, more than any other '
        f'reaction, but in {int(cal.cooc_abstracts_discovery)} of the 100 discovery abstracts (Figure 1). Unspecified '
        f'haemorrhage appeared in {int(row.loc["Haemorrhage (unspecified)"].cooc_abstracts_discovery)}. A zero in a '
        f'sample does not mean there is no literature: {int(log.matches["focus"])} records matched the focus search.'),
      figure('fig1_circular_retrieval.png', 15),
      P('<i>Figure 1. Abstracts naming each pair, with and without the focus set.</i>', small),
      P('3.3 Ranked signals', h3)]

data = [['Rank', 'Reaction', 'FAERS reports', 'EB05', 'Discovery: named / supports', 'Score', 'Rank range']]
for x in rank.head(8).itertuples():
    data.append([x.rank, x.adr, int(x.faers_reports), f'{x.EB05:.1f}',
                 f'{x.cooc_abstracts_discovery} / {x.supports_discovery}', f'{x.priority_score:.2f}',
                 f'{x.rank_p05:.0f}-{x.rank_p95:.0f}'])
hae = row.loc['Haemorrhage (unspecified)']
s += [table(data, [1.2, 4.6, 1.7, 1.4, 2.8, 1.3, 2.6]),
      P('<i>Table 2. Top eight reactions. "Supports" counts come from the rules. Rank range is the 5th-95th '
        'percentile over random weights.</i>', small),
      P(f'Raised INR ranks first, but it is a laboratory sign of how warfarin works and not a new finding. '
        f'Calciphylaxis ranks {int(cal["rank"])}, with a range of {cal.rank_p05:.0f}-{cal.rank_p95:.0f}: its position '
        'depends heavily on how much FAERS strength counts. Without the literature component it moves to '
        f'{int(cal.rank_without_literature_score)} and unspecified haemorrhage moves from {int(hae["rank"])} to '
        f'{int(hae.rank_without_literature_score)}.'),
      figure('fig2_priority_components.png', 12.5),
      P('<i>Figure 2. What makes up each priority score.</i>', small),
      P('3.4 Calciphylaxis abstracts', h3),
      P(f'In the {len(cases)} focus abstracts, the rules found supporting wording in {stance.get("supports", 0)}, '
        f'uncertain wording in {stance.get("uncertain", 0)} and negation in {stance.get("negates", 0)} (these '
        'overlap, and were not checked by hand). Kidney disease or dialysis was mentioned, without a non-uraemic '
        f'statement, in {kidney.get("Kidney disease or dialysis mentioned", 0)}; '
        f'{kidney.get("Non-uraemic / normal kidney function stated", 0)} stated non-uraemic or normal kidney function; '
        f'{kidney.get("Neither mentioned", 0)} mentioned neither. These are text mentions, not patient proportions. '
        'The charts are also available in an interactive dashboard (dashboard.html) and a Streamlit app.'),

      P('4. Discussion', h2),
      P('The calciphylaxis signal is strong in FAERS, and the targeted search shows that case reports and other '
        'articles discuss it. It did not appear in the general adverse-effects sample, so the two kinds of evidence '
        'should be read separately. A recent review proposes that warfarin impairs activation of matrix Gla protein, '
        'which normally limits vascular calcification [4]. Kidney disease is an important alternative or additional '
        'explanation, and the reason for anticoagulation may matter too. This study cannot separate these.'),
      P('For the method, the main lesson is that how abstracts are retrieved can change the ranking a great deal, and '
        'that rules can look good on the examples used to write them but not on new ones.'),
      P('<b>Limitations.</b> One FAERS quarter with limited case deduplication; a simplified EBGM; 200 abstracts '
        'without full text; MeSH indexing delay; published cases may also be in FAERS; each reaction uses one FAERS '
        'term (intracranial haemorrhage leaves out reports coded only as cerebral haemorrhage); a limited term list; '
        'weak abstract-level and drug-class links; judgement-based weights; one annotator and small test samples.'),

      P('5. Conclusion and future work', h2),
      P('Calciphylaxis is worth a proper clinical review, but these results do not show that warfarin causes it. Next '
        'steps are more FAERS quarters, a comparator anticoagulant, full-text case review with a causality scale, a '
        'second annotator, and a relation model trained for drug-reaction pairs and tested on new labels.'),
      P('References', h2),
      P('[1] Evans SJW, Waller PC, Davis S. Use of proportional reporting ratios (PRRs) for signal generation from '
        'spontaneous adverse drug reaction reports. Pharmacoepidemiol Drug Saf. 2001;10(6):483-486.<br/>'
        '[2] DuMouchel W. Bayesian data mining in large frequency tables, with an application to the FDA spontaneous '
        'reporting system. Am Stat. 1999;53(3):177-190.<br/>'
        '[3] Chapman WW, et al. A simple algorithm for identifying negated findings and diseases in discharge '
        'summaries. J Biomed Inform. 2001;34:301-310.<br/>'
        '[4] Fusaro M, Sinha S, Bellasi A, et al. Targeting calciphylaxis: the emergence of vitamin K as a potential '
        'treatment. Clin Kidney J. 2026;19(10):sfag286. doi:10.1093/ckj/sfag286. PMID 42877409.<br/>'
        '[5] Models: huggingface.co/d4data/biomedical-ner-all; huggingface.co/typeform/distilbert-base-uncased-mnli. '
        'Data: FDA FAERS 2019 Q2; PubMed via NCBI E-utilities.', small)]

out = 'Report.pdf' if complete else 'Report_DRAFT.pdf'
pages = []
SimpleDocTemplate(out, pagesize=A4, leftMargin=1.7 * cm, rightMargin=1.7 * cm, topMargin=1.4 * cm,
                  bottomMargin=1.4 * cm, title='Warfarin signal mini-project', author=NAME).build(
    s, onFirstPage=lambda c, d: pages.append(d.page), onLaterPages=lambda c, d: pages.append(d.page))
print(f'Saved {out}: {max(pages)} pages')
