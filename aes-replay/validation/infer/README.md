# Frozen-model scores for the additional work-order panel

From the validation directory, run the following command with CPython 3.13. The check uses only the standard library. It verifies the locked input hashes and recalculates every stored decision without reading the reference labels to choose an action.

```shell
python -B -E -s -S -X utf8 infer/rederive.py
```

## Data lineage

- `../novel/prompts.json` maps prompt identifiers to text, task and the full input. Rows in each score matrix follow ascending identifiers. The 448 prompts cover 64 family–language combinations and seven inputs per combination. These are repeated evaluations of 32 work-order families.
- `inference_lock.json` records the model and input manifests, tokenizer digest, 18 student training conditions and five paired seeds. The creation time refers to a local lock. It does not establish public preregistration.
- `scores8.json` contains the logits of Prior 8B and the 90 decision-adapted models. Prior 8B uses Qwen3-8B with the existing focused1186 explanation adapter. One frozen forward pass supplied the final-block representations for all 91 outputs. The additional adapter for each trained condition acted on the final feed-forward down projection. We did not update model parameters on these prompts.
- `scores14.json` contains the Qwen3-14B reference logits. The teacher processed the same inputs in two batches of 224. The reported session durations describe this run and do not estimate per-order service latency.
- `controls.json` contains the logistic decision scores. For each task we refit character TF–IDF logistic regression (one to four characters, sublinear term frequency) and normalized frozen-feature logistic regression using only the original development set. The target and prerequisite classifiers used 240 and 144 training inputs, respectively. Both used scikit-learn 1.7.2 with default regularization and an iteration limit of 4,000. The logistic code also reproduced the archived scores for both controls on all 448 earlier transfer prompts.
- `receipt_all.json` records file hashes, configuration and session metadata. The upstream hashes identify model and training artifacts used locally. The receipt contains no training examples, model weights, saved hidden states or service credentials.
- `decisions.csv` stores the selected actions. The neural models returned logits for letters A–E. Target selection uses all five scores in Q/H/K/B/U order. Prerequisite classification uses the first three scores in confirmed/incomplete/insufficient order, encoded 0/1/2. The logistic controls return one score per eligible class. Ties default to U or 2. Scores are not calibrated probabilities.

## Reproducibility boundary

The score matrices reproduce action selection, including ties. Downstream scripts use the recorded actions to evaluate retrieval and delivery. Independent regeneration of these matrices requires the exact model files, adapters, tokenizer, development inputs and feature extraction pipeline. The hashes identify those artifacts without distributing them. The replay does not retrain models, repeat inference or evaluate a new site.
