# Reproducing the TG1 and TG2 water-side rates in Table 3

The cited inspection comes from Wang RZ (王仁忠), 臺北市工商業節能評估輔導技術服務說明, Taipei, 12 April 2013, slide 43. The original host returned HTTP 404 on 29 December 2026. We retained the bibliographic reference.

A second publication of these observations is available in [Lin WX (林文祥), 能源管理系統應用實務簡介](https://www.slideshare.net/slideshow/04-7953701/7953701), Taiwan Green Productivity Foundation, slide 38, handout page 19 of 47, posted 13 May 2011. Select the lower panel for 10–11 June 2008. The upper panel gives nominal values. The public page was accessed on 29 December 2026. Its 14 relevant fields agree with the archived readings for CH-1 (TG1) and CH-2 (TG2).

The two publications describe the same measurements. They count as two records in total. Neither publication establishes synchronized whole-unit input power. The listed electrical power belongs to the compressor section. No whole-unit COP or heat balance is calculated.

## Offline check

Run `python verify_ref26.py` in this directory with Python 3.9 or later. It recomputes Q and H in kW using the converted flow rates and temperature differences in Source_26.json. No packages or network connection are required.

| ID | Chilled-water flow (m³/h) | Condenser-water flow (m³/h) | Chilled-water drop (K) | Condenser-water rise (K) | Q (kW) | H (kW) |
|---|---:|---:|---:|---:|---:|---:|
| TG1 | 466.80 | 538.98 | 3.25 | 3.53 | 1755.42 | 2201.48 |
| TG2 | 458.40 | 559.20 | 4.95 | 4.77 | 2625.53 | 3086.41 |

Multiply L/min by 0.06 to obtain m³/h. Subtract outlet from inlet on the chilled-water side and inlet from outlet on the condenser side. On each side, Eq. (1) gives the heat rate as 995.586 × 4.184 × flow × temperature difference / 3600. Round to 0.01 kW only for comparison with Table 3.

## Optional source check

Save the public handout's HTML locally as UTF-8, including the text transcript. Run `python verify_ref26.py --source-html saved.html`. This command extracts the inspection fields, checks the converted flows, temperature differences and compressor powers, and compares all four heat rates with Table 3. If the host changes its layout, compare the readings manually on slide 38. This package contains no copies of either presentation.
