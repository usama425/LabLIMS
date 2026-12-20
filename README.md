<div align="center">

<img src="lab_lims/public/images/lablims-logo.svg" width="72" alt="LabLIMS logo">

# LabLIMS

**A laboratory information system on Frappe**

Orders & Accessioning · Barcoded Samples & Chain of Custody · Reference Ranges & Flags · Calculated Results · Delta & Critical Values · Two-Step Sign-off · Worklists & Instrument Import · Westgard QC & Levey-Jennings · Instruments & Reagents · Turnaround Tracking · Report Portal

![Frappe](https://img.shields.io/badge/Frappe-v14%20%7C%20v15%20%7C%20v16-0089FF?logo=frappe&logoColor=white)
![ERPNext](https://img.shields.io/badge/ERPNext-optional-2F9E44)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

</div>

---

LabLIMS runs a diagnostic or testing laboratory, from the request to the signed report.

- **Orders**: reception registers the patient and the tests ordered. LabLIMS prices the order (with client discounts) and creates one **barcoded sample per specimen type**, with tube labels ready to print.
- **Receipt**: scanning a sample at reception records its **condition**.
  - An unacceptable specimen (haemolysed, clotted, insufficient…) is rejected and a new one is requested.
  - An acceptable one opens a **result** for each test and starts the **turnaround clock**, which runs faster for Urgent and STAT orders.
  - Every move is written to the sample's **chain of custody**.
- **The bench**: technicians enter results on the **Bench** or import them from an **instrument file**. LabLIMS then:
  - picks the **reference range** for the patient's sex and age, and flags low, high, critical and abnormal values
  - works out **calculated analytes** (e.g. LDL) with a safe formula engine
  - compares each value with the patient's **previous result**
- **Sign-off**:
  - Critical values alert the pathologists, and the call to the requester must be recorded before release.
  - Results are **verified** by a technician, which is blocked if that day's **QC** for the analyte was rejected, unless an override reason is given.
  - They are then **authorised** by a different person.
  - Authorised results cannot be edited, only **amended** with a reason, and the report is re-issued.
- **Quality**: QC runs are judged against the **Westgard rules** and shown on a **Levey-Jennings chart**. Instruments keep their calibration dates from maintenance logs, and reagent lots track expiry after opening and their stock.
- **Reports**: reports go to patients and clients by email, with a private **portal link** and a PDF. With ERPNext installed, reported orders for clients become draft Sales Invoices.

## Table of contents

- [Features](#features)
- [Modules and DocTypes](#modules-and-doctypes)
- [Installation](#installation)
- [Getting started](#getting-started)
- [Sample and result life cycle](#sample-and-result-life-cycle)
- [Reference ranges and flags](#reference-ranges-and-flags)
- [Calculated analytes](#calculated-analytes)
- [Quality control](#quality-control)
- [Turnaround](#turnaround)
- [Instrument result files](#instrument-result-files)
- [Roles](#roles)
- [Reports, pages and print formats](#reports-pages-and-print-formats)
- [Automation](#automation)
- [Demo data](#demo-data)
- [Running tests](#running-tests)
- [Project structure](#project-structure)
- [License](#license)

## Features

### Setup
- **Departments**, and **specimen types** with container, tube colour, volume, storage and **stability hours**.
- **Analytes**:
  - code, name, department, unit and decimals
  - result types: numeric, text, option list or **calculated** (a formula)
  - method, instrument code, limit of detection and delta-check limit
  - **reference ranges** by sex and age band, with normal, critical and normal-text values
- **Tests and panels**: the analytes, specimen type, price, turnaround hours, method and patient preparation. A calculated analyte needs its inputs on the same test.
- **Instruments** with status (Active, Down, Calibration Due, Retired) and calibration interval.
- **Clients** (doctors, clinics, hospitals, companies) with a discount and whether reports are emailed to them.

### Samples
- **Patients** with sex, birth date, contact details and ID, and a **trend chart** of any analyte over time.
- **Orders**: patient, client, referring doctor, priority (Routine, Urgent, STAT), clinical notes and fasting. They carry tests with prices, discount, total, payment and balance, and the status Ordered, Collected, In Progress, Partly Reported, Reported or Cancelled.
- **Samples**:
  - an accession number of prefix + date + running number + a **Luhn check digit**, which catches mistyped numbers
  - collection, with the stability deadline worked out
  - **receipt** with the specimen condition: rejection with automatic **recollection**, or results opened for every test
  - **aliquots**, storage with a retention date, moves and disposal
  - the **chain of custody**, printable
- **Sample Reception** page: receive by scanner or camera and set the condition before scanning a bad specimen.

### Testing
- **Results**:
  - one per test, with a row per analyte: value, unit, flag, reference, previous value and change
  - abnormal and critical markers, interpretation comments
  - sign-off: entered, verified and authorised, each with who and when
- **Entry** checks mandatory analytes, numbers and option lists. It notes values below the detection limit and specimens tested after their stability window.
- **Critical values** alert pathologists and managers and email the client. Authorisation waits until the call (to whom, when) is recorded.
- **Verification** is blocked after a rejected QC run on the same instrument that day. An override needs a reason, which is kept on the result.
- **Authorisation** must be by someone other than the verifier (setting). Optionally, all-normal results are authorised on verification.
- **Amendments** reopen an authorised result with a reason and count, and the report is sent again marked as amended.
- **Rejection** (e.g. interference) requests a new sample.
- **Worklists** by department, instrument and test, filled with waiting results. An **instrument CSV** fills their values, and the worklist can be printed.
- **Bench** page: results in priority and due order with inline entry, flags, ranges, previous values and deltas, critical call records, and verification or authorisation of many results at once.

### Quality
- **QC materials**: analyte, level, lot, expiry, instrument, target mean and SD.
- **QC runs**: the z-score, the **Westgard** violations and a status of Accepted, Warning or Rejected. A rejected run alerts the technicians.
- **QC Chart** page: a **Levey-Jennings** chart with ±1/2/3 SD lines, run statistics (n, mean, SD, CV), bias against the target and the runs that broke a rule.
- **Maintenance logs** (calibration, preventive maintenance, repair, verification) keep the instrument's last and next calibration. A failed check marks the instrument *Down*.
- **Reagent lots**: expiry, and a shorter *use-by* once opened, plus quantity and reorder level. The status is Unopened, In Use, Expired or Finished.

## Modules and DocTypes

22 DocTypes in 4 modules, all prefixed **LIMS**.

| Module | DocTypes |
|---|---|
| **LIMS Setup** | LabLIMS Settings, LIMS Department, LIMS Specimen Type, LIMS Analyte (+ Reference Range), LIMS Test (+ Test Analyte), LIMS Instrument, LIMS Client |
| **LIMS Samples** | LIMS Patient, LIMS Order (+ Order Test), LIMS Sample (+ Custody Event) |
| **LIMS Testing** | LIMS Result (+ Result Value), LIMS Worklist (+ Worklist Item) |
| **LIMS Quality** | LIMS QC Material, LIMS QC Run, LIMS Maintenance Log, LIMS Reagent Lot |

## Installation

| Branch | Frappe | Python |
|---|---|---|
| [`version-16`](https://github.com/usama425/LabLIMS/tree/version-16) | v16 | 3.14 |
| [`version-15`](https://github.com/usama425/LabLIMS/tree/version-15) | v15 | 3.10 or newer |
| [`version-14`](https://github.com/usama425/LabLIMS/tree/version-14) | v14 | 3.10 or newer |

```bash
cd ~/frappe-bench
bench get-app https://github.com/usama425/LabLIMS --branch version-16   # or version-15 / version-14

bench --site your-site.local install-app lab_lims
bench --site your-site.local migrate
```

On install, LabLIMS adds:
- **Roles**: LIMS Manager, LIMS Receptionist, LIMS Technician and LIMS Pathologist.
- **Five departments**: Haematology, Clinical Chemistry, Immunology, Microbiology and Urinalysis.
- **Six specimen types**: EDTA blood, serum, fluoride plasma, citrate plasma, urine and swab, each with its stability.
- **With ERPNext installed**: a company and laboratory item in settings, a customer on clients and a Sales Invoice link on orders.

Barcodes are drawn by LabLIMS itself (Code 128). There are no other dependencies.

## Getting started

1. In **LabLIMS Settings**, set the lab name, accreditation, accession prefix, sign-off rules and report footer.
2. Check the **departments** and **specimen types**, and add **analytes** with their reference ranges.
3. Build **tests** from the analytes, with prices and turnaround times.
4. Add **instruments**, **QC materials** and **reagent lots**.
5. Reception creates **orders** and prints tube labels, then receives samples on **Sample Reception**. Technicians work on the **Bench** and pathologists authorise there too.

## Sample and result life cycle

```
Sample:  Awaiting Collection ─▶ Collected ─receive─▶ Received ─▶ Stored ─▶ Disposed
                                      └─ unacceptable ─▶ Rejected (a new sample is requested)

Result:  Pending ─enter─▶ Entered ─verify (QC)─▶ Verified ─authorise (second person)─▶ Authorised
                                                                        └─ amend ─▶ Amended ─▶ … ─▶ Authorised
```

The order is *Reported* when every test is authorised. The report is then emailed with the portal link.

## Reference ranges and flags

- **Choosing a range**: a range for the patient's sex beats one for *Any*, and the narrowest matching age band wins. This is how newborn and paediatric ranges are handled.
- **Numeric results**:
  - **LL** below the critical low, **L** below the low
  - **H** above the high, **HH** above the critical high
  - **N** otherwise
  - Values written as `<0.5` or `>100` count as their limit.
- **Text and option results**: **A** (abnormal) unless the value is one of the range's normal texts (e.g. *Negative, Nil*).
- **Delta check**: when the change from the patient's last authorised value is more than the analyte's limit, the change % is shown.
- **Range limits** are stored as text, so an empty limit really means *no limit*.

## Calculated analytes

A formula uses analyte codes in braces, arithmetic, and `sqrt`, `log10`, `ln`, `abs`, `min`, `max` and `round`:

```
LDL     {CHOL} - {HDL} - {TG} / 5
NONHDL  {CHOL} - {HDL}
```

- Formulas are parsed into a syntax tree and only these operations are allowed. Nothing else can run.
- Calculations that use other calculations are worked out in the right order, and loops are refused.
- A missing input or a division by zero leaves the value empty.

## Quality control

Each run gets a z-score against the material's target, and the newest run is checked with the run before it:

| Rule | Meaning | Effect |
|---|---|---|
| 1-2s | one value beyond 2 SD | warning |
| 1-3s | one value beyond 3 SD | **reject** |
| 2-2s | two in a row beyond 2 SD on the same side | **reject** |
| R-4s | two in a row beyond 2 SD on opposite sides | **reject** |
| 4-1s | four in a row beyond 1 SD on the same side | **reject** |
| 10x | ten in a row on the same side of the mean | **reject** |

When a run is rejected, results of that analyte on that instrument cannot be verified that day without a recorded override.

## Turnaround

The clock starts when the order's first sample is received. The test's turnaround applies in full for Routine orders, at half for **Urgent** and at a quarter for **STAT** (capped at the STAT limit in settings, 1 hour by default).

| State | When |
|---|---|
| On Time | within the time, or reported in time |
| At Risk | past a set share of the time (80% by default) and not yet reported |
| Late | past the due time, or reported after it |

## Instrument result files

Attach a CSV to a worklist and press *Import Instrument Results*. Each line holds the sample, the analyte's instrument code (or its LabLIMS code) and the value:

```csv
sample,code,value
T26121200013,GLU,104
T26121200013,CHOL,212
```

Lines for samples not on the worklist, or with unknown codes, are skipped and listed in the import log. Calculated analytes are worked out after the import.

## Roles

| Role | Can |
|---|---|
| LIMS Manager | everything: settings, catalogue, overrides |
| LIMS Receptionist | patients, clients, orders, collection and receipt |
| LIMS Technician | results, worklists, verification, QC, instruments, reagents, sample storage |
| LIMS Pathologist | authorisation and amendments, and reading everything |

## Reports, pages and print formats

**Pages**
- **Sample Reception**: scanning and specimen conditions.
- **Bench**: entering, verifying and authorising results.
- **QC Chart**: Levey-Jennings charts.
- **/lab-report/\<token\>** (public): the patient's or client's released results with a PDF download. The link carries a random token and only its hash is stored. Each email issues a fresh link.

**Reports**
| Report | Shows |
|---|---|
| LIMS TAT Analysis | per test and priority: median and 90th-percentile minutes from receipt to authorisation, and the share within target |
| LIMS Pending Work | results not yet authorised, by priority and due time, with hours waiting |
| LIMS Critical Values | every critical value, who was told and how many minutes it took |
| LIMS Sample Rejections | rejected specimens by reason and type, as a share of all receipts |
| LIMS Test Volume | tests ordered, reported and cancelled, with revenue after discounts |
| LIMS QC Summary | per QC material: runs, observed mean, SD, CV, bias, warnings and rejections |
| LIMS Reagent Expiry | lots expiring soon (counting stability after opening) or below their reorder level |

**Print formats**
- LIMS Lab Report: patient details, authorised results by department with flags and ranges, comments, sign-off and footer
- LIMS Sample Labels (all tubes of an order) and LIMS Sample Label: 50 × 25 mm with a Code 128 barcode
- LIMS Chain of Custody
- LIMS Worklist Sheet

**Workspace**: six number cards, four charts, shortcuts and links to every list and report. On Frappe v16, a dock with one sidebar per module.

## Automation

| Every | Job |
|---|---|
| Hour | refresh the At Risk and Late turnaround flags |
| Day | mark instruments due for calibration, expire reagent lots, and alert technicians and managers about calibrations due, reagents expiring or low on stock, and stored samples past their retention |

Settings has a *Run Scheduled Checks Now* button.

## Demo data

*LabLIMS Settings → Load Demo Data* creates:
- 14 analytes with reference ranges (including a calculated LDL and two urine option results) and six tests
- two instruments (one overdue for calibration), three QC materials with a month of runs (one rejected and corrected), and four reagent lots (one expiring, one low)
- three clients and ten patients
- ten days of orders taken through the real code from collection to authorised reports, including a haemolysed specimen that was recollected and a critical potassium with its call record
- today's work at every stage, from awaiting collection to waiting for authorisation, plus an open chemistry worklist

## Running tests

```bash
# pure logic: accession numbers, barcodes, ranges and flags, formulas, Westgard rules, turnaround
bench --site your-site.local run-tests --app lab_lims --module lab_lims.tests.test_calculations

# integration: samples, receipt and recollection, results and sign-off, critical values, QC blocks, reagents, portal, imports
bench --site your-site.local run-tests --app lab_lims --module lab_lims.tests.test_lab_lims
```

## Project structure

```
lab_lims/
├── api.py                  # bench, reception scans, QC chart, the report PDF, settings buttons
├── hooks.py · install.py · tasks.py
├── utils/
│   ├── accession.py        # accession numbers with Luhn check digits (pure)
│   ├── barcode.py          # Code 128 barcodes as SVG (pure)
│   ├── ranges.py           # range choice, flags, deltas, rounding (pure)
│   ├── formula.py          # safe calculated-analyte formulas (pure)
│   ├── westgard.py         # QC rules and statistics (pure)
│   ├── tat.py              # due times, TAT state, percentiles, stability (pure)
│   ├── samples.py · results.py · quality.py
│   ├── portal.py           # report links and released results
│   ├── labels.py           # barcodes and report data for print formats (jinja)
│   ├── erpnext.py          # optional Sales Invoices
│   └── notify.py · reports.py · demo.py · settings.py · roles.py
├── lims_setup/ lims_samples/ lims_testing/ lims_quality/
├── www/lab-report.html     # the report portal
├── templates/emails/       # report ready, critical value
└── tests/
```

## Contributing

Bug reports, ideas and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, code style and how to run the tests, and use the [issue forms](https://github.com/usama425/LabLIMS/issues/new/choose) to report a bug or request a feature.

Security problems should be reported privately as described in [SECURITY.md](SECURITY.md).

## License

MIT. See [license.txt](license.txt).
