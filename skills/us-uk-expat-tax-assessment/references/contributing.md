# Contribution Guidelines for `us-uk-expat-tax-assessment`

Follow these guidelines when updating US or UK tax year thresholds, rates,
treaty rules, or calculation logic in `us-uk-expat-tax-assessment`:

1.  **Deterministic Calculation First**: Never move arithmetic for calendar-year
    payslip aggregation, `Form 1116` Regular and AMT basket limitations, `Form
    8949` specific-lot and 61-day Wash Sale matching, `Schedule E` 30-year `ADS`
    depreciation, `Form 8960` `3.8%` NIIT, or `Form 2210` safe-harbour checks
    out of `scripts/us_uk_expat_tax_calculator.py` into free-form prompt
    instructions.
2.  **Annual IRS Revenue Procedure / Tax Year Updates**: When the IRS publishes
    annual inflation adjustments (`Form 2555` FEIE cap, Standard Deduction,
    marginal tax brackets, `Form 6251` AMT exemption/phase-out, `IRC Section
    402(g)` / `Section 415(c)` pension limits):
    -   Update constants and bracket tables in
        `scripts/us_uk_expat_tax_calculator.py`.
    -   Add corresponding unit tests in
        `scripts/us_uk_expat_tax_calculator_test.py`.
    -   Update `references/irs_form_mapping_for_uk_expats.md` and
        `references/us_uk_treaty_and_expat_traps.md`.
3.  **Currency & Formatting Hygiene**:
    -   Always escape currency symbols (`\$`, `\£`) in Markdown outputs and
        prompts to avoid LaTeX math mode collisions.
    -   Use British English spelling throughout `SKILL.md` and `references/`.
    -   Never use Unicode em-dashes or en-dashes inside inline code spans or
        fenced code blocks (`SNIPPET_EM_DASH`).
4.  **Validation Commands**: Run both the unit tests and the skill structure
    validator before committing:

    ```bash
    python3 -m unittest discover -s scripts -p "*_test.py"
      skills/...
    ```
