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

"""Unit tests for us_uk_expat_tax_calculator."""

import os
import tempfile

try:
  from absl.testing import absltest
except ImportError:
  import unittest as absltest
  from compat import patch_unittest
  patch_unittest()

import us_uk_expat_tax_calculator


class UsUkExpatTaxCalculatorTest(absltest.TestCase):

  def test_calendar_year_bridge_treaty_art18_and_payroll_giving_addback(self):
    res = us_uk_expat_tax_calculator.calculate_expat_assessment({
        "tax_year": 2025,
        "filing_status": "single",
        "uk_gross_wages_usd": 210000.0,
        "trailing_us_w2_wages_usd": 40000.0,
        "uk_payroll_giving_non_us_charity_addback_usd": 2500.0,
        "uk_employee_pension_usd": 25000.0,  # $1,500 over $23,500 402(g) cap
        "uk_employer_pension_usd": 14700.0,
        "claim_treaty_art18_pension": True,
        "uk_paye_tax_paid_usd": 92000.0,
    })
    comp = res["compensation_bridge"]
    self.assertAlmostEqual(comp["pension_excess_addback_usd"], 1500.0)
    self.assertAlmostEqual(comp["treaty_art18_excluded_pension_usd"], 38200.0)
    self.assertAlmostEqual(comp["foreign_source_uk_wages_usd"], 214000.0)
    self.assertAlmostEqual(comp["total_form_1040_line1_wages_usd"], 254000.0)
    self.assertTrue(comp["ca_540nr_trailing_w2_review_required"])

  def test_dual_regular_and_amt_form_1116_carryforwards_and_niit(self):
    res = us_uk_expat_tax_calculator.calculate_expat_assessment({
        "tax_year": 2025,
        "filing_status": "single",
        "uk_gross_wages_usd": 240000.0,
        "uk_paye_tax_paid_usd": 96000.0,
        "regular_ftc_carryforward_general_usd": 20000.0,
        "amt_ftc_carryforward_general_usd": 12000.0,
        "us_dividends_qualified_usd": 5000.0,
        "long_term_cap_gains_usd": 25000.0,
        "uk_tax_on_dividends_usd": 1900.0,
        "uk_cgt_paid_usd": 6000.0,
        "us_estimated_tax_paid_usd": 1000.0,
        "prior_year_overpayment_applied_usd": 200.0,
    })
    ftc = res["form_1116_and_2555"]
    gen = ftc["general_basket"]
    niit = res["form_8960_and_estimated_tax"]

    self.assertAlmostEqual(ftc["chapter1_tax_after_ftc_usd"], 0.0)
    self.assertNotAlmostEqual(
        gen["regular_ftc_carryforward_closing_usd"],
        gen["amt_ftc_carryforward_closing_usd"],
    )
    self.assertAlmostEqual(niit["form_8960_niit_3_8_pct_usd"], 1140.0)
    self.assertAlmostEqual(niit["net_us_balance_due_or_refund_usd"], -60.0)
    self.assertTrue(niit["form_2210_safe_harbour_met"])

  def test_cross_account_wash_sale_and_8949_csv_export(self):
    res = us_uk_expat_tax_calculator.calculate_expat_assessment({
        "tax_year": 2025,
        "filing_status": "single",
        "lot_transactions": [
            {
                "date": "2025-05-10",
                "acquisition_date": "2024-11-10",
                "tx_type": "SELL",
                "shares": 20.0,
                "price_usd": 150.0,
                "cost_basis_per_share_usd": 180.0,
                "account": "Vanguard US 1099-B",
                "symbol": "ACME",
                "is_hmrc_reporting_fund": False,
            },
            {
                "date": "2025-05-25",
                "tx_type": "VEST",
                "shares": 10.0,
                "price_usd": 155.0,
                "account": "Morgan Stanley RSU",
                "symbol": "ACME",
            },
        ],
    })
    cap = res["capital_gains_and_1099"]
    self.assertAlmostEqual(cap["wash_sale_disallowed_usd"], 300.0)
    self.assertAlmostEqual(cap["short_term_cap_gains_usd"], -300.0)
    self.assertTrue(cap["has_non_reporting_us_etf_oig_risk"])

    with tempfile.NamedTemporaryFile(
        mode="r", suffix=".csv", delete=False
    ) as tmp:
      csv_path = tmp.name
    try:
      us_uk_expat_tax_calculator.export_form_8949_csv(
          cap["disposals"], csv_path
      )
      with open(csv_path, "r", encoding="utf-8") as f:
        content = f.read()
      self.assertIn("20 sh ACME", content)
      self.assertIn(",W,300.00,-300.00,SHORT_TERM,Vanguard US 1099-B", content)
    finally:
      if os.path.exists(csv_path):
        os.remove(csv_path)

  def test_schedule_e_per_account_fbar_and_software_worksheet(self):
    res = us_uk_expat_tax_calculator.calculate_expat_assessment({
        "tax_year": 2025,
        "filing_status": "single",
        "uk_gross_wages_usd": 180000.0,
        "uk_paye_tax_paid_usd": 65000.0,
        "sch_e_gross_rent_usd": 30000.0,
        "sch_e_mortgage_interest_usd": 12000.0,
        "sch_e_other_expenses_usd": 3000.0,
        "sch_e_building_basis_usd": 360000.0,
        "section_988_mortgage_fx_gain_usd": 4500.0,
        "backdoor_roth_ira_contribution_usd": 7000.0,
        "qualifying_us_children_count": 2,
        "treasury_dec31_usd_gbp_fx": 1.25,
        "foreign_accounts": [
            {
                "institution": "Barclays UK",
                "account_type": "Current",
                "last4": "1234",
                "max_balance_gbp": 40000.0,
                "max_balance_date": "2025-03-25",
                "dec31_balance_gbp": 20000.0,
            },
            {
                "institution": "UK Workplace Pension",
                "account_type": "Pension",
                "last4": "9876",
                "max_balance_gbp": 180000.0,
                "max_balance_date": "2025-12-31",
                "dec31_balance_gbp": 180000.0,
            },
        ],
        "has_uk_stocks_isa_or_jisa": True,
        "has_uk_sipp": True,
        "hsa_contribution_while_in_uk_usd": 4300.0,
    })
    rent = res["schedule_e_rental"]
    self.assertAlmostEqual(rent["mandatory_30yr_ads_depreciation_usd"], 12000.0)
    self.assertAlmostEqual(rent["schedule_e_net_rental_income_usd"], 3000.0)

    fbar = res["fbar_fatca_and_wrappers"]
    # (40,000 + 180,000) * 1.25 = $275,000 max; (20,000 + 180,000) * 1.25 =
    # $250,000 EOY
    self.assertAlmostEqual(fbar["fbar_max_aggregate_usd"], 275000.0)
    self.assertAlmostEqual(fbar["fatca_eoy_aggregate_usd"], 250000.0)
    self.assertTrue(fbar["fincen_form_114_fbar_required"])
    self.assertTrue(fbar["form_8938_fatca_required"])
    self.assertTrue(fbar["uk_sipp_form_3520_grey_area_alert"])

    sw = res["tax_software_entry_worksheet"]
    self.assertAlmostEqual(
        sw["wages_and_income_prompts"]["foreign_earned_wages_not_on_w2_usd"],
        180000.0,
    )
    self.assertAlmostEqual(
        sw["schedule_e_software_prompts"]["line_18_depreciation_30yr_ads_usd"],
        12000.0,
    )
    tiers = {a["tier"] for a in sw["risk_tiered_advisories"]}
    self.assertIn("[STATUTORY]", tiers)
    self.assertIn("[TREATY ELECTION]", tiers)
    self.assertIn("[GREY AREA / CPA JUDGMENT]", tiers)


if __name__ == "__main__":
  absltest.main()
