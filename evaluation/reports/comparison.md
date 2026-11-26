# Evaluation comparison

Historical results recorded on 2026-05-02 on an Apple M3 with 16 GB of memory.
The test set is PriMock57, a set of mock primary-care consultations. It is not in
this repository, and these runs have not been reproduced since.

## Aggregate metrics

| Run | n | ROUGE-L | ROUGE-1 | BLEU | Sections | Latency (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Demo rules (no model) | 57 | 0.0947 | 0.1819 | 0.0050 | 4.00 | 2 |
| Qwen 2.5 1.5B base (MLX) | 57 | 0.0827 | 0.1438 | 0.0062 | 3.40 | 26 747 |
| Qwen 2.5 1.5B with LoRA, full mix (faulty training data) | 57 | 0.0155 | 0.0156 | 0.0000 | 0.04 | 11 414 |
| Qwen 2.5 1.5B with LoRA, MTS-Dialog only (faulty training data) | 57 | 0.0150 | 0.0150 | 0.0000 | 0.00 | 4 425 |
| Qwen 2.5 7B (Ollama), before the worked example | 15 | 0.1416 | 0.2437 | 0.0096 | 4.00 | 70 440 |
| Qwen 2.5 7B (Ollama), with the worked example | 57 | 0.1757 | 0.3223 | 0.0135 | 3.98 | 57 588 |

"Sections" is the mean number of populated SOAP sections out of four.

## Same 15 examples

The 7B run without the worked example covers only the first part of the test set,
so its aggregate is not comparable with the 57-example runs. On the 15 examples it
shares with them:

| Run | ROUGE-L | ROUGE-1 |
| --- | ---: | ---: |
| Demo rules | 0.0776 | 0.1318 |
| Qwen 2.5 7B, before the worked example | 0.1416 | 0.2437 |
| Qwen 2.5 7B, with the worked example | 0.1935 | 0.3251 |

## Caveats

- The worked example added to the system prompt was written in the abbreviated
  register of the test notes, so the prompt was tuned with the test set in view.
  There is no held-out set that confirms the gain.
- Each configuration was run once.
- Reference notes are split into SOAP sections by heuristics in the PriMock57
  adapter. ROUGE and BLEU measure word overlap, not clinical correctness.
- The two LoRA runs produced almost entirely empty notes. The notes kept with
  those runs attribute this to dataset adapters that put whole notes into the
  Subjective field. No evaluation of a model retrained afterwards is committed.

## Result files

| File | Run |
| --- | --- |
| `results_demo_baseline.json` | Demo rules |
| `results_qwen2.5-1.5b-instruct-4bit_base.json` | 1.5B base |
| `results_qwen2.5-1.5b-instruct-4bit_ft_full.json` | 1.5B LoRA, full mix |
| `results_qwen2.5-1.5b-instruct-4bit_ft_mts.json` | 1.5B LoRA, MTS-Dialog only |
| `results_ollama_qwen25_7b.json` | 7B before the worked example, n=15 |
| `results_ollama_qwen25_7b_fewshot.json` | 7B with the worked example |
| `demo_results.json` | Demo rules on eight synthetic examples whose input file is not committed |

## Reproducing

```bash
python scripts/build_dataset_stack.py --output-dir data/splits \
    --augment-cap 1000 --train-cap 4000 --no-style \
    --train-min-sections 3 --train-min-section-chars 25

ollama pull qwen2.5:7b
( cd backend && GENERATION_MODE=ollama OLLAMA_MODEL=qwen2.5:7b \
    OLLAMA_TIMEOUT_S=600 uvicorn app.main:app )

# in another terminal
python evaluation/scripts/batch_evaluate.py \
    --dataset data/splits/test.jsonl \
    --output evaluation/reports/results_new.json \
    --mode ollama --per-source --timeout 600
```

`evaluation/scripts/compare_runs.py` can regenerate the tables from result files.
It writes to this path by default and does not produce the commentary, so pass
`--out` to keep this file.
