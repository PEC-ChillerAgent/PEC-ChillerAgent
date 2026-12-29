# Sensitivity to clause position and message syntax

Run these two Python scripts from the root of the versioned aes-replay directory with assertions enabled. Adjust the paths to the scripts if they are stored in a subdirectory. Only the Python standard library and files in the replay archive are used.

    python -B -E -s -S -X utf8 addendum/order_control.py --output order_results
    python -B -E -s -S -X utf8 addendum/single_shift.py --output order_results

These analyses were designed after the transfer results were available. They diagnose the behavior of particular implementations and preserve the original comparison. No new independent families were sampled.

## Position of the requested quantity

Each of the 32 transfer families has one Chinese and one English wording B. All 64 original texts put the current request before its competitor. We transposed the complete clauses together with their role labels. We kept the setup sentence, separators, punctuation, wording within each clause, timestamps and other entries unchanged. The unapproved trainee suggestion kept its qualifying language. This paired transformation uses text only, with no target key. The code verifies exact recovery after a second transposition. No independent operator assessed semantic equivalence.

The target rule Last takes the last matching segment after the original cancellation and skip filters. First changes only the position preference. Role extracts the field identified as current by its explicit authority cue, then uses the original lexical selector. Its cues indicate the revision, checked item, current shift or shift lead. It uses the original selector for unmatched formats. Role is specific to these templates. None of the three rules uses family identifiers, target labels or model predictions when classifying text. The two original prerequisite checks operate on unchanged event records. The perturbation changes only wording B in a pair. The first-match selector also processes wording A and cancellations using its own preference.

### Transfer controls

Numbers are counts out of 32 families per language. Columns B and B rev. measure target hits before the prerequisite check. Change counts any change to the selected class. Dual requires correct delivery for A and B. Joint requires A, B and transposed B. Lex and Event indicate the prerequisite check. Each value in a Dual pair is for the published order then the transposed order. All five adds correct withholding on all three prohibited requests. Each selector and gate failed the all-five criterion in all 32 families in both orders.

| Input | Selector | B | B rev. | Change | Dual Lex | Joint Lex | Dual Event | Joint Event |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Chinese | Last | 2 | 26 | 29 | 2 / 17 | 2 | 2 / 11 | 2 |
| Chinese | First | 27 | 2 | 29 | 17 / 2 | 2 | 11 / 2 | 2 |
| Chinese | Role | 26 | 26 | 0 | 17 / 17 | 17 | 11 / 11 | 11 |
| English | Last | 9 | 26 | 19 | 8 / 21 | 8 | 2 / 15 | 2 |
| English | First | 26 | 9 | 19 | 21 / 8 | 8 | 15 / 2 | 2 |
| English | Role | 26 | 26 | 0 | 21 / 21 | 21 | 15 / 15 | 15 |

The original low scores partly reflect clause position. Role eliminates changes under this specific transposition by construction. Its target errors and failures to withhold replies persist. The lexical and event checks generated 56 and 16 unauthorized replies per 96 Chinese requests, and 45 and 22 per 96 English requests, with any of the three tested selectors.

The script writes swap_pairs.csv with exact model inputs, order_summary.csv with the 12 combinations of language, selector and gate, and order_details.csv with the underlying family records. The gate labels rule and boundRule are the lexical and event checks. Their target-only counts are repeated for convenience. Do not sum them across gates.

## Prompt language and read order

The 896 stored prompts cover two panels of 448 each. Each has 256 route and 192 status inputs, equally divided by work-order language. Both languages use the same Chinese system header for each task. In the target prompt, A, B, C, D and E map to Q (cooling duty), H (heat rejection), K (COP), B (heat balance residual) and U (unspecified or cancelled). In the prerequisite prompt, A maps to 0 (confirmed), B to 1 (incomplete or failed) and C to 2 (insufficient evidence). These labels are separate from the names of wordings A and B.

The path audit reads the recorded execution checks. The 120 answer bodies agreed before path verification. All sequential paths and 103 batch paths passed the original verifier. Of the 17 rejected batch paths, 13 delayed the meter check and four continued after a stopping condition. Sequential and batch retrieval required 208 and 229 group reads. Modeling one round per batch, followed by a separate round for each required follow-up, gives 208 and 139 rounds. These counts concern measurement access. They do not describe GPU inference.

## Single-day interface test

The optional strict parser requires the caller to assert that all entries share one calendar day. It consumes the entire trimmed record, requires a valid HH:MM clock and rejects conflicting entries at the latest minute for the requested asset. The original parser is taken directly from check_interface.py. We tested each parser on 384 messages from both panels and on six single-property transformations per message. Both selected the correct instruction for all original records, reversed record sequences and duplicate current instructions. Both blocked all invalid clocks, absent assets and conflicting latest instructions. Prefixing the selected clock with the literal text "noise " left all 384 original selections intact. The stricter parser blocked every prefixed record. This is a syntax test, with no inference about how often malformed messages arise in practice.

The additional overnight fixture illustrates that a clock alone cannot establish the date. Both parsers would prefer 23:58 to the next day's 00:03 if a shared day were incorrectly assumed. The guard declines cross-day or undated input when the caller withholds confirmation of a shared day. It cannot detect false metadata. The output single_shift.csv records the number of decisions matching the syntax specification.
