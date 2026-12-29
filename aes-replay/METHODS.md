# From a work order to a result

## Inspect one order

From this directory, run the following two commands. Both use recorded choices and check the selected panel before returning the five events for order N24.

    python -B -E -s -S -X utf8 replay_orders.py --case N24 --method hardCE_20261225
    python -B -E -s -S -X utf8 replay_orders.py --case N24 --method hardKD_20261225

Inspect the second event, wording B. The requested quantity is B (heat balance residual). The first run reads C, P and M and defers because the time windows disagree. The second reads C and returns 236.0 kW for H (heat rejection). Both receipts pass verification. Only the first response addresses the requested quantity. The example is illustrative. The comparison across five seeds is in plot_data/N24.csv, while all 32 families contribute to the primary comparison.

## Files and scoring

| Question | Inputs or output | Manuscript |
| --- | --- | --- |
| Which readings justify the calculation? | plot_data/bench.csv, plot_data/tool_bank.csv, reference/status_codes.csv | Tables 1–3 and Fig. 3 |
| What were the two classifier decisions? | inputs/, reference/decisions.csv, transfer/decisions.csv | Fig. 1 and Tables 4, 9 |
| How did training conditions differ? | study_design.json, plot_data/training_budget.csv, plot_data/history.csv, adapter.py | Sections 2.4–2.5, Fig. 2 |
| What happened after each decision? | replay_orders.py, baselines.py, families.csv and summary.csv inside each panel | Figs. 4–5, Tables 4–5 and 9 |
| Did per-input teacher targets help? | primary.csv inside each panel, template_tests.csv, construction_changes.csv | Table 6, Figs. 6 and 10, Tables S1 and S4 |
| Did the verifier accept the wrong request? | plot_data/N24.csv, reference/verifier_summary.csv | Fig. 7 |
| How much did tools cost? | reference/wall_samples.csv, reference/cpu_samples.csv, reference/derived/retrieval.csv | Fig. 8, Table 7 and Section 4.8 |
| Which component explains an effect? | component_swaps.csv and each panel's derived/components.csv | Fig. 9, Tables 8, S3 and S5 |
| What changes when an earlier outcome changes? | inputs/cycle_keys.json, cycle_decisions.csv, cycle_summary.csv | Table S2 |

* N01–N32 and X01–X32 index two wordings and event constructions for matched assignments across panels. Inside each family, a and b are eligible requests. Plan, no and cancel require silence. The same family appears in two languages. The identifiers are experimental codes.
* E denotes the evaporator circuit, C the condenser circuit, P the power channel, M a meter boundary or interval check and D a flow or temperature direction check. The selected action is Q, H, K, B or U. U stops the work order. A prerequisite of 0 permits work, 1 means incomplete, and 2 means insufficient evidence. A deferral is a delivered response and needs a verified reason. A rejected proposal is withheld.
* In plot_data/tool_bank.csv, number flags a verified numerical answer. badproposal flags a wrong numerical proposal before delivery. case_value gives the heat rejection illustrated for N24 only. Other values are deliberately omitted. The released parser checks and coded controller do not reconstruct the raw readings.
* Per panel, 96 configurations × 2 languages × 8 policies × 160 requests give 245,760 evaluations. These are repeated calculations, not new independent samples. replay_orders.py verifies both lexical controls against the released texts, joins the routes to 240 coded outcomes and compares all recorded family passes and summary columns. analysis.py in each panel also reconstructs the branches from measurement status codes. Aggregate results in the article are seed means, never a best run.
* The fixed-selector comparison in Table S5 is exploratory. Filter derived/components.csv by mode = main, target_model = CE, lang = zh. Read the status_model field for the alternative prerequisite classifier. The same cost weight applies to a misroute and an unauthorized response. A miss has weight one. The weights illustrate trade-offs and have no monetary unit.

## Optional adapter code

Run `python -B adapter.py` with PyTorch installed for a small, synthetic check of masks, gradients, weights and controls. The offline statistical verification uses only the Python standard library.

The fit function implements the additional rank-16 update with scaling 32/16 on cached final-block activations. It expects the following tensors on one device, ordered as 96 original and 96 added bilingual pairs, with two language views per pair. Do not use the evaluation prompts as training examples.

* x and residual are frozen float32 inputs of sizes [192, 2, 12288] and [192, 2, 4096]. norm is the final RMS normalization weight [4096]. output holds the five vocabulary rows [5, 4096]. The prior answer adapter is already represented in the cached forward pass.
* labels is an integer vector of length 192. status, added and hard are Boolean vectors of that length. Only added pairs were screened for hard examples. scores stores teacher logits [192, 2, 5]. The final two entries are masked for prerequisite classification.
* permutation is a zero-based integer vector of length 192. Within the study it shuffled pairs inside source, task and label strata. The original mapping appears under training.permutation in study_design.json. Each stratum contains 12 pairs.
* arm is one of ARMS in adapter.py and seed is one of training.seeds. Each run takes 240 steps with eight pairs per batch. The function returns the additional matrices. It assumes the caller has prepared the model inputs. Its synthetic example has no scientific performance interpretation.

The original training inputs, cached activations, model weights, teacher scores for training and adapters are outside this release. The portable implementation exposes the loss and optimization steps. Recreating the exact fitted parameters or repeating inference requires the missing model artifacts and original execution environment.
