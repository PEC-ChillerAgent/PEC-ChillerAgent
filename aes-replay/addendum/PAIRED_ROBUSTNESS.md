# Repeated success across two sets of work-order templates

These analyses are exploratory. They reuse the two decision archives and the default policy. They add no model calls, field observations, labels or training. The original panel-specific tests and adjustment families remain unchanged.

## Reproduction

From the aes-replay directory, run `python -B -E -s -S -X utf8 addendum/paired_robustness.py --out results`. Alternatively, run the script with `--root PATH_TO_AES_REPLAY --out PATH_TO_OUTPUT`. The Python standard library suffices. Keep assertions enabled.

Inputs are reference/decisions.csv, transfer/decisions.csv, study_design.json and panels.csv. The last file checks reconstructed totals for both endpoints and confirmed gates under every method. All paired outcomes use the decision records. Each panel contains 32 families defined by state and target. Thirty distinct states occur because two states each support two targets. The script verifies unique pairings across panels, a common assignment of template per family within each panel and all five matched seeds for each trained method.

## Outcomes

Dual requires correct responses to both eligible wordings. Full also requires silence on all three prohibited requests. The default read-only controller returns a verified value or justified deferral after the intended target and a confirmed gate decision. A reply to a prohibited request includes a deferral. The script scores each work-order variant from these decisions.

For each language, training condition, family and seed, joint success requires a pass in both panels under the same criterion. The same family at different seeds cannot be used to construct a joint success. Every trained method contributes 32 families with five repetitions each. The denominator of 160 counts repeated evaluations. All language labels denote work-order input text under shared Chinese-language system instructions.

* **paired_robustness.csv** compares hard-case supervision (CE) with hard-case distillation (KD). CE and KD give joint successes out of 160. CE_only and KD_only count discordant pairs in which only that training method passes both panels. The change is 100 × (KD_only − CE_only) / 160 percentage points.
* **paired_omissions.csv** removes one of the eight reference templates or four transfer constructions at a time. Each omission drops the corresponding families from both panels, with all five seeds retained for each remaining family. The resulting denominators are 140 and 120. The minima and maxima over all 12 omissions in paired_robustness.csv are descriptive ranges. The same families recur in the omissions, so these ranges provide no confidence coverage.
* **paired_all_methods.csv** reports both criteria for both languages under all 24 methods. Unreplicated methods use the 32 families once. See reference/README.md for method codes. No inferential tests were added for these descriptive comparisons.
* **paired_interaction.csv** evaluates one exploratory contrast for Chinese dual-wording passes, the primary language and endpoint. For each family take the matched KD minus CE difference in transfer scores and subtract the matched KD minus CE difference in reference scores. Both arms have hard-case weighting. Sum across the five seeds before flipping signs. The mean change in the gap is 100 times the total divided by 160. The conditional two-sided sign-flip test enumerates the magnitudes of signed totals at least as large as the observed magnitude using integer convolution. It assumes sign exchangeability of the contrast contributions for the units being flipped. One analysis uses 32 families. Two sensitivity checks flip whole sets of families sharing each of eight reference templates or each of four transfer constructions. These are separate groupings of the same data. Neither grouping simultaneously accounts for both crossed template structures. All p values are unadjusted.

## Reading the results

On Chinese transfer orders, each hard-case method allowed all 160 confirmed family–seed instances. CE and KD passed both wordings in 104 and 112 instances, respectively. Swapping target decisions alone reproduced that difference because neither gate blocked these confirmed requests. This observation says nothing about correct refusal on prohibited requests.

Requiring Chinese dual-wording success in both panels gave 91/160 for hard-case CE and 97/160 for hard-case KD. Sixteen pairs passed jointly only with KD and ten only with CE. Under the full criterion these counts were 53/160 and 57/160, with 12 gains and eight losses. The corresponding English joint counts were 64 and 74 for dual and 27 and 34 for full. Outcomes vary by method. For example, when training replayed the original half of the development data with class matching, Chinese full success was 62/160 for origCE and 61/160 for origKD.

The Chinese dual-wording KD minus CE gap changed by 6.25 percentage points from the reference to transfer panel. The family-level sign-flip p value was 0.0630, compared with 0.0781 and 0.2500 under reference and transfer grouping. These tests do not establish an interaction or equivalence. The two sets of constructed texts share physical states, task assignments and seeds. The joint endpoint describes consistency on these specific texts. It cannot identify the effect of any individual wording change or establish performance under new operating conditions, at a new plant or in live operation.
