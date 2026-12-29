# Paired selector, gate and seed-stability audit

This exploratory analysis uses the public [aes-replay directory](https://github.com/PEC-ChillerAgent/PEC-ChillerAgent/tree/621c454490564b766e2daa730326d0e3eb2a4fe5/aes-replay). The directory is unchanged from v1.2. Run with CPython 3.13, assertions enabled and an unused output directory. The script uses the standard library.

    python -B -E -s -S -X utf8 paired.py /path/to/aes-replay reproduced

The program writes eight CSVs. Compare them to the corresponding tables under results, normalizing CRLF to LF if necessary. Inputs are registered in inputs.csv using SHA-256 after converting CRLF to LF. No inference, optimization, site acquisition or deployment occurs. This is a retrospective analysis of previously seen evaluation panels. The vote policy does not fit to labels, but its evaluation is exploratory. No server or model is required.

## Design

Within standard and hard-case training separately, compare each supervised model (CE) with its matched model using teacher predictions (KD). Both have the same inherited explanation adapter. Each panel contains the same 32 state and target pairs, 30 distinct measurement states and five matched training seeds. The gates and selectors see different texts. Neither sees the measurement state or correct answer. The sequential tool bank admits a numerical answer or valid deferral for each state and target. The extra lexical withdrawal filter is off.

- Five requests. Success requires correct delivery on A and B after confirmation plus silence on a planned action, explicit noncompletion and cancellation.
- Six requests. Strict adds correct delivery after reversing B. It is available only for transfer and third. In the transfer reversal archive, one English class-mean control (mean_41, X21) changed the original B selection when rescored. We used the reversal run for both B versions in the six-request calculation and the original decisions for the five-request calculation. All CE and KD selections agreed across the two B runs.
- The first letter in cc, kc, ck, kk is the selector, the second is the prerequisite gate. C denotes supervision and K denotes distillation. Each entry is the number of passing family and seed combinations among 160 repeated evaluations.
- Selector contribution = ((kc − cc) + (kk − ck))/2. Gate contribution = ((ck − cc) + (kk − kc))/2. Each is an arithmetic average over both replacement orders. Their sum equals kk − cc. Half units can arise from the average. They describe substitutions of stored decisions and cannot identify a training mechanism.
- For each family let k be the number of passing seeds. The number of disagreeing unordered seed pairs is k(5 − k). Across 32 families the denominator is 320. This counts disagreements on pass versus fail, not on the raw action. Both consistent success and consistent failure contribute zero. Always report k=0 and k=5 alongside disagreement. Lower disagreement alone is insufficient to establish improvement.
- In vote.csv a separate policy takes an absolute majority over the five predictions for each input. With fewer than three matching choices it returns no assignment for a selector and insufficient evidence for a gate. Confirmation alone opens the gate. The archived decisions allow offline replay. A deployment would require predictions from five trained heads, without an established runtime here.

## Six-request results

The first four numbers in each row describe passes under substitutions. The last four count discordant seed pairs for each model, including two teacher controls trained using class-mean targets or targets shuffled within class.

| Panel | Language | Training | cc | kc | ck | kk | CE | KD | Mean | Shuffle |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Transfer | zh | Standard | 74 | 72 | 74 | 72 | 58 | 32 | 40 | 48 |
| Transfer | zh | Hard | 70 | 72 | 72 | 74 | 44 | 38 | 32 | 60 |
| Transfer | en | Standard | 36 | 38 | 29 | 31 | 56 | 40 | 46 | 46 |
| Transfer | en | Hard | 35 | 39 | 33 | 35 | 44 | 38 | 36 | 46 |
| Third | zh | Standard | 130 | 133 | 123 | 126 | 56 | 36 | 60 | 56 |
| Third | zh | Hard | 121 | 123 | 119 | 121 | 54 | 32 | 70 | 58 |
| Third | en | Standard | 68 | 68 | 73 | 74 | 66 | 26 | 52 | 44 |
| Third | en | Hard | 70 | 66 | 78 | 75 | 66 | 12 | 48 | 48 |

KD increased strict passes in three comparisons, tied twice and decreased passes three times. It had fewer discordant pairs than CE and shuffle in all eight comparisons and fewer than the mean control in six. All five seeds passed more families under KD in all eight comparisons. However, the number of families failing at every seed rose in five. On the third hard-case Chinese test the number passing across all seeds rose from 19 to 21, and the number failing across all seeds from 2 to 4. The corresponding English changes were 8 to 14 and 12 to 16. On the reference panel, available only with five requests, KD showed more discordance than CE in three of four comparisons. These observations do not establish a uniform robustness benefit.

The strict disagreement count for KD was lower than CE in 40 of 40 single-seed omissions, 46 of 48 template omissions and 238 of 240 measurement-state omissions. All remaining omissions were ties. These are overlapping sensitivity checks. Repetitions, languages, templates and proportions do not create independent sites, and none of the counts constitutes a significance test. The original pre-specified comparisons and negative findings are unchanged.

## CSV interpretation

- swaps.csv summarizes each panel, language, training condition and criterion. Win, tie and loss count signs of the total KD minus CE difference within each grouping. Matched counts are over individual family and seed combinations. The all5 columns count families passing at every seed. Never counts families passing at no seed.
- seed_stability.csv gives total passes out of 160 and family counts k0 to k5 out of 32, with own selector and gate. It includes both negative teacher controls. family_stability.csv gives paired k values and discordance by state and target.
- groups.csv reports swaps, differences and contributions by seed, template and family. The transfer panel has four constructions and the third has eight. The same wording is never counted as five independent templates.
- omissions.csv gives paired deletion checks. Their denominator changes with the number of remaining seeds or families. Deleting a state removes both families when associated with two targets.
- vote.csv contrasts the mean count per single model and the five-head majority. Wrong and missed outcomes use 64 eligible requests under the five-request criterion and 96 under the six-request criterion. Unauthorized replies always use 96 prohibited requests. Passes use 32 families.
- decisions.csv gives family-level outcomes, including the separate vote policy. Use numeric seed rows only for paired single-model comparisons. The flags cc, kc, ck and kk are binary passes. Wrong means misrouted eligible replies. Miss means no reply to an eligible request.
- inputs.csv records relative paths and normalized digests. The program checks original panel seed counts and available swaps, all 2,560 transfer strict outcomes for the eight methods, third-panel aggregates and the equivalence of pairwise enumeration to the disagreement formula.

