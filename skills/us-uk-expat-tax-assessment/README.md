# US-UK Expat Tax Assessment Skill for US-UK Expats (`us-uk-expat-tax-assessment`)

To calculate and reconcile your US Federal income tax return (`IRS Form 1040`,
`Form 1116`, `Form 2555`, `Form 8949`, `Schedule D`, `Schedule B`, `Schedule E`,
`Form 8960`, `Form 8959`, `Form 8606`, `FinCEN Form 114`, and `Form 8938`)
alongside your UK HMRC obligations, install and run the
**`us-uk-expat-tax-assessment`** skill in your AI agent.

## 1. Quick Install

Link the skill directory into your personal `~/.gemini/config/skills/` folder:

```bash
mkdir -p ~/.gemini/config/skills
ln -s "$(pwd)/skills/us-uk-expat-tax-assessment" ~/.gemini/config/skills/us-uk-expat-tax-assessment
```

## 2. Capabilities

-   **Calendar-Year (`1 Jan - 31 Dec`) Compensation & Trailing US `Form W-2`
    Bridge**: Aggregates 12 monthly UK payslips and late-April RSU adjustment
    payslips in USD, apportions pre-transfer US RSU vests via
    `employer equity workday apportionment statement` workdays (`Form W-2` vs. foreign-source wages), adds
    back non-US `UK payroll giving scheme` salary-sacrifice donations, and applies **UK-US Tax
    Treaty Article 18** occupational pension exclusions (`UK Workplace Pension` employee and
    employer match up to `IRC Section 402(g)` and `Section 415(c)` limits).
-   **`Form 1116` Foreign Tax Credit Baskets & Dual Regular / AMT 10-Year
    Carryforwards**: Separates **General Category**, **Passive Category**, and
    **Treaty Re-Sourced** baskets (`Treaty Article 24`), maintains parallel
    **Regular `Form 1116`** and **AMT `Form 1116` (`Form 6251`)** 10-year
    carryforward ledgers, and models `Paid` vs. `Accrued` elections.
-   **`Form 2555` (`FEIE`) vs. `Form 1116` (`FTC`) Comparison**: Evaluates the
    5-year revocation lockout and flags collateral disqualifications when
    claiming `Form 2555`, including the `6%` `Form 5329` penalty on **Backdoor
    Roth IRA (`Form 8606`)** contributions and loss of the refundable
    **Additional Child Tax Credit (`Schedule 8812`, up to `$1,700`/child)**.
-   **Multi-Account US `Form 1099`s, `Form 8949` USD Specific-Lot Matching &
    Cross-Account Wash Sales**: Tracks individual USD RSU vest and brokerage
    lots (`Short-Term` vs. `Long-Term`), detects 61-day `IRC Section 1091` Wash
    Sales across Morgan Stanley and external retail `1099-B` accounts, and
    checks whether US ETFs hold **HMRC Reporting Fund status** (to avoid `45%`
    UK Offshore Income Gains).
-   **`Form 8960` (`3.8%` NIIT), `Form 8959` (`0.9%` Additional Medicare Tax) &
    `Form 1040-ES` Safe-Harbour Reconciliation**: Computes standalone Chapter 2A
    NIIT and Additional Medicare Tax that cannot be offset by UK Foreign Tax
    Credits, credits quarterly `Form 1040-ES` estimated payments and prior-year
    overpayments (`Form 1040` Line 26), and validates `Form 2210` safe harbours.
-   **UK Rental Property (`Schedule E` & `IRC Section 988`)**: Deducts 100% of
    UK residential mortgage interest, computes mandatory **30-year straight-line
    `ADS` building depreciation** (`Form 4562`) at historical acquisition FX,
    and flags `IRC Section 988` USD currency gains on GBP mortgage refinancing.
-   **Foreign Account & Wrapper Compliance (`FinCEN 114`, `Form 8938`, `Form
    8621`)**: Batch-audits per-account intra-year peak and 31 December GBP
    balances (`foreign_accounts`) against `$10,000` FBAR and `$200k`/`$300k`
    expat FATCA thresholds using the 31 December Treasury FX rate, flags `PFIC`
    exposure in UK Stocks & Shares ISAs and Junior ISAs (`JISA`), and warns
    against US `HSA` contributions whilst covered by NHS/private medical insurance.
-   **Tax Software Copy-Paste Worksheet (TurboTax / OLT / TaxAct),
    `--export_8949_csv` & 3-Tier Risk Labels**: Generates a ready-to-import
    `Form 8949` `.csv` file with adjusted RSU cost basis and `W` Wash Sale
    codes, maps outputs directly to TurboTax / OLT / TaxAct interview prompts,
    labels every position as `[STATUTORY]`, `[TREATY ELECTION]`, or `[GREY AREA
    / CPA JUDGMENT]`, and provides a pre-filing sanity-check diff against tax
    software summary screens.

## 3. Standalone CLI Usage

```bash
python3 skills/us-uk-expat-tax-assessment/scripts/us_uk_expat_tax_calculator.py \
  --tax_year=2025 \
  --filing_status=single \
  --uk_gross_wages_usd=240000 \
  --uk_paye_tax_paid_usd=92000 \
  --us_dividends_qualified_usd=3500 \
  --long_term_cap_gains_usd=18000 \
  --us_estimated_tax_paid_usd=800 \
  --output_format=markdown
```

See [SKILL.md](./SKILL.md) and
[references/irs_form_mapping_for_uk_expats.md](./references/irs_form_mapping_for_uk_expats.md)
for full details.
