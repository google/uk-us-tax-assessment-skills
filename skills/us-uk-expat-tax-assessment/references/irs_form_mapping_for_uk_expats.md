# IRS Form Mapping & US-UK Cross-Border Reconciliation Reference

This reference maps UK compensation, equity, property, and investment documents
(`payroll portal`, `P11D`, trailing US `Form W-2`, `employer equity workday apportionment statement`, Morgan
Stanley / Charles Schwab statements, external US `1099`s, and UK `SA100`/`SA109`
returns) to the corresponding US IRS forms (`Form 1040`, `Schedule B`, `Schedule
D`, `Form 8949`, `Schedule E`, `Form 1116`, `Form 2555`, `Form 6251`, `Form
8960`, `Form 8959`, `Form 8606`, `Schedule 8812`, `Form 8833`, `Form 8938`, and
`FinCEN Form 114`).

--------------------------------------------------------------------------------

## 1. Primary US-UK Form & FX Mapping Matrix

| Income or Asset Stream  | UK HMRC    | US IRS Form (1    | Foreign Exchange    | Key US-UK           |
:                         : Form (6    : Jan - 31 Dec)     : (FX) Rule           : Reconciliation      :
:                         : Apr - 5    :                   :                     : Difference          :
:                         : Apr)       :                   :                     :                     :
| :---------------------- | :--------- | :---------------- | :------------------ | :------------------ |
| **UK Base Salary, Bonus | `SA102`    | `Form 1040` Line  | Yearly average rate | Must slice **12     |
: & `UK payroll giving scheme` Add-Back**  : Box 1      : 1a / `1z`         : (salary) or payroll : monthly payslips    :
:                         : (`P60`)    :                   : date spot rate      : (`Jan-Dec`)**;      :
:                         :            :                   : (bonus)             : **add back          :
:                         :            :                   :                     : `UK payroll giving scheme` UK        :
:                         :            :                   :                     : payroll donations** :
:                         :            :                   :                     : unless paid to a    :
:                         :            :                   :                     : dual-qualified      :
:                         :            :                   :                     : US/UK charity.      :
| **RSU Vests & Trailing  | `SA102`    | `Form 1040` Line  | **Spot USD/GBP rate | Pre-transfer US     |
: US-to-UK Transfer `W-2` : Box 1 (via : 1a (`W-2`) & Line : on exact vest       : grants vesting in   :
: (`employer equity workday apportionment statement`)** : payroll +  : `1z` (UK          : date** (or actual   : the UK up to 4      :
:                         : April      : foreign-source    : USD vest value)     : years post-move     :
:                         : adjustment : portion)          :                     : generate a **US     :
:                         : payslip)   :                   :                     : `Form W-2`**;       :
:                         :            :                   :                     : apportion US vs. UK :
:                         :            :                   :                     : workdays via        :
:                         :            :                   :                     : `employer equity workday apportionment statement` :
:                         :            :                   :                     : (and check `CA Form :
:                         :            :                   :                     : 540NR` / `Form      :
:                         :            :                   :                     : 8959` `0.9%`        :
:                         :            :                   :                     : Medicare tax).      :
| **UK Workplace Pension  | Deducted   | Excluded via      | Monthly payroll FX  | Employer 7% match   |
: (`UK Workplace Pension` Employee &     : from `P60` : **UK-US Treaty    : rate                : and employee        :
: Employer)**             : (Salary    : Art. 18(1)-(2)**  :                     : contributions must  :
:                         : Sacrifice  : (up to `IRC       :                     : be added back to US :
:                         : / Net Pay) : Section 402(g)` / :                     : gross wages if they :
:                         : or `SA100` : `Section 415(c)`  :                     : exceed `IRC Section :
:                         :            : caps)             :                     : 415(c)`/`Section    :
:                         :            :                   :                     : 402(g)` or if       :
:                         :            :                   :                     : Treaty Art. 18 is   :
:                         :            :                   :                     : not claimed.        :
| **UK PAYE & SA Income   | `SA102`    | **`Form 1116`     | **Spot FX rate on   | **UK National       |
: Tax Paid (Regular & AMT : Box 2 +    : (Regular)** &     : exact               : Insurance (`NIC`)   :
: FTC)**                  : `SA100`    : **`AMT Form 1116` : payment/withholding : is NOT              :
:                         : balancing  : (`Form 6251`)**   : date** (`Paid`) or  : creditable**;       :
:                         : payments   :                   : annual average      : requires tracking   :
:                         :            :                   : (`Accrued`)         : separate            :
:                         :            :                   :                     : **Regular** and     :
:                         :            :                   :                     : **AMT 10-year FTC   :
:                         :            :                   :                     : carryforward        :
:                         :            :                   :                     : ledgers**.          :
| **External US Account   | `SA106`    | **`Schedule B`**, | Native USD on       | Check               |
: `1099`s (`1099-INT`,    : Foreign    : **`Form 8949` /   : `1099`s (converted  : **cross-account     :
: `1099-DIV`, `1099-B`,   : Income /   : `Schedule D`**,   : to GBP for UK       : `IRC Section 1091`  :
: `1099-R`,               : `SA108`    : **`Form 1040`     : `SA106`/`SA108`)    : Wash Sales**,       :
: `1099-MISC`)**          : Capital    : Lines 4a/4b &     :                     : **Treaty Art. 24    :
:                         : Gains (if  : 5a/5b**, **`Form  :                     : Re-Sourcing** (if   :
:                         : on UK      : 8606`**           :                     : on UK Arising       :
:                         : Arising    :                   :                     : Basis), and **HMRC  :
:                         : Basis;     :                   :                     : Reporting Fund      :
:                         : exempt for :                   :                     : status** on US ETFs :
:                         : 4 yrs      :                   :                     : (to avoid `45%` UK  :
:                         : under UK   :                   :                     : Offshore Income     :
:                         : `FIG`      :                   :                     : Gains).             :
:                         : regime)    :                   :                     :                     :
| **Backdoor Roth IRA     | N/A (Roth  | **`Form 8606`**   | Paid/calculated in  | Both require        |
: (`Form 8606`) &         : IRA        : (Nondeductible    : USD                 : **unexcluded earned :
: Refundable Child Tax    : recognised : IRA / Roth        :                     : income (`Form 1116` :
: Credit (`Schedule       : under      : conversion) &     :                     : FTC)**; claiming    :
: 8812`)**                : Treaty     : **`Schedule       :                     : full `Form 2555`    :
:                         : Art.       : 8812`** (`ACTC`   :                     : (`FEIE`) triggers a :
:                         : 17/18)     : up to             :                     : **`6%` `Form 5329`  :
:                         :            : `\$1,700`/child)  :                     : IRA penalty** and   :
:                         :            :                   :                     : bars refundable     :
:                         :            :                   :                     : `ACTC`.             :
| **UK & US Bank Interest | `SA100`    | **`Schedule B`    | Spot rate or IRS    | **UK Cash ISA       |
: (incl. Cash ISA)**      : TR3 Box    : Part I** + `Form  : annual average rate : interest is 100%    :
:                         : 1/2 (Cash  : 1040` Line 2b     :                     : taxable** on US     :
:                         : ISA is     :                   :                     : `Schedule B`.       :
:                         : exempt in  :                   :                     :                     :
:                         : UK)        :                   :                     :                     :
| **`ACME` & Foreign      | `SA100`    | **`Schedule B`    | Spot rate on        | `ACME` dividends    |
: Dividends (incl. S&S    : TR3 Box 4  : Part II** + `Form : dividend payment    : are US-source; UK   :
: ISA / `JISA`)**         : / `SA106`  : 1040` Line 3a/3b  : date                : tax paid on them    :
:                         :            :                   :                     : requires **Treaty   :
:                         :            :                   :                     : Re-Sourcing (`Form  :
:                         :            :                   :                     : 1116`)**.           :
| **`ACME` Share          | `SA108`    | **`Form 8949` &   | **USD vest value on | Completely separate |
: Disposals (RSU Sales)** : (`TCGA     : `Schedule D`**    : acquisition date**  : cost basis from UK  :
:                         : 1992`      : (`Specific ID` /  : vs. **USD proceeds  : `Section 104` pool; :
:                         : Same-Day,  : `FIFO` in USD;    : on trade date**     : split into          :
:                         : 30-Day     : `IRC Section      :                     : Short-Term (`<=1    :
:                         : B&B,       : 1091` Wash Sale   :                     : yr`) and Long-Term  :
:                         : `Section   : on losses)        :                     : (`>1 yr`).          :
:                         : 104` Pool  :                   :                     :                     :
:                         : in GBP)    :                   :                     :                     :
| **UK Rental Property    | `SA105`    | **`Schedule E`    | Historical          | US allows **100%    |
: (`SA105` vs `Schedule   : Boxes      : Part I** +        : acquisition date FX : mortgage interest   :
: E`)**                   : 20-44      : **`Form 4562`**   : rate for building   : deduction** on      :
:                         : (`Section  : (30-year `ADS`    : basis; annual       : `Schedule E` and    :
:                         : 24`        : straight-line     : average FX for      : requires            :
:                         : restricts  : depreciation)     : rent/expenses       : **mandatory 30-year :
:                         : mortgage   :                   :                     : `ADS` building      :
:                         : interest   :                   :                     : depreciation**.     :
:                         : to a `20%` :                   :                     :                     :
:                         : tax        :                   :                     :                     :
:                         : credit)    :                   :                     :                     :
| **3.8% `NIIT` (`Form    | N/A        | **`Form 8960`**   | N/A (computed on    | **Cannot be offset  |
: 8960`) & 0.9%           :            : (`3.8%` on NII    : USD figures)        : by UK Foreign Tax   :
: Additional Medicare Tax :            : over              :                     : Credits (`Form      :
: (`Form 8959`)**         :            : `\$200k`/`\$250k` :                     : 1116`)**.           :
:                         :            : MAGI) & **`Form   :                     :                     :
:                         :            : 8959`** (`0.9%`   :                     :                     :
:                         :            : on trailing US    :                     :                     :
:                         :            : `W-2` wages)      :                     :                     :
| **US Quarterly          | N/A        | **`Form 1040`     | Paid directly in    | Offsets `Form 8960` |
: Estimated Tax &         : (distinct  : Line 26** (`Form  : USD                 : NIIT and any        :
: Extension Payments**    : from UK    : 1040-ES` Q1-Q4 +  :                     : residual US tax;    :
:                         : HMRC       : prior-year        :                     : evaluated against   :
:                         : Jan/Jul    : overpayment       :                     : `Form 2210` safe    :
:                         : Payments   : credit) & **`Form :                     : harbours            :
:                         : on         : 4868`** / **`Form :                     : (`100%`/`110%` of   :
:                         : Account)   : 2210`**           :                     : prior-year tax or   :
:                         :            :                   :                     : `90%` of            :
:                         :            :                   :                     : current-year tax).  :
| **Foreign Bank, ISA,    | N/A        | **`FinCEN Form    | **31 December US    | Triggered at        |
: `JISA` & Pension        :            : 114` (`FBAR`)** + : Treasury Reporting  : `>\$10,000`         :
: Reporting**             :            : **`Form 8938`     : Rate of Exchange**  : aggregate max       :
:                         :            : (`FATCA`)** +     :                     : balance (`FBAR`)    :
:                         :            : `Schedule B Part  :                     : and `>\$200k` EOY / :
:                         :            : III`              :                     : `>\$300k` max       :
:                         :            :                   :                     : (`Form 8938`        :
:                         :            :                   :                     : Single/MFS Living   :
:                         :            :                   :                     : Abroad).            :

--------------------------------------------------------------------------------

## 2. Required Calendar-Year (`1 Jan - 31 Dec`) Documents Checklist

Prompt the user to gather the following 8 document sets for the US calendar tax
year:

1.  **12 Monthly UK Payslips (`January - December`), Late-April RSU Payslip &
    Trailing US `Form W-2` / `employer equity workday apportionment statement`**: All 12 UK monthly payslips,
    any late-April RSU adjustment payslip, and any trailing US `Form W-2` and
    `employer equity workday apportionment statement` workday apportionment for US-to-UK transfers.
2.  **UK `P11D` (`6 April - 5 April`)**: Private medical and dental benefit in
    kind statements (or monthly payslip private medical insurance lines) prorated across the calendar
    year.
3.  **Morgan Stanley / Charles Schwab Equity Statements (`1 Jan - 31 Dec`) &
    External US Account `1099`s**: `Releases Report`, `Withdrawals Report`, and
    all `Form 1099-INT`, `1099-DIV`, `1099-B`, `1099-R`, `1099-MISC`,
    `1099-OID`, and `Schedule K-1` statements from external US brokerage, bank,
    and retirement accounts.
4.  **UK Self Assessment Tax Return (`SA100`/`SA109`) & HMRC Payment History (`1
    Jan - 31 Dec`)**: Exact dates and GBP amounts of any HMRC Payments on
    Account or Balancing Payments made during the calendar year, plus
    confirmation of UK Arising Basis vs. 4-Year `FIG` / Remittance Basis status.
5.  **US IRS Quarterly Estimated Tax (`Form 1040-ES`) & Extension (`Form 4868`)
    Payment Receipts**: Exact dates and USD amounts of Q1-Q4 estimated tax
    payments and any prior-year `Form 1040` overpayment credited forward.
6.  **UK Rental Property Ledger & Original Completion Statement**: Calendar-year
    rent and expenses, calendar-year mortgage interest certificate, original
    purchase price, and original purchase date.
7.  **Foreign Account Maximum Balance Summary (`1 Jan - 31 Dec`)**: Highest
    balance during the calendar year and 31 December balance for every UK bank
    account, ISA, Junior ISA (`JISA`), and UK pension (`UK Workplace Pension` or SIPP).
8.  **Prior-Year US Tax Return (`Form 1040` + Regular & AMT `Form 1116`
    Carryover Schedules + `Form 6251` + `Form 8606` + `Form 4562`)**: Required
    to seed both Regular and AMT 10-year FTC carryforward ledgers, prior
    Traditional IRA basis, prior accumulated `Schedule E` depreciation, and
    prior-year total US tax for `Form 2210` safe-harbour validation.

--------------------------------------------------------------------------------

## 3. Tax Software Interview Mapping (TurboTax, OLT & TaxAct) & `--export_8949_csv`

Because commercial e-filing packages (TurboTax, OnLine Taxes `OLT`, and TaxAct)
only ingest standardized US `Form W-2` and `1099` schemas natively, map the
calculator's Section 6 worksheet into the software interview as follows:

| Calculator Output Line  | TurboTax        | OLT (OnLine  | Software Entry Notes                   |
:                         : Interview Path  : Taxes) /     :                                        :
:                         :                 : TaxAct Path  :                                        :
| :---------------------- | :-------------- | :----------- | :------------------------------------- |
| **UK Calendar-Year      | `Wages & Income | `Federal ->  | Enter net of `[TREATY ELECTION]`       |
: Wages (`Form 1040` Line : -> Less Common  : Income ->    : `Article 18` `UK Workplace Pension` pension exclusion :
: `1z`)**                 : Income ->       : Foreign      : (`<= \$23,500` employee / `\$70,000`   :
:                         : Foreign Earned  : Earned       : total) and inclusive of non-US         :
:                         : Income and      : Income /     : `UK payroll giving scheme` add-back. Select *"No"* when :
:                         : Exclusion ->    : Foreign      : asked to exclude income on `Form 2555` :
:                         : Foreign Wages   : Compensation : if using `Form 1116` (`FTC`).          :
:                         : (Not on a W-2)` : (Not on      :                                        :
:                         :                 : W-2)`        :                                        :
| **Trailing US Transfer  | `Wages & Income | `Federal ->  | Enter the US `W-2` as issued; in the   |
: `Form W-2`              : -> Wages and    : Income ->    : `Form 1116` interview, include only    :
: (`employer equity workday apportionment statement`)** : Salaries (W-2)` : Form W-2`    : the post-transfer UK-earned portion in :
:                         :                 :              : foreign-source General Category gross  :
:                         :                 :              : income.                                :
| **`Form 8949` RSU &     | `Wages & Income | `Federal ->  | Pass                                   |
: Brokerage Disposals     : -> Investment   : Income ->    : `--export_8949_csv=/tmp/form_8949.csv` :
: (`--export_8949_csv`)** : Income ->       : Capital      : to export a software-ready `.csv` with :
:                         : Stocks,         : Gains and    : stepped-up USD vest cost basis         :
:                         : Cryptocurrency, : Losses       : (avoiding `$0`-basis double taxation   :
:                         : Mutual Funds,   : (Schedule D  : on `1099-B` Box B/E lots) and `W` Wash :
:                         : Bonds, Other    : / Form 8949) : Sale adjustments.                      :
:                         : (1099-B) ->     : -> Import    :                                        :
:                         : Upload CSV /    : CSV`         :                                        :
:                         : Enter Sales`    :              :                                        :
| **`Form 1116` Baskets   | `Deductions &   | `Federal ->  | Create a separate `Form 1116` copy for |
: (`General`, `Passive`,  : Credits ->      : Credits ->   : each active basket, enter prior-year   :
: `Treaty Re-Sourced`)**  : Estimates and   : Foreign Tax  : **Regular** and **AMT (`Form 6251`)**  :
:                         : Other Taxes     : Credit (Form : carryovers separately, and confirm UK  :
:                         : Paid -> Foreign : 1116)`       : National Insurance (`NIC`) is          :
:                         : Taxes`          :              : excluded.                              :
| **Pre-Filing Software   | `Tax Tools ->   | `Summary /   | Compare `Form 1040` Line 11 (`AGI`),   |
: vs. Calculator          : Tools -> View   : View Form    : Line 16 (`Regular Tax`), Line 20       :
: Sanity-Check Diff**     : Tax Summary /   : 1040 PDF`    : (`Form 1116 FTC`), Line 23 (`Form 8960 :
:                         : Preview 1040`   :              : NIIT + Form 8959`), and Line 37 (`Net  :
:                         :                 :              : Balance Due`) against Section 1 of the :
:                         :                 :              : calculator report before e-filing.     :
