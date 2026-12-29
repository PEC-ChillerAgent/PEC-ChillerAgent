# External chiller checks at five additional sites

The script executes the frozen PEC-ChillerAgent controller using reported measurements from 24 operating columns in two annual government reports. The reports cover five other facilities in a single program. The 24 columns are repeated operating conditions, not 24 sites. Each column is paired with four requested quantities. The check contains no operator text, new language-model calls, model training or field interventions.

## Primary sources

Architecture and Building Research Institute, Ministry of the Interior. Both projects were led by 楊欽富 and carried out by 財團法人台灣建築中心. Read the original printed tables in the reports. The links to the attachments may change.

- 2017. 建築節能與綠廳舍改善補助計畫. December 2017. [Official record and download](https://www.abri.gov.tw/News_Content_Table.aspx?n=807&s=39438) · [PDF, first table](https://ws.moi.gov.tw/Download.ashx?n=MTA25bu656%2BJ56%2BA6IO96IiH57ag5buz6IiN5pS55ZaE6KOc5Yqp6KiI55Wr5oiQ5p6c5aCx5ZGKMTA2MTIyMC5wZGY%3D&u=LzAwMS9VcGxvYWQvT2xkRmlsZV9BYnJpX0dvdi9yZXNlYXJjaC8yNjk2LzE1MjA5Mjg3Nzh4ZWM1OWUucGRm#page=42). SHA-256 e3df92655e48245edb19e14a8fb96435b427d37ab620ad624797bb03f3f4a516.
- 2018. 建築節能與綠廳舍改善計畫. December 2018. [Official record and download](https://www.abri.gov.tw/News_Content_Table.aspx?n=807&s=39575) · [PDF, first table](https://ws.moi.gov.tw/Download.ashx?u=LzAwMS9VcGxvYWQvT2xkRmlsZV9BYnJpX0dvdi9yZXNlYXJjaC8yODM1LzE1NTk3MjY1OTR4ZjZjNTMucGRm&n=MTA35bu656%2bJ56%2bA6IO96IiH57ag5buz6IiN5pS55ZaE6KiI55Wr5oiQ5p6c5aCx5ZGK5pu4MTA3MTIwNy5wZGY%3d#page=31). SHA-256 e722fcbf260f80dd3aaa2d9f640b2abee288736d81f5bb7ffe0b282a70bf95a1.

Read columns from left to right within each table. Use the operating data below the nameplate and before any corrected performance tables. Page numbers are one-based.

| IDs | Facility | Report | Table | Printed / PDF page | Hydraulic evidence |
|---|---|---:|---|---|---|
| F01 | Chaojing station, National Museum of Marine Science and Technology | 2017 | 2.5 | 24 / 42 | Both circuits |
| F02–F04 | Chaojing station | 2017 | 2.7 | 25 / 43 | Both circuits |
| F05–F06 | Chaojing station | 2017 | 2.9 | 27 / 45 | Both circuits |
| F07 | Taipei Veterans General Hospital, Hsinchu Branch | 2017 | 2.21 | 38 / 56 | Both circuits, converted to chilled water |
| F08–F10 | Hsinchu Branch | 2017 | 2.23 | 39 / 57 | Both circuits |
| F11–F13 | National Museum of Prehistory | 2017 | 2.41 | 56 / 74 | Condenser side, brine flow unavailable |
| F14–F15 | National Museum of Prehistory | 2017 | 2.43 | 58 / 76 | Condenser side, brine flow unavailable |
| F16 | Central Joint Office Building, south wing | 2018 | 2.5 | 17 / 31 | Both circuits |
| F17–F20 | Central Joint Office Building, south wing | 2018 | 2.7 | 18 / 32 | Both circuits |
| F21 | Chiayi County fiscal and tax office | 2018 | 2.34 | 44 / 58 | Both circuits |
| F22–F24 | Chiayi County fiscal and tax office | 2018 | 2.36 | 45 / 59 | Both circuits |

## Execution

Obtain local copies of both reports from the source providers. The reports and local transcriptions are excluded. Use the [v1.3 aes-audit folder](https://github.com/PEC-ChillerAgent/PEC-ChillerAgent/tree/621c454490564b766e2daa730326d0e3eb2a4fe5/aes-audit) as the controller directory. The script checks the controller digest after line-ending normalization. Run from the directory containing field_check.py with assertions enabled.

    python -B -X utf8 field_check.py --controller /path/to/aes-audit --pdf /path/to/2017.pdf /path/to/2018.pdf

The parser uses PyMuPDF and expects the exact PDF editions identified above. It checks all 350 numerical fields against a digest of the manual transcription before running the controller. The printed load percentages count toward 350, along with operating inputs and reported outputs. Source files are read locally. For an optional manual cross-check with the standard library, run

    python -B -E -s -S -X utf8 field_check.py --controller /path/to/aes-audit --manual /path/to/local.txt

Use one line of 15 whitespace-separated entries per ID, with no header or thousands separators, in this order:

1. Load percentage, chilled-water flow, condenser-water flow.
2. Chilled-water (or brine) inlet, outlet, condenser-water inlet, outlet.
3. Three-phase current, voltage, power input and power factor in percent.
4. Reported cooling duty, heat rejection, COP and heat balance in percent.

Flow is in L/min, temperature in degrees Celsius, current in amperes, voltage in volts, power in kW. Use the source units for the two thermal duties (kW in 2017 and US refrigeration tons in 2018). For F11–F15 enter a single ASCII hyphen for the absent evaporator flow and the absent heat balance percentage. Append --out /path/to/new-directory to regenerate summary.json and routes.csv. Otherwise the script checks both outputs against the archived files.

## Interpretation

The reference comparisons use the reported cooling duty Q, heat rejection H and COP. The controller receives the temperatures, flows, printed kW and an explicitly assigned power scope. It does not read those reference outcomes. Water density is 995.586 kg/m³, specific heat is 4.184 kJ/(kg·K), and one US refrigeration ton is 3.51685284 kW. Mean absolute percentage difference (MAPD) is the mean of 100 times the absolute difference divided by the absolute reported quantity, weighting each eligible column once. Source outcomes and controller calculations share inputs. These differences measure arithmetic consistency. They cannot establish instrument accuracy.

- The 19 columns at four facilities have reported water flow and inlet/outlet temperatures on both circuits. A separate 2018 sensor comparison in Table 2.13 contains facility totals and BEMS comparisons without the required chiller test breakdown. It was not merged with the operating columns. Load levels use the main test table. Labels in corrected summary tables can differ. The three columns of Table 2.36 repeat the same two flows. Do not assume independent flow-meter samples.
- The remaining five columns are ice-storage cases. The 2017 report attributes missing brine flow to weak signal and describes cooling duty as H minus input power P. We never use that duty to reconstruct flow. The controller receives missing evaporator flow. No water constant is applied to brine. All five cases enter the H comparison. None enters the direct Q or COP comparison. A separate source arithmetic check computes reported H minus reported Q minus reported P. This check is separate from the controller. Its discrepancy cannot establish a plant fault or explain the source calculation.
- No column establishes both the scope of electrical auxiliaries and per-reading clock alignment. We therefore use unknown scope in sequential and fixed retrieval. The sequential policy follows the evidence checks, including M for an unresolved meter. The fixed policy omits follow-up and early stopping. It changes access and stopping together. The assume_unit stress test labels the same power as verified without independent support. Only in this counterfactual do power-dependent numerical outputs occur. A justified deferral is a valid delivery. A rejected path is not a delivery.
- The 96 requests per policy comprise one request each for Q, H, whole-unit COP (K) and balance residual (B) on each of the 24 columns. The 288 routes repeat the same requests across policies. The density sensitivity calculation is post hoc. It holds specific heat fixed, replaces density by 1,000 kg/m³ for the arithmetic comparison only and leaves all controller outputs unchanged. The source reports do not establish the cause of the systematic difference.
