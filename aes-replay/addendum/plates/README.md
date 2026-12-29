# Rebuilding the ten revised PEC-ChillerAgent figures

The scripts in this directory reproduce the revised Figures 1–10 from the decision replay tables. The earlier plotting scripts at the repository root reproduce the earlier layouts. Use the version here when checking the revised figures.

## Run from the aes-replay directory

Use a clean, writable output directory and keep Python assertions enabled. For a reference environment use CPython 3.13.9 with the versions in this directory's requirements file. The reference machine used Windows, FreeType 2.13.3, Arial and Times New Roman. Fonts are not distributed here.

    python -m pip install -r addendum/plates/requirements.txt
    python -B -X utf8 addendum/plates/rebuild.py --output revised_figures --jobs 2

The output directory must be new or empty. If this directory has been moved outside the repository, pass the path to the checkout's aes-replay directory via --data. The default is one rendering process. No network, model weights, accelerator, manuscript or existing image files are needed for rendering. The ten figNN.py scripts run separately. art.py provides the geometry for Figures 1, 2 and 7.

## Verification

The run writes Fig01 through Fig10 in PNG, PDF and SVG formats plus observed.csv. Each plot is 165 mm wide with a 600 dpi PNG. The individual PDFs and SVGs exclude captions and page numbers. expected.csv records SHA-256 hashes of the three original files for each figure, the PNG dimensions in pixels and the hash of the uncompressed RGBA pixel sequence in row order. The reference run reproduced all 30 files byte for byte. The script reports any differences, including file-level differences with the same pixel content. Differences in PNG dimensions or pixels cause a nonzero exit. Fonts, PDF backends, rasterization and compression libraries can change these hashes across machines.

## Data mapping

Names below refer to existing files in aes-replay. Tabular file names omit the .csv suffix.

| Figure | Source |
|---|---|
| 1 | inputs/reference_orders.json, reference/decisions, reference/derived/retrieval, plot_data/N24 and plot_data/tool_bank |
| 2 | study_design.json, plot_data/history and plot_data/training_budget |
| 3 | plot_data/bench, plot_data/tool_bank, plot_data/execution_checks and reference/derived/retrieval |
| 4 | reference/summary and reference/means |
| 5 | reference/families, reference/summary, reference/means and transfer/means |
| 6 | reference/primary, plot_data/record_sensitivity and reference/derived/seed_results |
| 7 | reference/verifier_summary, plot_data/N24, plot_data/tool_bank and study_design.json |
| 8 | reference/wall, reference/wall_samples, reference/cpu_samples and reference/cpu_summary |
| 9 | reference/derived/paired_diagnostics and reference/derived/components |
| 10 | reference/primary, transfer/primary, component_swaps, templates, transfer/decisions and template_tests |

For Figure 1 the code checks the N24 order, selected class, evidence path, deferral reason and heat-rejection value against the replay records. The three condenser-water labels in panel d are included at their displayed precision of three decimals. They match the displayed heat rejection to 0.1 kW. The interval diagram is schematic. These labels cannot verify the source instruments or reconstruct unrounded measurements. The matrix symbols in Figure 2 indicate dimensions and workflow. The charts use stored results, including the reported pointwise intervals. Rebuilding them does not repeat inference, training or interval estimation.
