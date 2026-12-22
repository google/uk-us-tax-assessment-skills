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

"""Deterministic UK Self Assessment and Equity CGT Calculator for UK Employees with Equity Compensation.

Computes UK Adjusted Net Income (ANI), Personal Allowance taper
(£100k-£125,140),
rUK and Scottish Income Tax bands, Dividend Tax and US Foreign Tax Credit Relief
(SA106), Pension Annual Allowance taper (£200k Threshold / £260k Adjusted
Income),
High Income Child Benefit Charge (HICBC), Student Loan repayments, and HMRC
TCGA 1992 Capital Gains Tax share matching (Same-Day, 30-Day Bed & Breakfast,
and Section 104 Pool) for RSU vests and sales.
"""

from collections.abc import Sequence
import csv
import dataclasses
import datetime
import itertools
import json
import re
from typing import Any

try:
  from absl import app
  from absl import flags
except ImportError:
  from compat import get_absl
  app, flags = get_absl()

_INPUT_JSON = flags.DEFINE_string(
    "input_json",
    None,
    "Path to JSON file containing tax year inputs and equity transactions.",
)
_CGT_CSV = flags.DEFINE_string(
    "cgt_csv",
    None,
    "Optional path to CSV file of equity transactions (date,type,shares,"
    "price_gbp,fees_gbp[,price_usd,fees_usd,fx_rate]).",
)
_TAX_YEAR = flags.DEFINE_string(
    "tax_year",
    "2025-26",
    "UK tax year to evaluate (e.g. 2024-25, 2025-26, 2026-27).",
)
_REGION = flags.DEFINE_enum(
    "region",
    "ruk",
    ["ruk", "scotland"],
    "UK tax jurisdiction: 'ruk' (England, Wales, Northern Ireland) or"
    " 'scotland'.",
)
_P60_PAY = flags.DEFINE_float(
    "p60_pay", 0.0, "Total gross pay from P60 (including payrolled RSU vests)."
)
_LATE_APRIL_RSU_PAY = flags.DEFINE_float(
    "late_april_rsu_pay",
    0.0,
    "Additional 1 March - 5 April RSU vest income if not yet reflected in P60.",
)
_P60_TAX_PAID = flags.DEFINE_float(
    "p60_tax_paid",
    0.0,
    "Total PAYE Income Tax deducted per P60 (plus late-April RSU payslip tax).",
)
_P11D_BIK = flags.DEFINE_float(
    "p11d_bik",
    0.0,
    "Total taxable Benefits in Kind from P11D (e.g. private medical/dental).",
)
_SALARY_SACRIFICE_PENSION = flags.DEFINE_float(
    "salary_sacrifice_pension",
    0.0,
    "Employee pension contributions made via salary sacrifice (already excluded"
    " from P60 gross pay, used for Pension Annual Allowance taper).",
)
_EMPLOYER_PENSION = flags.DEFINE_float(
    "employer_pension",
    0.0,
    "Employer pension contributions (used for Pension Annual Allowance taper).",
)
_RAS_PENSION_GROSS = flags.DEFINE_float(
    "ras_pension_gross",
    0.0,
    "Gross Relief-at-Source (SIPP/personal) pension contributions (net / 0.8).",
)
_PENSION_CARRY_FORWARD = flags.DEFINE_float(
    "pension_carry_forward",
    0.0,
    "Unused Pension Annual Allowance carried forward from the prior 3 tax"
    " years.",
)
_GIFT_AID_GROSS = flags.DEFINE_float(
    "gift_aid_gross",
    0.0,
    "Gross Gift Aid charitable donations (net donation / 0.8).",
)
_UK_INTEREST = flags.DEFINE_float(
    "uk_interest", 0.0, "Untaxed UK savings interest outside ISAs."
)
_RENTAL_GROSS_INCOME = flags.DEFINE_float(
    "rental_gross_income",
    0.0,
    "Gross UK property rental income (SA105 Box 20).",
)
_RENTAL_EXPENSES = flags.DEFINE_float(
    "rental_expenses",
    0.0,
    "Allowable UK property deductible expenses excluding mortgage interest"
    " (SA105 Boxes 24-29).",
)
_RENTAL_MORTGAGE_INTEREST = flags.DEFINE_float(
    "rental_mortgage_interest",
    0.0,
    "Residential property finance costs / mortgage interest eligible for"
    " Section 24 20% basic-rate tax reduction (SA105 Box 44).",
)
_UK_DIVIDENDS = flags.DEFINE_float(
    "uk_dividends", 0.0, "Gross UK dividends outside ISAs."
)
_FOREIGN_DIVIDENDS_GBP = flags.DEFINE_float(
    "foreign_dividends_gbp",
    0.0,
    "Gross foreign (e.g. US Parent Company) dividends converted to GBP.",
)
_FOREIGN_DIVIDEND_TAX_WITHHELD_GBP = flags.DEFINE_float(
    "foreign_dividend_tax_withheld_gbp",
    0.0,
    "Foreign withholding tax paid on dividends in GBP.",
)
_HAS_VALID_W8BEN = flags.DEFINE_bool(
    "has_valid_w8ben",
    True,
    "Whether a valid W-8BEN was in place (caps US treaty FTCR at 15%).",
)
_CHILD_BENEFIT_RECEIVED = flags.DEFINE_float(
    "child_benefit_received",
    0.0,
    "Total Child Benefit received during the tax year for HICBC calculation.",
)
_STUDENT_LOAN_PLAN = flags.DEFINE_enum(
    "student_loan_plan",
    "none",
    ["none", "plan1", "plan2", "plan4", "plan5"],
    "Undergraduate student loan plan type.",
)
_POSTGRAD_LOAN = flags.DEFINE_bool(
    "postgrad_loan", False, "Whether subject to Postgraduate Loan repayment."
)
_P60_STUDENT_LOAN_PAID = flags.DEFINE_float(
    "p60_student_loan_paid",
    0.0,
    "Student/Postgraduate loan deductions already collected via PAYE on P60.",
)
_BROUGHT_FORWARD_CGT_LOSSES = flags.DEFINE_float(
    "brought_forward_cgt_losses",
    0.0,
    "HMRC-registered capital losses brought forward from prior tax years.",
)
_OUTPUT_FORMAT = flags.DEFINE_enum(
    "output_format",
    "markdown",
    ["markdown", "json"],
    "Output format: 'markdown' (with escaped currency) or 'json'.",
)

# Constants for 2024-25 / 2025-26 / 2026-27 UK Tax Years
STANDARD_PERSONAL_ALLOWANCE = 12570.0
PA_TAPER_THRESHOLD = 100000.0
PA_ZERO_THRESHOLD = 125140.0
RUK_BASIC_BAND = 37700.0
RUK_HIGHER_LIMIT = 125140.0

DIVIDEND_ALLOWANCE = 500.0
CGT_ANNUAL_EXEMPT_AMOUNT = 3000.0

TAX_YEAR_RATES: dict[str, dict[str, Any]] = {
    "2024-25": {
        "dividend_rates": {
            "basic": 0.0875,
            "higher": 0.3375,
            "additional": 0.3935,
        },
        # Widths above the £12,570 Personal Allowance (gov.scot / mygov.scot).
        # Starter + Basic + Intermediate = £31,092 (£12,570 -> £43,662).
        "scottish_bands": {
            "starter": 2306.0,       # £12,571 - £14,876 (19%)
            "basic": 11685.0,        # £14,877 - £26,561 (20%)
            "intermediate": 17101.0, # £26,562 - £43,662 (21%)
            "higher": 31338.0,       # £43,663 - £75,000 (42%)
            "advanced": 62710.0,     # £75,001 - £125,140 (45%)
        },
        # Annual thresholds (gov.uk/repaying-your-student-loan/what-you-pay).
        # Plan 5 repayments commence April 2026 (2026-27 tax year).
        "student_loan_thresholds": {
            "plan1": (24990.0, 0.09),
            "plan2": (27295.0, 0.09),
            "plan4": (31395.0, 0.09),
            "plan5": (25000.0, 0.0),
        },
    },
    "2025-26": {
        "dividend_rates": {
            "basic": 0.0875,
            "higher": 0.3375,
            "additional": 0.3935,
        },
        "scottish_bands": {
            "starter": 2827.0,       # £12,571 - £15,397 (19%)
            "basic": 12094.0,        # £15,398 - £27,491 (20%)
            "intermediate": 16171.0, # £27,492 - £43,662 (21%)
            "higher": 31338.0,       # £43,663 - £75,000 (42%)
            "advanced": 62710.0,     # £75,001 - £125,140 (45%)
        },
        "student_loan_thresholds": {
            "plan1": (26065.0, 0.09),
            "plan2": (28470.0, 0.09),
            "plan4": (32745.0, 0.09),
            "plan5": (25000.0, 0.0),
        },
    },
    "2026-27": {
        # Autumn Budget 2025 (+2pp basic & higher; additional unchanged).
        "dividend_rates": {
            "basic": 0.1075,
            "higher": 0.3575,
            "additional": 0.3935,
        },
        "scottish_bands": {
            "starter": 3967.0,       # £12,571 - £16,537 (19%)
            "basic": 12989.0,        # £16,538 - £29,526 (20%)
            "intermediate": 14136.0, # £29,527 - £43,662 (21%)
            "higher": 31338.0,       # £43,663 - £75,000 (42%)
            "advanced": 62710.0,     # £75,001 - £125,140 (45%)
        },
        "student_loan_thresholds": {
            "plan1": (26900.0, 0.09),
            "plan2": (29385.0, 0.09),
            "plan4": (33795.0, 0.09),
            "plan5": (25000.0, 0.09),
        },
    },
}


def _resolve_tax_year_rates(tax_year: str) -> tuple[dict[str, Any], list[str]]:
  """Returns year-specific tax rate tables and any fallback warnings."""
  normalized = re.sub(r"[/–—]", "-", str(tax_year).strip())
  if normalized in TAX_YEAR_RATES:
    return TAX_YEAR_RATES[normalized], []
  m = re.fullmatch(r"(\d{4})-(\d{2})", normalized)
  if m:
    start_year = int(m.group(1))
    if start_year < 2024:
      fallback_year = "2024-25"
    elif start_year > 2026:
      fallback_year = "2026-27"
    else:
      fallback_year = "2025-26"
  else:
    fallback_year = "2025-26"
  return TAX_YEAR_RATES[fallback_year], [
      f"Unrecognised tax year '{str(tax_year).strip()}'; falling back to"
      f" {fallback_year} dividend rates, Scottish bands, and Student Loan"
      " thresholds."
  ]


def _compute_dividend_tax(
    total_div_after_pa: float,
    base_cursor: float,
    extended_basic_limit: float,
    extended_higher_limit: float,
    div_rates: dict[str, float],
) -> float:
  """Computes UK dividend tax for dividends above the Personal Allowance."""
  if total_div_after_pa <= 0:
    return 0.0
  div_allowance_used = min(total_div_after_pa, DIVIDEND_ALLOWANCE)
  div_chargeable = max(0.0, total_div_after_pa - div_allowance_used)
  if div_chargeable <= 0:
    return 0.0

  # The £500 Dividend Allowance still consumes rate-band space.
  div_cursor = base_cursor + div_allowance_used
  dividend_tax = 0.0
  rem_div = div_chargeable

  basic_rem = max(0.0, extended_basic_limit - div_cursor)
  in_basic = min(rem_div, basic_rem)
  dividend_tax += in_basic * div_rates["basic"]
  rem_div -= in_basic
  div_cursor += in_basic

  higher_rem = max(0.0, extended_higher_limit - div_cursor)
  in_higher = min(rem_div, higher_rem)
  dividend_tax += in_higher * div_rates["higher"]
  rem_div -= in_higher
  div_cursor += in_higher

  if rem_div > 0:
    dividend_tax += rem_div * div_rates["additional"]
  return dividend_tax


def _score_ftcr_order(
    order: Sequence[dict[str, Any]],
    div_total_after_pa: float,
    base_cursor: float,
    extended_basic_limit: float,
    extended_higher_limit: float,
    div_rates: dict[str, float],
) -> tuple[float, list[dict[str, Any]], float]:
  """Evaluates one top-slice stacking order for positive-credit sources."""
  remaining_stack = max(0.0, div_total_after_pa)
  breakdown: list[dict[str, Any]] = []
  total_ftcr = 0.0

  for s in order:
    slice_amt = min(s["gross_gbp"], remaining_stack)
    tax_with = _compute_dividend_tax(
        remaining_stack,
        base_cursor,
        extended_basic_limit,
        extended_higher_limit,
        div_rates,
    )
    tax_without = _compute_dividend_tax(
        remaining_stack - slice_amt,
        base_cursor,
        extended_basic_limit,
        extended_higher_limit,
        div_rates,
    )
    uk_tax_attributable = round(max(0.0, tax_with - tax_without), 2)
    ftcr_allowed = round(
        min(s["eligible_foreign_credit_gbp"], uk_tax_attributable), 2
    )
    remaining_stack = max(0.0, remaining_stack - slice_amt)
    total_ftcr += ftcr_allowed
    breakdown.append({
        "country": s["country"],
        "gross_gbp": round(s["gross_gbp"], 2),
        "foreign_tax_withheld_gbp": round(s["foreign_tax_withheld_gbp"], 2),
        "treaty_rate_cap": s["treaty_rate_cap"],
        "eligible_foreign_credit_gbp": round(
            s["eligible_foreign_credit_gbp"], 2
        ),
        "uk_dividend_tax_attributable_gbp": uk_tax_attributable,
        "ftcr_claimed_gbp": ftcr_allowed,
    })

  return round(total_ftcr, 2), breakdown, remaining_stack


def _compute_per_source_ftcr(
    foreign_sources: Sequence[dict[str, Any]],
    div_total_after_pa: float,
    base_cursor: float,
    extended_basic_limit: float,
    extended_higher_limit: float,
    div_rates: dict[str, float],
) -> tuple[float, list[dict[str, Any]], list[str]]:
  """Computes per-country/source FTCR per TIOPA 2010 s.36 and HMRC HS263.

  Uses beneficial ordering (HMRC INTM165050): starts from highest effective
  foreign credit rate descending; when 2-6 positive-credit sources exist,
  evaluates permutations to avoid stranding a smaller source in the £500
  Dividend Allowance or basic band (ties preserve highest-rate-first order).
  Zero-credit sources sit below positive sources and still report their
  marginal UK dividend tax attributable with £0.00 FTCR claimed.

  Note: Inside the £100k-£125,140 Personal Allowance taper zone, full HS263
  Working Sheet 1 also captures PA restoration when removing a foreign source.
  Capping against UK dividend tax only is conservative (never overclaims) and
  never binds for standard US 15% W-8BEN dividends because higher/additional
  dividend rates (33.75%-39.35%) exceed 15%.
  """
  if not foreign_sources:
    return 0.0, [], []

  prepared: list[dict[str, Any]] = []
  source_warnings: list[str] = []

  for item in foreign_sources:
    country = str(item.get("country", "USA")).strip().upper() or "UNKNOWN"
    gross = max(0.0, float(item.get("gross_gbp", 0.0)))
    withheld = max(0.0, float(item.get("foreign_tax_withheld_gbp", 0.0)))
    raw_cap = item.get("treaty_rate_cap", 0.15)
    treaty_cap = None if raw_cap is None else max(0.0, float(raw_cap))

    if treaty_cap is not None:
      max_treaty_credit = gross * treaty_cap
      eligible_credit = min(withheld, max_treaty_credit)
      # Allow small FX rounding tolerance (max 5p or 0.5%) before warning.
      warning_tolerance = max(0.05, gross * 0.005)
      if gross > 0 and withheld > max_treaty_credit + warning_tolerance:
        if country in ("USA", "US"):
          source_warnings.append(
              f"Foreign dividend tax withheld for {country}"
              f" (\\£{withheld:,.2f}) exceeds the {treaty_cap * 100:.0f}%"
              " US-UK treaty rate. HMRC caps Foreign Tax Credit Relief at"
              f" {treaty_cap * 100:.0f}%—ensure a valid W-8BEN is on file with"
              " your equity broker."
          )
        else:
          source_warnings.append(
              f"Foreign dividend tax withheld for {country}"
              f" (\\£{withheld:,.2f}) exceeds the {treaty_cap * 100:.0f}%"
              " Double Taxation Agreement cap. HMRC restricts Foreign Tax"
              f" Credit Relief to {treaty_cap * 100:.0f}%; reclaim excess"
              " withholding from the overseas tax authority."
          )
    else:
      eligible_credit = withheld

    eff_rate = (eligible_credit / gross) if gross > 0 else 0.0
    prepared.append({
        "country": country,
        "gross_gbp": gross,
        "foreign_tax_withheld_gbp": withheld,
        "treaty_rate_cap": treaty_cap,
        "eligible_foreign_credit_gbp": eligible_credit,
        "eff_rate": eff_rate,
    })

  positive_sorted = sorted(
      [s for s in prepared if s["eligible_foreign_credit_gbp"] > 0],
      key=lambda s: s["eff_rate"],
      reverse=True,
  )
  zero_credit = [s for s in prepared if s["eligible_foreign_credit_gbp"] <= 0]

  best_ftcr, breakdown, remaining_stack = _score_ftcr_order(
      positive_sorted,
      div_total_after_pa,
      base_cursor,
      extended_basic_limit,
      extended_higher_limit,
      div_rates,
  )
  if 1 < len(positive_sorted) <= 6:
    for perm in itertools.permutations(positive_sorted):
      perm_ftcr, perm_breakdown, perm_rem = _score_ftcr_order(
          perm,
          div_total_after_pa,
          base_cursor,
          extended_basic_limit,
          extended_higher_limit,
          div_rates,
      )
      if perm_ftcr > best_ftcr:
        best_ftcr = perm_ftcr
        breakdown = perm_breakdown
        remaining_stack = perm_rem

  for s in zero_credit:
    slice_amt = min(s["gross_gbp"], remaining_stack)
    tax_with = _compute_dividend_tax(
        remaining_stack,
        base_cursor,
        extended_basic_limit,
        extended_higher_limit,
        div_rates,
    )
    tax_without = _compute_dividend_tax(
        remaining_stack - slice_amt,
        base_cursor,
        extended_basic_limit,
        extended_higher_limit,
        div_rates,
    )
    uk_tax_attributable = round(max(0.0, tax_with - tax_without), 2)
    remaining_stack = max(0.0, remaining_stack - slice_amt)
    breakdown.append({
        "country": s["country"],
        "gross_gbp": round(s["gross_gbp"], 2),
        "foreign_tax_withheld_gbp": round(s["foreign_tax_withheld_gbp"], 2),
        "treaty_rate_cap": s["treaty_rate_cap"],
        "eligible_foreign_credit_gbp": 0.0,
        "uk_dividend_tax_attributable_gbp": uk_tax_attributable,
        "ftcr_claimed_gbp": 0.0,
    })

  max_total_div_tax = round(
      _compute_dividend_tax(
          div_total_after_pa,
          base_cursor,
          extended_basic_limit,
          extended_higher_limit,
          div_rates,
      ),
      2,
  )
  return round(min(best_ftcr, max_total_div_tax), 2), breakdown, source_warnings

PENSION_STANDARD_AA = 60000.0
PENSION_THRESHOLD_INCOME_LIMIT = 200000.0
PENSION_ADJUSTED_INCOME_LIMIT = 260000.0
PENSION_MIN_TAPERED_AA = 10000.0

HICBC_START = 60000.0
HICBC_END = 80000.0


@dataclasses.dataclass
class EquityTransaction:
  """Represents an equity acquisition (vest) or disposal (sale)."""

  date: datetime.date
  tx_type: str  # "ACQUIRE" or "DISPOSE"
  shares: float
  price_gbp: float  # Per-share price in GBP
  fees_gbp: float = 0.0
  label: str = ""
  is_pre_oct_2024: bool = False


@dataclasses.dataclass
class MatchedDisposal:
  """Result of matching a share disposal under HMRC TCGA 1992 rules."""

  date: datetime.date
  shares_sold: float
  proceeds_gbp: float
  allowable_cost_gbp: float
  fees_gbp: float
  net_gain_gbp: float
  match_breakdown: list[str]
  is_pre_oct_2024: bool = False


def parse_date(date_str: str) -> datetime.date:
  return datetime.date.fromisoformat(date_str.strip())


def match_uk_shares(
    transactions: Sequence[EquityTransaction],
) -> tuple[list[MatchedDisposal], dict[str, float]]:
  """Matches share disposals using HMRC Same-Day, 30-Day B&B, and s104 rules.

  Args:
    transactions: Chronological or unsorted sequence of EquityTransaction.

  Returns:
    Tuple of (list of MatchedDisposal, final Section 104 pool state dict).
  """
  # Aggregate same-day acquisitions and same-day disposals per TCGA 1992 s.105
  acq_by_date: dict[datetime.date, dict[str, float]] = {}
  disposals: list[EquityTransaction] = []

  for tx in sorted(transactions, key=lambda x: (x.date, x.tx_type)):
    kind = tx.tx_type.upper()
    if kind in ("ACQUIRE", "VEST", "BUY"):
      if tx.date not in acq_by_date:
        acq_by_date[tx.date] = {"shares": 0.0, "cost_gbp": 0.0}
      acq_by_date[tx.date]["shares"] += tx.shares
      acq_by_date[tx.date]["cost_gbp"] += (
          tx.shares * tx.price_gbp
      ) + tx.fees_gbp
    elif kind in ("DISPOSE", "SELL", "SALE"):
      disposals.append(tx)
    else:
      raise ValueError(f"Unsupported transaction type: {tx.tx_type}")

  # Merge same-day disposals
  merged_disposals_map: dict[datetime.date, EquityTransaction] = {}
  for d in disposals:
    if d.date not in merged_disposals_map:
      merged_disposals_map[d.date] = EquityTransaction(
          date=d.date,
          tx_type="DISPOSE",
          shares=d.shares,
          price_gbp=d.price_gbp,
          fees_gbp=d.fees_gbp,
          label=d.label,
          is_pre_oct_2024=(d.date < datetime.date(2024, 10, 30)),
      )
    else:
      existing = merged_disposals_map[d.date]
      total_proceeds = (existing.shares * existing.price_gbp) + (
          d.shares * d.price_gbp
      )
      total_shares = existing.shares + d.shares
      existing.shares = total_shares
      existing.price_gbp = (
          total_proceeds / total_shares if total_shares else 0.0
      )
      existing.fees_gbp += d.fees_gbp

  merged_disposals = [
      merged_disposals_map[dt] for dt in sorted(merged_disposals_map.keys())
  ]

  # Track remaining unmatched shares in each acquisition lot for Pass 1 & Pass 2
  acq_dates = sorted(acq_by_date.keys())
  unmatched_disposal_shares: dict[datetime.date, float] = {
      d.date: d.shares for d in merged_disposals
  }
  disposal_cost_map: dict[datetime.date, float] = {
      d.date: 0.0 for d in merged_disposals
  }
  disposal_notes_map: dict[datetime.date, list[str]] = {
      d.date: [] for d in merged_disposals
  }

  # Pass 1: Same-Day Rule (TCGA 1992 s.105)
  for d in merged_disposals:
    rem_to_match = unmatched_disposal_shares[d.date]
    if rem_to_match > 1e-9 and d.date in acq_by_date:
      lot = acq_by_date[d.date]
      if lot["shares"] > 1e-9:
        matched = min(rem_to_match, lot["shares"])
        proportion = matched / lot["shares"]
        cost_allocated = lot["cost_gbp"] * proportion
        lot["shares"] -= matched
        lot["cost_gbp"] -= cost_allocated
        unmatched_disposal_shares[d.date] -= matched
        disposal_cost_map[d.date] += cost_allocated
        disposal_notes_map[d.date].append(
            f"Same-Day ({d.date.isoformat()}): {matched:.4f} shares @"
            f" \\£{cost_allocated / matched:.2f}/sh"
        )

  # Pass 2: 30-Day Bed & Breakfast Rule (TCGA 1992 s.106A(5))
  # Matches disposals against acquisitions occurring within the NEXT 30 days
  for d in merged_disposals:
    rem_to_match = unmatched_disposal_shares[d.date]
    if rem_to_match <= 1e-9:
      continue
    window_end = d.date + datetime.timedelta(days=30)
    for acq_dt in acq_dates:
      if d.date < acq_dt <= window_end:
        lot = acq_by_date[acq_dt]
        if lot["shares"] > 1e-9 and rem_to_match > 1e-9:
          matched = min(rem_to_match, lot["shares"])
          proportion = matched / lot["shares"]
          cost_allocated = lot["cost_gbp"] * proportion
          lot["shares"] -= matched
          lot["cost_gbp"] -= cost_allocated
          rem_to_match -= matched
          unmatched_disposal_shares[d.date] -= matched
          disposal_cost_map[d.date] += cost_allocated
          disposal_notes_map[d.date].append(
              f"30-Day B&B (vest/buy on {acq_dt.isoformat()}): {matched:.4f}"
              f" shares @ \\£{cost_allocated / matched:.2f}/sh"
          )

  # Pass 3: Section 104 Pool (chronological walk of remaining lots)
  s104_shares = 0.0
  s104_cost_gbp = 0.0
  all_dates = sorted(set(acq_dates) | {d.date for d in merged_disposals})
  disposal_by_date = {d.date: d for d in merged_disposals}
  results: list[MatchedDisposal] = []

  for dt in all_dates:
    if dt in acq_by_date:
      lot = acq_by_date[dt]
      if lot["shares"] > 1e-9:
        s104_shares += lot["shares"]
        s104_cost_gbp += lot["cost_gbp"]

    if dt in disposal_by_date:
      d = disposal_by_date[dt]
      rem_to_match = unmatched_disposal_shares[dt]
      if rem_to_match > 1e-9:
        if rem_to_match > s104_shares + 1e-6:
          raise ValueError(
              f"Disposal on {dt.isoformat()} has {rem_to_match:.4f} unmatched"
              f" shares, but Section 104 pool only holds {s104_shares:.4f}"
              " shares. Ensure prior historical vests are included to seed the"
              " Section 104 pool."
          )
        matched = min(rem_to_match, s104_shares)
        proportion = matched / s104_shares if s104_shares > 0 else 0.0
        cost_allocated = s104_cost_gbp * proportion
        avg_cost = cost_allocated / matched if matched > 0 else 0.0
        s104_shares -= matched
        s104_cost_gbp -= cost_allocated
        unmatched_disposal_shares[dt] = 0.0
        disposal_cost_map[dt] += cost_allocated
        disposal_notes_map[dt].append(
            f"Section 104 Pool: {matched:.4f} shares @ \\£{avg_cost:.2f}/sh"
        )

      gross_proceeds = d.shares * d.price_gbp
      net_proceeds = gross_proceeds - d.fees_gbp
      allowable_cost = disposal_cost_map[dt]
      net_gain = net_proceeds - allowable_cost
      results.append(
          MatchedDisposal(
              date=dt,
              shares_sold=d.shares,
              proceeds_gbp=round(net_proceeds, 2),
              allowable_cost_gbp=round(allowable_cost, 2),
              fees_gbp=round(d.fees_gbp, 2),
              net_gain_gbp=round(net_gain, 2),
              match_breakdown=disposal_notes_map[dt],
              is_pre_oct_2024=d.is_pre_oct_2024,
          )
      )

  pool_state = {
      "s104_shares": round(s104_shares, 4),
      "s104_cost_gbp": round(s104_cost_gbp, 2),
      "s104_avg_cost_per_share_gbp": (
          round(s104_cost_gbp / s104_shares, 4) if s104_shares > 1e-9 else 0.0
      ),
  }
  return results, pool_state


def compute_non_savings_tax(
    taxable_non_savings: float,
    basic_band_limit: float,
    higher_band_limit: float,
    region: str,
    tax_year: str = "2025-26",
) -> tuple[float, list[dict[str, Any]]]:
  """Computes UK or Scottish Income Tax on non-savings income."""
  if taxable_non_savings <= 0:
    return 0.0, []

  breakdown = []
  total_tax = 0.0

  if region == "scotland":
    year_cfg, _ = _resolve_tax_year_rates(tax_year)
    sb = year_cfg["scottish_bands"]
    # Extended by Gift Aid / RAS pension just like rUK
    extension = basic_band_limit - RUK_BASIC_BAND
    bands = [
        ("Starter Rate (19%)", sb["starter"], 0.19),
        ("Basic Rate (20%)", sb["basic"], 0.20),
        ("Intermediate Rate (21%)", sb["intermediate"] + extension, 0.21),
        ("Higher Rate (42%)", sb["higher"], 0.42),
        ("Advanced Rate (45%)", sb["advanced"], 0.45),
        ("Top Rate (48%)", float("inf"), 0.48),
    ]
  else:
    higher_width = max(0.0, higher_band_limit - basic_band_limit)
    bands = [
        ("Basic Rate (20%)", basic_band_limit, 0.20),
        ("Higher Rate (40%)", higher_width, 0.40),
        ("Additional Rate (45%)", float("inf"), 0.45),
    ]

  remaining = taxable_non_savings
  for name, width, rate in bands:
    if remaining <= 0:
      break
    taxed_in_band = min(remaining, width)
    tax = taxed_in_band * rate
    total_tax += tax
    breakdown.append({
        "band": name,
        "amount_gbp": round(taxed_in_band, 2),
        "rate": rate,
        "tax_gbp": round(tax, 2),
    })
    remaining -= taxed_in_band

  return round(total_tax, 2), breakdown


def calculate_self_assessment(data: dict[str, Any]) -> dict[str, Any]:
  """Runs full UK Self Assessment tax calculation from structured input dict."""
  tax_year = data.get("tax_year", "2025-26")
  year_cfg, year_warnings = _resolve_tax_year_rates(tax_year)
  region = data.get("region", "ruk").lower()

  p60_pay = float(data.get("p60_pay", 0.0))
  late_april_rsu_pay = float(data.get("late_april_rsu_pay", 0.0))
  total_employment_pay = p60_pay + late_april_rsu_pay
  p60_tax_paid = float(data.get("p60_tax_paid", 0.0))
  p11d_bik = float(data.get("p11d_bik", 0.0))

  salary_sacrifice_pension = float(data.get("salary_sacrifice_pension", 0.0))
  employer_pension = float(data.get("employer_pension", 0.0))
  ras_pension_gross = float(data.get("ras_pension_gross", 0.0))
  pension_carry_forward = float(data.get("pension_carry_forward", 0.0))
  gift_aid_gross = float(data.get("gift_aid_gross", 0.0))

  uk_interest = float(data.get("uk_interest", 0.0))
  rental_gross_income = float(data.get("rental_gross_income", 0.0))
  rental_expenses = float(data.get("rental_expenses", 0.0))
  rental_mortgage_interest = float(data.get("rental_mortgage_interest", 0.0))
  net_rental_profit = max(0.0, rental_gross_income - rental_expenses)

  uk_dividends = float(data.get("uk_dividends", 0.0))
  raw_foreign_sources = data.get("foreign_dividend_sources")
  scalar_foreign_dividends_gbp = float(data.get("foreign_dividends_gbp", 0.0))
  scalar_foreign_tax_withheld_gbp = float(
      data.get("foreign_dividend_tax_withheld_gbp", 0.0)
  )
  has_valid_w8ben = bool(data.get("has_valid_w8ben", True))

  if raw_foreign_sources:
    if scalar_foreign_dividends_gbp > 0 or scalar_foreign_tax_withheld_gbp > 0:
      raise ValueError(
          "Provide either 'foreign_dividend_sources' or scalar"
          " 'foreign_dividends_gbp'/'foreign_dividend_tax_withheld_gbp', not"
          " both (avoids double-counting)."
      )
    foreign_dividend_sources = list(raw_foreign_sources)
    foreign_dividends_gbp = sum(
        max(0.0, float(s.get("gross_gbp", 0.0)))
        for s in foreign_dividend_sources
    )
    foreign_tax_withheld_gbp = sum(
        max(0.0, float(s.get("foreign_tax_withheld_gbp", 0.0)))
        for s in foreign_dividend_sources
    )
  else:
    foreign_dividends_gbp = scalar_foreign_dividends_gbp
    foreign_tax_withheld_gbp = scalar_foreign_tax_withheld_gbp
    # HMRC caps US dividend FTCR at the 15% treaty rate even if a lapsed
    # W-8BEN caused 30% broker withholding; excess 15% must be reclaimed from
    # the IRS/broker rather than HMRC.
    _ = has_valid_w8ben
    foreign_dividend_sources = (
        [{
            "country": "USA",
            "gross_gbp": foreign_dividends_gbp,
            "foreign_tax_withheld_gbp": foreign_tax_withheld_gbp,
            "treaty_rate_cap": 0.15,
        }]
        if foreign_dividends_gbp > 0
        else []
    )

  child_benefit_received = float(data.get("child_benefit_received", 0.0))
  student_loan_plan = str(data.get("student_loan_plan", "none")).lower()
  postgrad_loan = bool(data.get("postgrad_loan", False))
  p60_student_loan_paid = float(data.get("p60_student_loan_paid", 0.0))
  brought_forward_cgt_losses = float(
      data.get("brought_forward_cgt_losses", 0.0)
  )

  # 1. Total Gross Income & Adjusted Net Income (ANI)
  total_dividends = uk_dividends + foreign_dividends_gbp
  total_non_savings_income = total_employment_pay + p11d_bik + net_rental_profit
  total_gross_income = total_non_savings_income + uk_interest + total_dividends

  adjusted_net_income = max(
      0.0, total_gross_income - ras_pension_gross - gift_aid_gross
  )

  # 2. Personal Allowance & Taper (£100,000 to £125,140)
  if adjusted_net_income <= PA_TAPER_THRESHOLD:
    personal_allowance = STANDARD_PERSONAL_ALLOWANCE
  elif adjusted_net_income >= PA_ZERO_THRESHOLD:
    personal_allowance = 0.0
  else:
    reduction = (adjusted_net_income - PA_TAPER_THRESHOLD) / 2.0
    personal_allowance = max(0.0, STANDARD_PERSONAL_ALLOWANCE - reduction)

  pa_lost = STANDARD_PERSONAL_ALLOWANCE - personal_allowance

  # 3. Band Extensions (Relief at Source Pension + Gross Gift Aid)
  band_extension = ras_pension_gross + gift_aid_gross
  extended_basic_limit = RUK_BASIC_BAND + band_extension
  extended_higher_limit = RUK_HIGHER_LIMIT + band_extension

  # Allocate PA against non-savings first, then savings, then dividends
  pa_remaining = personal_allowance
  pa_used_non_savings = min(total_non_savings_income, pa_remaining)
  pa_remaining -= pa_used_non_savings
  taxable_non_savings = total_non_savings_income - pa_used_non_savings

  pa_used_savings = min(uk_interest, pa_remaining)
  pa_remaining -= pa_used_savings
  taxable_savings_before_psa = uk_interest - pa_used_savings

  pa_used_dividends = min(total_dividends, pa_remaining)
  taxable_dividends_before_allowance = total_dividends - pa_used_dividends

  # 4. Non-Savings Tax & Section 24 Finance Tax Reduction (SA105 Box 44)
  non_savings_tax, non_savings_bands = compute_non_savings_tax(
      taxable_non_savings,
      extended_basic_limit,
      extended_higher_limit,
      region,
      tax_year=tax_year,
  )
  eligible_finance_costs = min(
      rental_mortgage_interest, net_rental_profit, taxable_non_savings
  )
  section24_tax_reduction = round(max(0.0, eligible_finance_costs * 0.20), 2)

  # 5. Savings Interest Tax (PSA depends on highest marginal band)
  total_taxable_income = (
      taxable_non_savings
      + taxable_savings_before_psa
      + taxable_dividends_before_allowance
  )
  if total_taxable_income > extended_higher_limit:
    psa = 0.0
  elif total_taxable_income > extended_basic_limit:
    psa = 500.0
  else:
    psa = 1000.0

  savings_taxable = max(0.0, taxable_savings_before_psa - psa)
  # Slice where savings sits on top of non-savings
  cursor = taxable_non_savings
  savings_tax = 0.0
  if savings_taxable > 0:
    rem_sav = savings_taxable
    # Basic band remaining
    basic_rem = max(0.0, extended_basic_limit - cursor)
    in_basic = min(rem_sav, basic_rem)
    savings_tax += in_basic * 0.20
    rem_sav -= in_basic
    cursor += in_basic
    # Higher band remaining
    higher_rem = max(0.0, extended_higher_limit - cursor)
    in_higher = min(rem_sav, higher_rem)
    savings_tax += in_higher * 0.40
    rem_sav -= in_higher
    cursor += in_higher
    # Additional band
    if rem_sav > 0:
      savings_tax += rem_sav * 0.45
      cursor += rem_sav
  else:
    cursor += taxable_savings_before_psa

  # 6. Dividend Tax & Per-Country Foreign Tax Credit Relief (SA106 / HS263)
  # Note: The £500 Dividend Allowance still consumes band space.
  div_total_after_pa = taxable_dividends_before_allowance
  div_allowance_used = min(div_total_after_pa, DIVIDEND_ALLOWANCE)
  div_base_cursor = taxable_non_savings + taxable_savings_before_psa
  div_rates = year_cfg["dividend_rates"]

  dividend_tax_gross = _compute_dividend_tax(
      div_total_after_pa,
      div_base_cursor,
      extended_basic_limit,
      extended_higher_limit,
      div_rates,
  )
  ftcr_claimed, ftcr_breakdown, ftcr_warnings = _compute_per_source_ftcr(
      foreign_dividend_sources,
      div_total_after_pa,
      div_base_cursor,
      extended_basic_limit,
      extended_higher_limit,
      div_rates,
  )
  net_dividend_tax = max(0.0, dividend_tax_gross - ftcr_claimed)

  # 7. Pension Annual Allowance & Taper (£200k Threshold / £260k Adjusted)
  threshold_income = total_gross_income - ras_pension_gross
  total_pension_input = (
      salary_sacrifice_pension + employer_pension + ras_pension_gross
  )
  adjusted_income = (
      total_gross_income + salary_sacrifice_pension + employer_pension
  )

  if (
      threshold_income > PENSION_THRESHOLD_INCOME_LIMIT
      and adjusted_income > PENSION_ADJUSTED_INCOME_LIMIT
  ):
    aa_reduction = (adjusted_income - PENSION_ADJUSTED_INCOME_LIMIT) / 2.0
    current_year_pension_aa = max(
        PENSION_MIN_TAPERED_AA, PENSION_STANDARD_AA - aa_reduction
    )
  else:
    current_year_pension_aa = PENSION_STANDARD_AA

  total_available_pension_aa = current_year_pension_aa + pension_carry_forward
  pension_aa_excess = max(0.0, total_pension_input - total_available_pension_aa)
  # Excess is taxed at the individual's marginal non-savings tax rate
  marginal_rate = (
      0.45
      if total_taxable_income > extended_higher_limit
      else (0.40 if total_taxable_income > extended_basic_limit else 0.20)
  )
  pension_aa_charge = round(pension_aa_excess * marginal_rate, 2)

  # 8. High Income Child Benefit Charge (HICBC: £60,000 - £80,000 ANI)
  if child_benefit_received > 0 and adjusted_net_income > HICBC_START:
    if adjusted_net_income >= HICBC_END:
      hicbc_pct = 100
    else:
      # 1% for every £200 over £60,000 (floored to whole percent per HMRC rules)
      hicbc_pct = int((adjusted_net_income - HICBC_START) // 200)
    hicbc_charge = round(child_benefit_received * (hicbc_pct / 100.0), 2)
  else:
    hicbc_pct = 0
    hicbc_charge = 0.0

  # 9. Student Loan & Postgraduate Loan Repayments
  plan_thresholds = year_cfg["student_loan_thresholds"]
  # Unearned income only counts towards Student Loan if > £2,000
  unearned_income = net_rental_profit + uk_interest + total_dividends
  sl_assessable_income = (
      total_employment_pay
      + p11d_bik
      + (unearned_income if unearned_income > 2000.0 else 0.0)
  )
  gross_student_loan = 0.0
  student_loan_warnings: list[str] = []
  if student_loan_plan in plan_thresholds:
    thresh, sl_rate = plan_thresholds[student_loan_plan]
    if student_loan_plan == "plan5" and sl_rate == 0.0:
      student_loan_warnings.append(
          "Plan 5 student loan repayments commence in April 2026 (2026-27 tax"
          f" year); \\£0.00 repayment due for {tax_year}."
      )
    gross_student_loan += max(0.0, (sl_assessable_income - thresh) * sl_rate)
  if postgrad_loan:
    gross_student_loan += max(0.0, (sl_assessable_income - 21000.0) * 0.06)
  student_loan_balancing_payment = max(
      0.0, round(gross_student_loan - p60_student_loan_paid, 2)
  )

  # 10. Capital Gains Tax (SA108)
  raw_txs = data.get("equity_transactions", [])
  tx_objs: list[EquityTransaction] = []
  for item in raw_txs:
    fx = float(item.get("fx_rate_usd_to_gbp", 1.0))
    if "price_gbp" in item and item["price_gbp"] is not None:
      p_gbp = float(item["price_gbp"])
    else:
      p_gbp = float(item["price_usd"]) * fx
    if "fees_gbp" in item and item["fees_gbp"] is not None:
      f_gbp = float(item["fees_gbp"])
    else:
      f_gbp = float(item.get("fees_usd", 0.0)) * fx
    dt = parse_date(item["date"])
    tx_objs.append(
        EquityTransaction(
            date=dt,
            tx_type=item["type"],
            shares=float(item["shares"]),
            price_gbp=p_gbp,
            fees_gbp=f_gbp,
            label=item.get("label", ""),
            is_pre_oct_2024=(dt < datetime.date(2024, 10, 30)),
        )
    )

  matched_disposals, s104_pool = match_uk_shares(tx_objs)
  total_gains = sum(
      d.net_gain_gbp for d in matched_disposals if d.net_gain_gbp > 0
  )
  current_year_losses = sum(
      -d.net_gain_gbp for d in matched_disposals if d.net_gain_gbp < 0
  )
  net_gains_after_current_losses = max(0.0, total_gains - current_year_losses)
  aea_used = min(net_gains_after_current_losses, CGT_ANNUAL_EXEMPT_AMOUNT)
  gains_after_aea = max(0.0, net_gains_after_current_losses - aea_used)
  bf_losses_used = min(gains_after_aea, brought_forward_cgt_losses)
  taxable_capital_gain = round(gains_after_aea - bf_losses_used, 2)

  # Unused basic rate band available for CGT
  unused_basic_band = max(0.0, extended_basic_limit - total_taxable_income)
  cgt_in_basic = min(taxable_capital_gain, unused_basic_band)
  cgt_in_higher = max(0.0, taxable_capital_gain - cgt_in_basic)
  # Post-30 Oct 2024 main rates: 18% basic, 24% higher
  cgt_tax = round((cgt_in_basic * 0.18) + (cgt_in_higher * 0.24), 2)

  # 11. Total Self Assessment Balancing Payment / Refund
  income_tax_before_section24 = round(
      non_savings_tax + savings_tax + net_dividend_tax, 2
  )
  section24_applied = min(section24_tax_reduction, income_tax_before_section24)
  total_income_tax_liability = round(
      income_tax_before_section24
      - section24_applied
      + pension_aa_charge
      + hicbc_charge,
      2,
  )
  net_income_tax_due = round(total_income_tax_liability - p60_tax_paid, 2)
  total_self_assessment_balance = round(
      net_income_tax_due + student_loan_balancing_payment + cgt_tax, 2
  )

  # 12. 60% Tax Trap & Allowance Diagnostics
  in_60_pct_trap = PA_TAPER_THRESHOLD < adjusted_net_income < PA_ZERO_THRESHOLD
  excess_over_100k = (
      round(min(adjusted_net_income, PA_ZERO_THRESHOLD) - PA_TAPER_THRESHOLD, 2)
      if adjusted_net_income > PA_TAPER_THRESHOLD
      else 0.0
  )
  # To fully clear the £100k threshold if ANI <= £160k:
  gross_contribution_to_reach_100k = (
      round(adjusted_net_income - PA_TAPER_THRESHOLD, 2)
      if PA_TAPER_THRESHOLD < adjusted_net_income <= 160000.0
      else 0.0
  )

  warnings: list[str] = list(year_warnings) + student_loan_warnings
  if late_april_rsu_pay > 0:
    warnings.append(
        "Included 1 March - 5 April RSU vest income from the late-April"
        " adjustment payslip. Verify against your final P60 in late May so it"
        " is not double-counted."
    )
  if p11d_bik > 0:
    warnings.append(
        f"P11D Benefits in Kind (\\£{p11d_bik:,.2f}) increase Adjusted Net"
        " Income without PAYE tax deducted at source, often generating a"
        " balancing tax bill."
    )
  if rental_gross_income > 0:
    warnings.append(
        f"UK Property net rental profit (\\£{net_rental_profit:,.2f} on SA105)"
        " is taxed at your marginal non-savings rate, with Section 24"
        f" residential finance costs (\\£{rental_mortgage_interest:,.2f})"
        " providing a 20% basic-rate tax reduction"
        f" (-\\£{section24_applied:,.2f})."
    )
  warnings.extend(ftcr_warnings)
  has_bed_and_breakfast = False
  for d in matched_disposals:
    for note in d.match_breakdown:
      if "30-Day B&B" in note:
        has_bed_and_breakfast = True
  if has_bed_and_breakfast:
    warnings.append(
        "One or more share sales triggered the 30-Day Bed & Breakfast rule"
        " because a subsequent RSU vest or purchase occurred within 30 days"
        " after the sale date."
    )

  return {
      "tax_year": tax_year,
      "region": region,
      "income_summary": {
          "p60_pay_gbp": round(p60_pay, 2),
          "late_april_rsu_pay_gbp": round(late_april_rsu_pay, 2),
          "p11d_bik_gbp": round(p11d_bik, 2),
          "rental_gross_income_gbp": round(rental_gross_income, 2),
          "rental_expenses_gbp": round(rental_expenses, 2),
          "net_rental_profit_gbp": round(net_rental_profit, 2),
          "rental_mortgage_interest_gbp": round(rental_mortgage_interest, 2),
          "uk_interest_gbp": round(uk_interest, 2),
          "uk_dividends_gbp": round(uk_dividends, 2),
          "foreign_dividends_gbp": round(foreign_dividends_gbp, 2),
          "total_gross_income_gbp": round(total_gross_income, 2),
          "ras_pension_gross_gbp": round(ras_pension_gross, 2),
          "gift_aid_gross_gbp": round(gift_aid_gross, 2),
          "adjusted_net_income_gbp": round(adjusted_net_income, 2),
          "personal_allowance_gbp": round(personal_allowance, 2),
          "personal_allowance_lost_gbp": round(pa_lost, 2),
      },
      "tax_breakdown": {
          "non_savings_tax_gbp": non_savings_tax,
          "non_savings_bands": non_savings_bands,
          "section24_mortgage_tax_reduction_gbp": round(section24_applied, 2),
          "personal_savings_allowance_gbp": psa,
          "savings_tax_gbp": round(savings_tax, 2),
          "dividend_allowance_used_gbp": round(div_allowance_used, 2),
          "dividend_tax_gross_gbp": round(dividend_tax_gross, 2),
          "foreign_tax_credit_relief_gbp": round(ftcr_claimed, 2),
          "foreign_dividend_ftcr_breakdown": ftcr_breakdown,
          "net_dividend_tax_gbp": round(net_dividend_tax, 2),
          "pension_aa_charge_gbp": pension_aa_charge,
          "hicbc_charge_gbp": hicbc_charge,
          "total_income_tax_liability_gbp": total_income_tax_liability,
          "p60_tax_paid_gbp": round(p60_tax_paid, 2),
          "net_income_tax_balancing_payment_gbp": net_income_tax_due,
          "student_loan_balancing_payment_gbp": student_loan_balancing_payment,
      },
      "pension_allowance": {
          "threshold_income_gbp": round(threshold_income, 2),
          "adjusted_income_gbp": round(adjusted_income, 2),
          "current_year_aa_gbp": round(current_year_pension_aa, 2),
          "carry_forward_aa_gbp": round(pension_carry_forward, 2),
          "total_pension_input_gbp": round(total_pension_input, 2),
          "aa_excess_gbp": round(pension_aa_excess, 2),
          "remaining_unused_aa_gbp": round(
              max(0.0, total_available_pension_aa - total_pension_input), 2
          ),
      },
      "capital_gains": {
          "disposals": [dataclasses.asdict(d) for d in matched_disposals],
          "s104_pool": s104_pool,
          "total_gains_gbp": round(total_gains, 2),
          "current_year_losses_gbp": round(current_year_losses, 2),
          "annual_exempt_amount_used_gbp": round(aea_used, 2),
          "brought_forward_losses_used_gbp": round(bf_losses_used, 2),
          "taxable_capital_gain_gbp": taxable_capital_gain,
          "cgt_tax_due_gbp": cgt_tax,
      },
      "optimiser": {
          "in_60_pct_pa_taper_zone": in_60_pct_trap,
          "income_in_60_pct_taper_band_gbp": excess_over_100k,
          "gross_pension_or_gift_aid_to_restore_full_pa_gbp": (
              gross_contribution_to_reach_100k
          ),
          "net_ras_contribution_to_restore_full_pa_gbp": round(
              gross_contribution_to_reach_100k * 0.80, 2
          ),
      },
      "total_self_assessment_balance_gbp": total_self_assessment_balance,
      "warnings": warnings,
  }


def format_markdown_report(res: dict[str, Any]) -> str:
  """Formats the calculation dictionary as a Markdown report."""
  inc = res["income_summary"]
  tax = res["tax_breakdown"]
  pen = res["pension_allowance"]
  cgt = res["capital_gains"]
  opt = res["optimiser"]

  ftcr_breakdown = tax.get("foreign_dividend_ftcr_breakdown", [])
  is_single_us_15_cap = (
      len(ftcr_breakdown) == 1
      and ftcr_breakdown[0]["country"] in ("USA", "US")
      and ftcr_breakdown[0]["treaty_rate_cap"] == 0.15
  )
  show_per_country = bool(ftcr_breakdown) and not is_single_us_15_cap
  if show_per_country:
    foreign_div_label = "Foreign Dividends (SA106, GBP)"
    ftcr_row = (
        "| Less: Foreign Tax Credit Relief (SA106 per-country) |"
        f" -\\£{tax['foreign_tax_credit_relief_gbp']:,.2f} | Per-source HS263"
        " cap |"
    )
  else:
    foreign_div_label = "Foreign Dividends (US Equity in GBP)"
    ftcr_row = (
        "| Less: Foreign Tax Credit Relief (15% max) |"
        f" -\\£{tax['foreign_tax_credit_relief_gbp']:,.2f} | SA106 US W-8BEN"
        " credit |"
    )
  lines = [
      (
          f"# UK Self Assessment Tax Calculation ({res['tax_year']} —"
          f" {res['region'].upper()})"
      ),
      "",
      (
          "> **Disclaimer**: This output is an educational and analytical"
          " calculation based on HMRC Self Assessment rules. It is not formal"
          " financial or tax advice."
      ),
      "",
      (
          "## 1. Income & Personal Allowance Summary (SA100 / SA102 / SA105 /"
          " SA106)"
      ),
      "",
      "| Metric | Amount (GBP) | Source / Notes |",
      "| :--- | ---: | :--- |",
      (
          f"| P60 Employment Gross Pay | \\£{inc['p60_pay_gbp']:,.2f} | SA102"
          " Box 1 |"
      ),
      (
          "| Late-April RSU Payslip (1 Mar–5 Apr) |"
          f" \\£{inc['late_april_rsu_pay_gbp']:,.2f} | Add to SA102 Box 1 if"
          " pre-P60 |"
      ),
      (
          "| P11D Benefits in Kind (Medical/Dental) |"
          f" \\£{inc['p11d_bik_gbp']:,.2f} | SA102 Box 13 |"
      ),
      (
          "| UK Property Net Rental Profit |"
          f" \\£{inc['net_rental_profit_gbp']:,.2f} | SA105 (Gross"
          f" \\£{inc['rental_gross_income_gbp']:,.2f} less"
          f" \\£{inc['rental_expenses_gbp']:,.2f} expenses) |"
      ),
      (
          f"| Untaxed UK Savings Interest | \\£{inc['uk_interest_gbp']:,.2f} |"
          " SA100 Interest Box 2 |"
      ),
      (
          f"| UK Dividends | \\£{inc['uk_dividends_gbp']:,.2f} | SA100"
          " Dividends Box 4 |"
      ),
      (
          f"| {foreign_div_label} |"
          f" \\£{inc['foreign_dividends_gbp']:,.2f} | SA106 Foreign Dividends |"
      ),
      (
          "| **Total Gross Income** |"
          f" **\\£{inc['total_gross_income_gbp']:,.2f}** | |"
      ),
      (
          "| Less: Gross Relief-at-Source Pension |"
          f" -\\£{inc['ras_pension_gross_gbp']:,.2f} | SA100 Tax Reliefs"
          " Box 1 |"
      ),
      (
          "| Less: Gross Gift Aid Donations |"
          f" -\\£{inc['gift_aid_gross_gbp']:,.2f} | SA100 Gift Aid Box 5 |"
      ),
      (
          "| **Adjusted Net Income (ANI)** |"
          f" **\\£{inc['adjusted_net_income_gbp']:,.2f}** | Determines \\£100k"
          " PA taper |"
      ),
      (
          "| **Effective Personal Allowance** |"
          f" **\\£{inc['personal_allowance_gbp']:,.2f}** |"
          f" \\£{inc['personal_allowance_lost_gbp']:,.2f} tapered away |"
      ),
      "",
      "## 2. Income Tax, Dividend Tax & Balancing Payment",
      "",
      "| Tax Component | Liability (GBP) | Notes |",
      "| :--- | ---: | :--- |",
      (
          f"| Non-Savings Income Tax | \\£{tax['non_savings_tax_gbp']:,.2f} |"
          " Employment + P11D BiK + Net Rental Profit |"
      ),
      (
          "| Less: Section 24 Mortgage Interest Credit (20%) |"
          f" -\\£{tax['section24_mortgage_tax_reduction_gbp']:,.2f} | SA105 Box"
          f" 44 (on \\£{inc['rental_mortgage_interest_gbp']:,.2f} finance"
          " costs) |"
      ),
      (
          f"| Savings Interest Tax | \\£{tax['savings_tax_gbp']:,.2f} | PSA:"
          f" \\£{tax['personal_savings_allowance_gbp']:,.2f} |"
      ),
      (
          f"| Dividend Tax (Gross) | \\£{tax['dividend_tax_gross_gbp']:,.2f} |"
          f" Allowance used: \\£{tax['dividend_allowance_used_gbp']:,.2f} |"
      ),
      ftcr_row,
      (
          "| Pension Annual Allowance Charge |"
          f" \\£{tax['pension_aa_charge_gbp']:,.2f} | SA101 Additional Info |"
      ),
      (
          "| High Income Child Benefit Charge |"
          f" \\£{tax['hicbc_charge_gbp']:,.2f} | \\£60k–\\£80k ANI taper |"
      ),
      (
          "| **Total Income Tax Liability** |"
          f" **\\£{tax['total_income_tax_liability_gbp']:,.2f}** | |"
      ),
      (
          "| Less: PAYE Tax Already Deducted (P60) |"
          f" -\\£{tax['p60_tax_paid_gbp']:,.2f} | SA102 Box 2 |"
      ),
      (
          "| **Net Income Tax Due / (Refund)** |"
          f" **\\£{tax['net_income_tax_balancing_payment_gbp']:,.2f}** | |"
      ),
      (
          "| Student / Postgrad Loan Balancing Due |"
          f" \\£{tax['student_loan_balancing_payment_gbp']:,.2f} | |"
      ),
      (
          f"| Capital Gains Tax Due (SA108) | \\£{cgt['cgt_tax_due_gbp']:,.2f}"
          f" | Taxable gain: \\£{cgt['taxable_capital_gain_gbp']:,.2f} |"
      ),
      (
          "| **Total Self Assessment Balance Due / (Refund)** |"
          f" **\\£{res['total_self_assessment_balance_gbp']:,.2f}** | Negative"
          " = HMRC Refund Owed to Taxpayer |"
      ),
      "",
  ]
  if show_per_country:
    lines.extend(["### SA106 Per-Country FTCR Breakdown", ""])
    for src in ftcr_breakdown:
      cap_note = (
          f"{src['treaty_rate_cap'] * 100:.0f}% treaty cap"
          if src["treaty_rate_cap"] is not None
          else "no treaty cap"
      )
      lines.append(
          f"- **{src['country']}**: Gross `\\£{src['gross_gbp']:,.2f}` |"
          f" Withheld `\\£{src['foreign_tax_withheld_gbp']:,.2f}` ({cap_note})"
          f" | UK tax attributable `\\£{src['uk_dividend_tax_attributable_gbp']:,.2f}`"
          f" | FTCR claimed `\\£{src['ftcr_claimed_gbp']:,.2f}`"
      )
    lines.append("")
  lines.extend([
      "## 3. Capital Gains Tax & Section 104 Pool (SA108)",
      "",
      (
          "- **Section 104 Pool Ending Balance**:"
          f" `{cgt['s104_pool']['s104_shares']}` shares, total pooled cost"
          f" `\\£{cgt['s104_pool']['s104_cost_gbp']:,.2f}`"
          f" (`\\£{cgt['s104_pool']['s104_avg_cost_per_share_gbp']:,.2f}`/share)"
      ),
      (
          f"- **Total Gains**: `\\£{cgt['total_gains_gbp']:,.2f}` |"
          " **Current-Year Losses**:"
          f" `\\£{cgt['current_year_losses_gbp']:,.2f}` | **Annual Exempt"
          f" Amount Used**: `\\£{cgt['annual_exempt_amount_used_gbp']:,.2f}` |"
          f" **CGT Due**: `\\£{cgt['cgt_tax_due_gbp']:,.2f}`"
      ),
      "",
      "## 4. Pension Annual Allowance & Tax-Trap Diagnostics",
      "",
      (
          f"- **Threshold Income**: `\\£{pen['threshold_income_gbp']:,.2f}` |"
          f" **Adjusted Income**: `\\£{pen['adjusted_income_gbp']:,.2f}`"
      ),
      (
          "- **Current-Year Annual Allowance**:"
          f" `\\£{pen['current_year_aa_gbp']:,.2f}` | **Total Pension Input**:"
          f" `\\£{pen['total_pension_input_gbp']:,.2f}` | **Remaining Unused"
          f" AA**: `\\£{pen['remaining_unused_aa_gbp']:,.2f}`"
      ),
  ])
  if opt["gross_pension_or_gift_aid_to_restore_full_pa_gbp"] > 0:
    lines.append(
        "- **60% Personal Allowance Taper Mitigation**: Contributing"
        f" `\\£{opt['gross_pension_or_gift_aid_to_restore_full_pa_gbp']:,.2f}`"
        " gross (`\\£"
        f"{opt['net_ras_contribution_to_restore_full_pa_gbp']:,.2f}` net via"
        " SIPP/Gift Aid) reduces ANI to `\\£100,000` and restores the lost"
        " Personal Allowance."
    )
  if res["warnings"]:
    lines.extend(["", "## 5. Key Alerts & Audit Checks", ""])
    for w in res["warnings"]:
      lines.append(f"- ⚠️ {w}")

  return "\n".join(lines)


def load_cgt_csv(csv_path: str) -> list[dict[str, Any]]:
  """Loads equity transactions from a CSV file."""
  txs = []
  with open(csv_path, mode="r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
      txs.append({
          "date": row["date"].strip(),
          "type": row["type"].strip(),
          "shares": float(row["shares"]),
          "price_gbp": (
              float(row["price_gbp"])
              if row.get("price_gbp") and row["price_gbp"].strip()
              else None
          ),
          "fees_gbp": (
              float(row["fees_gbp"])
              if row.get("fees_gbp") and row["fees_gbp"].strip()
              else None
          ),
          "price_usd": (
              float(row["price_usd"])
              if row.get("price_usd") and row["price_usd"].strip()
              else 0.0
          ),
          "fees_usd": (
              float(row["fees_usd"])
              if row.get("fees_usd") and row["fees_usd"].strip()
              else 0.0
          ),
          "fx_rate_usd_to_gbp": (
              float(row["fx_rate"])
              if row.get("fx_rate") and row["fx_rate"].strip()
              else 1.0
          ),
          "label": row.get("label", "").strip(),
      })
  return txs


def main(argv: Sequence[str]) -> None:
  if len(argv) > 1:
    raise app.UsageError("Too many command-line arguments.")

  payload: dict[str, Any]
  if _INPUT_JSON.value:
    with open(_INPUT_JSON.value, mode="r", encoding="utf-8") as f:
      payload = json.load(f)
  else:
    payload = {
        "tax_year": _TAX_YEAR.value,
        "region": _REGION.value,
        "p60_pay": _P60_PAY.value,
        "late_april_rsu_pay": _LATE_APRIL_RSU_PAY.value,
        "p60_tax_paid": _P60_TAX_PAID.value,
        "p11d_bik": _P11D_BIK.value,
        "salary_sacrifice_pension": _SALARY_SACRIFICE_PENSION.value,
        "employer_pension": _EMPLOYER_PENSION.value,
        "ras_pension_gross": _RAS_PENSION_GROSS.value,
        "pension_carry_forward": _PENSION_CARRY_FORWARD.value,
        "gift_aid_gross": _GIFT_AID_GROSS.value,
        "uk_interest": _UK_INTEREST.value,
        "rental_gross_income": _RENTAL_GROSS_INCOME.value,
        "rental_expenses": _RENTAL_EXPENSES.value,
        "rental_mortgage_interest": _RENTAL_MORTGAGE_INTEREST.value,
        "uk_dividends": _UK_DIVIDENDS.value,
        "foreign_dividends_gbp": _FOREIGN_DIVIDENDS_GBP.value,
        "foreign_dividend_tax_withheld_gbp": (
            _FOREIGN_DIVIDEND_TAX_WITHHELD_GBP.value
        ),
        "has_valid_w8ben": _HAS_VALID_W8BEN.value,
        "child_benefit_received": _CHILD_BENEFIT_RECEIVED.value,
        "student_loan_plan": _STUDENT_LOAN_PLAN.value,
        "postgrad_loan": _POSTGRAD_LOAN.value,
        "p60_student_loan_paid": _P60_STUDENT_LOAN_PAID.value,
        "brought_forward_cgt_losses": _BROUGHT_FORWARD_CGT_LOSSES.value,
        "equity_transactions": [],
    }

  if _CGT_CSV.value:
    existing_txs = list(payload.get("equity_transactions") or [])
    existing_txs.extend(load_cgt_csv(_CGT_CSV.value))
    payload["equity_transactions"] = existing_txs

  result = calculate_self_assessment(payload)
  if _OUTPUT_FORMAT.value == "json":
    print(json.dumps(result, indent=2, default=str))
  else:
    print(format_markdown_report(result))


if __name__ == "__main__":
  app.run(main)
