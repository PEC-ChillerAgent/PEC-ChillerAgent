# Replaying the component and retrieval comparisons

Read README.md for the core study, input provenance, labels and limits. Its manifest.json applies to the original subset. SHA256SUMS covers this extended archive except the checksum list itself. See the parent README for scope and provenance.

## Reproduce

Use CPython 3.13 without optimisation. Extract to a fresh folder. In that folder run the following commands in order.

    python -B -E -s -S -X utf8 aggregate_replay.py
    python -B -E -s -S -X utf8 analysis.py

The first program checks the archived primary evidence and tests. The second uses the standard library to write six new CSVs under derived. An optional third command, python -B -X utf8 figure9.py, requires Matplotlib 3.10.6 and Arial for the original typography. It reads paired_diagnostics.csv. All three commands are offline. No model weights are needed.

## Inputs added for this revision

- decisions.csv contains 96 configurations × 2 languages × 32 constructed work orders. State IDs are pseudonyms. Every order links to one state and one of eight event templates. The five requests use (a,yes), (b,yes), (a,plan), (a,no) and (cancel,yes). mixed is the alternative route for the long-message replay. U denotes no task. yes, plan and no contain model predictions, not the reference stages.
- status_codes.csv holds the observable branch categories of 30 states. E is the chilled-water side, C the condenser side, P power, M the meter boundary or time check, D the temperature direction check. They determine paths and response types without disclosing sensor readings.
- tool_audit.csv encodes 120 comparisons. Fixed reads the default path without a follow-up. Batch reads the same defaults and may check M or D with the same eligibility as sequential. Fixed_content ignores extra reads. Fixed_allowed also requires protocol compliance. Paths are ordered strings of one-letter codes. Raw values and deferral text were compared separately in a local decimal implementation, dropping only the path prefix.
- stress.csv covers the 16 original test-bench states, four goals and 24 settings of three factors. The 64 unchanged cases are included. A further 16 zero-power cases exercise only COP. These are software tests, not independent observations. content is the archived comparison with the decimal implementation. accepted records the sequential verifier.

## Outputs and interpretation

1. components.csv and seed_results.csv supply section 4.7 and Table 8. Rows select the target and status independently. A single configuration is reused across seeds when paired with a trained arm. The diagonal also includes 14 other arms. mixed, fixed and no_status are additional policies for diagonal arms. both and full are counts out of 32, forbidden is out of 96, miss and wrong_goal out of 64. riskW = miss + W × (wrong_goal + forbidden) per 160 requests. Do not add wrong_num again. These costs are hypothetical.
2. paired_diagnostics.csv gives model minus control in percentage points. both requires two eligible successes. full also requires three withheld responses. Average seeds within order before 10,000 paired order resamples with seed 29025. The interval is pointwise. Leaving one event template out of the evaluation is a sensitivity check, not retraining or a held-out validation. No new primary hypotheses are tested.
3. subsets.csv describes the 16 original, 11 modified and 5 archived order families. They are not independent sites. The separate languages cover the same orders.
4. retrieval.csv and stress_summary.csv support section 4.8. A batch shares one communication round for the default set and one more for an optional check. A sequential read consumes one round per group. Round counts do not measure network performance. A matching answer body need not pass the original path constraints.

The replay checks scoring, decisions, categorical branches and paired analyses. It cannot retrain the models, re-score text, independently recover measured values or reproduce raw hardware latency. The separate internal scripts need the original restricted freeze. Do not publish the internal files without a rights review.
