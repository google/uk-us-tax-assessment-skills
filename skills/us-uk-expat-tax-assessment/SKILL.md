---
name: us-uk-expat-tax-assessment
description: >-
  Calculates and reconciles US Federal income tax (IRS Form 1040) and UK-US
  cross-border tax obligations for US citizens and Green Card holders in the UK.
  Computes calendar-year (1 Jan-31 Dec) UK wages and RSU vests in USD, trailing
  US Form W-2 workday apportionment, multi-account Form 1099 income, Form 1116
  Foreign Tax Credit baskets (General, Passive, Treaty Re-Sourced) with Regular
  and AMT 10-year carryforwards, Form 2555 FEIE comparisons (Backdoor Roth IRA
  Form 8606 and Schedule 8812 ACTC), Form 8949 USD specific-lot gains with
  cross-account Wash Sales and HMRC Reporting Fund checks, Form 8960 3.8% NIIT,
  Form 8959 0.9% Medicare tax, Form 1040-ES payments and Form 2210 safe
  harbours, Schedule E UK rental property (30-year ADS depreciation and Section
  988 FX), Treaty Art. 18 pensions, and FBAR/FATCA/PFIC thresholds. Use when a
  US person in the UK reconciles US 1040 taxes or dual US-UK compensation. Don't
  use for UK-only HMRC returns (use uk-tax-assessment) or regulated CPA advice.
metadata:
  icon: 🗽
---

# US-UK Expat Tax Assessment Skill (`us-uk-expat-tax-assessment`)

> [!IMPORTANT] **Educational & Analytical Scope**: This skill provides
> deterministic cross-border US-UK tax reconciliation arithmetic and IRS form
> mapping based on the Internal Revenue Code (`IRC`) and the 2001 UK-US Income
> Tax Treaty. Cross-border filings carry severe statutory penalties for omitted
> foreign information returns (starting at `\$10,000` per form for `Form 8938`,
> `Form 8621`, `Form 3520`, or `FinCEN Form 114`). It does not constitute
> regulated US CPA, IRS Enrolled Agent, UK tax, or legal advice.

## Why Deterministic Execution Matters

A naive port of UK Self Assessment (`uk-tax-assessment`) to US Federal `Form
1040` filings produces materially wrong IRS figures because of six structural
divergences between HMRC and the IRS:

1.  **Calendar Year (`1 Jan - 31 Dec`) vs. UK Fiscal Year (`6 Apr - 5 Apr`)**: A
    UK `P60` cannot be used as `Form 1040` Line 1a wages. You must slice **12
    monthly UK payslips (January through December)** plus any late-April RSU
    adjustment payslip, apportion pre-transfer US RSU vests on trailing **US
    `Form W-2`s** via `employer equity workday apportionment statement` workdays, and add back non-US
    `UK payroll giving scheme` salary-sacrifice charitable deductions.
2.  **`Form 1116` Basket Isolation & Dual Regular vs. AMT Carryforwards**:
    Excess UK PAYE taxes in the **General Category** basket cannot offset US tax
    on **Passive Category** or **Treaty Re-Sourced** income, and taxpayers must
    track parallel **Regular `Form 1116`** and **AMT `Form 1116` (`Form 6251`)**
    10-year carryforward ledgers.
3.  **`Form 8960` (`3.8%` NIIT) & `Form 8959` (`0.9%` Additional Medicare Tax)
    Blind Spots**: Under `IRC Section 1411`, UK Foreign Tax Credits **cannot**
    offset the `3.8%` Net Investment Income Tax once `MAGI` exceeds `\$200,000`
    (`Single`/`MFS`) or `\$250,000` (`MFJ`), nor the `0.9%` Additional Medicare
    Tax on trailing US `W-2` wages. These must be reconciled against quarterly
    **`Form 1040-ES` estimated tax payments** and **`Form 2210` safe harbours**.
4.  **Divergent Capital Gains Basis (`Form 8949` USD Lots vs. UK `Section 104`
    GBP Pool)**: The IRS tracks individual acquisition lots in USD (`FIFO` or
    `Specific ID`) with **61-day `IRC Section 1091` Wash Sales** on losses
    across all accounts (including external US `1099-B` brokerages and Morgan
    Stanley RSU vests), whereas HMRC pools shares in GBP under `TCGA 1992`.
5.  **`Schedule E` Mandatory 30-Year `ADS` Depreciation & `Section 988` FX**:
    Unlike UK `SA105` (`Section 24` 20% credit), US `Schedule E` deducts 100% of
    residential mortgage interest, requires mandatory **30-year straight-line
    `ADS` depreciation** (`IRC Section 168(g)`), and taxes GBP mortgage
    principal refinancing gains in USD under **`IRC Section 988`**.
6.  **UK Tax-Wrapper & Treaty Asymmetries**: UK ISAs and Junior ISAs (`JISA`)
    are fully taxable in the US and trigger punitive **`PFIC` (`Form 8621`)**
    rules if holding non-US ETFs/OEICs; conversely, US ETFs without **HMRC
    Reporting Fund status** are taxed in the UK at up to `45%` as Offshore
    Income Gains (`OIG`).

Always execute the bundled deterministic calculator rather than computing USD FX
conversions, `Form 1116` baskets, or `Form 8949` lot matching in prose.

--------------------------------------------------------------------------------

## Core Guardrails (Six Non-Negotiable Rules)

1.  **Never Use a UK `P60` Directly as `Form 1040` Calendar-Year Wages**: Always
    sum the 12 monthly UK payslips (`Jan-Dec`), late-April RSU adjustment
    payslips, and trailing US `Form W-2` wages, converting GBP to USD using spot
    rates on vest/bonus dates and IRS annual average or monthly rates for base
    salary.
2.  **Never Perform Free-Form LLM Arithmetic**: Always run
    `python3 skills/us-uk-expat-tax-assessment/scripts/us_uk_expat_tax_calculator.py`
    to compute USD conversions, `Form 1116` Regular and AMT baskets, `Form 8949`
    lot matching, `Schedule E` 30-year `ADS` depreciation, `Form 8960` NIIT, and
    `Form 1040-ES` net cash balance due.
3.  **Never Offset `3.8%` NIIT (`Form 8960`) or `0.9%` Additional Medicare Tax
    (`Form 8959`) with Foreign Tax Credits (`Form 1116`)**: Compute `Form 8960`
    and `Form 8959` as standalone US liabilities, credit quarterly `Form
    1040-ES` payments and prior-year overpayments (`Form 1040` Line 26), and
    evaluate `Form 2210` safe harbours (`100%`/`110%` of prior-year tax or `90%`
    of current-year tax).
4.  **Never Mix `Form 1116` Baskets or Conflate Regular and AMT Carryforwards**:
    Keep **General Category**, **Passive Category**, and **Treaty Re-Sourced**
    baskets strictly separated, and track both **Regular `Form 1116`** and **AMT
    `Form 1116` (`Form 6251`)** 10-year carryforward ledgers.
5.  **Never Apply UK `Section 104` Share Pooling to US `Form 8949`**: Track each
    lot's USD acquisition cost basis and holding period (`Short-Term <= 1 year`
    vs. `Long-Term > 1 year`), apply `IRC Section 1091` 30-day Wash Sale rules
    across all accounts, and verify **HMRC Reporting Fund status** on US ETFs.
6.  **Human-in-the-Loop (HITL) Governance & Privacy**: Never write to external
    documents, spreadsheets, or email drafts without staging the exact payload
    and obtaining explicit user confirmation. Redact
    `SSN`, `ITIN`, `NINO`, and full bank/brokerage account numbers (retain at
    most the last 4 digits).

--------------------------------------------------------------------------------

## Workflow

### Step 1: Collect & Batch-Extract Calendar-Year (`1 Jan - 31 Dec`) Source Documents

When the user provides a local folder or batch of PDFs/CSVs, **batch-extract**
the structured `--input_json` payload directly from their raw statements rather
than asking them to type totals by hand (e.g., 12 monthly UK payslips,
late-April RSU payslip, US `Form W-2`, brokerage statements, and `1099` PDFs):

1.  **UK Payslips (`Jan-Dec`), Late-April RSU Payslip & Trailing US `Form W-2` /
    `employer equity workday apportionment statement`**: Batch-read all 12 monthly UK payslip PDFs and the
    late-April RSU adjustment payslip into `monthly_uk_payslips`, extract any
    trailing US `Form W-2` and `employer equity workday apportionment statement` workday apportionment for
    US-to-UK transfers, and extract any `UK payroll giving scheme` UK salary-sacrifice charitable
    donations (added back to US gross wages unless donated via a dual-qualified
    US/UK charity). UK National Insurance (`NIC`) is exempt from US FICA under
    the US-UK Totalization Agreement and is **not** creditable on `Form 1116`.
2.  **UK Self Assessment Return (`SA100`/`SA109`) & US Estimated Tax Payments
    (`Form 1040-ES`)**: Confirm whether the taxpayer files on the **UK Arising
    Basis** or the **4-Year `FIG` / Remittance Basis** (`SA109`), check UK
    balancing payment dates (`Paid` vs. `Accrued` election on `Form 1116`), and
    collect quarterly US `Form 1040-ES` payments (`Q1-Q4`), prior-year `Form
    1040` overpayment credits, and `Form 4868` extension payments.
3.  **Morgan Stanley Equity Statements & External US Account `1099`s**: Parse
    Morgan Stanley / Charles Schwab `1099-B`, `1099-DIV`, `Releases Report`, and
    `Withdrawals Report` PDFs/CSVs into `equity_lots` and `equity_disposals`,
    plus consolidated `1099` packs (`1099-INT`, `1099-DIV`, `1099-B`, `1099-R`
    for `401(k)`/`IRA` distributions or Backdoor Roth IRA `Form 8606`
    conversions, `1099-MISC`, `1099-OID`, and `Schedule K-1`) from all external
    US brokerage, bank, and retirement accounts.
4.  **UK Rental Property Ledger (`Jan-Dec`)**: Extract gross rent, itemised
    repairs vs. capital improvements, 100% of residential mortgage interest
    paid, original building purchase price, and historical USD/GBP FX rate on
    acquisition date (plus any GBP mortgage refinancing principal payoff data
    for `IRC Section 988`).
5.  **Foreign Account Maximum Balances (`1 Jan - 31 Dec`)**: Batch-scan 12
    months of UK bank, ISA, Junior ISA (`JISA`), workplace pension (`UK Workplace Pension`),
    and SIPP statements into `foreign_accounts` to identify each account's
    intra-year peak GBP balance (and peak date) plus 31 December balance.
6.  **Prior-Year US Tax Return (`Form 1040`, Regular & AMT `Form 1116` Carryover
    Schedules, `Form 6251`, `Form 8606`, `Form 4562`)**: Import Regular and AMT
    10-year FTC carryforwards, prior nondeductible IRA basis, accumulated
    `Schedule E` depreciation, and prior-year total US tax for `Form 2210`.

### Step 2: Apply Official IRS & Treasury Foreign Exchange (`FX`) Rates

-   **Spot USD/GBP Rate (`IRC Section 986(a)`)**: Use the exact vest date, trade
    date, dividend payment date, and UK tax withholding/payment date spot rates.
-   **IRS Yearly Average Rate**: Acceptable for uniform monthly salary and
    ongoing rental income/expenses.
-   **31 December US Treasury Reporting Rate**: Mandatory for `FinCEN Form 114`
    (`FBAR`) and `Form 8938` (`FATCA`) balance conversions.

### Step 3: Run the Deterministic Calculator

Execute the calculator via `python3`:

```bash
python3 skills/us-uk-expat-tax-assessment/scripts/us_uk_expat_tax_calculator.py \
  --tax_year=2025 \
  --filing_status=single \
  --uk_gross_wages_usd=220000 \
  --trailing_us_w2_wages_usd=30000 \
  --uk_payroll_giving_non_us_charity_addback_usd=2000 \
  --uk_employee_pension_usd=15000 \
  --uk_employer_pension_usd=15400 \
  --uk_paye_tax_paid_usd=95000 \
  --us_dividends_qualified_usd=4000 \
  --external_1099_int_usd=1500 \
  --external_1099_div_usd=2500 \
  --uk_tax_on_dividends_usd=2200 \
  --short_term_cap_gains_usd=3000 \
  --long_term_cap_gains_usd=20000 \
  --uk_cgt_paid_usd=4800 \
  --regular_ftc_carryforward_general_usd=18000 \
  --amt_ftc_carryforward_general_usd=14500 \
  --us_estimated_tax_paid_usd=1200 \
  --prior_year_overpayment_applied_usd=300 \
  --sch_e_gross_rent_usd=24000 \
  --sch_e_mortgage_interest_usd=9000 \
  --sch_e_other_expenses_usd=4000 \
  --sch_e_building_basis_usd=450000 \
  --fbar_max_aggregate_usd=85000 \
  --output_format=markdown
```

For full multi-lot `Form 8949` matching, cross-account Wash Sale detection,
12-month UK payslip slicing, per-account `foreign_accounts` FBAR/FATCA auditing,
and exporting a software-ready `Form 8949` `.csv` file (for TurboTax, OLT, or
TaxAct bulk import), pass `--input_json={path}` and `--export_8949_csv={path}`:

```bash
python3 skills/us-uk-expat-tax-assessment/scripts/us_uk_expat_tax_calculator.py \
  --input_json=/tmp/us_uk_expat_input.json \
  --export_8949_csv=/tmp/form_8949_import.csv \
  --output_format=markdown
```

### Step 4: Audit UK-US Treaty Positions, 3-Tier Risk Labels & Expat Traps

Evaluate and surface the following diagnostics from the calculator output,
explicitly tagging every rule with its 3-tier certainty label (`[STATUTORY]`,
`[TREATY ELECTION]`, or `[GREY AREA / CPA JUDGMENT]`):

1.  **UK Workplace Pension (`UK Workplace Pension`, `[TREATY ELECTION]` `Article 18`) vs. UK
    `SIPP` (`[GREY AREA / CPA JUDGMENT]`) & `UK payroll giving scheme` Add-Back
    (`[STATUTORY]`)**: Verify that employer/employee `UK Workplace Pension` contributions stay
    within `IRC Section 402(g)` (`\$23,500` in 2025; `\$24,500` in 2026) and
    `IRC Section 415(c)` (`\$70,000`), confirm non-US `UK payroll giving scheme` payroll
    deductions are added back to US wages, and flag the practitioner debate over
    whether a personal UK `SIPP` requires precautionary `Form 3520`/`3520-A`
    grantor trust filings or is reported solely as a treaty pension on `Form
    8938`/`FBAR`.
2.  **`ACME` & External `1099` Treaty Re-Sourcing (`[TREATY ELECTION]` `Article
    24`) vs. UK `FIG` Regime (`[STATUTORY]`)**: When taxed on the UK Arising
    Basis, isolate UK tax paid on US-source dividends and gains into the
    **Treaty Re-Sourced `Form 1116` basket**. When exempt in the UK under the
    4-Year `FIG` regime (`SA109`), confirm zero UK FTC is claimed on `Form 1116`
    and verify US ETFs hold **HMRC Reporting Fund status**.
3.  **`Form 8960` (`3.8%` NIIT), `Form 8959` (`0.9%` Medicare) & `Form 1040-ES`
    Safe-Harbour Check (`[STATUTORY]`)**: Show the exact out-of-pocket US tax
    surviving `Form 1116`, deduct `Form 1040-ES` and prior-year overpayment
    credits, and report whether `Form 2210` safe harbours are satisfied.
4.  **Backdoor Roth IRA (`Form 8606`), `Schedule 8812` (`ACTC`) & US `HSA`
    (`Form 8889`) (`[STATUTORY]`)**: Verify `Form 1116` (`FTC`) is used rather
    than full `Form 2555` (`FEIE`) when contributing to a Backdoor Roth IRA (to
    avoid the `6%` `Form 5329` excise penalty) or claiming the refundable
    `\$1,700`/child Additional Child Tax Credit, and warn against US `HSA`
    contributions whilst covered by NHS/private medical insurance.
5.  **`ISA`, `JISA` & `PFIC` (`Form 8621`) Audit (`[STATUTORY]`) & `Schedule E`
    Repairs vs. Improvements (`[GREY AREA / CPA JUDGMENT]`)**: Flag any UK
    Stocks & Shares ISA, US-citizen child's `JISA`, or non-US collective
    investment funds held outside a treaty-qualified pension, and distinguish
    immediately deductible `Schedule E` repairs from 30-year `ADS` capital
    improvements.

### Step 5: Generate the IRS, Tax Software & CPA Reconciliation Pack

Present a 6-part reconciliation report using
[irs_form_mapping_for_uk_expats.md](references/irs_form_mapping_for_uk_expats.md)
and
[us_uk_treaty_and_expat_traps.md](references/us_uk_treaty_and_expat_traps.md):

1.  **Executive Summary (`Form 1040` + `Form 8960` + `Form 8959` Net Cash
    Balance)**: Total US tax, allowable `Form 1116` FTC, standalone NIIT and
    Additional Medicare Tax, `Form 1040-ES` credits, and `Form 2210` status.
2.  **`Jan-Dec` GBP-to-USD Compensation Bridge**: 12-month UK payslip rollup,
    trailing US `W-2` / `employer equity workday apportionment statement` apportionment, `UK payroll giving scheme` add-back,
    and Treaty Article 18 pension exclusion.
3.  **`Form 1116` Baskets & Dual Regular / AMT Carryforward Ledgers**: Side-by-
    side Regular and AMT FTC utilization and 10-year carryforward balances
    across General, Passive, and Treaty Re-Sourced baskets.
4.  **`Schedule B`, `Form 8949` / `Schedule D` & `Schedule E` Schedules**:
    Specific-lot USD gains (plus `--export_8949_csv`), cross-account Wash Sales,
    HMRC Reporting Fund flags, and UK rental property 30-year `ADS`
    depreciation.
5.  **`FinCEN 114` (`FBAR`), `Form 8938` (`FATCA`), `Form 8606` & `Form 8833`
    Checklist**: Per-account peak/EOY balances and mandatory disclosures.
6.  **Tax Software Copy-Paste Worksheet (TurboTax / OLT / TaxAct), 3-Tier Risk
    Register & Pre-Filing Sanity-Check Diff**: Exact software interview entry
    lines, `[STATUTORY]` vs. `[TREATY ELECTION]` vs. `[GREY AREA / CPA
    JUDGMENT]` classifications, and benchmark figures to verify against the
    user's tax software summary screen before e-filing.

--------------------------------------------------------------------------------

## References

-   **IRS Form Mapping & US-UK Reconciliation Table (`Form 1040`, `Form 1116`,
    `Form 8949`, `Schedule E`, `Form 8960`, `FBAR`/`FATCA`)**:
    [irs_form_mapping_for_uk_expats.md](references/irs_form_mapping_for_uk_expats.md)
-   **UK-US Tax Treaty Elections, Community Scenarios & Expat Traps**:
    [us_uk_treaty_and_expat_traps.md](references/us_uk_treaty_and_expat_traps.md)

## Contributions

To contribute or modify this skill or its references, follow the
[contribution guidelines](references/contributing.md) before making changes.
