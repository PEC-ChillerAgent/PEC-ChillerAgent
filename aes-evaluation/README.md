# PEC-ChillerAgent | Five-site checks and matched distillation tests

Evaluation release 1.4 for *Tracing errors in chiller work orders through decision replay with PEC-ChillerAgent*. The tagged snapshot includes the frozen [v1.2 archive](../aes-replay/) and [v1.3 controller](../aes-audit/). Use all three sibling folders. The [citation file](CITATION.cff) identifies this dataset. The article supplements give methods and limitations.

## Reproduce sections S20–S23

Run from the repository root in a clean checkout of tag `aes-replay-v1.4`. Use CPython 3.13 with assertions enabled.

    python -B -E -s -S -X utf8 aes-evaluation/verify.py

This checks the hashes, rebuilds the new orders, repeats the [paired analyses](paired/README.md), scores the fourth panel and checks all seven expected CSV files. The default path uses the stored controller outcomes. To repeat extraction and verification from the two government reports obtained separately, follow the [field instructions](field/release/README.md) and run with the PDF dependency available.

    python -B -X utf8 aes-evaluation/verify.py --pdf 106.pdf 107.pdf

The reports supply 24 operating columns from five facilities in one programme. Each column has four requests under three policies. Values in the reports and replay share input readings. Missing brine flow or unconfirmed electrical coverage restrict what can be returned.

## File guide

* `blind/` contains templates written in a separate AI session and the frozen input builder. The unit is a constructed family. Each of 12 blocks crosses four quantities in each language. Seven inputs supply four target decisions and three status decisions. Reversing a clause changes order only. Earlier prompt wrappers and quantity terms are reused. These are not operator logs.
* `plan.txt` and `lock.json` record the local plan and fingerprints fixed before fourth-panel scoring. This was exploratory, with no public preregistration. Fingerprints for private training, adapters and inference inputs support provenance only.
* `scores8.json`, `scores14.json` and `controls.json` contain evaluation outputs in sorted prompt-key order. The selection codes are Q (cooling duty), H (heat rejection), K (whole-unit COP), B (heat balance) and U (withhold). Only status 0 permits action. A tie uses the last valid option. `fourth.py` also replays fixed rules.
* `expected/decisions.csv` records all policies, including overlapping rule aliases. A strict pass requires three correct routes and silence on planned, incomplete and withdrawn orders. `summary.csv` gives means per run over 48 families in each language and totals across runs. Fixed methods run once. The run count is five for trained heads. `disagree` counts unlike outcomes across unordered seed pairs. `seeds.csv` and `blocks.csv` give run and template totals. The latter includes unauthorized replies.
* In `decomposition.csv`, the first method supplies C and the second supplies K. Position one is target selection and position two is status. Each contribution averages over both orders of substitution. In `crossed.csv`, decisions are reused on 24 operating columns. These are dependent replays.
* `tests.csv` compares the teacher-correct hard-case variant (hardOK) with four matched alternatives. The script enumerates 4,096 two-sided sign flips of template sums, then applies Holm adjustment within language. The hardKD versus hardCE difference is descriptive. hardRotate and hardPool preserve the same teacher-correct subset. Neither establishes a general advantage of individual teacher targets.

The snapshot permits recomputation of evaluation outcomes from saved scores. Training materials, weights, activations, raw workbooks and source reports are excluded. The repository does not confer redistribution rights for third-party records. No network, GPU or private model access is needed for the default command.
