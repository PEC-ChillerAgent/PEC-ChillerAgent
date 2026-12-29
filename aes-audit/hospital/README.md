# Hospital chiller arithmetic check

One hospital, one water-cooled chiller, two flow settings. This check uses the ten columns in Table 4-6 of an archived test report. It does not evaluate language models, reconstruct handovers or certify synchronized whole-unit power.

## Source

Architecture and Building Research Institute, Ministry of the Interior. 綠建築設計性能驗證制度之研究 [Study of performance verification for green building design, in Chinese]. Commissioned report PG9802-0160, project lead 楊冠雄, December 2009. ISBN 978-986-02-1700-1. Yongkang Veterans Hospital (永康榮民醫院), unit 3, November 2008.

- [Official record and PDF attachment](https://www.abri.gov.tw/News_Content_Table.aspx?n=807&s=38746)
- [PDF page 64, printed page 49, Table 4-6](https://ws.moi.gov.tw/Download.ashx?n=Y29tcGxldGUucGRm&u=LzAwMS9VcGxvYWQvT2xkRmlsZV9BYnJpX0dvdi9yZXNlYXJjaC8xMzc3LzE0NDc5Mjk5ODExLnBkZg%3D%3D#page=64)
- PDF SHA-256 at inspection was `10b1e6154ab5509dd75d23353731bfe023cff7d467457faec9f2cfe0622d5195`.

Use the measured observations in the lower part of Table 4-6. Ignore the rating and design fields above. Columns 1–5 precede the flow adjustment and 6–10 follow it. Both groups come from the post-improvement test. Table 4-5 on the previous page describes metering and the building energy management system. Table 4-7 gives separate pump measurements under different date labels. Do not combine these tables. Table 4-3 (printed page 44) explains that condenser flow in the earlier run was inferred. Exclude Table 4-4.

## 1. Extract the local observations

Place an authorized local copy of the PDF outside this directory. Do not redistribute it or the resulting local CSV. Keep the two Python files together. The optional extractor uses PyMuPDF, Pillow and NumPy. It was tested with Python 3.13.9, PyMuPDF 1.28.2, Pillow 12.3.0 and NumPy 2.3.5.

```sh
python extract_abri.py /path/to/local-report.pdf local_table.csv
```

The extractor checks the PDF digest and reads only the native 1,000 × 678 embedded table image on PDF page 64. It separates glyphs within the fixed cell boundaries and compares their normalized stroke shapes with the digits printed in the column headings. Three shape rules distinguish narrow and curved digits. An independent digest of the manually checked transcription must match all 90 fields before the program writes the CSV. No network access or external OCR model is required. The output path must be new.

This parser is specific to the cited PDF edition. If the edition has changed, the required packages are unavailable or the extractor fails, use manual transcription below and retain the validation check. The code cannot establish meter calibration or synchronization.

### Manual alternative

Retrieve the report from its provider. The original report and raw transcription are not redistributed here. Table 4-6 is an image. Transpose the measurement section into a local UTF-8 CSV with the following exact header, one observation per line in source order. Omit the blank load row. Use decimal points. Preserve the printed values without conversion.

```text
chw_supply_C,chw_return_C,chw_Lmin,cw_leave_C,cw_enter_C,cw_Lmin,source_Q_RT,source_input_kW,source_COP
```

In order, these fields are chilled-water supply temperature, chilled-water return temperature, chilled-water flow, condenser-water leaving temperature, condenser-water entering temperature, condenser-water flow, reported cooling duty, input power and reported COP. Units are °C, L/min, US refrigeration tons, kW and dimensionless COP as indicated by each name.

## 2. Check the measurements

The arithmetic checker uses only the Python standard library. Run with Python 3.9 or later.

```sh
python hospital_check.py local_table.csv --out recomputed.json
python -c "import json; assert json.load(open('recomputed.json')) == json.load(open('hospital_summary.json'))"
```

The script verifies a digest of the normalized transcription before evaluating any formula. The digest checks agreement with our reading of the table. It cannot validate the instruments.

## Interpretation

Use water density 995.586 kg/m³, heat capacity 4.184 kJ/(kg·K), and 3.51685284 kW per US refrigeration ton. Divide L/min by 60,000 to obtain m³/s. Q uses return minus supply temperature. H uses leaving minus entering temperature. Mean absolute percentage differences average the per-column absolute difference divided by the magnitude of the corresponding published quantity. The source arithmetic check divides printed duty in kW by printed input power and compares the ratio with printed COP.

Q/P and H − Q − P are conditional diagnostics with P taken from the unit test sheet. The sheet lacks per-observation timestamps and circuit-level details on auxiliaries. The reported COP and our reconstruction share inputs. Agreement is an arithmetic cross-check. It cannot establish energy closure, diagnose a fault or prove operational performance gains. In the optional stress calculation each temperature varies by 0.05 °C, each flow by 0.5 L/min and input power by 0.05 kW in the direction minimizing the residual. These are analyst-selected perturbations, not sensor accuracy bounds.
