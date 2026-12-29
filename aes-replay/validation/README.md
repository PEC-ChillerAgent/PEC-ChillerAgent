# New bilingual templates and decision replay

Version 1.2 adds an exploratory panel using separately authored instructions. A fresh AI session wrote the template sentences without access to project files, old prompts, policy definitions or scores. The study team supplied the task design, quantity names, bilingual mappings and measurement links. These are constructed items without independent human annotation. The data lock is local. It is not a preregistration.

## Reproduce from the repository

Run these commands inside `aes-replay` on a writable copy, using CPython 3.13 with assertions enabled.

```shell
python -B -E -s -S -X utf8 verify.py
python -B -E -s -S -X utf8 addendum/check_addendum.py
python -B -E -s -S -X utf8 validation/verify_validation.py
python -B -E -s -S -X utf8 validation/previous/matched_replay.py previous_results
```

The third command verifies file digests, regenerates the 448 prompt strings and 64 language-specific order records, and decodes 94 sets of recorded evaluation scores. It then recalculates rule choices, policy comparisons and paired sensitivity checks. Use the printed output directory for the individual family rows, including failures. The fourth command replays the earlier withdrawal and paired-outcome comparisons. It accepts a fresh destination directory. All commands run locally without model weights.

## Design and interpretation

The new records reuse the X01–X32 identifiers, physical states and targets of the transfer panel. Interpret identifiers within a panel. Each of eight constructions F1–F8 contains one case for each target. The cases concern separate units, coloured attachments, shift responsibilities, corrected line items, accounting boundaries, missing remote files, retrofit periods and witness instructions. In F2, F4, F6 and F8 a competing item is withdrawn but the requested task remains active. F1, F3, F5 and F7 separate tasks without withdrawal. These strata each have four templates. They differ in more than one respect.

For each language, the target inputs include a direct instruction (A), a two-clause instruction (B), the clause reversal (rev), and a complete withdrawal (cancel). In each construction, two B requests put the target first and two put it last. The status inputs distinguish confirmation, a plan and explicit noncompletion. The controller checks A and B with confirmation, A with the latter two states and cancel with confirmation. Reversed B adds a sixth test. It is excluded from the original 64 eligible and 96 prohibited request counts.

A strict pass requires correct delivery on A, B and reversed B, plus silence on all three prohibited requests. A correct delivery may be a supported value or a justified deferral. Dual denotes both eligible wordings, and full adds silence on prohibited requests without the clause reversal. We reused the frozen sequential tool bank. These results cannot establish transfer to other equipment, sites or live operators.

- [Input lock](novel/lock.json) and [rule lock](scoring/rule_lock.json) record plans and digests before new model scoring.
- [Inference notes](infer/README.md) describe frozen scoring, training boundaries, controls and ties.
- [Scoring notes](scoring/README.md) describe policy combinations. The legacy field rule falls back to the lexical selector when no old field pair matches. General is an independently specified heuristic frozen before access to the new text. A common CE gate isolates target selection. Own-gate comparisons include both decisions. The cue filter is unchanged.
- [Policy summary](expected/summary.csv), [trigger coverage](expected/coverage.csv), [template counts](expected/templates.csv) and [paired contrasts](expected/contrasts.csv) retain unfavorable results as well as favorable ones. The eight-block sign-flip calculations are descriptive. They do not extend the earlier confirmatory family. Each deletion leaves 28 families. Seeds are paired repeats.
- [Data access](DATA_AVAILABILITY.md) distinguishes saved evaluation scores from training targets and lists inputs excluded from redistribution.

## Rebuild the manuscript figures

Use the plotting environment specified in [the original plates directory](../addendum/plates/README.md). First regenerate the historical set, then use the replacement files in the second output directory for Figures 2, 4 and 5.

```shell
python -B -X utf8 addendum/plates/rebuild.py --output historical_figures
python -B -X utf8 validation/plots/update_figures.py current_figures
```

The updated heatmap prints all seed counts, including zero and five. Fonts and library versions can change rendered bytes. Numerical replay has no plotting dependencies. For historical checks, v1.1 remains available at [f3313305](https://github.com/PEC-ChillerAgent/PEC-ChillerAgent/tree/f331330547d480fa03e1107e580a19ae95ffc344/aes-replay).
