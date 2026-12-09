# Deliverable checklist

- [ ] `client.py` — request, cost, latency, errors, no retry  
- [ ] `references.py` — normalize, canonical, extract with boundaries  
- [ ] `schema.py` — `ModelIntake` + `IntakeRecord`, `extra="forbid"`  
- [ ] `intake.py` — parse order, validate grounding, context budget, `run_intake`  
- [ ] `metrics.py` — score / summarize / breakdown  
- [ ] `recommend.py` — constraints + tie-breaks (expect `nano` on frozen data)  
- [ ] `prompts/student_revision.txt` — one targeted change from schema_guided  
- [ ] `tests/regression_cases.json` — ≥2 new messages, honest expected, fixes ≥5 words  
- [ ] `evidence/results.csv` — only from `python -m src evaluate`  
- [ ] `report.md` — six sections, each ≥25 words, no TODO  
- [ ] ZIP roots: `src`, `prompts`, `tests`, `evidence`, `report.md`  
- [ ] `python -m unittest -v test.sample_test` green  
- [ ] `python -m unittest discover tests` green  

Do **not** commit `.env` or secrets into the ZIP.
