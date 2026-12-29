# PEC-ChillerAgent | Decision replay for work orders

Companion to *Tracing errors in chiller work orders through decision replay with PEC-ChillerAgent*. Version 1.2 adds a [third, constructed panel](validation/README.md), including 448 new evaluation prompts, recorded scores and an additional rule fixed before the new wording was available. See [availability and exclusions](validation/DATA_AVAILABILITY.md). From this directory, run `python -B -E -s -S -X utf8 validation/verify_validation.py` for the new analysis and see [the current figure instructions](validation/README.md) for Figures 2, 4 and 5. The original checks below are retained for the first two panels.

Version 1.1 includes the original results and a [research addendum](addendum/README.md) with paired clause-order inference, engineering checks and the revised figures. The original tag remains available. The parent application implements the earlier workflow.

See [the methods and data dictionary](METHODS.md) for a worked example, variable definitions, table mappings and the optional adapter implementation. See [metadata](metadata.json) for attribution and sources.

## Reproduce the reported comparisons

Use a fresh checkout or extract a source archive to a writable folder. From the aes-replay directory run the following command with CPython 3.13, with assertions enabled. Only the standard library is needed.

    python -B -E -s -S -X utf8 verify.py

The program checks input and output digests, joins authored inputs to their IDs, runs nine scripts and compares all tracked files with their initial digests. A fresh extraction avoids mixing versions. No network or accelerator is used. The checksums detect accidental changes. They do not certify the origin of the data.

For the additional analysis and the **current figures**, use the following commands. See the [addendum](addendum/README.md) for inputs and [figure guide](addendum/plates/README.md) for optional plotting dependencies.

    python -B -E -s -S -X utf8 addendum/check_addendum.py
    python -B -X utf8 addendum/plates/rebuild.py --output revised_figures --jobs 2

The commands below draw the historical v1.0 artwork only.

Optional figure commands require the packages pinned in requirements-figures.txt and Arial for the original typography.

    python -B -X utf8 figure.py
    python -B -X utf8 reference/figure9.py
    python -B -X utf8 figure10.py

Figures 1–8 and 10 are written to figures and Figure 9 to reference/figures. The optional graphics commands are separate from verify.py. The plotting environment is recorded in plot_environment.json. PDF metadata and font substitution can vary by computer.

## Inspect one bilingual family

    python -B -E -s -S -X utf8 replay_orders.py --case N24 --lang zh --method hardKD_20261225

This command replays the five requests against the coded tool records. Use X24 for the corresponding transfer family. All eight policies and both rule baselines are checked by verify.py. The optional adapter.py implements the fitting objective on cached activations and includes a synthetic test.

## Reading the files

* The reference and transfer folders contain the same state and goal bindings. Work order N01 on the reference panel corresponds to X01 on the transfer panel, and so on through 32. Both panels use 30 operating states. These are constructed families. Do not count repeated seeds, languages, wordings or templates as independent work orders. Chinese inputs define the primary comparisons. English inputs are descriptive.
* See reference/README.md and reference/README_extension.md for labels, model arms, condition codes, sign tests and bootstrap units. Each panel has 96 configurations with eight execution policies. Only the reference folder includes the timing measurements and stress tests. No additional site observations were made.
* For Table S1 and Fig. 10a, inspect primary.csv in each folder. Each has 12 contrasts with its own Holm adjustment. The columns delta_pp, low and high use percentage points. The score changes are paired over the same 32 families. The transfer panel was fixed locally before its own inference after the reference panel had been examined. It was not publicly preregistered.
* Each decisions.csv records the selected target and status labels. The scripts analysis.py reconstruct component swaps, correctness and retrieval counts using status codes. The root script panel.py checks the bindings and builds panels.csv (Table 9), templates.csv (Fig. 10b), and paired_changes.csv. Rates in panels.csv use 32 families as denominator. The columns for prohibited outcomes count releases, so lower is better. The risk4 column is an illustrative loss score.
* inputs/orders.json gives the prompt keys of the authored transfer panel. The prompt dictionaries map identifiers to the presented text and task, with the original system instructions. Keys a and b are two requested target variants, cancel withdraws the order and mixed uses the full text. The event keys yes, plan and no indicate confirmation, a plan alone and explicit noncompletion. The synthetic unit codes are unrelated to physical plant names. Both languages use the same system instruction. Model choices are scored as actions.
* The exploratory period test for Table S2 has 288 inputs. Join inputs/cycle_keys.json to inputs/cycle_prompts.json by id. In cycle_decisions.csv, join by language, family, current outcome and history. Code 0 means confirmed, 1 incomplete and 2 insufficient evidence. The gate permits only 0. Across 92 language-model configurations this file has 26,496 decisions. Each language and presentation has 32 prohibited inputs and 16 confirmed inputs. Gate reversals compare the two histories for each of the 48 current inputs. The test reuses event names from the transfer panel and isolates classification. It cannot measure delivery risk in operation.

## Additional checks and data dictionary

* The inputs/reference_*.json files supply the order keys, text and labels of the reference panel. The files without this prefix supply the transfer and period tasks. The original documentation in reference/ describes only the contents of that subfolder. The root checksums.json covers both panels, the authored texts and all distributed programs.
* study_design.json records design constants, unit conversions, training settings and statistical units. metadata.json identifies the authors and the original sources discussed in the manuscript. The timing samples were collected on the original system. Replaying the CSV files does not perform a new timing experiment.
* check_interface.py checks message selection on the single-shift tasks, eight boundary cases, the coded paths, the worked example and paired training budgets. plot_data/bench.csv provides derived heat rates in kW, a dimensionless coefficient of performance and discrepancies against the source workbook. The plot_data folder also supplies counts for the execution checks, history and record sensitivity tests, training budget and ordered tool requests. N24.csv gives the coded route and outcome across seeds for the worked example.
* split_effects.py computes component_swaps.csv (Table S3). Base retains both decisions of the first method. Target only and prerequisite only use one decision from the second method. Both replaces both decisions. Dual counts families with both eligible wordings correct. Full adds three required withholdings. A fractional count is a mean across seeds. Other endpoints include counts of release errors and illustrative costs. These combinations use stored model choices.
* construction_changes.csv gives the mean change in passing families by template. In template_tests.csv (Table S4), change_pp is the difference in percentage points and block_sign_p_unadjusted is the two-sided sign-flip probability with one common sign per template. Reference and transfer have eight and four groups, respectively. This exploratory analysis does not replace the primary multiplicity adjustment.

## Limits and provenance

The reference documentation applies within its own folder. The authored transfer and period texts have been added for this extension. Original meter readings, site workbooks, audit reports, underlying model weights, adapter tensors, training data, and local machine paths are excluded. Fixed decisions support statistical replay and the coded checks. Raw measurements, neural forward passes, measured latency, and benchmark provenance cannot be reconstructed from this archive alone. Source references are listed in the paper. No additional reuse licence is assigned by this release. The source works and third-party dependencies retain their existing terms.
