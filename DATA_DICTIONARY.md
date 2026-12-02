# Output files

| File | One row is | Main columns |
|---|---|---|
| `results/raw_data.csv` | one abstract | pmid, title, abstract, source, set (discovery or focus), year, journal, pub_types |
| `results/clean_text.csv` | one sentence | sentence_original, sentence_clean (stopwords removed, lemmatised) |
| `results/entities.csv` | one entity mention | entity_type, text, concept, context, ner_source (term list, model or both) |
| `results/drug_adr_pairs.csv` | one drug-reaction mention | adr, link_level, predicted_context, sentence, pubmed_url |
| `results/ranked_signals.csv` | one reaction, ranked | see below |
| `results/search_log.csv` | one PubMed search | query, matches, sampled, retrieved_on |
| `results/validation_*.csv` | validation scores on new abstracts | precision, recall, F1 |

## Columns of `ranked_signals.csv`
| Column | Meaning |
|---|---|
| rank, drug, adr | position and drug-reaction pair |
| faers_pt, faers_reports | FAERS Preferred Term used and its report count (2019 Q2, six warfarin names pooled) |
| PRR, ROR, ROR_CI_lower | proportional reporting ratio, reporting odds ratio and its lower 95% limit |
| EBGM, EB05 | simplified empirical Bayes estimate and its 5th percentile |
| faers_signal | at least 3 reports, PRR at least 2 and chi-square at least 4 |
| cooc_abstracts_all200 / _discovery / _focus | abstracts naming the pair |
| supports_discovery, negates_discovery, uncertain_discovery | discovery abstracts with such a sentence, **as labelled by rules that are often wrong** |
| design_score, seriousness | 0 to 1; seriousness is a project judgement |
| tfidf_similarity | mean of the 5 highest sentence similarities to a causal-wording query; not part of the score |
| faers_score, literature_score | components scaled 0 to 1 |
| priority_score | 0.40 FAERS + 0.30 literature + 0.15 design + 0.15 seriousness |
| rank_median, rank_p05, rank_p95, top3_share | stability over 5,000 random weight sets |
| rank_without_* | rank when that component is removed |

Blank FAERS columns mean the term had fewer than 3 reports for warfarin in this quarter.
