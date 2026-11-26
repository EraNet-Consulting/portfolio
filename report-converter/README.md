# Report Converter

Reads a folder of daily report PDFs and builds one master workbook with a tab per report type.
The output is the layout the `site-health` demo reads.

```
pip install -r requirements.txt
python make_sample_pdfs.py     # writes fake report PDFs to sample_pdfs/
python convert.py              # sample_pdfs/ -> output/master.xlsx
python convert.py <pdf_folder> <master.xlsx>

# then, to see the result in the dashboard:
DEMO_XLSX=../report-converter/output/master.xlsx python ../site-health/app.py
```

- Re-running is safe: rows already in the master are skipped.
- PDFs it can't read are listed at the end and the exit code is 1.
- Fault severity isn't on the PDFs. It comes from the `SEVERITY` table at the top of `convert.py`; edit it to suit.
- Every name, code and report in the samples is generated.
