# Access to data and software

The article reports software tests using constructed work orders. The three panels use the same 32 measurement–target pairs drawn from 30 measurement states. The third panel changes language and context. It does not add equipment or field work orders. The accompanying scripts run on saved decisions and tool outcomes. The current version of this package is 1.2.

## What can be verified without an accelerator

| Material or analysis | Released files | How to check |
|---|---|---|
| Reference and transfer panels | Authored prompts, decisions, coded paths, training budgets and timing summaries | Run `verify.py` in the parent directory |
| Clause order and repeated tasks | Stored evaluation scores, counterbalanced variants and paired comparisons | Run `addendum/check_addendum.py` |
| Withdrawal filter, paired gains and losses | Historical comparison code and the recorded decisions | Run `validation/previous/matched_replay.py` with a new output directory from the parent directory |
| New templates | Generator, authored bilingual phrases, 448 rendered evaluation prompts and keys in `novel/` | Rebuild from the generator and compare the normalized input digests with the earlier records |
| Inference check | Prompt-level **evaluation** scores, action labels and run metadata in `infer/` | Decode choices from the saved scores with `infer/rederive.py` |
| Fixed policies | Previous rule code, added rule, original cue veto and component swaps | Run `validation/verify_validation.py` for a full record-level check |
| Article figures | Earlier script set in `addendum/plates/`. Use the three overrides in `validation/plots/` for Figures 2, 4 and 5 | Follow the plotting instructions in the validation README |

## Access boundaries

The authors have not confirmed redistribution permissions for the original ASHRAE RP-1043 workbook or for the materials used to train the explanation and decision adapters. The release therefore excludes the workbook, training text, teacher drafts, per-example **training** scores, weights, adapters and cached activations. Separate access to these items is not offered with this release. No claim is made about whether a third party could obtain independent permission.

Source reports, inspection records and worked examples remain with their providers. The source references and links are in the parent [metadata file](../metadata.json) under entries 25–28. Consult the original providers for access. Recomputing new physical quantities from source readings requires the underlying documents. The public tables contain derived or coded results of the reported checks. They do not constitute a new field data release.

The 8B model inherited an explanation adapter from earlier domain adaptation. The 14B teacher supplied class probabilities for the subsequent decision task. The archived class scores for the new **evaluation** prompts are distinct from those teacher training targets. Readers can check the evaluation and attribution arithmetic, including failure cases. Training, new model inference and hardware benchmarking need additional artifacts or hardware. The archive does not establish independent human adjudication.

These restrictions on the contents of the release do not change the terms of any upstream dataset, software or model. No password, private access token or cloud service is required for offline replay.
