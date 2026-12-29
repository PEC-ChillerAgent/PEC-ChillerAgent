# PEC-ChillerAgent | External engineering checks

Companion to *Tracing errors in chiller work orders through decision replay with PEC-ChillerAgent*. Version 1.3 adds evaluation code and derived outcomes in `aes-audit/`. The adjacent `aes-replay/` directory is byte-identical to the [v1.2 release](https://github.com/PEC-ChillerAgent/PEC-ChillerAgent/tree/fdb0ea1d1bd4a35a9a9257b7e6ae6a7b0d8a0fc2/aes-replay). The older parent application is not needed.

## Reproduce the evaluations

Extract both directories next to each other. From this folder with CPython 3.13 and assertions enabled, run

    python -B -E -s -S -X utf8 verify_audit.py

This standard-library pass checks the released files, recounts source subsets, recalculates TG1/TG2 from the reported inputs and combines archived decisions with archived hospital route outcomes. It does not read the original hospital measurements. Use the optional raw-input check below to test arithmetic and actually execute the retrieval policies.

- [Source recovery for the 2008 inspection](ref26/README.md) documents the two publications of the same data. Neither is an additional site.
- [Hospital source and transcription protocol](hospital/README.md) identifies the report, table, column order, source digest and units. Neither the report nor the raw transcription is distributed.
- [Sensitivity to the composition of the original panels](stress/README.md) explains the intersection, weighting and deletion checks. Counts are paired observations, not independent sites.

For a local CSV created from the cited hospital report, using the optional extractor or manual transcription in the hospital guide, run

    python -B -E -s -S -X utf8 verify_audit.py --table /path/to/measurements.csv

A different base path can be supplied with `--archive /path/to/aes-replay`. The manifest uses SHA-256 after converting CRLF to LF. Local copies of the input reports, training data, teacher drafts, weights and activations are excluded. Use the original providers for access. The workbooks and training materials have no confirmed redistribution permission. These checks do not train or run a language model.

## What the checks measure

The hospital check used one chiller at two flow settings in November 2008. For each of ten records, the controller received one target at a time (Q, H, K or B). In the primary setting, the electrical scope was marked unknown because the report does not document an aligned interval or the metered circuit for each observation. We kept the reported chiller kW for arithmetic sensitivity only.

- **Sequential** requests evidence as needed. With unknown scope, K and B require M, a further check. The result is a reason for deferral.
- **Fixed** reads the default groups with no follow-up. The same verifier rejects K and B for missing M. This is a combined change in stopping and access rights. It cannot isolate read order.
- **Assume unit** deliberately labels the power as synchronized whole-unit input. It shows what the software accepts if the supplied scope is trusted. An unsupported value has inadequate provenance. Its actual physical error is unknown.

The controller and verifier share routines. To check their outputs, a separate arithmetic implementation using the same readings calculates Q, H and the two conditional quantities with decimal arithmetic at reporting precision. Measurement precision, sensor calibration, operator judgement and eventual field benefits are outside this check.

## Files and denominators

`controller.py` contains evaluation-only code extracted without changing the function bodies. The upstream source digests in the frozen tool manifest are `dd62c602d968ce34a4d67f570ceab5180eda11ae8ef365ae97fad677ec38ee13` (physics7.py) and `fcc22423955eb5e7633eeaded7b6a80589456b0cf7c27f5280666d2c1b2e0ecd` (policy.py). Training examples, prompting and unrelated functions are not included.

`expected/routes.csv` has 10 observations × 4 targets × 3 policies. E and C indicate evaporator and condenser measurements, P indicates power and M its scope. The software records the path, verdict, delivery status and read count. Y01–Y10 follow the numbered columns in the report.

`expected/crossed.csv` combines saved third-panel decisions with each observation separately. The pairing is constructed. The recorded instructions do not originate at the hospital. Each policy uses its own gate without an extra withdrawal filter. For each language there are 32 families and three eligible requests per family (A, B and reversed B). Three further requests per family prohibit a reply. Counts are means over ten replays and, where applicable, five seeds. Each observation gave identical category counts. Never use the ten repetitions as independent language evaluations.

For the 96 eligible requests, the mutually exclusive counts are correct numerical deliveries, justified deferrals, misses, misroutes and right-target numerical releases lacking verified power (unsupported). A wrong-target reply is a misroute even if its value is unsupported. Unauthorized replies have a separate denominator of 96. Strict passes require all six correct outcomes in one family. Changing a numerical answer to a justified deferral preserves a pass when the intended target is correct. The verification script checks this invariance against the original third panel. No new-site language performance is estimated.

## Attribution

Zexu Liu, Jia Wang, Yalong Yang and Chi Zhang. External engineering checks for PEC-ChillerAgent, version 1.3. Cite the release tag and the corresponding commit. Third-party reports remain with their providers. The release does not confer redistribution rights to these reports.
