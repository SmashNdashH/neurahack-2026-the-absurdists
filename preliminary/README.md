# ScamShield BD: Team The Absurdists

Submission package for the NSUCEC NeuraHack 2026 Preliminary Round (ScamShield BD: Multilingual Conversation Intelligence).

## Approach Summary

Our notebook (`notebook.ipynb`) classifies single messages and multi-turn conversations (`|||`) across English, Bangla script, Banglish, and mixed-language text. Each record is assigned a primary fraud class (0 to 5), a set of attack technique codes (`T1` to `T6`, or `NONE`), an intended victim action (0 to 5), and a calibrated confidence score between 0 and 1.

The pipeline runs in five stages:

1. Text normalization cleans adversarial noise before classification. It applies Unicode NFKC normalization, replaces Cyrillic and Greek lookalike characters with Latin equivalents, removes zero-width characters and emojis, converts Bangla digits to ASCII digits, masks alphanumeric transaction or tracking IDs (such as `TrxID`, `Ref`, `Receipt no.`, and `tracking code`) so random codes are not decoded into words, reverses leetspeak while keeping real alphanumeric tokens (`10GB`, `24h`, `RX86321`), repairs single stray punctuation marks inside words (`PI.N`, `de.n`), restores common dropped-space negations (`donot`, `neverask`), collapses repeated characters, strips random consonant-only noise strings, and replaces URLs, masked phone numbers, hotlines, and USSD codes with canonical tokens.

2. Corpus-fitted spelling and spacing repair learns single-edit typos and missing-space word splits strictly from unlabeled `test.csv` text. A candidate correction is accepted only when the token appears far more often in noisy rows than in clean rows, with a protected vocabulary guard so real legitimate words and unseen scenario terms are not altered. This step produces 12,272 noise-derived repairs.

3. Concept detectors and priority rules encode the competition labeling hierarchy (MFS/OTP scam > prize/lottery > delivery/parcel phishing > fake job/investment > promotional spam > legitimate) across English, Bangla, and Banglish. Negation checks are scoped to the same sentence so legitimate alerts (such as OTP non-sharing notices, cash-on-delivery reminders, and job confirmations warning applicants not to pay anyone) stay Class 0. Quoted scam warnings where one person warns another about a scam message are routed to Class 0. Multi-speaker group chats (`[Group]`) evaluate each speaker separately so casual filler turns do not pollute or mask a scam turn. Common email headers and footers are stripped only during rule scoring while the machine learning models train on the full wrapped text, making the models invariant to boilerplate wrappers. Before training begins, the rules are checked against 80 primary-class unit tests and 51 multi-task technique/action unit tests.

4. Two complementary multi-task machine learning models are trained on clean rule-labeled rows plus synthetic perturbations, with zero leakage from `sample.csv` or the held-out validation splits:
   - Character (2-5) and word (1-2) TF-IDF (400,000 sublinear features) with logistic SGD classifiers (`SGDClassifier(loss='log_loss')`) trained on 310,000 rows: 200,000 clean rows, 90,000 synthetically corrupted rows (character drops, swaps, insertions, repetitions, missing spaces, leetspeak, and noise tokens), and 20,000 brand-swapped rows.
   - Fine-tuned `xlm-roberta-base` (mean-pooled multi-task encoder predicting primary class, victim action, and technique probabilities in one forward pass, using a 256-token head-and-tail window in FP16 on GPU) trained on 60,600 class-balanced and minority-action-balanced clean and corrupted rows, with 25% of training examples swapping known brand names for unseen synthetic organizations.
   - An optional second neural backbone (`bert-base-multilingual-cased`) is present in Cell 6 behind the `RUN_MBERT` flag and is set to `False` for this submitted run.

5. Hybrid assembly combines rule predictions with the `0.70 TF-IDF+SGD + 0.30 XLM-R` probability blend. Noisy rows use the ML ensemble to recover corrupted text where regex rules fail, while clean rows keep the priority rules unless both models unanimously disagree at high confidence. Structural task rules enforce consistency across columns (Class 0 and Class 5 always output `NONE` and action `0`; parcel phishing requesting credentials escalates to Class 1 with `T2`; Class 1 with credential sharing includes `T2`; Class 2 includes `T4`; Class 3 includes `T6`; payment actions include `T3`; non-payment parcel link rows drop spurious `T3`). Confidence scores reflect agreement between rules, TF-IDF+SGD, and XLM-R together with predicted class probability.

## External Resources, Models, and APIs

| Resource Type | Declaration |
|---|---|
| External datasets | None. Only the official competition files (`sample.csv`, `test.csv`, `sample_submission.csv`) are used. |
| Pretrained models | `xlm-roberta-base` (FacebookAI on Hugging Face, MIT License, 278M parameters). Optional code for `bert-base-multilingual-cased` (Google Research, Apache-2.0 License) is disabled (`RUN_MBERT = False`) in this run. |
| Hosted LLMs and APIs | None. No API calls or API keys are used ($0 cost). An empty `.env` file is included in this ZIP package. |
| Semi-supervised use of `test.csv` | Unlabeled `test.csv` text is used strictly by code inside `notebook.ipynb` to fit the guarded spelling repair table and to generate clean-row pseudo-labels with synthetic corruption and brand-swap augmentation. No manual labeling, label lookup, or hand-edited predictions are used. |

## Environment and Libraries

Verified on a Kaggle Tesla T4 GPU runtime (Linux x86_64, 4 CPU threads, 15.6 GB GPU VRAM, internet enabled):

- Python 3.13.16 (compatible with Python 3.11-3.14)
- `numpy==2.1.3`, `pandas==2.3.3`, `scipy==1.16.3`, `scikit-learn==1.6.1`
- `torch==2.11.0+cu130`, `transformers==5.20.2`, `sentencepiece`

All libraries come preinstalled on standard Kaggle GPU images.

## Random Seeds

- `SEED_SPLIT = 42` for NumPy permutations, validation splits, stratified sampling, and PyTorch CPU/CUDA initialization.
- `SEED_MODEL = 0` for `SGDClassifier`, Python `random`, and deterministic per-row synthetic corruption and brand-swap seeds.

## How to Reproduce

1. Attach the competition dataset `nsucec-neurahack-2026-preliminary` on Kaggle (or place `sample.csv`, `test.csv`, and `sample_submission.csv` inside `./nsucec-neurahack-2026-preliminary/` locally). Cell 2 automatically locates `test.csv` under `/kaggle/input/**/test.csv` first and falls back to local folders.
2. Enable a GPU accelerator (NVIDIA Tesla T4 or equivalent with at least 15 GB VRAM) and internet access so `transformers` can download `xlm-roberta-base` from Hugging Face. No API keys or secrets are needed. On CPU-only machines without CUDA, the notebook skips the transformer cell and runs the Rules + TF-IDF+SGD pipeline.
3. Run all cells in order (`Run All`).
4. The notebook writes `submission.csv` to the working directory and checks exact row count, ID alignment, valid value ranges, and multi-task consistency against `sample_submission.csv`.
5. To score any new unseen text without editing the pipeline, call `predict_new_texts(texts)` in Cell 8.

Observed end-to-end runtime on a Kaggle Tesla T4 GPU is 29.89 minutes (normalization, speller, and rules: 3.1 minutes; TF-IDF+SGD training and 500k inference: 5.2 minutes; `xlm-roberta-base` fine-tuning and 500k FP16 inference: 20.8 minutes; assembly and evaluation diagnostics: 0.8 minutes). Measured operational speed is 557.6 records/sec (1.79 ms/record) on a 1,000-row batch, with 24.70 ms average and 26.84 ms P95 single-record latency.

## Validation Results (Zero Leakage)

Neither `sample.csv` nor the held-out validation splits are used to fit the speller, rules, TF-IDF+SGD, or `xlm-roberta-base`.

| Evaluation Split | System | Task A Macro F1 | Task B Macro F1 | Task C Macro F1 | Task D (1 - Brier) |
|---|---|---:|---:|---:|---:|
| Untouched `sample.csv` (86 rows) | Rules only | 1.0000 | 1.0000 | 1.0000 | 0.9975 |
| Untouched `sample.csv` (86 rows) | TF-IDF + SGD | 0.9096 | 0.8791 | 0.5185 | 0.9342 |
| Untouched `sample.csv` (86 rows) | XLM-R (T4 GPU) | 0.8678 | 0.8778 | 0.6399 | 0.8835 |
| Untouched `sample.csv` (86 rows) | Final Hybrid Ensemble | 1.0000 | 0.9916 | 1.0000 | 0.9933 |
| Held-out corrupted text (20,000 rows) | Rules on corrupted | 0.9110 | 0.8710 | 0.7787 | 0.9100 |
| Held-out corrupted text (20,000 rows) | TF-IDF + SGD | 0.9998 | 0.9971 | 0.9999 | 0.9993 |
| Held-out corrupted text (20,000 rows) | XLM-R (T4 GPU) | 0.9981 | 0.9959 | 0.9991 | 0.9983 |
| Held-out corrupted text (20,000 rows) | Final Hybrid Ensemble | 0.9996 | 0.9962 | 0.9798 | 0.9996 |
| Held-out unseen brands (5,000 rows) | Rules on unseen brands | 0.9895 | - | - | - |
| Held-out unseen brands (5,000 rows) | TF-IDF + SGD | 1.0000 | - | - | - |
| Held-out unseen brands (5,000 rows) | XLM-R (brand-augmented) | 0.9997 | - | - | - |
| Held-out unseen brands (5,000 rows) | ML Ensemble (0.70 SGD + 0.30 XLM-R) | 1.0000 | - | - | - |
