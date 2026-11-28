import unittest
from dataclasses import replace
from pathlib import Path

from data_quality.automatic import (
    generate_model_checks,
    discover_automatic_checks,
    merge_checks,
    check_signature,
)


class TestAutomaticQuality(unittest.TestCase):

    def setUp(self):
        self.metadata = {
            "tenant_column": "organisation_id",
            "primary_key": [
                "organisation_id",
                "account_id",
                "processing_date",
            ],
            "source_table": "bronze_accounts",
            "references": {
                "client_id": "silver_clients",
            },
        }

        self.checks = generate_model_checks(
            "wealth_management",
            "silver_accounts",
            self.metadata,
        )

    def test_default_checks(self):
        self.assertEqual(len(self.checks), 5)

    def test_tenant_required(self):
        self.assertTrue(any(
            c.name == "auto_tenant_not_null"
            for c in self.checks
        ))

    def test_composite_key(self):
        check = next(
            c for c in self.checks
            if c.check_type == "unique_key"
        )

        self.assertEqual(
            check.parameters["columns"],
            self.metadata["primary_key"],
        )

    def test_reference_generated(self):
        check = next(
            c for c in self.checks
            if c.check_type == "cross_tenant_check"
        )

        self.assertEqual(
            check.parameters["reference_table"],
            "silver_clients",
        )

    def test_duplicate_prevention(self):
        merged = merge_checks(self.checks, self.checks)
        self.assertEqual(len(merged), len(self.checks))

    def test_mandatory_severity(self):
        check = self.checks[0]
        warning = replace(check, severity="WARNING")

        merged = merge_checks([warning], [check])
        self.assertEqual(merged[0].severity, "ERROR")

    def test_missing_tenant_key(self):
        self.metadata["primary_key"] = ["account_id"]

        with self.assertRaises(ValueError):
            generate_model_checks(
                "wealth_management",
                "silver_accounts",
                self.metadata,
            )

    def test_all_ten_tables(self):
        checks = discover_automatic_checks(
            Path("data_quality/config")
        )

        self.assertEqual(
            len({c.table for c in checks}),
            10,
        )

    def test_all_tables_have_mandatory_guards(self):
        checks = discover_automatic_checks(
            Path("data_quality/config")
        )

        for table in {c.table for c in checks}:
            selected = [
                c for c in checks if c.table == table
            ]

            self.assertTrue(any(
                c.check_type == "null_check"
                and c.parameters["column"] == "organisation_id"
                and c.severity == "ERROR"
                for c in selected
            ))

            self.assertTrue(any(
                c.check_type == "unique_key"
                and "organisation_id" in c.parameters["columns"]
                and c.severity == "ERROR"
                for c in selected
            ))

    def test_unique_signatures(self):
        checks = discover_automatic_checks(
            Path("data_quality/config")
        )

        signatures = [
            check_signature(c) for c in checks
        ]

        self.assertEqual(
            len(signatures), len(set(signatures))
        )


if __name__ == "__main__":
    unittest.main()
