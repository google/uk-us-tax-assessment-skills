---
name: uk-tax-assessment
description: >-
  Calculates and reconciles UK HMRC Self Assessment tax liabilities for UK
  employees with equity compensation (RSUs), cash bonuses, P11D benefits in
  kind, UK property rental income (SA105 and Section 24 mortgage interest
  relief), foreign US dividends, and workplace or personal pensions. Computes
  Adjusted Net Income, the 100k to 125,140 GBP Personal Allowance taper, the
  200k/260k GBP Pension Annual Allowance taper, High Income Child Benefit
  Charge, Student Loan repayments, and TCGA 1992 share matching (Same-Day,
  30-Day Bed and Breakfast, and Section 104 pool) across SA100, SA101, SA102,
  SA105, SA106, and SA108. Use when assessing UK Self Assessment tax,
  calculating RSU capital gains, reconciling P60, P11D, or late-April RSU
  payslips, or modelling pension and Gift Aid contributions to mitigate the 60%
  tax trap. Don't use for US IRS 1040 filings, corporate procurement budgets, or
  formal regulated financial or legal advice.
metadata:
  icon: 💷
---

# UK Self Assessment Tax Skill (`uk-tax-assessment`)

> [!IMPORTANT] **Educational & Analytical Scope**: This skill provides
> deterministic arithmetic and HMRC box-mapping guidance based on UK legislation
> (`ITEPA 2003` and `TCGA 1992`). It does not constitute regulated financial or
> tax advice.

## Why Deterministic Execution Matters

Free-form LLM arithmetic routinely fails on UK Self Assessment for employees
with complex compensation because of four structural traps:

1.  **Forward-Looking 30-Day Share Matching (`TCGA 1992 s.106A(5)`)**: When you
    sell vested Parent Company (`ACME`) shares and have a subsequent monthly
    RSU vest within the *next 30 calendar days*, HMRC matches your sale against
    that future vest rather than your historical Section 104 pool.
2.  **The 1 March – 5 April RSU Payroll Cutoff Lag**: RSU vests occurring
    between 1 March and 5 April miss the March payroll cutoff and are reported
    on a separate **late-April RSU-only payslip** for the closing tax year.
    Using the 25 March payslip alone under-reports taxable employment income.
3.  **P11D & Personal Allowance Taper Interaction**: Private medical and dental
    insurance on your `P11D` increases Adjusted Net Income without PAYE tax
    withheld at source, frequently pushing income into or past the `£100,000`
    to `£125,140` Personal Allowance taper zone (60% effective Income Tax, or
    62% including Employee NIC).
4.  **US Broker Accounting Mismatch**: Morgan Stanley and Charles Schwab
    statements report gains in USD using US lot selection (`FIFO` / specific
    lots) and do not compute UK Section 104 pooled GBP cost basis.

Always run the bundled deterministic calculator rather than computing tax bands
or share pools manually in prose.

--------------------------------------------------------------------------------

## Workflow

### Step 1: Scope & Eligibility Triage Gate

Before ingesting numbers, verify whether any **cross-border or specialist
regime** triggers apply:

-   **International Mobility / Trailing Grants**: Did any RSU grant vest during
    the tax year that was awarded whilst working in another country (or did you
    transfer in/out of the UK mid-year)? If yes, flag that dual-country
    apportionment and specialist cross-border tax consultation apply.
-   **Statutory Residence Test (SRT) / FIG Regime**: Are you claiming Split-Year
    Treatment, the 4-year Foreign Income and Gains (FIG) regime (post-6 April
    2025), or US dual-citizenship tax treaty relief? If yes, warn that
    specialist schedules (`SA109`) are required alongside standard calculations.
-   **Tax Jurisdiction**: Confirm whether the taxpayer is resident in **England,
    Wales, or Northern Ireland (`ruk`)** or **Scotland (`scotland`)**, as
    non-savings Income Tax bands differ substantially.

### Step 2: Hybrid Data Ingestion

Accept inputs via any of the three supported channels:

1.  **Conversational Q&A / Pasted Figures**: Collect figures from:
    -   `P60` (available on `payroll portal` by 31 May) — Gross pay (`SA102 Box 1`)
        and PAYE tax deducted (`SA102 Box 2`).
    -   **Pre-P60 Check**: If calculating in April or May before the `P60` is
        published, sum the 25 March regular payslip YTD figures and the
        **late-April RSU-only payslip** (for vests between 1 March and 5 April
        on `payroll portal`).
    -   `P11D` (available on `payroll portal` in late June) — Private medical/dental
        insurance benefit in kind (`SA102 Box 13`).
    -   **Pension Contributions**: Distinguish strictly between **Workplace
        Salary Sacrifice** (already deducted from P60 Box 1 pay; do **not**
        deduct again from Adjusted Net Income) and **Relief at Source (RAS /
        SIPP)** personal contributions (enter grossed up as `Net ÷ 0.80`). Also
        collect **Employer Pension Contributions** if total income exceeds
        `£200,000` to test the `£260,000` Adjusted Income pension taper.
    -   **Brokerage Activity (Morgan Stanley / Charles Schwab)**:
        -   Gross US dividends in GBP and 15% US withholding tax in GBP (verify
            a valid `W-8BEN` was active).
        -   Full history of `VEST`/`ACQUIRE` and `SELL`/`DISPOSE` transactions
            in GBP (including prior-year vests needed to seed the Section 104
            pool).
2.  **Local JSON / CSV Files or Batch PDF Extraction**:
    -   Pass `--input_json={path}` or `--cgt_csv={path}` directly to the
        calculator.
    -   When the user provides multiple PDF statements (e.g., 12 monthly UK
        payslips, late-April RSU payslip, P60, P11D, and brokerage statements),
        extract and merge the structured `--input_json` payload before running
        the Python calculator.
3.  **Spreadsheet Workbook**: Export the user's tax tracker spreadsheet to CSV
    or JSON, transform it into the calculator schema, and run the deterministic
    script.

### Step 3: Run the Deterministic Calculator

Execute the calculator via `python3`:

```bash
python3 skills/uk-tax-assessment/scripts/uk_tax_calculator.py \
  --tax_year=2025-26 \
  --region=ruk \
  --p60_pay=118500 \
  --p60_tax_paid=36200 \
  --p11d_bik=1850 \
  --salary_sacrifice_pension=12000 \
  --employer_pension=8000 \
  --ras_pension_gross=5000 \
  --gift_aid_gross=1250 \
  --uk_interest=900 \
  --foreign_dividends_gbp=1400 \
  --foreign_dividend_tax_withheld_gbp=210 \
  --output_format=markdown
```

For full Capital Gains Tax matching across Same-Day, 30-Day Bed & Breakfast, and
Section 104 holdings, or multi-country `SA106` foreign dividend FTCR
(`foreign_dividend_sources`), pass `--input_json={path}` or `--cgt_csv={path}`:

```bash
python3 skills/uk-tax-assessment/scripts/uk_tax_calculator.py \
  --input_json=/tmp/uk_tax_input.json \
  --output_format=markdown
```

`--tax_year` supports `2024-25`, `2025-26`, and `2026-27` (applying year-keyed
dividend rates—including the 2026–27 increase to `10.75%` / `35.75%` /
`39.35%`—alongside Scottish Income Tax bands and Student Loan thresholds).

#### CSV Schema for `--cgt_csv`

```csv
date,type,shares,price_gbp,fees_gbp,price_usd,fees_usd,fx_rate,label
2024-06-25,VEST,100,110.50,0.00,,,,Initial s104 seed vest
2025-05-10,SELL,40,138.00,12.50,,,,Mid-month market sale
2025-05-25,VEST,25,142.00,0.00,,,,Monthly vest within 30 days of sale
```

### Step 4: Tax-Efficiency & Trap Diagnostics

After running the calculator, evaluate and present actionable diagnostics:

1.  **`£100,000`–`£125,140` Personal Allowance Taper (60% Tax Trap)**:
    -   Report the exact `personal_allowance_lost_gbp` and the
        `gross_pension_or_gift_aid_to_restore_full_pa_gbp` (plus the `80%` net
        cash outlay required via a SIPP or Gift Aid carry-back).
2.  **`£200,000` Threshold / `£260,000` Adjusted Income Pension Taper**:
    -   When `adjusted_income_gbp > 260000`, warn that every `£2` above
        `£260,000` reduces the `£60,000` Annual Allowance by `£1` down to
        `£10,000`. Check 3-year carry-forward before reporting an `SA101`
        Annual Allowance charge.
3.  **High Income Child Benefit Charge (`£60,000`–`£80,000` ANI)** and
    **Student Loan Balancing Repayments**:
    -   Highlight any clawback percentage (1% per `£200` over `£60,000`) and
        any Student Loan balancing payment due on unearned income or P11D
        benefits.
4.  **CGT Matching Audit**:
    -   Explicitly show the breakdown of each share sale across **Same-Day**,
        **30-Day Bed & Breakfast**, and **Section 104 Pool**, along with the
        closing Section 104 pool share count and GBP cost basis to carry forward
        into the next tax year.

### Step 5: HMRC Self Assessment Box Mapping & HITL Export Gate

Map the verified outputs directly to HMRC's Self Assessment form boxes using
[hmrc_sa_box_mapping.md](references/hmrc_sa_box_mapping.md).

-   **Formatting & Safety Rules**:
    -   Always escape currency symbols with a backslash (`£`, `$`) in Markdown
        tables and prose to prevent LaTeX math collisions.
    -   Never request or output confidential HR performance ratings or private
        medical records.
    -   **Human-in-the-Loop (HITL) Gate for External Writes**: If the user asks
        to write the tax reconciliation back to a spreadsheet, document, or chat
        space, stage the exact cells/content first and confirm with the user
        before executing any mutation.

--------------------------------------------------------------------------------

## Leadership Alignment (Manage Context vs. Control)

This skill elevates annual tax preparation from error-prone manual spreadsheet
wrangling to an auditable decision workflow:

-   **Deterministic Verification**: Separates mechanical statutory arithmetic
    (`TCGA 1992` share pooling, marginal band slicing, foreign tax credit caps)
    from strategic financial decisions (pension carry-forward allocation, Gift
    Aid carry-back, Bed & ISA, or inter-spousal `s.58` transfers).
-   **Zero-Surprise Cashflow Planning**: Surfaces hidden balancing liabilities
    (P11D medical benefits, March/April RSU cutoff lags, and 60% taper traps)
    early enough in the tax year to execute salary sacrifice or SIPP adjustments
    before the 5 April deadline.

--------------------------------------------------------------------------------

## References

-   **HMRC Form & Box Mapping (`SA100`, `SA101`, `SA102`, `SA106`, `SA108`)**:
    [hmrc_sa_box_mapping.md](references/hmrc_sa_box_mapping.md)
-   **UK Equity Compensation, TCGA 1992 Share Matching & Taper Traps**:
    [uk_equity_and_allowances.md](references/uk_equity_and_allowances.md)

## Contributions

To contribute or modify this skill or its references, follow the
[contribution guidelines](references/contributing.md) before making changes.
