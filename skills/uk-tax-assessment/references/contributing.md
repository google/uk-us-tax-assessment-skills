# Contribution Guidelines for `uk-tax-assessment`

Follow these guidelines when updating tax year thresholds, rates, or calculation
logic in `uk-tax-assessment`:

1.  **Deterministic Calculation First**: Never move arithmetic for Section 104
    share pooling, 30-day Bed & Breakfast matching, Personal Allowance tapering,
    or Pension Annual Allowance tapering out of `scripts/uk_tax_calculator.py`
    into free-form prompt instructions.
2.  **Annual Budget / Tax Year Updates**: When HMRC updates thresholds or
    CGT/dividend rates for a new UK tax year (6 April – 5 April):
    -   Update constants and band tables in `scripts/uk_tax_calculator.py`.
    -   Add corresponding unit tests in `scripts/uk_tax_calculator_test.py`.
    -   Update `references/hmrc_sa_box_mapping.md` and
        `references/uk_equity_and_allowances.md`.
3.  **Currency & Formatting Hygiene**:
    -   Always escape currency symbols (`\$`, `\£`) in Markdown outputs and
        prompts to avoid LaTeX math mode collisions.
    -   Use British English spelling throughout `SKILL.md` and `references/`.
4.  **Validation Commands**: Run both the unit tests and the skill structure
    validator before committing:

    ```bash
    python3 -m unittest discover -s scripts -p "*_test.py"
      skills/...
    ```
