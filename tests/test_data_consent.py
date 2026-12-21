import json
import os
import unittest
from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient

import main


def actual_payload(consent=True):
    return {
        "city": "Jaipur",
        "niche": "cafe",
        "period_month": "2026-12-01",
        "days_per_month": 30,
        "actual_customers_per_day": 11,
        "actual_avg_ticket": 110,
        "actual_margin_pct": 40,
        "actual_rent": 1200,
        "actual_staff_cost": 700,
        "actual_other_monthly": 300,
        "actual_monthly_sales": 40000,
        "consent": consent,
    }


class ActualResultsTests(unittest.TestCase):
    def test_requires_consent_before_snowflake_write(self):
        with patch.object(main, "sf_query") as sf_query:
            response = TestClient(main.app).post("/actual-results", json=actual_payload(False))

        self.assertEqual(response.status_code, 400)
        sf_query.assert_not_called()

    def test_submissions_are_disabled_without_operator_opt_in(self):
        with patch.dict(os.environ, {"ACTUAL_DATA_SUBMISSIONS_ENABLED": "false"}), patch.object(main, "sf_query") as sf_query:
            response = TestClient(main.app).post("/actual-results", json=actual_payload())

        self.assertEqual(response.status_code, 503)
        sf_query.assert_not_called()

    def test_saves_unverified_values_without_locality_or_identity(self):
        statements = []

        def capture_write(sql, params):
            statements.append((sql, params))
            return []

        with patch.dict(os.environ, {"ACTUAL_DATA_SUBMISSIONS_ENABLED": "true"}), patch.object(main, "sf_query", side_effect=capture_write):
            response = TestClient(main.app).post("/actual-results", json=actual_payload())

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["saved"])
        self.assertEqual(response.json()["data_status"], "USER_REPORTED_UNVERIFIED")
        self.assertEqual(response.json()["actual_monthly_net"], 13800)
        self.assertFalse(response.json()["used_in_forecasts"])
        self.assertNotIn("comparison", response.json())
        self.assertEqual(len(statements), 1)
        sql, params = statements[0]
        self.assertIn("ACTUAL_OBSERVATIONS", sql)
        self.assertNotIn("EST_", sql.upper())
        self.assertNotIn("AREA", sql.upper())
        self.assertNotIn("EMAIL", sql.upper())
        self.assertEqual(params[0:4], ("Jaipur", "cafe", date(2026, 12, 1), 30))
        self.assertEqual(len(params), 12)

    def test_analyze_blocks_estimate_only_financial_projections(self):
        calls = []

        def fake_query(sql, params):
            calls.append(sql)
            if "FROM MARKET_DATA" in sql:
                return [{
                    "CUST": 10, "TICKET": 100, "MARGIN": 50, "RENT": 1000,
                    "STAFF": 500, "OTHER": 200, "SETUP": 10000, "LICENCE_COST": 0,
                    "TREND": "stable", "SOURCE": "seeded baseline",
                    "UPDATED_ON": date(2026, 12, 1), "DATA_STATUS": "ESTIMATE",
                    "COST_SOURCE": "curated demo", "COST_UPDATED": date(2026, 12, 1),
                    "COST_STATUS": "ESTIMATE",
                }]
            if "FROM NICHE_DYNAMICS" in sql:
                return [{
                    "DAYS": 30, "RAMP_M1": 0.5, "RAMP_M2": 0.7, "RAMP_M3": 0.85,
                    "AGG_DRAG": 0, "SEASONALITY": json.dumps([1.0] * 12),
                    "SOURCE": "test dynamics", "UPDATED_ON": date(2026, 12, 1),
                    "DATA_STATUS": "ESTIMATE",
                }]
            if "FROM CAPEX_BREAKDOWN" in sql:
                return [{
                    "DEPOSIT": 1000, "INTERIORS": 2000, "EQUIPMENT": 3000,
                    "INVENTORY": 4000, "TOTAL_SETUP": 10000, "WORKING_CAP_2MO": 2000,
                    "SOURCE": "test capex", "UPDATED_ON": date(2026, 12, 1),
                    "DATA_STATUS": "ESTIMATE",
                }]
            self.fail("Unexpected Snowflake statement")

        with patch.object(main, "sf_query", side_effect=fake_query), patch.object(main, "explain", return_value="test explanation"):
            response = TestClient(main.app).post(
                "/analyze",
                json={"city": "Jaipur", "niche": "cafe", "budget": 50000, "lang": "en"},
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()
        sources = result["sources"]
        self.assertFalse(result["data_available"])
        self.assertNotIn("scenarios", result)
        self.assertIn("gross margin", result["missing_metrics"])
        self.assertEqual([source["dataset"] for source in sources], [
            "MARKET_DATA", "COST_DATA", "NICHE_DYNAMICS", "CAPEX_BREAKDOWN",
        ])
        self.assertTrue(all(source["status"] == "ESTIMATE" for source in sources))
        self.assertEqual(len(calls), 3)
        self.assertFalse(any("INSERT INTO SAVED_REPORTS" in sql for sql in calls))


if __name__ == "__main__":
    unittest.main()
