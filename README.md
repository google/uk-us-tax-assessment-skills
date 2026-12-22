# UK & US-UK Expat Tax Assessment Skills

Deterministic tax calculators and LLM agent skills for UK HMRC Self Assessment and US-UK cross-border expat tax analysis.

## Overview

This repository provides two agent skills and standalone Python CLI calculation engines:

1. **UK Tax Assessment (`skills/uk-tax-assessment`)**:
   - Calculates and reconciles UK HMRC Self Assessment tax liabilities for UK employees with equity compensation (RSUs), cash bonuses, P11D benefits in kind, UK property rental income (SA105 and Section 24 mortgage interest relief), foreign dividends, and pension relief.
   - Computes Adjusted Net Income, the personal allowance taper (£100,000–£125,140, 60% marginal tax trap), pension annual allowance tapers, High Income Child Benefit Charge (HICBC), student loan repayments (Plans 1, 2, 4, 5 & Postgraduate), and TCGA 1992 share matching (Same-Day, 30-Day Bed & Breakfast, and Section 104 holding pool).
   - Generates exact HMRC Self Assessment box-by-box mapping across SA100, SA101, SA102, SA105, SA106, and SA108.

2. **US-UK Expat Tax Assessment (`skills/us-uk-expat-tax-assessment`)**:
   - Calculates and reconciles US Federal income tax (IRS Form 1040) and cross-border obligations for US citizens and Green Card holders resident in the UK.
   - Computes calendar-year (1 Jan–31 Dec) UK wages and RSU vests in USD, trailing US Form W-2 workday apportionment, multi-account Form 1099 income, and Form 1116 Foreign Tax Credit (FTC) baskets (General, Passive, Treaty Re-Sourced) with 10-year carryforward tracking.
   - Evaluates Form 2555 Foreign Earned Income Exclusion (FEIE) comparisons, Form 8949 USD specific-lot capital gains with cross-account wash sale tracking and HMRC Reporting Fund checks, Net Investment Income Tax (NIIT Form 8960), Additional Medicare Tax (Form 8959), Schedule E UK rental property (30-year ADS alternative depreciation and Section 988 foreign exchange rules), and UK-US Income Tax Treaty Article 18 pension relief.

## Quickstart

### Prerequisites
- Python 3.10+
- `absl-py>=2.0.0` (optional — both calculators include a bundled `compat.py` fallback for standard-library Python)

Install optional dependencies:
```bash
pip install -r requirements.txt
```

### Running Calculators via CLI

#### UK Tax Calculator
```bash
python3 skills/uk-tax-assessment/scripts/uk_tax_calculator.py \
    --tax_year=2025-26 \
    --p60_pay=150000.00 \
    --p60_tax_paid=52000.00 \
    --p11d_bik=1800.00 \
    --ras_pension_gross=5000.00 \
    --gift_aid_gross=1000.00 \
    --output_format=json
```

#### US-UK Expat Tax Calculator
```bash
python3 skills/us-uk-expat-tax-assessment/scripts/us_uk_expat_tax_calculator.py \
    --tax_year=2025 \
    --filing_status=single \
    --uk_gross_wages_usd=240000.00 \
    --uk_paye_tax_paid_usd=92000.00 \
    --us_dividends_qualified_usd=3500.00 \
    --long_term_cap_gains_usd=18000.00 \
    --output_format=json
```
For trailing US Form W-2 wages, share disposals, or complex multi-lot inputs, pass `--trailing_us_w2_wages_usd` or `--input_json` (run with `--help` for all flags).

### Running Unit Tests
```bash
# Run UK Tax Assessment test suite
python3 -m unittest discover -s skills/uk-tax-assessment/scripts -p "*_test.py"

# Run US-UK Expat Tax Assessment test suite
python3 -m unittest discover -s skills/us-uk-expat-tax-assessment/scripts -p "*_test.py"
```

## Using as Agent Skills

These folders conform to standard Agent Skill specifications (`SKILL.md`):
- To install in your local agent configuration, copy or symlink `skills/uk-tax-assessment` and `skills/us-uk-expat-tax-assessment` into your agent's skills directory.
- The skills include comprehensive reference playbooks covering box mappings, treaty traps, and worked calculation examples.

## Disclaimer & Support

This is not an officially supported Google product. Issues and contributions are handled on a best effort basis.

Eligibility for the [Google Open Source Software Vulnerability Rewards Program](https://bughunters.google.com/open-source-security) is determined by the [Google Open Source Software Vulnerability Reward Program Rules](https://bughunters.google.com/about/rules/open-source/google-open-source-software-vulnerability-reward-program-rules).

**Important Legal & Tax Notice**: This software is provided for educational and illustrative purposes only and does not constitute formal legal, accounting, or tax advice. Tax laws, rates, and treaty interpretations change frequently. Always consult a qualified tax professional (such as a Chartered Tax Adviser in the UK or a CPA / Enrolled Agent in the US) regarding your specific personal circumstances before filing tax returns.
