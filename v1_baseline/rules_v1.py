"""Frozen version 1 term list and context rules. Do not edit."""
import re

# concept -> (regex over lower-case text, FAERS Preferred Term, seriousness weight)
# Seriousness weights are a project judgement: 1.0 often life-threatening, 0.8 usually medically important,
# 0.4 moderate or laboratory finding, 0.2 usually mild.
ADR_LEXICON = {
    'Calciphylaxis': (r'calciphylaxis|calcific ur(?:a)?emic arteriolopathy|(?-i:CUA)', 'Calciphylaxis', 1.0),
    'Intracranial haemorrhage': (r'(?:intracranial|intracerebral|cerebral) (?:ha?emorrhages?|bleed(?:s|ing)?|ha?ematomas?)|(?-i:ICH)', 'Haemorrhage intracranial', 1.0),
    'Subdural haematoma': (r'subdural (?:ha?ematomas?|ha?emorrhages?|bleed(?:s|ing)?)', 'Subdural haematoma', 1.0),
    'Gastrointestinal haemorrhage': (r'(?:gastrointestinal|gi) (?:tract )?(?:ha?emorrhages?|bleed(?:s|ing)?)', 'Gastrointestinal haemorrhage', 0.8),
    'Haemorrhage (unspecified)': (r'ha?emorrhages?|bleeding(?: events?| complications?)?|bleeds', 'Haemorrhage', 0.8),
    'Haematoma (other)': (r'ha?ematomas?', 'Haematoma', 0.8),
    'Skin necrosis': (r'(?:skin|cutaneous) necrosis', 'Skin necrosis', 0.8),
    'Anticoagulant-related nephropathy': (r'(?:anticoagula(?:nt|tion)|warfarin)[- ](?:related|induced|associated) (?:nephropathy|kidney injury)', 'Anticoagulant-related nephropathy', 0.8),
    'INR increased': (r'(?:elevated|increased|raised|high|supratherapeutic|prolonged) (?:inr|international normali[sz]ed ratio)(?: values?| levels?)?|(?:inr|international normali[sz]ed ratio) (?:elevation|increase[ds]?)|over[- ]?anticoagulation', 'International normalised ratio increased', 0.4),
    'Haematuria': (r'ha?ematuria', 'Haematuria', 0.4),
    'Anaemia': (r'an(?:a)?emia', 'Anaemia', 0.4),
    'Epistaxis': (r'epistaxis|nose ?bleeds?', 'Epistaxis', 0.2),
    'Vascular calcification': (r'(?:vascular|arterial|arteriolar|coronary(?: artery)?|aortic|valvular) calcifications?', 'Vascular calcification', 0.8),
    'Osteoporosis / fracture': (r'osteoporosis|osteoporotic fractures?|bone fractures?', 'Osteoporosis', 0.8),
    'Liver injury': (r'hepatotoxicity|(?:drug[- ]induced )?liver injury|hepatitis', 'Drug-induced liver injury', 0.8),
    'Purple toe syndrome': (r'(?:purple|blue) toes? syndrome', 'Purple toe syndrome', 0.8),
    'Warfarin embryopathy': (r'(?:warfarin|coumarin) embryopathy|f(?:o)?etal warfarin syndrome', 'Foetal warfarin syndrome', 1.0),
    'Alopecia': (r'alopecia|hair loss', 'Alopecia', 0.2),
}
DRUG_RE = re.compile(r'\b(warfarin|coumadin|jantoven|marevan|vitamin[- ]k antagonists?|vkas?)\b', re.I)


def find_adr_terms(text):
    """Longest-match-first term search, so 'gastrointestinal bleeding' is not also counted as 'bleeding'."""
    found = []
    for concept, (pattern, _, _) in ADR_LEXICON.items():
        for m in re.finditer(rf'\b(?:{pattern})\b', text, flags=re.I):
            found.append((m.start(), m.end(), concept))
    found.sort(key=lambda x: (x[0] - x[1], x[0]))
    kept = []
    for s, e, c in found:
        if all(e <= ks or s >= ke for ks, ke, _ in kept):
            kept.append((s, e, c))
    return sorted(kept)


assert [c for *_, c in find_adr_terms('Gastrointestinal bleeding and calciphylaxis')] == \
       ['Gastrointestinal haemorrhage', 'Calciphylaxis']



NEGATE = [r'\bno (?:significant |clear |evidence of (?:an? )?|increased |excess )?(?:association|increase|difference|risk|relationship|link|cases?|major|episodes?)',
          r'\bnot (?:significantly )?(?:associated|related|linked|increased?|caused?)', r'\bdid not (?:\w+ )?(?:increase|develop|occur|experience|cause)',
          r'\b(?:without|absence of|free of|no) (?:\w+ ){0,2}(?=TARGET)', r'\bunrelated to\b', r'\bruled out\b']
AIM = r'(?:(?:background and )?(?:objectives?|aims?|purpose)\b|to (?:identify|determine|evaluate|assess|investigate|compare|describe|examine)\b|we (?:aimed|sought)\b|the (?:aim|objective|purpose)\b)'
UNCERTAIN = r'\b(?:suggest\w*|may|might|could|possibl[ey]|potential(?:ly)?|hypothesi[sz]\w*|speculat\w*|suspected to|unclear|unknown|controversial|whether|remains? to be|is thought to)\b'
TREATMENT = r'\b(?:treatment|treat\w*|management|managed|therapy for|used to|prevention of|prevent\w*|prophylaxis|reversal of) (?:of |for )?(?:\w+ ){0,3}(?=TARGET)'
SUPPORT = (r'induced|associated|caus\w+|due to|secondary to|attribut\w+|risk factors?|risks? of|(?:increas|higher|elevat)\w* (?:\w+ ){0,3}(?:risk|rates?|incidence|odds)|'
           r'related|developed|developing|development of|complications?|adverse (?:effect|event|reaction)s?|side[- ]effects?|'
           r'precipitat\w+|trigger\w+|implicated|led to|leading to|result(?:ed|ing|s)? in|presented with|experienced|contribut\w+|linked|predispos\w+')


def classify_context(sentence, start, end):
    """Label one drug-ADR mention. The ADR span is replaced by TARGET so cues are read relative to it."""
    marked = (sentence[:start] + 'TARGET' + sentence[end:]).lower()
    # Restrict to the clause that holds the target, so a cue about another statement is not borrowed
    clauses = re.split(r';|\bbut\b|\bhowever\b|\bwhereas\b|\balthough\b', marked)
    clause = next((c for c in clauses if 'target' in c), marked)
    low = clause.replace('target', 'TARGET')
    if any(re.search(p, low) for p in NEGATE):
        return 'negates'
    if re.search(TREATMENT, low):
        return 'other'
    if re.match(AIM, marked):  # a study aim is a question or a plan, not a finding
        return 'uncertain' if 'whether' in marked else 'other'
    if re.search(UNCERTAIN, low):
        return 'uncertain'
    # "supports" is a claim about warfarin, so the drug must be named in the same sentence. Without this,
    # "calciphylaxis is associated with kidney disease" would count as evidence against warfarin.
    if DRUG_RE.search(sentence) and re.search(rf'\b(?:{SUPPORT})\b|-(?:induced|associated|related)\b', low):
        return 'supports'
    return 'other'
