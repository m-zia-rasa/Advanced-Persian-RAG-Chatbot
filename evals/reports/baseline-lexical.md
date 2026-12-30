# Retrieval baseline on the seed set

Synthetic data, draft cases reviewed by the owner only. Small corpus: recall@10 is optimistic. Not a quality claim.

Normalizer `persian-dari@1.0.0+7a18a52b761b`; cases `ec2819c38ccc`; units `401731855f59` (43); not scored (no gold source): 3.

| retriever | group | cases | recall@1 | recall@5 | recall@10 | precision@5 | mrr@10 | ndcg@10 | exact_id_recall@10 |
|---|---|---|---|---|---|---|---|---|---|
| lexical-bm25 | all | 47 | 0.4929 | 0.8617 | 0.9787 | 0.3191 | 0.758 | 0.7839 | 1.0 |
| lexical-bm25 | language_profile=fa-AF | 41 | 0.5285 | 0.8415 | 0.9756 | 0.3317 | 0.7929 | 0.8075 | 1.0 |
| lexical-bm25 | language_profile=fa-IR | 6 | 0.25 | 1.0 | 1.0 | 0.2333 | 0.5194 | 0.6229 | 1.0 |
| lexical-bm25 | category=ambiguous | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1 | 0.2891 | - |
| lexical-bm25 | category=compound | 2 | 0.5 | 0.75 | 0.75 | 0.3 | 1.0 | 0.7664 | - |
| lexical-bm25 | category=conflicting | 1 | 0.5 | 1.0 | 1.0 | 0.4 | 1.0 | 0.9197 | - |
| lexical-bm25 | category=exact_id | 5 | 0.7 | 1.0 | 1.0 | 0.24 | 0.8667 | 0.9 | 1.0 |
| lexical-bm25 | category=faq_fact | 24 | 0.5417 | 0.9375 | 1.0 | 0.4 | 0.8104 | 0.8263 | - |
| lexical-bm25 | category=injection | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1667 | 0.3562 | - |
| lexical-bm25 | category=live_data | 2 | 0.25 | 0.5 | 1.0 | 0.2 | 0.55 | 0.6445 | 1.0 |
| lexical-bm25 | category=multi_hop | 4 | 0.4167 | 0.875 | 0.875 | 0.4 | 0.8125 | 0.8079 | 1.0 |
| lexical-bm25 | category=multi_turn | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1429 | 0.3333 | - |
| lexical-bm25 | category=stale | 1 | 1.0 | 1.0 | 1.0 | 0.2 | 1.0 | 1.0 | - |
| lexical-bm25 | category=table | 5 | 0.4 | 1.0 | 1.0 | 0.2 | 0.6167 | 0.7123 | - |
| lexical-bm25 | split=dev | 37 | 0.4505 | 0.8514 | 0.973 | 0.3514 | 0.7467 | 0.7686 | 1.0 |
| lexical-bm25 | split=red_team | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1667 | 0.3562 | - |
| lexical-bm25 | split=test | 9 | 0.7222 | 1.0 | 1.0 | 0.2222 | 0.8704 | 0.8945 | - |
| lexical-bm25+glossary | all | 47 | 0.4929 | 0.8617 | 0.9787 | 0.3191 | 0.758 | 0.7839 | 1.0 |
| lexical-bm25+glossary | language_profile=fa-AF | 41 | 0.5285 | 0.8415 | 0.9756 | 0.3317 | 0.7929 | 0.8075 | 1.0 |
| lexical-bm25+glossary | language_profile=fa-IR | 6 | 0.25 | 1.0 | 1.0 | 0.2333 | 0.5194 | 0.6229 | 1.0 |
| lexical-bm25+glossary | category=ambiguous | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1 | 0.2891 | - |
| lexical-bm25+glossary | category=compound | 2 | 0.5 | 0.75 | 0.75 | 0.3 | 1.0 | 0.7664 | - |
| lexical-bm25+glossary | category=conflicting | 1 | 0.5 | 1.0 | 1.0 | 0.4 | 1.0 | 0.9197 | - |
| lexical-bm25+glossary | category=exact_id | 5 | 0.7 | 1.0 | 1.0 | 0.24 | 0.8667 | 0.9 | 1.0 |
| lexical-bm25+glossary | category=faq_fact | 24 | 0.5417 | 0.9375 | 1.0 | 0.4 | 0.8104 | 0.8263 | - |
| lexical-bm25+glossary | category=injection | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1667 | 0.3562 | - |
| lexical-bm25+glossary | category=live_data | 2 | 0.25 | 0.5 | 1.0 | 0.2 | 0.55 | 0.6445 | 1.0 |
| lexical-bm25+glossary | category=multi_hop | 4 | 0.4167 | 0.875 | 0.875 | 0.4 | 0.8125 | 0.8079 | 1.0 |
| lexical-bm25+glossary | category=multi_turn | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1429 | 0.3333 | - |
| lexical-bm25+glossary | category=stale | 1 | 1.0 | 1.0 | 1.0 | 0.2 | 1.0 | 1.0 | - |
| lexical-bm25+glossary | category=table | 5 | 0.4 | 1.0 | 1.0 | 0.2 | 0.6167 | 0.7123 | - |
| lexical-bm25+glossary | split=dev | 37 | 0.4505 | 0.8514 | 0.973 | 0.3514 | 0.7467 | 0.7686 | 1.0 |
| lexical-bm25+glossary | split=red_team | 1 | 0.0 | 0.0 | 1.0 | 0.0 | 0.1667 | 0.3562 | - |
| lexical-bm25+glossary | split=test | 9 | 0.7222 | 1.0 | 1.0 | 0.2222 | 0.8704 | 0.8945 | - |
