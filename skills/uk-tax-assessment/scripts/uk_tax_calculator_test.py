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

"""Unit tests for uk_tax_calculator."""

try:
  from absl.testing import absltest
except ImportError:
  import unittest as absltest
  from compat import patch_unittest
  patch_unittest()
import uk_tax_calculator


class UkTaxCalculatorTest(absltest.TestCase):

  def test_personal_allowance_taper_60_pct_trap(self):
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 110000.0,
        "p60_tax_paid": 33432.0,
    })
    inc = res["income_summary"]
    self.assertAlmostEqual(inc["adjusted_net_income_gbp"], 110000.0)
    # £10,000 over £100k tapers PA by £5,000 -> £7,570 remaining
    self.assertAlmostEqual(inc["personal_allowance_gbp"], 7570.0)
    self.assertAlmostEqual(inc["personal_allowance_lost_gbp"], 5000.0)
    self.assertTrue(res["optimiser"]["in_60_pct_pa_taper_zone"])
    self.assertAlmostEqual(
        res["optimiser"]["gross_pension_or_gift_aid_to_restore_full_pa_gbp"],
        10000.0,
    )

  def test_ras_pension_restores_personal_allowance(self):
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 120000.0,
        "ras_pension_gross": 20000.0,
        "p60_tax_paid": 39432.0,
    })
    inc = res["income_summary"]
    self.assertAlmostEqual(inc["adjusted_net_income_gbp"], 100000.0)
    self.assertAlmostEqual(inc["personal_allowance_gbp"], 12570.0)
    # Tax liability at £120k gross with £20k gross RAS pension:
    # Taxable income = 120,000 - 12,570 = 107,430
    # Basic band extended to 37,700 + 20,000 = 57,700 @ 20% = 11,540
    # Higher band = 107,430 - 57,700 = 49,730 @ 40% = 19,892
    # Total tax = 31,432 (saving £8,000 in tax + £4,000 basic relief at source)
    self.assertAlmostEqual(res["tax_breakdown"]["non_savings_tax_gbp"], 31432.0)

  def test_share_matching_same_day_bed_and_breakfast_and_s104(self):
    # Scenario:
    # 1. Historical vest on 2025-01-25: 100 shares @ £100/sh (s104 = £10,000)
    # 2. Vest on 2025-06-25: 20 shares @ £140/sh
    # 3. Sale on 2025-06-25: 50 shares @ £145/sh (fees £10)
    # 4. Vest on 2025-07-15 (within 30 days of 2025-06-25 sale): 15 sh @ £150/sh
    # Expected matching for the 50 shares sold on 2025-06-25:
    # - 20 shares matched Same-Day (2025-06-25) @ £140 = £2,800
    # - 15 shares matched 30-Day B&B (2025-07-15) @ £150 = £2,250
    # - 15 shares matched Section 104 Pool (2025-01-25) @ £100 = £1,500
    # Total allowable cost = 2,800 + 2,250 + 1,500 = £6,550
    # Net proceeds = (50 * 145) - 10 = 7,250 - 10 = £7,240
    # Net gain = 7,240 - 6,550 = £690
    txs = [
        uk_tax_calculator.EquityTransaction(
            date=uk_tax_calculator.parse_date("2025-01-25"),
            tx_type="VEST",
            shares=100.0,
            price_gbp=100.0,
        ),
        uk_tax_calculator.EquityTransaction(
            date=uk_tax_calculator.parse_date("2025-06-25"),
            tx_type="VEST",
            shares=20.0,
            price_gbp=140.0,
        ),
        uk_tax_calculator.EquityTransaction(
            date=uk_tax_calculator.parse_date("2025-06-25"),
            tx_type="SELL",
            shares=50.0,
            price_gbp=145.0,
            fees_gbp=10.0,
        ),
        uk_tax_calculator.EquityTransaction(
            date=uk_tax_calculator.parse_date("2025-07-15"),
            tx_type="VEST",
            shares=15.0,
            price_gbp=150.0,
        ),
    ]
    disposals, pool = uk_tax_calculator.match_uk_shares(txs)
    self.assertLen(disposals, 1)
    d = disposals[0]
    self.assertAlmostEqual(d.proceeds_gbp, 7240.0)
    self.assertAlmostEqual(d.allowable_cost_gbp, 6550.0)
    self.assertAlmostEqual(d.net_gain_gbp, 690.0)
    self.assertLen(d.match_breakdown, 3)
    self.assertIn("Same-Day", d.match_breakdown[0])
    self.assertIn("30-Day B&B", d.match_breakdown[1])
    self.assertIn("Section 104 Pool", d.match_breakdown[2])
    # Remaining s104 pool: 85 shares @ £100 = £8,500
    self.assertAlmostEqual(pool["s104_shares"], 85.0)
    self.assertAlmostEqual(pool["s104_cost_gbp"], 8500.0)

  def test_pension_annual_allowance_taper_and_foreign_dividends(self):
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 250000.0,
        "salary_sacrifice_pension": 30000.0,
        "employer_pension": 20000.0,
        "foreign_dividends_gbp": 2000.0,
        "foreign_dividend_tax_withheld_gbp": 300.0,
        "has_valid_w8ben": True,
    })
    pen = res["pension_allowance"]
    # Threshold income = 252,000 (> 200,000)
    # Adjusted income = 252,000 + 30,000 + 20,000 = 302,000 (> 260,000)
    # Reduction = (302,000 - 260,000) / 2 = 21,000 -> AA = 39,000
    self.assertAlmostEqual(pen["adjusted_income_gbp"], 302000.0)
    self.assertAlmostEqual(pen["current_year_aa_gbp"], 39000.0)
    self.assertAlmostEqual(pen["aa_excess_gbp"], 11000.0)
    # Foreign dividend FTCR: £2,000 gross, £500 allowance -> £1,500 @ 39.35%
    # Withheld 15% of £2,000 = £300.00 credit
    self.assertAlmostEqual(
        res["tax_breakdown"]["foreign_tax_credit_relief_gbp"], 300.0
    )

  def test_uk_property_and_section24_mortgage_interest_credit(self):
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 165000.00,
        "p60_tax_paid": 64000.00,
        "ras_pension_gross": 25000.00,
        "gift_aid_gross": 500.00,
        "rental_gross_income": 18000.00,
        "rental_expenses": 3000.00,
        "rental_mortgage_interest": 5000.00,
        "uk_interest": 200.00,
        "uk_dividends": 600.00,
        "foreign_dividends_gbp": 400.00,
        "foreign_dividend_tax_withheld_gbp": 60.00,
        "salary_sacrifice_pension": 10000.00,
        "employer_pension": 8000.00,
    })
    inc = res["income_summary"]
    tax = res["tax_breakdown"]
    self.assertAlmostEqual(inc["net_rental_profit_gbp"], 15000.00)
    # Section 24 credit = 20% of £5,000.00 = £1,000.00
    self.assertAlmostEqual(tax["section24_mortgage_tax_reduction_gbp"], 1000.00)
    self.assertLess(res["total_self_assessment_balance_gbp"], 0.0)


if __name__ == "__main__":
  absltest.main()
