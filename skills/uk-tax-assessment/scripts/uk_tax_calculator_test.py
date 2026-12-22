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

  def test_2026_27_dividend_rates_basic_higher_additional(self):
    # Basic-rate slice: £12,570 PA + £20,000 salary = £7,430 taxable non-savings.
    # £2,500 dividends: £500 allowance + £2,000 chargeable inside basic band.
    res_2526_basic = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 20000.0,
        "uk_dividends": 2500.0,
    })
    res_2627_basic = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2026-27",
        "region": "ruk",
        "p60_pay": 20000.0,
        "uk_dividends": 2500.0,
    })
    self.assertAlmostEqual(
        res_2526_basic["tax_breakdown"]["dividend_tax_gross_gbp"], 175.00
    )  # 2,000 * 8.75%
    self.assertAlmostEqual(
        res_2627_basic["tax_breakdown"]["dividend_tax_gross_gbp"], 215.00
    )  # 2,000 * 10.75%

    # Higher-rate slice: £60,000 salary (taxable £47,430 > £37,700).
    # £2,500 dividends: £500 allowance + £2,000 chargeable inside higher band.
    res_2526_higher = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 60000.0,
        "uk_dividends": 2500.0,
    })
    res_2627_higher = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2026-27",
        "region": "ruk",
        "p60_pay": 60000.0,
        "uk_dividends": 2500.0,
    })
    self.assertAlmostEqual(
        res_2526_higher["tax_breakdown"]["dividend_tax_gross_gbp"], 675.00
    )  # 2,000 * 33.75%
    self.assertAlmostEqual(
        res_2627_higher["tax_breakdown"]["dividend_tax_gross_gbp"], 715.00
    )  # 2,000 * 35.75%

    # Additional-rate slice stays 39.35% in both years.
    res_2526_add = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 150000.0,
        "uk_dividends": 2500.0,
    })
    res_2627_add = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2026-27",
        "region": "ruk",
        "p60_pay": 150000.0,
        "uk_dividends": 2500.0,
    })
    self.assertAlmostEqual(
        res_2526_add["tax_breakdown"]["dividend_tax_gross_gbp"], 787.00
    )  # 2,000 * 39.35%
    self.assertAlmostEqual(
        res_2627_add["tax_breakdown"]["dividend_tax_gross_gbp"], 787.00
    )

  def test_scottish_bands_and_student_loan_thresholds_by_tax_year(self):
    # £50,000 Scottish salary (taxable £37,430 above £12,570 PA):
    # Higher band starts at £43,662 (£31,092 above PA) -> £6,338 @ 42% = £2,661.96
    # 2024-25: 2306*0.19 + 11685*0.20 + 17101*0.21 + 6338*0.42 = £9,028.31
    # 2025-26: 2827*0.19 + 12094*0.20 + 16171*0.21 + 6338*0.42 = £9,013.80
    # 2026-27: 3967*0.19 + 12989*0.20 + 14136*0.21 + 6338*0.42 = £8,982.05
    expected = {
        "2024-25": (9028.31, 2250.90, 2043.45, 1674.45),
        "2025-26": (9013.80, 2154.15, 1937.70, 1552.95),
        "2026-27": (8982.05, 2079.00, 1855.35, 1458.45),
    }
    for tax_year, (scot_tax, sl_p1, sl_p2, sl_p4) in expected.items():
      res_p1 = uk_tax_calculator.calculate_self_assessment({
          "tax_year": tax_year,
          "region": "scotland",
          "p60_pay": 50000.0,
          "student_loan_plan": "plan1",
      })
      res_p2 = uk_tax_calculator.calculate_self_assessment({
          "tax_year": tax_year,
          "region": "scotland",
          "p60_pay": 50000.0,
          "student_loan_plan": "plan2",
      })
      res_p4 = uk_tax_calculator.calculate_self_assessment({
          "tax_year": tax_year,
          "region": "scotland",
          "p60_pay": 50000.0,
          "student_loan_plan": "plan4",
      })
      self.assertAlmostEqual(
          res_p1["tax_breakdown"]["non_savings_tax_gbp"], scot_tax, places=2
      )
      self.assertAlmostEqual(
          res_p1["tax_breakdown"]["student_loan_balancing_payment_gbp"],
          sl_p1,
          places=2,
      )
      self.assertAlmostEqual(
          res_p2["tax_breakdown"]["student_loan_balancing_payment_gbp"],
          sl_p2,
          places=2,
      )
      self.assertAlmostEqual(
          res_p4["tax_breakdown"]["student_loan_balancing_payment_gbp"],
          sl_p4,
          places=2,
      )

  def test_per_source_ftcr_prevents_cross_country_pooling(self):
    # £5,000 IRL ETF (0% withheld) + £1,000 USA (lapsed W-8BEN: £300 withheld).
    # Must NOT pool across countries: USA FTCR is capped at 15% of £1,000 = £150.
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 150000.0,
        "foreign_dividend_sources": [
            {
                "country": "IRL",
                "gross_gbp": 5000.0,
                "foreign_tax_withheld_gbp": 0.0,
                "treaty_rate_cap": 0.0,
            },
            {
                "country": "USA",
                "gross_gbp": 1000.0,
                "foreign_tax_withheld_gbp": 300.0,
                "treaty_rate_cap": 0.15,
            },
        ],
    })
    tax = res["tax_breakdown"]
    self.assertAlmostEqual(tax["foreign_tax_credit_relief_gbp"], 150.00)
    self.assertLen(tax["foreign_dividend_ftcr_breakdown"], 2)
    irl_row = next(
        r for r in tax["foreign_dividend_ftcr_breakdown"] if r["country"] == "IRL"
    )
    self.assertAlmostEqual(irl_row["uk_dividend_tax_attributable_gbp"], 1770.75)
    self.assertAlmostEqual(irl_row["ftcr_claimed_gbp"], 0.00)
    self.assertTrue(any("W-8BEN" in w for w in res["warnings"]))
    report = uk_tax_calculator.format_markdown_report(res)
    self.assertIn("SA106 Per-Country FTCR Breakdown", report)

  def test_per_source_ftcr_capped_by_uk_dividend_tax_attributable(self):
    # Basic-rate taxpayer (2025-26, 8.75% dividend rate) with £1,000 UK dividends
    # + £400 US dividends (£60 withheld, 15%).
    # Attributable UK dividend tax on the US slice is £400 * 8.75% = £35.00,
    # NOT total dividend tax (£900 * 8.75% = £78.75).
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 25000.0,
        "uk_dividends": 1000.0,
        "foreign_dividends_gbp": 400.0,
        "foreign_dividend_tax_withheld_gbp": 60.0,
    })
    tax = res["tax_breakdown"]
    self.assertAlmostEqual(tax["dividend_tax_gross_gbp"], 78.75)
    self.assertAlmostEqual(tax["foreign_tax_credit_relief_gbp"], 35.00)
    self.assertAlmostEqual(tax["net_dividend_tax_gbp"], 43.75)

  def test_per_source_ftcr_beneficial_ordering_and_conflict_validation(self):
    # Non-savings taxable = £36,700 (£49,270 - £12,570), leaving £1,000 of basic
    # band before higher band starts at £37,700.
    # Sources: DEU £1,000 gross / £150 withheld (15% cap) and CHE £1,000 gross /
    # £100 withheld (10% cap). Total dividends = £2,000 (£500 allowance + £500
    # in basic band @ 8.75% + £1,000 in higher band @ 33.75%).
    # Beneficial order (INTM165050): DEU (15%) takes top slice (£1,000 @ 33.75%
    # = £337.50) -> full £150.00 FTCR; CHE (10%) takes next slice (£500 @ 8.75%
    # = £43.75) -> £43.75 FTCR. Total = £193.75.
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 49270.0,
        "foreign_dividend_sources": [
            {
                "country": "CHE",
                "gross_gbp": 1000.0,
                "foreign_tax_withheld_gbp": 100.0,
                "treaty_rate_cap": 0.10,
            },
            {
                "country": "DEU",
                "gross_gbp": 1000.0,
                "foreign_tax_withheld_gbp": 150.0,
                "treaty_rate_cap": 0.15,
            },
        ],
    })
    tax = res["tax_breakdown"]
    self.assertAlmostEqual(tax["foreign_tax_credit_relief_gbp"], 193.75)
    self.assertEqual(tax["foreign_dividend_ftcr_breakdown"][0]["country"], "DEU")
    self.assertAlmostEqual(
        tax["foreign_dividend_ftcr_breakdown"][0]["ftcr_claimed_gbp"], 150.00
    )
    self.assertEqual(tax["foreign_dividend_ftcr_breakdown"][1]["country"], "CHE")
    self.assertAlmostEqual(
        tax["foreign_dividend_ftcr_breakdown"][1]["ftcr_claimed_gbp"], 43.75
    )

    with self.assertRaises(ValueError):
      uk_tax_calculator.calculate_self_assessment({
          "tax_year": "2025-26",
          "foreign_dividends_gbp": 100.0,
          "foreign_dividend_sources": [{
              "country": "USA",
              "gross_gbp": 100.0,
              "foreign_tax_withheld_gbp": 15.0,
          }],
      })

  def test_plan5_student_loan_starts_in_2026_27(self):
    for ty in ("2024-25", "2025-26"):
      res = uk_tax_calculator.calculate_self_assessment({
          "tax_year": ty,
          "region": "ruk",
          "p60_pay": 50000.0,
          "student_loan_plan": "plan5",
      })
      self.assertAlmostEqual(
          res["tax_breakdown"]["student_loan_balancing_payment_gbp"], 0.00
      )
      self.assertTrue(any("Plan 5" in w for w in res["warnings"]))
    res_2627 = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2026-27",
        "region": "ruk",
        "p60_pay": 50000.0,
        "student_loan_plan": "plan5",
    })
    self.assertAlmostEqual(
        res_2627["tax_breakdown"]["student_loan_balancing_payment_gbp"], 2250.00
    )

  def test_optimal_ftcr_ordering_across_dividend_allowance(self):
    # £60k higher-rate taxpayer (2025-26): £1,000 USA (15%, £150) + £500 JPN
    # (10%, £50). Putting JPN on top yields £50 + £150 = £200 FTCR (greedy
    # highest-rate-first would strand JPN in the £500 allowance for £150).
    res = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 60000.0,
        "foreign_dividend_sources": [
            {
                "country": "USA",
                "gross_gbp": 1000.0,
                "foreign_tax_withheld_gbp": 150.0,
                "treaty_rate_cap": 0.15,
            },
            {
                "country": "JPN",
                "gross_gbp": 500.0,
                "foreign_tax_withheld_gbp": 50.0,
                "treaty_rate_cap": 0.10,
            },
        ],
    })
    self.assertAlmostEqual(
        res["tax_breakdown"]["foreign_tax_credit_relief_gbp"], 200.00
    )

  def test_single_non_us_and_uncapped_markdown_labels_and_warnings(self):
    res_che = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 150000.0,
        "foreign_dividend_sources": [{
            "country": "CHE",
            "gross_gbp": 1000.0,
            "foreign_tax_withheld_gbp": 250.0,
            "treaty_rate_cap": 0.10,
        }],
    })
    report_che = uk_tax_calculator.format_markdown_report(res_che)
    self.assertIn("Foreign Dividends (SA106, GBP)", report_che)
    self.assertIn("SA106 Per-Country FTCR Breakdown", report_che)
    self.assertNotIn("US W-8BEN credit", report_che)
    self.assertTrue(
        any("Double Taxation Agreement cap" in w for w in res_che["warnings"])
    )

    res_uncapped = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 150000.0,
        "foreign_dividend_sources": [{
            "country": "ZZZ",
            "gross_gbp": 1000.0,
            "foreign_tax_withheld_gbp": 180.0,
            "treaty_rate_cap": None,
        }],
    })
    self.assertAlmostEqual(
        res_uncapped["tax_breakdown"]["foreign_tax_credit_relief_gbp"], 180.00
    )
    self.assertEqual(res_uncapped["warnings"], [])

    # 2p FX rounding tolerance should not emit a false W-8BEN warning.
    res_fx = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2025-26",
        "region": "ruk",
        "p60_pay": 150000.0,
        "foreign_dividends_gbp": 1000.0,
        "foreign_dividend_tax_withheld_gbp": 150.02,
    })
    self.assertAlmostEqual(
        res_fx["tax_breakdown"]["foreign_tax_credit_relief_gbp"], 150.00
    )
    self.assertFalse(any("W-8BEN" in w for w in res_fx["warnings"]))

  def test_tax_year_normalization_and_fallback_clamping(self):
    res_slash = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2024/25",
        "region": "scotland",
        "p60_pay": 50000.0,
    })
    self.assertAlmostEqual(
        res_slash["tax_breakdown"]["non_savings_tax_gbp"], 9028.31, places=2
    )
    self.assertEqual(res_slash["warnings"], [])

    res_early = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2023-24",
        "region": "scotland",
        "p60_pay": 50000.0,
    })
    self.assertAlmostEqual(
        res_early["tax_breakdown"]["non_savings_tax_gbp"], 9028.31, places=2
    )
    self.assertTrue(any("2024-25" in w for w in res_early["warnings"]))

    res_late = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "2027-28",
        "region": "scotland",
        "p60_pay": 50000.0,
    })
    self.assertAlmostEqual(
        res_late["tax_breakdown"]["non_savings_tax_gbp"], 8982.05, places=2
    )
    self.assertTrue(any("2026-27" in w for w in res_late["warnings"]))

    res_bad = uk_tax_calculator.calculate_self_assessment({
        "tax_year": "fy25",
        "region": "scotland",
        "p60_pay": 50000.0,
    })
    self.assertAlmostEqual(
        res_bad["tax_breakdown"]["non_savings_tax_gbp"], 9013.80, places=2
    )
    self.assertTrue(any("2025-26" in w for w in res_bad["warnings"]))


if __name__ == "__main__":
  absltest.main()
