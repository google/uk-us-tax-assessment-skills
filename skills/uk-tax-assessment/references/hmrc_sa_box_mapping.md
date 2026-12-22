# HMRC Self Assessment Box Mapping for UK UK Employees with Equity Compensation

This reference maps UK compensation and investment documents (`P60`, `P11D`,
`payroll portal`, Morgan Stanley / Charles Schwab statements, and pension records)
to the corresponding HMRC Self Assessment forms (`SA100`, `SA101`, `SA102`,
`SA106`, and `SA108`).

--------------------------------------------------------------------------------

## 1. Employment Pages (`SA102`)

Each UK employment held during the tax year (6 April to 5 April) requires an
`SA102` schedule.

-   **Box 1 (`Pay from this employment`)**:
    -   **Source**: P60 *"Pay — In this employment"* figure (issued via
        `payroll portal` by 31 May).
    -   **Critical Check (1 March – 5 April RSU Vests)**: P60 gross pay already
        includes base salary, annual bonus, peer/spot bonuses, and the
        UK-taxable value of RSUs vested during the tax year, **provided** you
        wait for the final P60. If you calculate your liability before the P60
        is issued, you must add the **late-April RSU-only payslip** (which
        reports RSU vests between 1 March and 5 April that missed the March
        payroll cut-off) to the March Year-to-Date (YTD) gross pay.
    -   **Salary Sacrifice Check**: Pension contributions made via UK employer
        workplace salary sacrifice are already deducted before arriving at
        Box 1. Do **not** enter salary sacrifice pension contributions again in
        the `SA100` Tax Reliefs section, as doing so double-counts tax relief.
-   **Box 2 (`UK tax taken off pay in box 1`)**:
    -   **Source**: P60 *"Tax deducted — In this employment"* figure (plus the
        tax deducted on the late-April RSU payslip if calculating pre-P60).
-   **Box 3 (`Tips and other payments not on your P60`)**:
    -   Leave blank unless you received taxable employment payments omitted from
        the P60.
-   **Box 4 (`PAYE tax reference of your employer`)**:
    -   **Source**: Employer PAYE reference printed on your P60 and P11D (e.g.,
        `XXX/XXXXXXX`).
-   **Boxes 9–16 (`Benefits from your employment - P11D`)**:
    -   **Source**: P11D statement (issued via `payroll portal` toward late June).
    -   **Box 13 (`Private medical and dental insurance`)**: Enter the cash
        equivalent value from Section I of your P11D. Because P11D benefits are
        not taxed through monthly payroll (unless explicitly payrolled), this
        figure increases your Adjusted Net Income and typically creates a
        balancing tax liability.
    -   **Other P11D Sections**: Map any relocation, voucher, or other taxable
        benefits on the P11D to the matching `SA102` box specified on the P11D
        line item.

--------------------------------------------------------------------------------

## 2. Main Tax Return (`SA100`) — Interest, Dividends, Reliefs & Charges

### UK Interest & Dividends (`SA100` Page TR 3)

-   **Box 1 (`Taxed UK interest`)**: Net interest where basic-rate tax was
    already deducted (uncommon since the introduction of the Personal Savings
    Allowance).
-   **Box 2 (`Untaxed UK interest`)**: Total gross interest earned outside ISAs
    (current accounts, high-yield savings accounts, money market deposits).
-   **Box 4 (`Dividends from UK companies`)**: Total gross dividends from UK
    shares and UK-domiciled OEICs/unit trusts held in a General Investment
    Account (GIA) outside an ISA. Include accumulation fund notional
    distributions (*excess reportable income* or reinvested distributions).

### Paying into Registered Pension Schemes & Charitable Giving (`SA100` Page TR 4)

-   **Pension Box 1 (`Payments to registered pension schemes where basic rate
    tax relief will be claimed by your pension provider`)**:
    -   **Who uses this**: Only enter **Relief at Source (RAS)** personal
        contributions (e.g., personal SIPP contributions or post-tax personal
        contributions where the provider adds 20% basic rate relief).
    -   **Gross-Up Rule**: Always enter the **gross** amount (`Net contribution
        ÷ 0.80`). For example, a `£8,000` cash payment into a SIPP is entered
        as `£10,000`.
    -   **Trap**: **Never** enter workplace **Salary Sacrifice** pension
        contributions here. Salary sacrifice already reduced your P60 Box 1 pay.
-   **Gift Aid Box 5 (`Gift Aid payments made in the year to 5 April`)**:
    -   Enter the actual **cash (net)** amount donated under Gift Aid during the
        tax year (HMRC's form asks for the actual amount paid in Box 5 and
        automatically grosses it up by `100 / 80` to extend your basic rate band
        and reduce Adjusted Net Income; note that the deterministic calculator
        script takes `--gift_aid_gross` so you can verify the exact band
        extension).
-   **Gift Aid Box 7 (`Gift Aid payments made in the year to 5 April but treated
    as if made in the preceding year`)** and **Box 8 (`Gift Aid payments made
    after 5 April 20XX but to be treated as if made in the year to 5 April
    20XX`)**:
    -   Donations made between 6 April and the date you file your return (on or
        before 31 January) can be carried back to the prior tax year to reduce
        Adjusted Net Income below `£100,000`, provided the return is submitted
        on time.

### High Income Child Benefit Charge & Student Loans (`SA100` Page TR 5)

-   **High Income Child Benefit Charge (Boxes 1–3)**:
    -   Required if your Adjusted Net Income exceeds `£60,000` (tapered up to
        `£80,000` from 2024/25 onwards), you or your partner received Child
        Benefit, and you have the higher Adjusted Net Income of the couple.
    -   Enter the total Child Benefit received in Box 1 and the number of
        children in Box 2.
-   **Student Loan & Postgraduate Loan (Boxes 1–3)**:
    -   Tick Box 1 if subject to Income Contingent Student Loan / Postgraduate
        Loan repayments.
    -   Enter the total PAYE Student Loan deductions from all P60s/payslips in
        Box 2 (and Postgraduate Loan deductions in Box 3).

--------------------------------------------------------------------------------

## 3. Additional Information (`SA101`) — Pension Annual Allowance Charge

-   **Page Ai 4, Boxes 10–12 (`Pension savings tax charges`)**:
    -   **Box 10 (`Amount saved towards your pension, in the period covered by
        this tax return, in excess of the Annual Allowance`)**: Enter the
        `aa_excess_gbp` calculated after applying the `£60,000` standard Annual
        Allowance (or tapered Annual Allowance down to `£10,000` if Threshold
        Income > `£200,000` and Adjusted Income > `£260,000`) plus any
        available unused carry-forward from the prior three tax years.
    -   **Box 11 (`Annual Allowance tax paid or payable by your pension
        scheme`)**: Enter any charge the pension scheme has agreed to pay via
        *Scheme Pays*.
    -   **Box 12**: Pension scheme tax reference (PSTR) if using Scheme Pays.

--------------------------------------------------------------------------------

## 4. Foreign Pages (`SA106`) — US Parent Company Dividends & Foreign Interest

Parent Company Inc. (`ACME`) dividends paid into Morgan Stanley (`StockPlan
Connect` / `E*TRADE`) or Charles Schwab are **US-source foreign dividends**.

-   **Country Code**: `USA`.
-   **Gross Foreign Dividend (GBP)**:
    -   Convert each quarterly USD gross dividend (before the 15% US withholding
        tax) into GBP using either the actual FX rate on the payment date or the
        HMRC average/spot exchange rate for that date.
    -   Include both cash dividends on vested shares and any dividend
        equivalents if not already processed as employment income via UK payroll
        (check your payslip: unvested RSU dividend equivalents paid via UK
        payroll are taxed as employment income on your P60, whereas dividends
        paid on **vested** shares held at the broker are foreign dividend
        income).
-   **Foreign Tax Paid (GBP)**:
    -   With a valid **Form W-8BEN** on file at the broker, the US withholds
        **15%** at source under the UK–US Double Taxation Convention.
    -   **30% Withholding Trap**: If no valid W-8BEN was on file and the broker
        withheld 30%, you **cannot** claim the full 30% as Foreign Tax Credit
        Relief on `SA106`. HMRC restricts the credit to the treaty rate
        (**15%**). The excess 15% must be reclaimed from the US IRS / broker.
-   **Per-Country / Per-Source FTCR (`TIOPA 2010 s.36` / `HMRC HS263`)**:
    -   Foreign Tax Credit Relief caps apply **per country/source** (matching
        `SA106` Country Code rows), not pooled across all foreign dividends
        together. This matters when combining 0%-withholding foreign funds (e.g.
        Irish ETFs) with equities where `> 15%` tax was withheld upfront (such as
        non-US stocks or a lapsed `W-8BEN`).
    -   Each source's credit is capped at the lowest of (a) foreign tax
        withheld, (b) the applicable Double Taxation Agreement rate, and (c) the
        UK dividend tax attributable to that specific source slice (using
        beneficial highest-rate-first ordering per `HMRC INTM165050`).
    -   For multi-country portfolios, pass `foreign_dividend_sources` in
        `--input_json` instead of scalar `foreign_dividends_gbp` flags (passing
        both raises an error to prevent double-counting):
        ```json
        "foreign_dividend_sources": [
          {"country": "IRL", "gross_gbp": 5000.0, "foreign_tax_withheld_gbp": 0.0, "treaty_rate_cap": 0.0},
          {"country": "USA", "gross_gbp": 1000.0, "foreign_tax_withheld_gbp": 150.0, "treaty_rate_cap": 0.15}
        ]
        ```
-   **Small Foreign Dividends (`< £300` Simplified Reporting vs `SA106`)**:
    -   If total foreign dividends are under `£300` (or under `£2,000`
        depending on HMRC's online return routing where no Foreign Tax Credit
        Relief is claimed), HMRC's online portal may allow reporting in the main
        return; however, to claim **Foreign Tax Credit Relief (FTCR)** against
        UK dividend tax above the `£500` Dividend Allowance, complete `SA106`
        Page F 3.

--------------------------------------------------------------------------------

## 5. Capital Gains Summary (`SA108`) — Listed Shares & Securities

When must you complete `SA108`?

-   Whenever your net chargeable gains (before deducting brought-forward losses)
    exceed the Annual Exempt Amount (`£3,000`), **or**
-   Whenever your total disposal proceeds exceed `£50,000` and you are
    registered for Self Assessment (even if the net gain is below `£3,000` or
    is a loss), **or**
-   Whenever you wish to register a capital loss to carry forward to future tax
    years.

### `SA108` Listed Shares & Securities Boxes

-   **Number of disposals**: Count of distinct disposal dates in the tax year
    (same-day sales of the same share class count as a single merged disposal
    under `TCGA 1992 s.105`).
-   **Disposal proceeds**: Total gross sale proceeds in GBP minus broker selling
    commissions/SEC fees (`proceeds_gbp` from `uk_tax_calculator`).
-   **Allowable costs (including purchase price, incidental costs)**: Total
    matched cost basis in GBP determined via the strict three-tier matching
    order:
    1.  **Same-Day Rule** (`s.105`): Shares acquired on the exact day of sale.
    2.  **30-Day Bed & Breakfast Rule** (`s.106A(5)`): Shares acquired within
        the 30 calendar days *following* the sale date.
    3.  **Section 104 Pool** (`s.104`): Weighted average GBP cost of all prior
        unmatched vested/purchased shares.
-   **Gains in the year, before losses**: Sum of positive gains across
    disposals.
-   **Losses in the year**: Sum of capital losses across disposals.
-   **Attach Computation Working Sheet**: HMRC requires a supporting calculation
    schedule showing the Section 104 pool walk and any Same-Day / 30-Day
    matches. Export the JSON/Markdown output from `uk_tax_calculator` as your
    working schedule.

--------------------------------------------------------------------------------

## 6. UK Property Pages (`SA105`) — Rental Income & Section 24 Finance Costs

-   **Box 20 (`Total rents and other income from property`)**:
    -   Enter total gross rents received during the tax year (`6 April to 5
        April`), plus any retained tenant deposit deductions used to cover
        repairs/cleaning if you also claim the corresponding repair/cleaning
        invoices in allowable expenses.
-   **Boxes 24–29 (`Allowable property expenses`)**:
    -   Letting agent management fees, tenancy set-up/check-in/check-out fees,
        gas safety certificates, EICR electrical testing, EPC certificates,
        gardening, cleaning, and like-for-like repairs/maintenance (`Box 25` and
        `Box 27`). Do **not** include residential mortgage interest here.
-   **Box 38 / Box 40 (`Adjusted profit for the year` / `Taxable profit`)**:
    -   `Gross Rental Income (Box 20) - Total Allowable Expenses (Boxes 24-29)`.
        Taxed at your marginal non-savings Income Tax rate (`20%`, `40%`, or
        `45%`).
-   **Box 44 (`Residential finance costs not included in box 26`)**:
    -   Enter 100% of residential mortgage interest paid during the tax year.
        Under `ITTOIA 2005 s.274AA` (Section 24), HMRC applies a **20%
        basic-rate tax reduction** calculated on the lowest of (a) residential
        finance costs (`Box 44`), (b) net property profit (`Box 40`), and (c)
        adjusted total non-savings income above the Personal Allowance.
