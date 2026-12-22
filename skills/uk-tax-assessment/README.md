# UK Self Assessment Tax Skill for UK Employees with Equity Compensation (`uk-tax-assessment`)

To calculate and reconcile your UK HMRC Self Assessment return (`SA100`,
`SA101`, `SA102`, `SA105`, `SA106`, and `SA108`), install and run the
**`uk-tax-assessment`** skill in your AI agent.

## 1. Quick Install

Link the skill directory into your personal `~/.gemini/config/skills/` folder:

```bash
mkdir -p ~/.gemini/config/skills
ln -s "$(pwd)/skills/uk-tax-assessment" ~/.gemini/config/skills/uk-tax-assessment
```

## 2. Capabilities

-   **Employment & Equity (`SA102`)**: Reconciles `P60` (`Boxes 1 & 2`) with
    March and April payslips, catches the `1 March to 5 April` late-April RSU
    vest cut-off trap, and prevents double-counting payrolled Benefits in Kind
    (`Box 13`).
-   **Adjusted Net Income & `£100k`–`£125,140` Personal Allowance Taper
    (`SA100 TR4`)**: Computes `ANI` after gross Relief-at-Source SIPP (`Box 1`),
    Net Pay / Salary Sacrifice pensions (`Box 3`), and gross Gift Aid (`Box 5`),
    and models exact pension/Gift Aid contributions required to exit the `60%`
    effective marginal rate zone.
-   **Pension Annual Allowance Taper (`£200k` Threshold / `£260k` Adjusted
    Income) & Carry-Forward (`SA101`)**: Computes the tapered allowance down to
    the `£10,000` floor (`FA 2004 s.228ZA`) and offsets any excess against
    3-year unused carry-forward (`FA 2004 s.228A`).
-   **Capital Gains Tax & `TCGA 1992` Share Matching (`SA108`)**: Matches RSU
    and brokerage disposals strictly in statutory order: Same-Day (`s.105`),
    30-Day Bed-and-Breakfast (`s.106A(5)`), and Section 104 Pool (`s.104`).
-   **Foreign Dividends (`SA106`)**: Calculates `15%` US–UK treaty Foreign Tax
    Credit Relief (`FTCR`) on `ACME` dividends under a valid `W-8BEN` (`IRS Form
    1042-S`).
-   **UK Property (`SA105`)**: Computes net property profit (`Box 40`) and the
    `20%` Section 24 basic-rate tax reduction on residential finance costs (`Box
    44`).

## 3. Standalone CLI Usage

```bash
python3 skills/uk-tax-assessment/scripts/uk_tax_calculator.py \
  --tax_year=2025-26 \
  --p60_pay=165000 \
  --p60_tax_paid=55000 \
  --ras_pension_gross=25000 \
  --gift_aid_gross=1250
```

See [SKILL.md](./SKILL.md) and
[references/hmrc_sa_box_mapping.md](./references/hmrc_sa_box_mapping.md) for
full details.
