import unittest

from fastapi.testclient import TestClient

import main


class JaipurEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_returns_cited_records_and_unavailable_metrics_for_a_niche(self):
        response = self.client.get("/jaipur-evidence", params={"business_type": "cafe"})

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["city"], "Jaipur")
        self.assertGreater(payload["source_count"], 0)
        records = payload["records"]
        rent = next(record for record in records if record["metric"] == "commercial_shop_rent")
        self.assertEqual(rent["status"], "OBSERVED")
        self.assertTrue(rent["sources"][0]["url"].startswith("https://"))
        self.assertTrue(any(
            record["metric"] == "avg_customers_per_day" and record["status"] == "UNAVAILABLE"
            for record in records
        ))

    def test_rejects_unknown_business_type(self):
        response = self.client.get("/jaipur-evidence", params={"business_type": "restaurant"})

        self.assertEqual(response.status_code, 422)

    def test_returns_all_business_types_when_no_filter_is_given(self):
        response = self.client.get("/jaipur-evidence")

        self.assertEqual(response.status_code, 200)
        types = {record["business_type"] for record in response.json()["records"]}
        self.assertIn("cafe", types)
        self.assertIn("clothing store", types)


if __name__ == "__main__":
    unittest.main()
