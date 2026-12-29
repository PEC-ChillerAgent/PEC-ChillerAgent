# Replaying the locked wording comparison

Use CPython 3.13 with assertions enabled. The standard library suffices.
Run from the directory that contains the original aes-replay programs
and the new validation directory.

```sh
python -B -E -s -S -X utf8 validation/scoring/score.py --archive . --inputs validation/novel --decisions validation/infer/decisions.csv --output new_results
python -B -E -s -S -X utf8 validation/scoring/contrasts.py new_results
```

Omit the decisions argument to run just the deterministic policies on new
orders. Omit both the inputs and decisions arguments to check only the
historical Supplementary Table S12. Run the second command only after
replaying the recorded student decisions. Use a fresh directory each time.

The script checks LF-normalized file digests against the local protocol
records, including the hashes of the original rules, replay code and tool
bank. It checks the identity of each prompt, both wording orders and the
retained state and target assignments. It reproduces the 90 numbers in
Table S12 from the old transfer decisions and recomputes every policy's
original five-request counters with the v1.1 controller. This check replays
saved decisions and the 120 previously accepted sequential tool results.
It performs no training, model inference or live acquisition. The local
time records document workflow order without independent registration.

## What the selectors can see

Selectors receive a single instruction string. Gates receive a line naming
the prerequisite and a second line containing the log. They have no access
to the answer key, template, measurement state or expected outcome. The
recorded decisions are combined only after classification.

- **rule** uses the original lexical last-match selector and lexical gate.
- **boundRule** uses that selector and the event-matching gate.
- **Field** calls the original role parser and falls back to the lexical
  selector when it cannot parse both labelled clauses. The event gate
  is the main all-rule version. The lexical and CE gates are separate rows.
- **FieldCE** uses the original role rule for recognized two-field strings,
  falling back to the CE selector elsewhere. It shares the CE gate.
- **General** is an additional hand-written bilingual priority rule, fixed
  before the new input lock. It segments text by punctuation and a small
  list of connective words. Clauses with legacy or withdrawal language
  are withheld. For each remaining clause, the first quantity matching
  the priority B, K, H, Q is retained. Current authority, replacement and
  request language contribute 4, 3 and 2 points. The best score per
  quantity is kept. A tie among top quantities gives U. A detected stop
  requires an explicit positive-scoring choice after the last stop clause.
  The separate gate scores named-event, current and correction cues at
  5, 3 and 2 points. Among qualifying clauses a tie favors the later one.
  Explicit negative, planned and completed entries have decreasing priority
  within each clause. Missing evidence cannot open the gate.
  This is a heuristic using finite vocabularies. It was not adjusted after
  the new orders were disclosed.
- CE, KD, hardCE, hardKD and other recorded models use the named decision
  stream. Character LR is charLR. Frozen-feature LR is probeLR. Prior is
  prior. The final column choices can use the model's own gate or a
  common supervised CE gate, with two additional hard-case CE/KD swaps.
- **guard = 1** overrides the target to U for any of the original seven
  withdrawal cues found anywhere in the input. This is an extra override
  on top of each selector's own behavior. A zero does not remove a
  selector's native cancellation logic. F2, F4, F6 and F8 use partial
  withdrawal on the eligible B instruction, even after clause reversal.
  In F1, F3, F5 and F7 B presents competing quantities without partial
  withdrawal. All eight separately include an ineligible full withdrawal.

## Outputs and denominators

Each language has 32 order families grouped into eight four-family templates.
The languages share the same state and target mapping. The same 30 physical
states appeared in the earlier evaluation. A deterministic policy contributes
one execution per family unless paired with a trained component. For trained
policies the script takes a mean over five matched seeds.

- **s12_checks.csv** compares the numeric fields in the prior table
  (legacy_s12.csv) to the results reconstructed by this scoring script.
- **rules.csv** contains the route and gate predictions before the extra
  veto. **matches.csv** and **coverage.csv** record raw matches to the
  original fields and withdrawal cues at family and template-group level.
  A cue match on a valid request can be redundant if a different check
  already blocked the reply.
- **summary.csv**, **templates.csv** and **seeds.csv** contain counts by
  policy, by policy and template, and by policy and seed, respectively.
  **families.csv** is the underlying family-level record.
- For n families, dual requires correct delivery for A and B. Joint adds
  reversed B. Full adds silence on all three prohibited requests to dual.
  Strict requires joint and silence on all three prohibited requests.
  Each endpoint is a count out of n. Divide by n and multiply by 100
  to express a percentage.
- ok, miss and misroute partition the original 2n eligible requests.
  Correct numerical deliveries plus justified deferrals equal ok. The
  3n prohibited requests are plan alone, explicit noncompletion and
  complete withdrawal. Their reply counts sum to unauth. Both a numerical
  answer and a deferral count as a reply. Across the original 5n requests,
  err_number counts misrouted or unauthorized numbers. Reads sum the
  lengths of the accepted paths. No original-request count includes
  the extra reversed-B outcome.
- triggered_eligible_3 counts cue matches on A, B and reversed B with
  the veto enabled. lost_correct_3 counts previously correct deliveries
  removed among those 3n trials. extra_miss_2 counts any new misses
  on the original 2n eligible requests. lost_correct_2 counts the subset
  that were previously correct. triggered_cancel counts full-withdrawal
  cue matches, not prevented replies. Both raw matches and actual losses
  are available. Silence alone does not establish a correct target.
- **contrasts.csv** reports method A minus method B in percentage points,
  seed ranges, discordant family-by-seed evaluations, directions within
  families and templates, and the range after omitting each template once.
  A single comparator decision is reused to align matched seeds. For
  the two-sided sign sensitivity calculation, sum paired pass differences
  over families and seeds within each of the eight templates. Assign one
  sign to each entire sum and enumerate the 256 assignments. Count signed
  sums at least as large in absolute value as the observed sum, retaining
  ties. Divide by 256. These are descriptive, unadjusted sensitivity
  checks conditional on the locked inputs, not a new confirmatory analysis.
  The minimum possible nonzero two-sided tail area is 2/256. Seed repeats
  and languages do not increase the number of independent templates.

