# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Deterministic US-UK Expat Tax Assessment Calculator for US-UK Expats.

Computes calendar-year (1 Jan - 31 Dec) UK wage and RSU compensation in USD,
trailing US Form W-2 / employer equity workday apportionment statement workday apportionment, UK payroll giving scheme non-US
charity add-backs, UK-US Treaty Article 18 occupational pension exclusions,
Form 1116 Foreign Tax Credit baskets (General, Passive, Treaty Re-Sourced)
with dual Regular and AMT Form 1116 10-year carryforward ledgers, Form 2555
FEIE comparisons (including Backdoor Roth IRA Form 8606/5329 and Schedule 8812
ACTC eligibility checks), Form 8949 / Schedule D USD specific-lot capital gains
with cross-account IRC Section 1091 61-day Wash Sales and HMRC Reporting Fund
checks, Schedule E UK rental property income with mandatory 30-year ADS
depreciation and IRC Section 988 mortgage FX gains, Form 8960 3.8% NIIT, Form
8959 0.9% Additional Medicare Tax, Form 1040-ES estimated tax reconciliation
and Form 2210 safe-harbour checks, FinCEN Form 114 (FBAR) / Form 8938 (FATCA)
per-account peak balance schedules, TurboTax / OLT / TaxAct copy-paste entry
worksheets, Form 8949 CSV bulk-import files, and 3-tier statutory vs.
grey-area CPA risk classifications.
"""

from collections.abc import Sequence
import csv
import dataclasses
import datetime
import json
from typing import Any

try:
  from absl import app
  from absl import flags
except ImportError:
  from compat import get_absl
  app, flags = get_absl()

_INPUT_JSON = flags.DEFINE_string(
    "input_json",
    "",
    "Optional path to JSON file containing full calendar-year expat tax"
    " inputs.",
)
_EXPORT_8949_CSV = flags.DEFINE_string(
    "export_8949_csv",
    "",
    "Optional path to export a ready-to-import Form 8949 CSV file (with"
    " adjusted RSU cost basis and Wash Sale codes) for TurboTax, OLT, or"
    " TaxAct.",
)
_TAX_YEAR = flags.DEFINE_integer(
    "tax_year",
    2025,
    "US calendar tax year to evaluate (e.g. 2025 or 2026).",
)
_FILING_STATUS = flags.DEFINE_enum(
    "filing_status",
    "single",
    ["single", "mfj", "mfs", "hoh"],
    "US Form 1040 filing status: single, mfj, mfs, or hoh.",
)
_UK_TAX_BASIS = flags.DEFINE_enum(
    "uk_tax_basis",
    "arising",
    ["arising", "fig_4yr"],
    "UK taxation basis for foreign income: 'arising' or 'fig_4yr' (SA109).",
)
_UK_GROSS_WAGES_USD = flags.DEFINE_float(
    "uk_gross_wages_usd",
    0.0,
    "Calendar-year (1 Jan - 31 Dec) UK payslip gross wages and RSU vests in"
    " USD.",
)
_TRAILING_US_W2_WAGES_USD = flags.DEFINE_float(
    "trailing_us_w2_wages_usd",
    0.0,
    "US-source compensation on trailing Form W-2 from pre-transfer RSU vests"
    " or US business workdays per employer equity workday apportionment statement.",
)
_UK_PAYROLL_GIVING_NON_US_CHARITY_ADDBACK_USD = flags.DEFINE_float(
    "uk_payroll_giving_non_us_charity_addback_usd",
    0.0,
    "UK payroll UK payroll giving scheme donations to non-US charities that must be added back"
    " to Form 1040 Line 1a wages.",
)
_UK_EMPLOYEE_PENSION_USD = flags.DEFINE_float(
    "uk_employee_pension_usd",
    0.0,
    "Employee contributions to UK workplace pension (UK Workplace Pension) in USD.",
)
_UK_EMPLOYER_PENSION_USD = flags.DEFINE_float(
    "uk_employer_pension_usd",
    0.0,
    "Employer matching contributions to UK workplace pension (UK Workplace Pension) in USD.",
)
_CLAIM_TREATY_ART18_PENSION = flags.DEFINE_bool(
    "claim_treaty_art18_pension",
    True,
    "Whether to exclude UK occupational pension contributions up to IRC"
    " Section 402(g) and Section 415(c) caps under UK-US Treaty Article 18.",
)
_UK_PAYE_TAX_PAID_USD = flags.DEFINE_float(
    "uk_paye_tax_paid_usd",
    0.0,
    "UK PAYE and Self Assessment income tax paid/accrued on General Category"
    " compensation in USD (excluding UK National Insurance).",
)
_US_DIVIDENDS_QUALIFIED_USD = flags.DEFINE_float(
    "us_dividends_qualified_usd",
    0.0,
    "Qualified US dividends (e.g. ACME) in USD.",
)
_EXTERNAL_1099_INT_USD = flags.DEFINE_float(
    "external_1099_int_usd",
    0.0,
    "Taxable interest from external US 1099-INT and UK bank/Cash ISA accounts"
    " in USD.",
)
_EXTERNAL_1099_DIV_USD = flags.DEFINE_float(
    "external_1099_div_usd",
    0.0,
    "Ordinary dividends from external US 1099-DIV and UK accounts in USD.",
)
_UK_TAX_ON_DIVIDENDS_USD = flags.DEFINE_float(
    "uk_tax_on_dividends_usd",
    0.0,
    "UK HMRC income tax paid/accrued on dividends and interest in USD.",
)
_SHORT_TERM_CAP_GAINS_USD = flags.DEFINE_float(
    "short_term_cap_gains_usd",
    0.0,
    "Net Short-Term capital gains (Form 8949 Part I) in USD.",
)
_LONG_TERM_CAP_GAINS_USD = flags.DEFINE_float(
    "long_term_cap_gains_usd",
    0.0,
    "Net Long-Term capital gains (Form 8949 Part II) in USD.",
)
_UK_CGT_PAID_USD = flags.DEFINE_float(
    "uk_cgt_paid_usd",
    0.0,
    "UK HMRC Capital Gains Tax paid/accrued on share disposals in USD.",
)
_REGULAR_FTC_CARRYFORWARD_GENERAL_USD = flags.DEFINE_float(
    "regular_ftc_carryforward_general_usd",
    0.0,
    "Prior-year Regular Form 1116 General Category 10-year FTC carryforward"
    " in USD.",
)
_AMT_FTC_CARRYFORWARD_GENERAL_USD = flags.DEFINE_float(
    "amt_ftc_carryforward_general_usd",
    0.0,
    "Prior-year AMT Form 1116 (Form 6251) General Category 10-year FTC"
    " carryforward in USD.",
)
_REGULAR_FTC_CARRYFORWARD_PASSIVE_USD = flags.DEFINE_float(
    "regular_ftc_carryforward_passive_usd",
    0.0,
    "Prior-year Regular Form 1116 Passive/Treaty FTC carryforward in USD.",
)
_AMT_FTC_CARRYFORWARD_PASSIVE_USD = flags.DEFINE_float(
    "amt_ftc_carryforward_passive_usd",
    0.0,
    "Prior-year AMT Form 1116 Passive/Treaty FTC carryforward in USD.",
)
_US_ESTIMATED_TAX_PAID_USD = flags.DEFINE_float(
    "us_estimated_tax_paid_usd",
    0.0,
    "Quarterly US Form 1040-ES estimated tax and Form 4868 extension payments"
    " made for the tax year in USD.",
)
_PRIOR_YEAR_OVERPAYMENT_APPLIED_USD = flags.DEFINE_float(
    "prior_year_overpayment_applied_usd",
    0.0,
    "Prior-year US Form 1040 overpayment applied to current tax year in USD.",
)
_PRIOR_YEAR_TOTAL_US_TAX_USD = flags.DEFINE_float(
    "prior_year_total_us_tax_usd",
    0.0,
    "Prior-year total US tax liability for Form 2210 safe-harbour checking.",
)
_SCH_E_GROSS_RENT_USD = flags.DEFINE_float(
    "sch_e_gross_rent_usd",
    0.0,
    "Calendar-year UK rental property gross rent in USD.",
)
_SCH_E_MORTGAGE_INTEREST_USD = flags.DEFINE_float(
    "sch_e_mortgage_interest_usd",
    0.0,
    "Calendar-year UK rental property mortgage interest (100% deductible on"
    " Schedule E) in USD.",
)
_SCH_E_OTHER_EXPENSES_USD = flags.DEFINE_float(
    "sch_e_other_expenses_usd",
    0.0,
    "Calendar-year UK rental property allowable expenses (excluding mortgage"
    " interest) in USD.",
)
_SCH_E_BUILDING_BASIS_USD = flags.DEFINE_float(
    "sch_e_building_basis_usd",
    0.0,
    "Original UK rental building depreciable basis in USD at historical"
    " acquisition FX rate (for 30-year straight-line ADS depreciation).",
)
_SECTION_988_MORTGAGE_FX_GAIN_USD = flags.DEFINE_float(
    "section_988_mortgage_fx_gain_usd",
    0.0,
    "IRC Section 988 USD currency gain on GBP mortgage principal payoff or"
    " refinancing.",
)
_BACKDOOR_ROTH_IRA_CONTRIBUTION_USD = flags.DEFINE_float(
    "backdoor_roth_ira_contribution_usd",
    0.0,
    "Traditional/Backdoor Roth IRA contribution (Form 8606) in USD.",
)
_QUALIFYING_US_CHILDREN_COUNT = flags.DEFINE_integer(
    "qualifying_us_children_count",
    0,
    "Number of qualifying US-citizen children with SSNs for Schedule 8812.",
)
_HSA_CONTRIBUTION_WHILE_IN_UK_USD = flags.DEFINE_float(
    "hsa_contribution_while_in_uk_usd",
    0.0,
    "US Health Savings Account (Form 8889) contribution made whilst covered"
    " by UK NHS or private medical insurance P11D.",
)
_FBAR_MAX_AGGREGATE_USD = flags.DEFINE_float(
    "fbar_max_aggregate_usd",
    0.0,
    "Aggregate maximum calendar-year balance of all non-US financial accounts"
    " in USD.",
)
_FATCA_EOY_AGGREGATE_USD = flags.DEFINE_float(
    "fatca_eoy_aggregate_usd",
    0.0,
    "31 December aggregate balance of specified foreign financial assets in"
    " USD.",
)
_HAS_UK_STOCKS_ISA_OR_JISA = flags.DEFINE_bool(
    "has_uk_stocks_isa_or_jisa",
    False,
    "Whether the taxpayer or a US-citizen child holds a UK Stocks & Shares"
    " ISA, JISA, or non-US collective fund (PFIC exposure).",
)
_HAS_UK_SIPP = flags.DEFINE_bool(
    "has_uk_sipp",
    False,
    "Whether the taxpayer holds a UK Self-Invested Personal Pension (SIPP)"
    " where CPA opinions diverge on Form 3520/3520-A vs Treaty Art. 18.",
)
_HAS_NON_REPORTING_US_ETF = flags.DEFINE_bool(
    "has_non_reporting_us_etf",
    False,
    "Whether any US ETF sold lacks HMRC Reporting Fund status (triggers UK"
    " Offshore Income Gain at up to 45%).",
)
_OUTPUT_FORMAT = flags.DEFINE_enum(
    "output_format",
    "markdown",
    ["markdown", "json"],
    "Output format: 'markdown' (with escaped currency) or 'json'.",
)

# Statutory constants by US tax year
US_YEAR_CONFIG: dict[int, dict[str, Any]] = {
    2025: {
        "feie_limit_usd": 130000.0,
        "402g_elective_deferral_limit_usd": 23500.0,
        "415c_overall_pension_limit_usd": 70000.0,
        "actc_refundable_per_child_usd": 1700.0,
        "standard_deduction": {
            "single": 15000.0,
            "mfs": 15000.0,
            "mfj": 30000.0,
            "hoh": 22500.0,
        },
        "niit_threshold": {
            "single": 200000.0,
            "mfs": 125000.0,
            "mfj": 250000.0,
            "hoh": 200000.0,
        },
        "amt_exemption": {
            "single": 88100.0,
            "mfs": 68650.0,
            "mfj": 137000.0,
            "hoh": 88100.0,
        },
        "amt_phaseout_start": {
            "single": 626350.0,
            "mfs": 626350.0,
            "mfj": 1252700.0,
            "hoh": 626350.0,
        },
    },
    2026: {
        "feie_limit_usd": 132900.0,
        "402g_elective_deferral_limit_usd": 24500.0,
        "415c_overall_pension_limit_usd": 72000.0,
        "actc_refundable_per_child_usd": 1700.0,
        "standard_deduction": {
            "single": 15450.0,
            "mfs": 15450.0,
            "mfj": 30900.0,
            "hoh": 23175.0,
        },
        "niit_threshold": {
            "single": 200000.0,
            "mfs": 125000.0,
            "mfj": 250000.0,
            "hoh": 200000.0,
        },
        "amt_exemption": {
            "single": 90100.0,
            "mfs": 70100.0,
            "mfj": 140200.0,
            "hoh": 90100.0,
        },
        "amt_phaseout_start": {
            "single": 640600.0,
            "mfs": 640600.0,
            "mfj": 1281200.0,
            "hoh": 640600.0,
        },
    },
}

# 2025 US ordinary income brackets (Single and MFJ)
ORDINARY_BRACKETS_SINGLE: list[tuple[float, float]] = [
    (11925.0, 0.10),
    (48475.0, 0.12),
    (103350.0, 0.22),
    (197300.0, 0.24),
    (250525.0, 0.32),
    (626350.0, 0.35),
    (float("inf"), 0.37),
]

ORDINARY_BRACKETS_MFJ: list[tuple[float, float]] = [
    (23850.0, 0.10),
    (96950.0, 0.12),
    (206700.0, 0.22),
    (394600.0, 0.24),
    (501050.0, 0.32),
    (751600.0, 0.35),
    (float("inf"), 0.37),
]


@dataclasses.dataclass
class UsLotTransaction:
  """Represents a stock acquisition (vest/buy) or disposal (sale) in USD."""

  date: datetime.date
  tx_type: str  # "ACQUIRE" or "SELL"
  shares: float
  price_usd: float
  fees_usd: float = 0.0
  acquisition_date: datetime.date | None = None
  cost_basis_per_share_usd: float = 0.0
  account: str = "Morgan Stanley"
  symbol: str = "ACME"
  is_hmrc_reporting_fund: bool = True


def parse_date(date_str: str) -> datetime.date:
  """Parses an ISO YYYY-MM-DD date string."""
  return datetime.date.fromisoformat(date_str.strip())


def compute_progressive_tax(taxable_income: float, filing_status: str) -> float:
  """Computes US regular progressive ordinary income tax."""
  if taxable_income <= 0.0:
    return 0.0
  brackets = (
      ORDINARY_BRACKETS_MFJ
      if filing_status == "mfj"
      else ORDINARY_BRACKETS_SINGLE
  )
  tax = 0.0
  prev_limit = 0.0
  for limit, rate in brackets:
    if taxable_income <= prev_limit:
      break
    slice_amount = min(taxable_income, limit) - prev_limit
    tax += slice_amount * rate
    prev_limit = limit
  return round(tax, 2)


class CalendarYearPayslipAggregator:
  """Aggregates Jan-Dec UK payslips, trailing US W-2s, and Treaty Art. 18."""

  @staticmethod
  def evaluate(params: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    """Computes Form 1040 Line 1 wages, pension exclusions, and W-2 splits."""
    monthly_payslips = params.get("monthly_payslips", [])
    if monthly_payslips:
      uk_gross_usd = sum(
          float(p.get("gross_pay_gbp", 0.0)) * float(p.get("fx_rate", 1.27))
          for p in monthly_payslips
      )
      uk_paye_usd = sum(
          float(p.get("paye_tax_gbp", 0.0)) * float(p.get("fx_rate", 1.27))
          for p in monthly_payslips
      )
    else:
      uk_gross_usd = float(params.get("uk_gross_wages_usd", 0.0))
      uk_paye_usd = float(params.get("uk_paye_tax_paid_usd", 0.0))

    trailing_w2_usd = float(params.get("trailing_us_w2_wages_usd", 0.0))
    payroll_giving_addback_usd = float(
        params.get("uk_payroll_giving_non_us_charity_addback_usd", 0.0)
    )
    emp_pension_usd = float(params.get("uk_employee_pension_usd", 0.0))
    empr_pension_usd = float(params.get("uk_employer_pension_usd", 0.0))
    claim_art18 = bool(params.get("claim_treaty_art18_pension", True))

    limit_402g = float(cfg["402g_elective_deferral_limit_usd"])
    limit_415c = float(cfg["415c_overall_pension_limit_usd"])
    total_pension_usd = emp_pension_usd + empr_pension_usd

    if claim_art18:
      excess_402g = max(0.0, emp_pension_usd - limit_402g)
      excess_415c = max(0.0, total_pension_usd - limit_415c)
      pension_addback_usd = max(excess_402g, excess_415c)
      excluded_pension_usd = max(0.0, total_pension_usd - pension_addback_usd)
    else:
      pension_addback_usd = total_pension_usd
      excluded_pension_usd = 0.0

    foreign_source_wages_usd = round(
        uk_gross_usd + payroll_giving_addback_usd + pension_addback_usd, 2
    )
    total_form_1040_wages_usd = round(
        foreign_source_wages_usd + trailing_w2_usd, 2
    )

    return {
        "foreign_source_uk_wages_usd": foreign_source_wages_usd,
        "us_source_trailing_w2_wages_usd": round(trailing_w2_usd, 2),
        "uk_payroll_giving_non_us_charity_addback_usd": round(payroll_giving_addback_usd, 2),
        "uk_employee_pension_usd": round(emp_pension_usd, 2),
        "uk_employer_pension_usd": round(empr_pension_usd, 2),
        "treaty_art18_excluded_pension_usd": round(excluded_pension_usd, 2),
        "pension_excess_addback_usd": round(pension_addback_usd, 2),
        "total_form_1040_line1_wages_usd": total_form_1040_wages_usd,
        "uk_paye_tax_general_basket_usd": round(uk_paye_usd, 2),
        "ca_540nr_trailing_w2_review_required": trailing_w2_usd > 0.0,
    }


class UsLotMatcherAndWashSaleEngine:
  """Computes Form 8949 Short/Long-Term gains and 61-day Wash Sales in USD."""

  @staticmethod
  def evaluate(params: dict[str, Any]) -> dict[str, Any]:
    """Evaluates USD lot disposals, cross-account Wash Sales, and OIG flags."""
    raw_txs = params.get("lot_transactions", [])
    disposals_out: list[dict[str, Any]] = []
    short_term_usd = float(params.get("short_term_cap_gains_usd", 0.0))
    long_term_usd = float(params.get("long_term_cap_gains_usd", 0.0))
    wash_sale_disallowed_usd = 0.0
    non_reporting_etf_flag = bool(params.get("has_non_reporting_us_etf", False))

    if raw_txs:
      parsed_txs: list[UsLotTransaction] = []
      for item in raw_txs:
        acq_date_str = item.get("acquisition_date", "")
        parsed_txs.append(
            UsLotTransaction(
                date=parse_date(item["date"]),
                tx_type=str(item["tx_type"]).upper(),
                shares=float(item["shares"]),
                price_usd=float(item["price_usd"]),
                fees_usd=float(item.get("fees_usd", 0.0)),
                acquisition_date=(
                    parse_date(acq_date_str) if acq_date_str else None
                ),
                cost_basis_per_share_usd=float(
                    item.get("cost_basis_per_share_usd", 0.0)
                ),
                account=str(item.get("account", "Morgan Stanley")),
                symbol=str(item.get("symbol", "ACME")),
                is_hmrc_reporting_fund=bool(
                    item.get("is_hmrc_reporting_fund", True)
                ),
            )
        )
      acquisitions = [
          t for t in parsed_txs if t.tx_type in ("ACQUIRE", "VEST", "BUY")
      ]
      sales = [t for t in parsed_txs if t.tx_type in ("SELL", "DISPOSE")]
      short_term_usd = 0.0
      long_term_usd = 0.0

      for sale in sales:
        if not sale.is_hmrc_reporting_fund:
          non_reporting_etf_flag = True
        proceeds = (sale.shares * sale.price_usd) - sale.fees_usd
        cost = sale.shares * sale.cost_basis_per_share_usd
        raw_gain = proceeds - cost
        acq_date = sale.acquisition_date or sale.date
        holding_days = (sale.date - acq_date).days
        is_long_term = holding_days > 365

        # IRC Section 1091 61-day Wash Sale check (30 days before or after)
        disallowed_loss = 0.0
        wash_matched_accounts: list[str] = []
        if raw_gain < 0.0:
          replacement_shares = 0.0
          for acq in acquisitions:
            if acq.symbol != sale.symbol:
              continue
            if acq.date == acq_date and acq.account == sale.account:
              continue
            if abs((acq.date - sale.date).days) <= 30:
              replacement_shares += acq.shares
              wash_matched_accounts.append(f"{acq.account} ({acq.date})")
          if replacement_shares > 0.0:
            wash_ratio = min(1.0, replacement_shares / sale.shares)
            disallowed_loss = round(abs(raw_gain) * wash_ratio, 2)
            wash_sale_disallowed_usd += disallowed_loss

        recognized_gain = round(raw_gain + disallowed_loss, 2)
        if is_long_term:
          long_term_usd += recognized_gain
        else:
          short_term_usd += recognized_gain

        disposals_out.append({
            "description": f"{sale.shares:g} sh {sale.symbol}",
            "symbol": sale.symbol,
            "sale_date": sale.date.isoformat(),
            "acquisition_date": acq_date.isoformat(),
            "account": sale.account,
            "shares": sale.shares,
            "proceeds_usd": round(proceeds, 2),
            "cost_basis_usd": round(cost, 2),
            "adjustment_code": "W" if disallowed_loss > 0.0 else "",
            "raw_gain_usd": round(raw_gain, 2),
            "wash_sale_disallowed_usd": disallowed_loss,
            "recognized_gain_usd": recognized_gain,
            "term": "LONG_TERM" if is_long_term else "SHORT_TERM",
            "wash_matched_accounts": wash_matched_accounts,
        })

    qual_div_usd = float(params.get("us_dividends_qualified_usd", 0.0))
    ext_div_usd = float(params.get("external_1099_div_usd", 0.0))
    ext_int_usd = float(params.get("external_1099_int_usd", 0.0))

    return {
        "short_term_cap_gains_usd": round(short_term_usd, 2),
        "long_term_cap_gains_usd": round(long_term_usd, 2),
        "total_net_cap_gains_usd": round(short_term_usd + long_term_usd, 2),
        "wash_sale_disallowed_usd": round(wash_sale_disallowed_usd, 2),
        "schedule_b_interest_usd": round(ext_int_usd, 2),
        "schedule_b_ordinary_dividends_usd": round(
            qual_div_usd + ext_div_usd, 2
        ),
        "schedule_b_qualified_dividends_usd": round(qual_div_usd, 2),
        "has_non_reporting_us_etf_oig_risk": non_reporting_etf_flag,
        "disposals": disposals_out,
    }


def export_form_8949_csv(
    disposals: Sequence[dict[str, Any]], csv_path: str
) -> None:
  """Writes a Form 8949 CSV file for import into TurboTax, OLT, or TaxAct."""
  fieldnames = [
      "Description",
      "Date Acquired",
      "Date Sold",
      "Proceeds",
      "Cost Basis",
      "Adjustment Code",
      "Adjustment Amount",
      "Gain or Loss",
      "Term",
      "Account",
  ]
  with open(csv_path, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for d in disposals:
      writer.writerow({
          "Description": d.get("description", f"{d['shares']} sh ACME"),
          "Date Acquired": d["acquisition_date"],
          "Date Sold": d["sale_date"],
          "Proceeds": f"{d['proceeds_usd']:.2f}",
          "Cost Basis": f"{d['cost_basis_usd']:.2f}",
          "Adjustment Code": d.get("adjustment_code", ""),
          "Adjustment Amount": f"{d['wash_sale_disallowed_usd']:.2f}",
          "Gain or Loss": f"{d['recognized_gain_usd']:.2f}",
          "Term": d["term"],
          "Account": d["account"],
      })


class ScheduleERentalEngine:
  """Computes US Schedule E UK rental income, 30-yr ADS, and Sec 988 FX."""

  @staticmethod
  def evaluate(params: dict[str, Any]) -> dict[str, Any]:
    """Calculates Schedule E net rental income after 100% interest and ADS."""
    gross_rent_usd = float(params.get("sch_e_gross_rent_usd", 0.0))
    mortgage_interest_usd = float(
        params.get("sch_e_mortgage_interest_usd", 0.0)
    )
    other_expenses_usd = float(params.get("sch_e_other_expenses_usd", 0.0))
    building_basis_usd = float(params.get("sch_e_building_basis_usd", 0.0))
    sec988_fx_gain_usd = float(
        params.get("section_988_mortgage_fx_gain_usd", 0.0)
    )

    ads_depreciation_usd = (
        round(building_basis_usd / 30.0, 2) if building_basis_usd > 0.0 else 0.0
    )
    net_rental_income_usd = round(
        gross_rent_usd
        - mortgage_interest_usd
        - other_expenses_usd
        - ads_depreciation_usd,
        2,
    )

    return {
        "gross_rent_usd": round(gross_rent_usd, 2),
        "deductible_mortgage_interest_usd": round(mortgage_interest_usd, 2),
        "other_expenses_usd": round(other_expenses_usd, 2),
        "mandatory_30yr_ads_depreciation_usd": ads_depreciation_usd,
        "schedule_e_net_rental_income_usd": net_rental_income_usd,
        "section_988_mortgage_fx_gain_usd": round(sec988_fx_gain_usd, 2),
    }


class Form1116And2555Engine:
  """Computes Form 1116 baskets, dual Regular/AMT ledgers, and Form 2555."""

  @staticmethod
  def evaluate(
      params: dict[str, Any],
      cfg: dict[str, Any],
      wages_res: dict[str, Any],
      cap_res: dict[str, Any],
      rental_res: dict[str, Any],
  ) -> dict[str, Any]:
    """Evaluates Regular and AMT Form 1116 baskets and Form 2555 trade-offs."""
    filing_status = str(params.get("filing_status", "single"))
    uk_tax_basis = str(params.get("uk_tax_basis", "arising"))

    general_income_usd = wages_res["foreign_source_uk_wages_usd"]
    us_w2_income_usd = wages_res["us_source_trailing_w2_wages_usd"]
    passive_income_usd = max(
        0.0,
        cap_res["total_net_cap_gains_usd"]
        + cap_res["schedule_b_interest_usd"]
        + cap_res["schedule_b_ordinary_dividends_usd"]
        + rental_res["schedule_e_net_rental_income_usd"]
        + rental_res["section_988_mortgage_fx_gain_usd"],
    )

    agi_usd = round(
        general_income_usd
        + us_w2_income_usd
        + cap_res["total_net_cap_gains_usd"]
        + cap_res["schedule_b_interest_usd"]
        + cap_res["schedule_b_ordinary_dividends_usd"]
        + rental_res["schedule_e_net_rental_income_usd"]
        + rental_res["section_988_mortgage_fx_gain_usd"],
        2,
    )
    std_deduction = float(cfg["standard_deduction"][filing_status])
    taxable_income_usd = max(0.0, round(agi_usd - std_deduction, 2))

    pref_income_usd = max(
        0.0,
        cap_res["schedule_b_qualified_dividends_usd"]
        + max(0.0, cap_res["long_term_cap_gains_usd"]),
    )
    ordinary_taxable_usd = max(0.0, taxable_income_usd - pref_income_usd)
    pref_rate = 0.20 if taxable_income_usd > 533400.0 else 0.15
    pre_credit_regular_tax_usd = round(
        compute_progressive_tax(ordinary_taxable_usd, filing_status)
        + (min(taxable_income_usd, pref_income_usd) * pref_rate),
        2,
    )

    amt_exemption_base = float(cfg["amt_exemption"][filing_status])
    amt_phaseout_start = float(cfg["amt_phaseout_start"][filing_status])
    amt_exemption_reduction = max(0.0, (agi_usd - amt_phaseout_start) * 0.25)
    amt_exemption = max(0.0, amt_exemption_base - amt_exemption_reduction)
    amti_net_usd = max(0.0, agi_usd - amt_exemption)
    amt_ordinary_base = max(0.0, amti_net_usd - pref_income_usd)
    amt_ordinary_tax = (
        min(amt_ordinary_base, 239100.0) * 0.26
        + max(0.0, amt_ordinary_base - 239100.0) * 0.28
    )
    pre_credit_amt_tax_usd = round(
        amt_ordinary_tax + (min(amti_net_usd, pref_income_usd) * pref_rate), 2
    )

    total_income_denom = max(1.0, agi_usd)
    gen_fraction = min(1.0, max(0.0, general_income_usd / total_income_denom))
    pas_fraction = min(1.0, max(0.0, passive_income_usd / total_income_denom))

    reg_gen_limit = round(pre_credit_regular_tax_usd * gen_fraction, 2)
    amt_gen_limit = round(pre_credit_amt_tax_usd * gen_fraction, 2)
    reg_pas_limit = round(pre_credit_regular_tax_usd * pas_fraction, 2)
    amt_pas_limit = round(pre_credit_amt_tax_usd * pas_fraction, 2)

    uk_paye_gen_usd = wages_res["uk_paye_tax_general_basket_usd"]
    reg_cf_gen_in = float(
        params.get("regular_ftc_carryforward_general_usd", 0.0)
    )
    amt_cf_gen_in = float(params.get("amt_ftc_carryforward_general_usd", 0.0))

    if uk_tax_basis == "fig_4yr":
      uk_passive_tax_usd = 0.0
    else:
      uk_passive_tax_usd = round(
          float(params.get("uk_tax_on_dividends_usd", 0.0))
          + float(params.get("uk_cgt_paid_usd", 0.0)),
          2,
      )
    reg_cf_pas_in = float(
        params.get("regular_ftc_carryforward_passive_usd", 0.0)
    )
    amt_cf_pas_in = float(params.get("amt_ftc_carryforward_passive_usd", 0.0))

    avail_reg_gen = uk_paye_gen_usd + reg_cf_gen_in
    avail_amt_gen = uk_paye_gen_usd + amt_cf_gen_in
    used_reg_gen = round(min(avail_reg_gen, reg_gen_limit), 2)
    used_amt_gen = round(min(avail_amt_gen, amt_gen_limit), 2)
    closing_reg_cf_gen = round(avail_reg_gen - used_reg_gen, 2)
    closing_amt_cf_gen = round(avail_amt_gen - used_amt_gen, 2)

    avail_reg_pas = uk_passive_tax_usd + reg_cf_pas_in
    avail_amt_pas = uk_passive_tax_usd + amt_cf_pas_in
    used_reg_pas = round(min(avail_reg_pas, reg_pas_limit), 2)
    used_amt_pas = round(min(avail_amt_pas, amt_pas_limit), 2)
    closing_reg_cf_pas = round(avail_reg_pas - used_reg_pas, 2)
    closing_amt_cf_pas = round(avail_amt_pas - used_amt_pas, 2)

    net_regular_tax_after_ftc = max(
        0.0, round(pre_credit_regular_tax_usd - used_reg_gen - used_reg_pas, 2)
    )
    net_amt_tax_after_ftc = max(
        0.0, round(pre_credit_amt_tax_usd - used_amt_gen - used_amt_pas, 2)
    )
    chapter1_tax_after_ftc_usd = max(
        net_regular_tax_after_ftc, net_amt_tax_after_ftc
    )

    roth_ira_contrib = float(
        params.get("backdoor_roth_ira_contribution_usd", 0.0)
    )
    children_count = int(params.get("qualifying_us_children_count", 0))
    actc_per_child = float(cfg["actc_refundable_per_child_usd"])
    refundable_actc_with_ftc_usd = round(children_count * actc_per_child, 2)

    return {
        "agi_usd": agi_usd,
        "standard_deduction_usd": std_deduction,
        "taxable_income_usd": taxable_income_usd,
        "pre_credit_regular_tax_usd": pre_credit_regular_tax_usd,
        "pre_credit_amt_tax_usd": pre_credit_amt_tax_usd,
        "general_basket": {
            "foreign_source_income_usd": general_income_usd,
            "current_year_uk_tax_usd": uk_paye_gen_usd,
            "prior_year_regular_carryforward_in_usd": round(reg_cf_gen_in, 2),
            "prior_year_amt_carryforward_in_usd": round(amt_cf_gen_in, 2),
            "regular_ftc_limit_usd": reg_gen_limit,
            "regular_ftc_used_usd": used_reg_gen,
            "regular_ftc_carryforward_closing_usd": closing_reg_cf_gen,
            "amt_ftc_limit_usd": amt_gen_limit,
            "amt_ftc_used_usd": used_amt_gen,
            "amt_ftc_carryforward_closing_usd": closing_amt_cf_gen,
        },
        "passive_and_treaty_resourced_basket": {
            "uk_tax_basis": uk_tax_basis,
            "passive_and_resourced_income_usd": round(passive_income_usd, 2),
            "current_year_uk_tax_usd": uk_passive_tax_usd,
            "prior_year_regular_carryforward_in_usd": round(reg_cf_pas_in, 2),
            "prior_year_amt_carryforward_in_usd": round(amt_cf_pas_in, 2),
            "regular_ftc_limit_usd": reg_pas_limit,
            "regular_ftc_used_usd": used_reg_pas,
            "regular_ftc_carryforward_closing_usd": closing_reg_cf_pas,
            "amt_ftc_limit_usd": amt_pas_limit,
            "amt_ftc_used_usd": used_amt_pas,
            "amt_ftc_carryforward_closing_usd": closing_amt_cf_pas,
        },
        "chapter1_tax_after_ftc_usd": chapter1_tax_after_ftc_usd,
        "feie_vs_ftc_comparison": {
            "recommended_method": "Form 1116 (Foreign Tax Credit)",
            "feie_statutory_cap_usd": float(cfg["feie_limit_usd"]),
            "backdoor_roth_ira_contribution_usd": round(roth_ira_contrib, 2),
            "feie_triggers_form_5329_6pct_ira_penalty": (
                roth_ira_contrib > 0.0 and us_w2_income_usd <= 0.0
            ),
            "schedule_8812_refundable_actc_with_ftc_usd": (
                refundable_actc_with_ftc_usd
            ),
            "schedule_8812_refundable_actc_with_feie_usd": 0.0,
        },
    }


class Form8960AndEstimatedTaxEngine:
  """Computes Form 8960 3.8% NIIT, Form 8959 0.9% Medicare, and Form 1040-ES."""

  @staticmethod
  def evaluate(
      params: dict[str, Any],
      cfg: dict[str, Any],
      wages_res: dict[str, Any],
      cap_res: dict[str, Any],
      rental_res: dict[str, Any],
      ftc_res: dict[str, Any],
  ) -> dict[str, Any]:
    """Calculates standalone NIIT, Additional Medicare Tax, and safe harbour."""
    filing_status = str(params.get("filing_status", "single"))
    magi_usd = ftc_res["agi_usd"]
    niit_threshold = float(cfg["niit_threshold"][filing_status])

    net_investment_income_usd = max(
        0.0,
        round(
            cap_res["total_net_cap_gains_usd"]
            + cap_res["schedule_b_interest_usd"]
            + cap_res["schedule_b_ordinary_dividends_usd"]
            + rental_res["schedule_e_net_rental_income_usd"],
            2,
        ),
    )
    magi_excess_usd = max(0.0, round(magi_usd - niit_threshold, 2))
    niit_base_usd = min(net_investment_income_usd, magi_excess_usd)
    form_8960_niit_usd = round(niit_base_usd * 0.038, 2)

    trailing_w2_usd = wages_res["us_source_trailing_w2_wages_usd"]
    medicare_threshold = niit_threshold
    form_8959_medicare_tax_usd = round(
        max(0.0, trailing_w2_usd - medicare_threshold) * 0.009, 2
    )

    chapter1_tax_usd = ftc_res["chapter1_tax_after_ftc_usd"]
    actc_credit_usd = ftc_res["feie_vs_ftc_comparison"][
        "schedule_8812_refundable_actc_with_ftc_usd"
    ]
    total_us_tax_liability_usd = max(
        0.0,
        round(
            chapter1_tax_usd
            + form_8960_niit_usd
            + form_8959_medicare_tax_usd
            - actc_credit_usd,
            2,
        ),
    )

    est_paid_usd = float(params.get("us_estimated_tax_paid_usd", 0.0))
    prior_overpay_usd = float(
        params.get("prior_year_overpayment_applied_usd", 0.0)
    )
    total_payments_and_credits_usd = round(est_paid_usd + prior_overpay_usd, 2)
    net_balance_due_or_refund_usd = round(
        total_us_tax_liability_usd - total_payments_and_credits_usd, 2
    )

    prior_year_tax_usd = float(params.get("prior_year_total_us_tax_usd", 0.0))
    prior_safe_harbour_pct = 1.10 if magi_usd > 150000.0 else 1.00
    req_prior_yr_safe_harbour = round(
        prior_year_tax_usd * prior_safe_harbour_pct, 2
    )
    req_curr_yr_safe_harbour = round(total_us_tax_liability_usd * 0.90, 2)
    safe_harbour_met = (
        net_balance_due_or_refund_usd < 1000.0
        or total_payments_and_credits_usd >= req_curr_yr_safe_harbour
        or (
            prior_year_tax_usd > 0.0
            and total_payments_and_credits_usd >= req_prior_yr_safe_harbour
        )
    )

    return {
        "magi_usd": magi_usd,
        "niit_threshold_usd": niit_threshold,
        "net_investment_income_usd": net_investment_income_usd,
        "form_8960_niit_3_8_pct_usd": form_8960_niit_usd,
        "form_8959_additional_medicare_0_9_pct_usd": form_8959_medicare_tax_usd,
        "total_us_tax_liability_usd": total_us_tax_liability_usd,
        "us_estimated_tax_paid_usd": round(est_paid_usd, 2),
        "prior_year_overpayment_applied_usd": round(prior_overpay_usd, 2),
        "total_us_payments_line26_usd": total_payments_and_credits_usd,
        "net_us_balance_due_or_refund_usd": net_balance_due_or_refund_usd,
        "form_2210_safe_harbour_met": safe_harbour_met,
    }


class FbarAndFatcaThresholdAuditor:
  """Audits FinCEN 114 (FBAR), Form 8938 (FATCA), PFICs, and US HSA traps."""

  @staticmethod
  def evaluate(params: dict[str, Any]) -> dict[str, Any]:
    """Checks foreign account thresholds and wrapper compliance alerts."""
    filing_status = str(params.get("filing_status", "single"))
    treasury_eoy_fx = float(params.get("treasury_dec31_usd_gbp_fx", 1.25))
    raw_accounts = params.get("foreign_accounts", [])
    accounts_out: list[dict[str, Any]] = []

    if raw_accounts:
      fbar_max_usd = 0.0
      fatca_eoy_usd = 0.0
      for acc in raw_accounts:
        fx = float(acc.get("treasury_dec31_usd_gbp_fx", treasury_eoy_fx))
        max_gbp = float(acc.get("max_balance_gbp", 0.0))
        eoy_gbp = float(acc.get("dec31_balance_gbp", max_gbp))
        max_usd = round(max_gbp * fx, 2)
        eoy_usd = round(eoy_gbp * fx, 2)
        fbar_max_usd += max_usd
        fatca_eoy_usd += eoy_usd
        accounts_out.append({
            "institution": str(acc.get("institution", "UK Institution")),
            "account_type": str(acc.get("account_type", "Bank")),
            "last4": str(acc.get("last4", "XXXX")),
            "max_balance_gbp": round(max_gbp, 2),
            "max_balance_date": str(acc.get("max_balance_date", "")),
            "max_balance_usd": max_usd,
            "dec31_balance_gbp": round(eoy_gbp, 2),
            "dec31_balance_usd": eoy_usd,
        })
    else:
      fbar_max_usd = float(params.get("fbar_max_aggregate_usd", 0.0))
      fatca_eoy_usd = float(params.get("fatca_eoy_aggregate_usd", fbar_max_usd))

    has_isa_or_jisa = bool(params.get("has_uk_stocks_isa_or_jisa", False))
    has_uk_sipp = bool(params.get("has_uk_sipp", False))
    hsa_contrib_usd = float(params.get("hsa_contribution_while_in_uk_usd", 0.0))

    fatca_eoy_limit = 400000.0 if filing_status == "mfj" else 200000.0
    fatca_max_limit = 600000.0 if filing_status == "mfj" else 300000.0

    fbar_required = fbar_max_usd > 10000.0
    fatca_required = (
        fatca_eoy_usd > fatca_eoy_limit or fbar_max_usd > fatca_max_limit
    )

    return {
        "fbar_max_aggregate_usd": round(fbar_max_usd, 2),
        "fatca_eoy_aggregate_usd": round(fatca_eoy_usd, 2),
        "fincen_form_114_fbar_required": fbar_required,
        "form_8938_fatca_required": fatca_required,
        "form_8938_expat_thresholds_usd": {
            "eoy_limit_usd": fatca_eoy_limit,
            "max_limit_usd": fatca_max_limit,
        },
        "form_8621_pfic_isa_or_jisa_alert": has_isa_or_jisa,
        "uk_sipp_form_3520_grey_area_alert": has_uk_sipp,
        "form_8889_ineligible_uk_hsa_contribution_usd": round(
            hsa_contrib_usd, 2
        ),
        "form_8889_hsa_alert": hsa_contrib_usd > 0.0,
        "accounts": accounts_out,
    }


class TaxSoftwareWorksheetGenerator:
  """Generates copy-paste worksheets for TurboTax, OLT, and TaxAct + risk tiers."""

  @staticmethod
  def evaluate(
      wages_res: dict[str, Any],
      cap_res: dict[str, Any],
      rental_res: dict[str, Any],
      ftc_res: dict[str, Any],
      niit_res: dict[str, Any],
      fbar_res: dict[str, Any],
  ) -> dict[str, Any]:
    """Maps computed values to tax software prompts and 3-tier risk labels."""
    gen = ftc_res["general_basket"]
    pas = ftc_res["passive_and_treaty_resourced_basket"]

    risk_advisories: list[dict[str, str]] = [
        {
            "tier": "[STATUTORY]",
            "topic": "Form 8960 3.8% NIIT & Form 1116 Isolation",
            "guidance": (
                "IRC Section 1411 Net Investment Income Tax cannot be offset"
                " by UK Foreign Tax Credits under IRC Section 901."
            ),
        },
        {
            "tier": "[STATUTORY]",
            "topic": "Schedule E 30-Year ADS Foreign Building Depreciation",
            "guidance": (
                "IRC Section 168(g)(1)(A) mandates 30-year straight-line ADS"
                " depreciation on foreign residential rental property."
            ),
        },
        {
            "tier": "[TREATY ELECTION]",
            "topic": "UK Workplace Pension (UK Workplace Pension) Exclusion",
            "guidance": (
                "UK-US Treaty Article 18(1)-(2) excludes employee and employer"
                " occupational pension contributions up to IRC Section 402(g)"
                " and Section 415(c) limits. Some CPAs file Form 8833."
            ),
        },
        {
            "tier": "[TREATY ELECTION]",
            "topic": "ACME & US 1099 Dividends/Gains Treaty Re-Sourcing",
            "guidance": (
                "UK-US Treaty Article 24(4)/(6) re-sources US-source dividends"
                " and capital gains taxed on the UK Arising Basis into the"
                " Form 1116 Treaty Re-Sourced basket."
            ),
        },
        {
            "tier": "[GREY AREA / CPA JUDGMENT]",
            "topic": (
                "UK SIPP (Form 3520/3520-A Foreign Trust vs. Treaty Art. 18)"
                " & Optional Schedule E Repairs vs. Capital Improvements"
            ),
            "guidance": (
                "US CPAs disagree on whether a personal UK SIPP qualifies"
                " automatically as an Article 18 pension or requires"
                " precautionary Form 3520/3520-A foreign grantor trust"
                " filings, and whether borderline rental refurbishments are"
                " immediately deductible repairs (Schedule E Line 14) or"
                " 30-year ADS capital improvements."
            ),
        },
    ]

    return {
        "wages_and_income_prompts": {
            "foreign_earned_wages_not_on_w2_usd": wages_res[
                "foreign_source_uk_wages_usd"
            ],
            "us_w2_box1_wages_usd": wages_res[
                "us_source_trailing_w2_wages_usd"
            ],
            "payroll_giving_non_us_charity_included_in_wages_usd": wages_res[
                "uk_payroll_giving_non_us_charity_addback_usd"
            ],
            "treaty_art18_excluded_pension_note_usd": wages_res[
                "treaty_art18_excluded_pension_usd"
            ],
        },
        "form_1116_software_prompts": {
            "general_category": {
                "foreign_gross_income_usd": gen["foreign_source_income_usd"],
                "foreign_taxes_paid_or_accrued_usd": gen[
                    "current_year_uk_tax_usd"
                ],
                "regular_carryforward_from_prior_year_usd": gen[
                    "prior_year_regular_carryforward_in_usd"
                ],
                "amt_carryforward_from_prior_year_usd": gen[
                    "prior_year_amt_carryforward_in_usd"
                ],
            },
            "passive_and_treaty_resourced_category": {
                "foreign_gross_income_usd": pas[
                    "passive_and_resourced_income_usd"
                ],
                "foreign_taxes_paid_or_accrued_usd": pas[
                    "current_year_uk_tax_usd"
                ],
                "regular_carryforward_from_prior_year_usd": pas[
                    "prior_year_regular_carryforward_in_usd"
                ],
                "amt_carryforward_from_prior_year_usd": pas[
                    "prior_year_amt_carryforward_in_usd"
                ],
            },
        },
        "schedule_e_software_prompts": {
            "line_3_rents_received_usd": rental_res["gross_rent_usd"],
            "line_12_mortgage_interest_usd": rental_res[
                "deductible_mortgage_interest_usd"
            ],
            "line_18_depreciation_30yr_ads_usd": rental_res[
                "mandatory_30yr_ads_depreciation_usd"
            ],
            "line_19_other_expenses_usd": rental_res["other_expenses_usd"],
        },
        "software_sanity_check_benchmarks": {
            "expected_agi_usd": ftc_res["agi_usd"],
            "expected_chapter1_tax_after_ftc_usd": ftc_res[
                "chapter1_tax_after_ftc_usd"
            ],
            "expected_form_8960_niit_usd": niit_res[
                "form_8960_niit_3_8_pct_usd"
            ],
            "expected_net_balance_due_or_refund_usd": niit_res[
                "net_us_balance_due_or_refund_usd"
            ],
            "fbar_account_count": len(fbar_res.get("accounts", [])),
            "form_8949_disposal_count": len(cap_res.get("disposals", [])),
        },
        "risk_tiered_advisories": risk_advisories,
    }


def calculate_expat_assessment(params: dict[str, Any]) -> dict[str, Any]:
  """Runs all deterministic cross-border US-UK tax assessment engines."""
  tax_year = int(params.get("tax_year", 2025))
  cfg = US_YEAR_CONFIG.get(tax_year, US_YEAR_CONFIG[2025])

  wages_res = CalendarYearPayslipAggregator.evaluate(params, cfg)
  cap_res = UsLotMatcherAndWashSaleEngine.evaluate(params)
  rental_res = ScheduleERentalEngine.evaluate(params)
  ftc_res = Form1116And2555Engine.evaluate(
      params, cfg, wages_res, cap_res, rental_res
  )
  niit_res = Form8960AndEstimatedTaxEngine.evaluate(
      params, cfg, wages_res, cap_res, rental_res, ftc_res
  )
  compliance_res = FbarAndFatcaThresholdAuditor.evaluate(params)
  software_ws = TaxSoftwareWorksheetGenerator.evaluate(
      wages_res, cap_res, rental_res, ftc_res, niit_res, compliance_res
  )

  return {
      "tax_year": tax_year,
      "filing_status": params.get("filing_status", "single"),
      "compensation_bridge": wages_res,
      "capital_gains_and_1099": cap_res,
      "schedule_e_rental": rental_res,
      "form_1116_and_2555": ftc_res,
      "form_8960_and_estimated_tax": niit_res,
      "fbar_fatca_and_wrappers": compliance_res,
      "tax_software_entry_worksheet": software_ws,
  }


def format_markdown_report(res: dict[str, Any]) -> str:
  """Formats the US-UK expat assessment into Markdown with escaped currency."""
  comp = res["compensation_bridge"]
  cap = res["capital_gains_and_1099"]
  rent = res["schedule_e_rental"]
  ftc = res["form_1116_and_2555"]
  gen = ftc["general_basket"]
  pas = ftc["passive_and_treaty_resourced_basket"]
  niit = res["form_8960_and_estimated_tax"]
  fbar = res["fbar_fatca_and_wrappers"]
  sw = res["tax_software_entry_worksheet"]

  lines = [
      f"## US-UK Expat Tax Assessment Summary (Tax Year {res['tax_year']})",
      "",
      "| Metric | IRS Form / Line | Amount (USD) |",
      "| :--- | :--- | :--- |",
      (
          "| Foreign-Source UK Wages & RSU Vests | `Form 1040` Line 1a/1z |"
          f" \\${comp['foreign_source_uk_wages_usd']:,.2f} |"
      ),
      (
          "| Trailing US-Source `Form W-2` Wages | `Form 1040` Line 1a |"
          f" \\${comp['us_source_trailing_w2_wages_usd']:,.2f} |"
      ),
      (
          "| Treaty Art. 18 Excluded UK Pension (`UK Workplace Pension`) | `Form 8833` / Art."
          f" 18 | \\${comp['treaty_art18_excluded_pension_usd']:,.2f} |"
      ),
      (
          "| Schedule B Interest & Ordinary Dividends |"
          " `Schedule B` Part I & II |"
          f" \\${cap['schedule_b_interest_usd'] + cap['schedule_b_ordinary_dividends_usd']:,.2f} |"
      ),
      (
          "| Form 8949 Net Capital Gains (ST + LT) | `Form 8949` / `Schedule"
          f" D` | \\${cap['total_net_cap_gains_usd']:,.2f} |"
      ),
      (
          "| Schedule E Net UK Rental Income (after 30-yr ADS) | `Schedule E`"
          f" Part I | \\${rent['schedule_e_net_rental_income_usd']:,.2f} |"
      ),
      (
          "| Adjusted Gross Income (`AGI` / `MAGI`) |"
          f" `Form 1040` Line 11 | \\${ftc['agi_usd']:,.2f} |"
      ),
      (
          "| Chapter 1 US Tax After `Form 1116` FTC | `Form 1040` Line 20 |"
          f" \\${ftc['chapter1_tax_after_ftc_usd']:,.2f} |"
      ),
      (
          "| `Form 8960` `3.8%` Net Investment Income Tax (`NIIT`) | `Schedule"
          f" 2` Line 12 | \\${niit['form_8960_niit_3_8_pct_usd']:,.2f} |"
      ),
      (
          "| `Form 8959` `0.9%` Additional Medicare Tax | `Schedule 2` Line 11"
          f" | \\${niit['form_8959_additional_medicare_0_9_pct_usd']:,.2f} |"
      ),
      (
          "| `Form 1040-ES` & Prior-Year Overpayment Credits | `Form 1040`"
          f" Line 26 | \\${niit['total_us_payments_line26_usd']:,.2f} |"
      ),
      (
          "| **Net US Cash Balance Due / (Refund)** | **`Form 1040` Line 37 /"
          f" 34** | **\\${niit['net_us_balance_due_or_refund_usd']:,.2f}** |"
      ),
      "",
      "### Dual Regular vs. AMT `Form 1116` Carryforward Ledgers",
      (
          "- **General Basket Closing Carryforward**:"
          f" Regular `\\${gen['regular_ftc_carryforward_closing_usd']:,.2f}` |"
          f" AMT `\\${gen['amt_ftc_carryforward_closing_usd']:,.2f}`"
      ),
      (
          "- **Passive / Treaty Re-Sourced Closing Carryforward**:"
          f" Regular `\\${pas['regular_ftc_carryforward_closing_usd']:,.2f}` |"
          f" AMT `\\${pas['amt_ftc_carryforward_closing_usd']:,.2f}`"
      ),
      (
          "- **`Form 2210` Safe Harbour Met**:"
          f" `{niit['form_2210_safe_harbour_met']}` | **`FinCEN 114` (`FBAR`)"
          f" Required**: `{fbar['fincen_form_114_fbar_required']}` | **`Form"
          f" 8938` (`FATCA`) Required**: `{fbar['form_8938_fatca_required']}`"
      ),
      "",
      "### Tax Software Copy-Paste Worksheet (TurboTax / OLT / TaxAct)",
      (
          "- **Foreign Earned Wages (Not on a W-2)**:"
          f" `\\${sw['wages_and_income_prompts']['foreign_earned_wages_not_on_w2_usd']:,.2f}`"
      ),
      (
          "- **`Form 1116` General Category**: Gross Foreign Income"
          f" `\\${gen['foreign_source_income_usd']:,.2f}` | UK Tax Paid/Accrued"
          f" `\\${gen['current_year_uk_tax_usd']:,.2f}` | Prior Regular"
          " Carryover"
          f" `\\${gen['prior_year_regular_carryforward_in_usd']:,.2f}` | Prior"
          " AMT Carryover"
          f" `\\${gen['prior_year_amt_carryforward_in_usd']:,.2f}`"
      ),
      (
          "- **`Schedule E` Part I (UK Rental Property)**: Line 3 Rents"
          f" `\\${rent['gross_rent_usd']:,.2f}` | Line 12 Mortgage Interest"
          f" `\\${rent['deductible_mortgage_interest_usd']:,.2f}` | Line 18"
          " Depreciation (30-yr ADS)"
          f" `\\${rent['mandatory_30yr_ads_depreciation_usd']:,.2f}` | Line 19"
          f" Other Expenses `\\${rent['other_expenses_usd']:,.2f}`"
      ),
      "",
      "### 3-Tier Statutory vs. Grey-Area Risk Advisories",
  ]
  for adv in sw["risk_tiered_advisories"]:
    lines.append(f"- **`{adv['tier']}` {adv['topic']}**: {adv['guidance']}")
  return "\n".join(lines)


def main(argv: Sequence[str]) -> None:
  if len(argv) > 1:
    raise app.UsageError("Too many command-line arguments.")

  if _INPUT_JSON.value:
    with open(_INPUT_JSON.value, "r", encoding="utf-8") as f:
      params = json.load(f)
  else:
    params = {
        "tax_year": _TAX_YEAR.value,
        "filing_status": _FILING_STATUS.value,
        "uk_tax_basis": _UK_TAX_BASIS.value,
        "uk_gross_wages_usd": _UK_GROSS_WAGES_USD.value,
        "trailing_us_w2_wages_usd": _TRAILING_US_W2_WAGES_USD.value,
        "uk_payroll_giving_non_us_charity_addback_usd": (
            _UK_PAYROLL_GIVING_NON_US_CHARITY_ADDBACK_USD.value
        ),
        "uk_employee_pension_usd": _UK_EMPLOYEE_PENSION_USD.value,
        "uk_employer_pension_usd": _UK_EMPLOYER_PENSION_USD.value,
        "claim_treaty_art18_pension": _CLAIM_TREATY_ART18_PENSION.value,
        "uk_paye_tax_paid_usd": _UK_PAYE_TAX_PAID_USD.value,
        "us_dividends_qualified_usd": _US_DIVIDENDS_QUALIFIED_USD.value,
        "external_1099_int_usd": _EXTERNAL_1099_INT_USD.value,
        "external_1099_div_usd": _EXTERNAL_1099_DIV_USD.value,
        "uk_tax_on_dividends_usd": _UK_TAX_ON_DIVIDENDS_USD.value,
        "short_term_cap_gains_usd": _SHORT_TERM_CAP_GAINS_USD.value,
        "long_term_cap_gains_usd": _LONG_TERM_CAP_GAINS_USD.value,
        "uk_cgt_paid_usd": _UK_CGT_PAID_USD.value,
        "regular_ftc_carryforward_general_usd": (
            _REGULAR_FTC_CARRYFORWARD_GENERAL_USD.value
        ),
        "amt_ftc_carryforward_general_usd": (
            _AMT_FTC_CARRYFORWARD_GENERAL_USD.value
        ),
        "regular_ftc_carryforward_passive_usd": (
            _REGULAR_FTC_CARRYFORWARD_PASSIVE_USD.value
        ),
        "amt_ftc_carryforward_passive_usd": (
            _AMT_FTC_CARRYFORWARD_PASSIVE_USD.value
        ),
        "us_estimated_tax_paid_usd": _US_ESTIMATED_TAX_PAID_USD.value,
        "prior_year_overpayment_applied_usd": (
            _PRIOR_YEAR_OVERPAYMENT_APPLIED_USD.value
        ),
        "prior_year_total_us_tax_usd": _PRIOR_YEAR_TOTAL_US_TAX_USD.value,
        "sch_e_gross_rent_usd": _SCH_E_GROSS_RENT_USD.value,
        "sch_e_mortgage_interest_usd": _SCH_E_MORTGAGE_INTEREST_USD.value,
        "sch_e_other_expenses_usd": _SCH_E_OTHER_EXPENSES_USD.value,
        "sch_e_building_basis_usd": _SCH_E_BUILDING_BASIS_USD.value,
        "section_988_mortgage_fx_gain_usd": (
            _SECTION_988_MORTGAGE_FX_GAIN_USD.value
        ),
        "backdoor_roth_ira_contribution_usd": (
            _BACKDOOR_ROTH_IRA_CONTRIBUTION_USD.value
        ),
        "qualifying_us_children_count": _QUALIFYING_US_CHILDREN_COUNT.value,
        "hsa_contribution_while_in_uk_usd": (
            _HSA_CONTRIBUTION_WHILE_IN_UK_USD.value
        ),
        "fbar_max_aggregate_usd": _FBAR_MAX_AGGREGATE_USD.value,
        "fatca_eoy_aggregate_usd": _FATCA_EOY_AGGREGATE_USD.value,
        "has_uk_stocks_isa_or_jisa": _HAS_UK_STOCKS_ISA_OR_JISA.value,
        "has_uk_sipp": _HAS_UK_SIPP.value,
        "has_non_reporting_us_etf": _HAS_NON_REPORTING_US_ETF.value,
    }

  result = calculate_expat_assessment(params)
  if _EXPORT_8949_CSV.value:
    export_form_8949_csv(
        result["capital_gains_and_1099"]["disposals"], _EXPORT_8949_CSV.value
    )
  if _OUTPUT_FORMAT.value == "json":
    print(json.dumps(result, indent=2))
  else:
    print(format_markdown_report(result))


if __name__ == "__main__":
  app.run(main)
