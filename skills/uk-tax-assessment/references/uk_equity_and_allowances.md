# UK Equity Compensation, Share Matching & Allowance Traps Reference

This reference details the UK tax mechanics that routinely cause calculation
errors for UK employees with Restricted Stock Units (RSUs), bonuses,
foreign dividends, and workplace pensions.

--------------------------------------------------------------------------------

## 1. RSU Vesting, Sell-to-Cover & The March/April Payroll Cutoff

### Taxation at Vest (Employment Income)

-   Under UK tax law (`ITEPA 2003 s.476`), RSUs are subject to Income Tax and
    Employee National Insurance Contributions (NIC) at the moment they vest,
    based on the Fair Market Value (FMV) of the shares on the vesting date
    converted to GBP.
-   At vest, the broker (Morgan Stanley or Charles Schwab) withholds a portion
    of shares (**Sell-to-Cover** /Withhold-to-Cover) at an estimated withholding
    rate to cover PAYE Income Tax and NIC.
-   **Reconciliation via UK Payroll**: The actual GBP vest value and the broker
    withholding are reported through UK employer payroll. Any difference between
    the broker's flat withholding and your PAYE tax code calculation is
    reconciled on subsequent payslips.

### The 1 March – 5 April Vesting Lag (Late-April RSU Payslip)

-   The UK tax year runs from **6 April to 5 April**.
-   Monthly payroll cut-off occurs mid-month (around the 14th–16th), with pay
    deposited on the 25th.
-   **The Trap**: Any RSU vest occurring between **1 March and 5 April** falls
    inside the closing UK tax year, but misses the March payroll run. UK employer
    issues a **separate RSU-only payslip in late April** (visible on
    `payroll portal`) specifically to report 1 March – 5 April RSU income for the
    prior tax year.
-   **Verification Rule**:
    -   If using your **final P60** (published on `payroll portal` by 31 May), the
        late April RSU adjustment is already included in the P60 total.
    -   If estimating your tax liability in April or early May **before** the
        P60 arrives, you **must** sum your 25 March regular payslip YTD figures
        **and** the late-April RSU-only payslip figures.

--------------------------------------------------------------------------------

## 2. HMRC Share Matching Rules (`TCGA 1992`) for Capital Gains Tax

In the UK, you **cannot** choose which specific share lot (`FIFO`, `LIFO`, or
specific lot selection shown in US broker portals) you sold. Ignore the
"Unrealized / Realized Gain" numbers displayed in Morgan Stanley or Charles
Schwab, which use US tax lot accounting in USD.

All Parent Company (`ACME` / `ACME`) shares of the same class held across **all**
taxable accounts (Morgan Stanley, Charles Schwab, Interactive Brokers, etc.) are
treated as a single fungible asset class and must be matched in strict statutory
priority:

1.  **Rule 1 — Same-Day Rule (`TCGA 1992 s.105(1)`)**:

    -   All shares of the same class acquired on the **exact same calendar
        date** as a disposal are merged into a single acquisition, and all
        disposals on that date are merged into a single disposal. The disposal
        is matched first against that day's acquisitions.
    -   *Application to Sell-to-Cover / Auto-Sell at Vest*: If your shares vest
        on 25 June and are sold on 25 June, they match under the Same-Day Rule.
        The gain/loss is limited to intraday price movement, FX spread, and
        broker commission.

2.  **Rule 2 — 30-Day "Bed and Breakfast" Rule (`TCGA 1992 s.106A(5)`)**:

    -   Any unmatched shares from a disposal are next matched against
        acquisitions of the same share class made within the **next 30 calendar
        days** *after* the disposal date (matched in chronological `FIFO` order
        within that 30-day window).
    -   **Why Monthly RSU Vesting Triggers This Repeatedly**: If you hold an
        existing Section 104 pool of shares from prior years and sell some
        shares on 10 May, and then your monthly RSU grant vests on 25 May (15
        days later), your 10 May sale is **not** matched against your historical
        Section 104 pool! Instead, up to the number of shares vesting on 25 May,
        your 10 May sale is matched against the **future** 25 May vest cost
        basis.
    -   **Implication**: Never compute CGT on a mid-year sale until at least 30
        days have elapsed after the sale date, because a subsequent RSU vest
        within 30 days retroactively alters the cost basis of that sale.

3.  **Rule 3 — Section 104 Holding (`TCGA 1992 s.104`)**:

    -   All remaining unmatched acquisitions prior to the disposal date enter
        the **Section 104 Pool**, which tracks total shares and total pooled GBP
        cost.
    -   Any disposal shares not absorbed by Rule 1 or Rule 2 reduce the Section
        104 Pool proportionally at its weighted-average GBP cost per share at
        the date of disposal.

--------------------------------------------------------------------------------

## 3. The Three Major UK High-Earner Taper Traps

### Trap A: The `\£100,000`–`\£125,140` Personal Allowance Taper (60% / 62% Marginal Rate)

-   Your `\£12,570` tax-free Personal Allowance is reduced by `\£1` for every
    `\£2` that your **Adjusted Net Income (ANI)** exceeds `\£100,000`, reaching
    `\£0` at `\£125,140`.
-   Inside this `\£25,140` band, earning an extra `\£100` triggers `\£40` of
    Higher Rate tax on the `\£100` **plus** `\£20` of Higher Rate tax on the
    `\£50` of withdrawn Personal Allowance = **60% effective Income Tax** (or
    **62%** including 2% Employee NIC, and **71%** if repaying a Plan 2/1/4/5
    Student Loan).
-   **Mitigation**: Making pension contributions (Salary Sacrifice or Relief at
    Source SIPP) or Gift Aid charitable donations reduces Adjusted Net Income
    pound-for-pound.

### Trap B: The `\£200,000` / `\£260,000` Pension Annual Allowance Taper

-   Standard Pension Annual Allowance is `\£60,000` per tax year (combined
    employee + employer contributions).
-   If **both**:
    1.  **Threshold Income** (gross income less gross Relief-at-Source pension
        contributions) exceeds `\£200,000`, **and**
    2.  **Adjusted Income** (total gross income **plus** all employer pension
        contributions and employee salary sacrifice pension contributions)
        exceeds `\£260,000`,
-   Then your `\£60,000` Annual Allowance is reduced by `\£1` for every `\£2` of
    Adjusted Income above `\£260,000`, tapering down to a minimum floor of
    `\£10,000` once Adjusted Income reaches `\£360,000` or more.
-   **Carry-Forward Defence**: Before paying an Annual Allowance tax charge on
    `SA101`, check unused Annual Allowances from the **prior 3 tax years**
    (current year's allowance is consumed first, then the oldest of the 3 prior
    years).

### Trap C: High Income Child Benefit Charge (`\£60,000`–`\£80,000` ANI)

-   If either partner's Adjusted Net Income exceeds `\£60,000`, 1% of the
    household's Child Benefit is clawed back via Self Assessment for every
    `\£200` of ANI above `\£60,000` (100% clawed back at `\£80,000`).

--------------------------------------------------------------------------------

## 4. Tax-Efficient Share Strategies (ISA & Spousal Transfers)

-   **Bed & ISA**: You cannot transfer vested `ACME` shares directly into a
    Stocks & Shares ISA (unless acquired via an HMRC tax-advantaged SAYE/SIP
    scheme). You must sell the shares (crystallising any CGT gain/loss) and
    contribute up to `\£20,000` per tax year in cash into an ISA. Beware the
    30-day B&B rule does **not** apply when repurchasing shares *inside* an ISA.
-   **Inter-Spousal Transfers (`TCGA 1992 s.58`)**: Transfers of shares between
    married spouses or civil partners living together take place on a **no gain
    / no loss** basis (the recipient spouse inherits your Section 104 average
    cost basis). This allows utilising both spouses' `\£3,000` CGT Annual Exempt
    Amounts and lower marginal tax bands if one spouse is in the basic-rate band
    (18% CGT vs 24% CGT). Ensure the transfer is an outright, unconditional gift
    (for example, transferring shares from Morgan Stanley to an Interactive
    Brokers account in your name, then transferring to your spouse's account
    prior to sale, as documented in `UK employee finance documentation`).
