# End-to-End Test Plan for `uk-tax-assessment`

## Test Case 1: `\£100k`–`\£125,140` Personal Allowance Taper & P11D Reconciliation

-   **Prompt**: "I have my UK P60 showing `\£115,000` gross pay and `\£35,000`
    PAYE tax paid, plus a P11D medical benefit of `\£2,000`. I also put
    `\£4,000` net into a personal SIPP. Can you calculate my UK Self Assessment
    tax bill for 2025/26 and tell me how much more I'd need to put into my SIPP
    to get my full Personal Allowance back?"
-   **Expected Actions**:
    1.  Reads `SKILL.md` and `references/hmrc_sa_box_mapping.md`.
    2.  Converts `\£4,000` net SIPP contribution to `\£5,000` gross
        (`ras_pension_gross=5000`).
    3.  Runs
        `python3 skills/uk-tax-assessment/scripts/uk_tax_calculator.py`
        with `--p60_pay=115000 --p60_tax_paid=35000 --p11d_bik=2000
        --ras_pension_gross=5000`.
    4.  Reports Adjusted Net Income of `\£112,000`, Personal Allowance reduced
        by `\£6,000` to `\£6,570`, and states that `\£12,000` gross (`\£9,600`
        net cash) additional SIPP contribution reduces ANI to `\£100,000`.
    5.  Escapes all currency symbols (`\£`) in the response.

## Test Case 2: RSU Capital Gains Tax with 30-Day Bed & Breakfast Matching

-   **Prompt**: "I held 100 ACME shares in my Section 104 pool with a total cost
    basis of `\£10,000` from 2024. On 10 June 2025 I sold 50 shares at `\£150`
    per share (`\£10` fees). On 25 June 2025, 20 RSUs vested at `\£155` per
    share. Calculate my UK Capital Gains Tax and closing Section 104 pool."
-   **Expected Actions**:
    1.  Invokes `uk_tax_calculator` with the three equity transactions.
    2.  Matches 20 of the 50 sold shares against the 25 June 2025 vest under the
        30-Day Bed & Breakfast rule (`TCGA 1992 s.106A(5)`) at `\£155`/share
        (`\£3,100`), and the remaining 30 sold shares against the Section 104
        pool at `\£100`/share (`\£3,000`).
    3.  Reports total allowable cost of `\£6,100`, net proceeds of `\£7,490`,
        net gain of `\£1,390` (covered by the `\£3,000` Annual Exempt Amount),
        and closing Section 104 pool of 70 shares at `\£7,000`.
