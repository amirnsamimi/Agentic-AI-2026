# How Quera checks this exercise

## Offline judge

- Unpacks your ZIP; keeps graded paths; uses **its own** copies of `config`, `provider`, `data`, frozen prompts.
- **No live API requests.** Everything uses recordings + unit tests.
- Your code also runs on **hidden** cases (new wording/ids, **same rules**). Do not hardcode public messages.

## Six scored sections

1. **Direct client** — request body, output cap, tokens/latency/cost, error behavior, no retry  
2. **References + record** — FA/AR digits, invented ids, multi-id, missing fields  
3. **Bad output + context** — typed rejects, history trimming, 2400 cap  
4. **Evaluator** — metrics definitions + exact numbers on labelled/unlabelled splits  
5. **Model selection** — cost / schema / latency constraints  
6. **Evidence + report** — `results.csv`, `student_revision.txt`, regressions, `report.md`

## `results.csv` integrity

Judge **re-runs** your submitted code in replay and compares replay rows to your CSV.

- Build only with: `python -m src evaluate`
- Never hand-edit the CSV
- Sample check expects ≥96 replay rows (2 frozen prompts × 48 cases)

## Local preview commands

```bash
python -m unittest -v test.sample_test
python -m unittest discover tests
python -m src evaluate
python -m src recommend
```

## ZIP shape

```
submission.zip
├── src/
├── prompts/
├── tests/
├── evidence/
└── report.md
```
