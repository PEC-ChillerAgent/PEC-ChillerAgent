# Supplemental engineering calculations

Both scripts are optional, read the cited source files directly and write aggregates only. Obtain the original files separately. Their SHA-256 values are checked against the study copies before extraction. A different copy or a re-exported PDF can have another hash. Inspect any discrepancy before comparing results. No language-model call, site deployment, handover evaluation or sensor calibration is performed.

## Power timing at the test bench

Use Python 3.13 with xlrd 2.0.2 and the ASHRAE RP-1043 normal-operation workbook.

    python -B addendum/timing_sensitivity.py /path/to/normal.xls --out results

The script verifies the two-minute sample series against every twelfth record of the full series. It identifies each of the 27 steady-state rows by a unique consecutive five-record average of four temperatures, two flows and the power channel. It checks all 65 non-index columns to an absolute tolerance of 0.000001 in the stored units. From 433 records it excludes all 135 source rows and eight further records failing the joint criterion of Unit Status = 20 and Active Fault = 0. This criterion matches the steady-state sheet. The remaining 290 records form 28 contiguous runs. They come from the same bench and test sequence as the main analysis.

Water-side heat rates use the difference between the displayed inlet and outlet temperatures, water density 995.586 kg/m³ and specific heat capacity 4.184 kJ/(kg K). A Fahrenheit temperature difference is multiplied by 5/9. One US gallon per minute is 0.22712470704 m³/h. The workbook kW column serves as chiller power by convention. No independent evidence of its physical boundary is implied. The arithmetic reference uses 3.51685284 kW per US refrigeration ton and the opposite sign for the workbook balance difference.

In each run, pair observations 1 and 2, then 3 and 4, and so on, leaving any last unpaired observation unused. For the earlier-power condition, combine water readings at the second time with power from the first time. Reverse this direction for the later-power condition. Compare each shifted result with the same water readings and power from their own row. Repeat the entire pairing from observation 2 within each run. No observation is shared across pairs for a given start and direction. The directions and starts reuse observations and must not be pooled. Dependence over time remains within the series.

For B = H − Q − P and COP = Q/P, use decimal arithmetic and compare unrounded absolute residuals. The output change counts use half-up rounding to 0.1 kW for B and 0.01 for COP. The overlap column counts smaller absolute residuals with a changed displayed B. The 144 pairs starting at the first observation cover 288 records. Earlier power reduced the absolute residual in 76 pairs, 69 of which also changed the displayed residual. A smaller apparent imbalance alone cannot establish a measurement time match. Transient storage can influence the balance. The mismatches are imposed deliberately and give no estimate of their frequency in service.

The output files are timing_pairs.csv and timing_workbook.json. This is an independent arithmetic implementation, separate from the coded policy replay.

## Water measurements in a worked example

Use Python 3.13 with PyMuPDF 1.28.2 and the [EEWH-GF manual](https://ws.moi.gov.tw/001/Upload/436/relfile/12414/218734/78a7afe1-7851-4118-96bd-3384c0b7e5df.pdf#page=64).

    python -B addendum/example_water.py /path/to/manual.pdf --out results

Architecture and Building Research Institute, Ministry of the Interior. Green Building Evaluation Manual for Factory (EEWH-GF). 2015 edition. New Taipei City, August 2014. Appendix 4, pp. 48, 53–55 (PDF pp. 59, 64–66). ISBN 978-986-04-2016-6.

The appendix is a worked example with project identifiers removed. Its method and summary refer to CHU-2. The time series uses CH2. We use the 62 water observations as published and make no inference that the reported test average shares the interval covered by those observations. The printed 711 kW average cannot be assigned to individual ten-second readings. The summary reports no point-specific power, so the script computes neither pointwise COP nor pointwise residuals. The source had been used during earlier development. It cannot serve as a blinded new-site test.

The script extracts all rows directly from the source PDF. It multiplies L/min by 0.06 for m³/h and uses temperature differences in kelvin from the displayed Celsius readings. Compute absolute percentage differences against the reported capacity columns expressed in US refrigeration tons, using the same water properties and ton conversion as above. The printed differences disagree with subtraction of the displayed temperatures by 0.1 K in seven evaporator and three condenser records. Recalculation using the printed differences gives a sensitivity check. Output in example_water.json includes both calculations.
