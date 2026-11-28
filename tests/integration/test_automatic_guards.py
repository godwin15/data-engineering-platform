import os
import unittest
from dataclasses import replace

from data_quality.automatic import discover_automatic_checks
from data_quality.engine import QualityEngine
from data_quality.adapters.clickhouse import ClickHouseCountAdapter


class TestAutomaticGuards(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.adapter = ClickHouseCountAdapter(
            password=os.environ["CLICKHOUSE_PASSWORD"]
        )
        cls.client = cls.adapter.client
        cls.engine = QualityEngine(cls.adapter)
        cls.database = "platform_guard_demo"

        cls.checks = [
            replace(c, database=cls.database)
            for c in discover_automatic_checks(
                "data_quality/config"
            )
        ]

        cls.tables = sorted({c.table for c in cls.checks})

        cls.client.command(
            f"CREATE DATABASE IF NOT EXISTS {cls.database}"
        )

        for table in cls.tables:
            source = table.replace("silver_", "bronze_", 1)

            for name in (table, source):
                cls.client.command(
                    f"DROP TABLE IF EXISTS {cls.database}.{name}"
                )

                cls.client.command(f"""
                    CREATE TABLE {cls.database}.{name}
                    AS wealth_management.{name}
                    ENGINE = MergeTree()
                    ORDER BY tuple()
                """)

                cls.client.command(f"""
                    INSERT INTO {cls.database}.{name}
                    SELECT * FROM wealth_management.{name}
                """)

    @classmethod
    def tearDownClass(cls):
        cls.adapter.close()

    def results(self):
        return self.engine.execute(self.checks)

    def test_clean_baseline(self):
        results = self.results()

        self.assertTrue(all(
            r.status == "PASS" for r in results
        ))

        print("\nPASS: All ten synthetic datasets are clean.")

    def test_corruption(self):
        scenarios = [
            (
                "Duplicate business key",
                "silver_clients",
                """
                INSERT INTO platform_guard_demo.silver_clients
                SELECT *
                FROM wealth_management.silver_clients
                LIMIT 1
                """,
                "unique_key",
            ),
            (
                "Missing required tenant",
                "silver_clients",
                """
                INSERT INTO platform_guard_demo.silver_clients
                SELECT * REPLACE ('' AS organisation_id)
                FROM wealth_management.silver_clients
                LIMIT 1
                """,
                "null_check",
            ),
            (
                "Cross-tenant reference",
                "silver_accounts",
                """
                INSERT INTO platform_guard_demo.silver_accounts
                SELECT * REPLACE (
                    'INVALID_TENANT' AS organisation_id
                )
                FROM wealth_management.silver_accounts
                LIMIT 1
                """,
                "cross_tenant_check",
            ),
        ]

        for label, table, sql, kind in scenarios:
            with self.subTest(scenario=label):
                try:
                    self.client.command(sql)
                    results = self.results()

                    detected = [
                        r for r in results
                        if r.table == table
                        and r.check_type == kind
                        and r.status == "ERROR"
                    ]

                    self.assertTrue(detected)
                    self.assertTrue(
                        self.engine.should_fail_pipeline(results)
                    )

                    print(
                        f"\nPASS: {label} detected. "
                        "Pipeline blocked."
                    )

                finally:
                    self.client.command(
                        f"TRUNCATE TABLE {self.database}.{table}"
                    )

                    self.client.command(f"""
                        INSERT INTO {self.database}.{table}
                        SELECT * FROM wealth_management.{table}
                    """)

                self.assertTrue(all(
                    r.status == "PASS"
                    for r in self.results()
                ))

                print("PASS: Clean state restored.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
