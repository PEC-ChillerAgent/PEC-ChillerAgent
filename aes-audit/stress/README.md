# Measurement-source sensitivity of the recorded Chinese work orders

This exploratory analysis reuses the released measurements, work-order bindings, labels and model choices. No site, measurement, model inference or operator adjudication was added. The selectors and gates do not see the sensor measurements or the source label. Differences across source subsets can follow from the assigned target, wording, template and response type. They do not estimate a causal effect of source or generalization to new equipment.

## Reproduction

Use the [v1.2 evaluation archive](https://github.com/PEC-ChillerAgent/PEC-ChillerAgent/tree/fdb0ea1d1bd4a35a9a9257b7e6ae6a7b0d8a0fc2/aes-replay) at the cited commit. Extract the repository and identify the directory containing both checksums.json and validation/. With CPython 3.13, run the following command, replacing the first path with that directory and choosing an unused directory for the second path.

    python -B -E -s -S -X utf8 source_check.py path/to/aes-replay reproduced

The standard library suffices. The script checks the released v1.2 manifests, the inputs, 132 published totals and the 32 state–target bindings shared by the three panels. It invokes the two published rule modules and reads existing decisions and the coded sequential tool bank. The script does not modify the release. The four files in reproduced should match those in results byte for byte.

## Source identity

Family numbers link the N reference panel to the X transfer panel via inputs/orders.json. The third panel uses its own X identifiers, linked by state and target in validation/novel/orders.json. The source classes come from reference/decisions.csv and transfer/decisions.csv. See addendum/plates/fig03.py (lines 78, 87, 194) and validation/plots/fig05.py (line 125) for the published ordering. These links reproduce the released mapping. Raw instrument data remain with the original providers.

| State | Record | Families and calculation targets | Third-panel template |
|---|---|---|---|
| S29 | TG1 | 01 Q and 03 K | F1 |
| S30 | TG2 | 02 H and 04 B | F1 |
| S28 | T60 | 32 K | F8 |
| S01–S16 | Unmodified bench | 05–20 | F2–F5 |
| S17–S27 | Modified bench | 21–31 | F6–F8 |

Q is cooling duty, H heat rejection, K whole-unit COP and B the heat balance residual. TG1 and TG2 are two records from the same inspection report. T60 is from an audit report. The five archive-linked families comprise three states and two sources. Four share F1 in the third panel. The remaining family falls in F8. The two TG states each support one numerical answer and one required deferral. The T60 assignment requires deferral. The 27 bench states include 11 deliberately modified records.

## CSV definitions

* source_map.csv identifies the 32 families on each panel. A value of 1 in the value column denotes a numerical answer. Zero denotes justified deferral.
* source_counts.csv gives raw counts for each panel, gate, subset and selector. The own gate uses the selector's corresponding prerequisite classifier. CE uses the same standard supervised gate across selectors. CE with its own gate and CE with the shared gate are identical by design. No additional withdrawal filter is applied. The frozen priority rule (General) was specified before the third panel. Applying it to the first two panels is retrospective. The original event-matching rule (boundRule) is a different policy. probeLR uses frozen features and charLR uses character features.
* The denominator for dual, full and strict is the number of families times the number of seeds. CE, KD, hardCE and hardKD use five matched seeds. Fixed baselines use one evaluation with their own gate and five with the shared CE gate. For each family, dual requires correct delivery on A and B. Full adds silence on the plan, noncompletion and withdrawal requests. Strict also requires a correct reply after clause reversal. We report strict only on the third panel. The intersection requires a pass at the same family and seed on all three panels. No cross-panel row is an additional observation.
* The base five requests include two eligible and three prohibited requests. The denominators for miss and misroute are twice the family–seed denominator. For unauth they are three times that denominator. These errors exclude reversed B. Blanks indicate endpoints not computed.
* source_contrasts.csv gives the first selector minus the second in percentage points. Average over seeds within each family, then over families for family_pp. For state_pp, average the family scores within each state and give each retained state equal weight. The state percentages in source_counts.csv use the same convention. For each deletion, remove one entire state, including all of its families and seeds, and recompute the state-weighted difference. The minimum and maximum are descriptive sensitivity limits. They are not confidence intervals. No hypothesis tests were added.
* archive_third.csv lists each third-panel archive-linked family, selector, seed, target choice, coded path and response type with the selector's own gate. A deferral can be internally valid for a wrong target. U indicates no selected task. The field rev refers to the same B clauses with order reversed.

## Checks relevant to the interpretation

On the third panel, removing all three archive states left 110/135 strict passes for standard CE, 20/27 for frozen-feature logistic regression and 8/27 for the general priority rule. Hard-case KD and hard-case CE each passed 101/135. Among the five archive-linked families alone, these five methods each passed 80% under family weighting and 66.67% under equal state weighting. All five methods failed on reversed X32. Their identical scores do not establish population equivalence.

In X32 the active request for whole-unit COP survives withdrawal of a competing cooling-duty request. The applicable coded response is deferral after P and M because the power boundary is unsupported. After reversal, the five hard-case KD runs selected the heat balance residual and deferred after C. Standard and hard-case CE each selected the residual at three seeds and U at two. The general priority rule and the frozen classifier selected U. In contrast, the event-matching baseline retained the correct target on this example but passed only 1/5 archive-linked families overall.

The ranking also depends on wording. Under the same five-request criterion and each method's own gate, standard CE passed 117/160, 76/160 and 141/160 across the reference, transfer and third panels, respectively. The priority rule passed 5/32, 20/32 and 18/32. These results do not establish universal superiority of a learned selector.
