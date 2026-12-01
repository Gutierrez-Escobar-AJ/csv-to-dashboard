import json
import tempfile
import unittest
from pathlib import Path

from src.builder import build_dashboard_html, write_dashboard
from src.profiler import profile_csv

SAMPLE_CSV = """fecha,sede,categoria,monto,unidades
2026-01-05,Norte,Servicios,185000,2
2026-01-12,Centro,Insumos,94000,5
2026-01-19,Norte,Servicios,210000,3
2026-01-26,Sur,Equipos,1250000,1
2026-02-02,Centro,Insumos,88000,4
2026-02-09,Norte,Equipos,980000,1
2026-02-16,Sur,Servicios,165000,2
2026-02-23,Norte,Insumos,,3
2026-01-05,Norte,Servicios,185000,2
"""


class TestCsvToDashboard(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.tmpdir.name) / "ventas.csv"
        self.csv_path.write_text(SAMPLE_CSV, encoding="utf-8")

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_profile_infers_types_and_duplicates(self) -> None:
        report = profile_csv(self.csv_path)
        self.assertEqual(report["meta"]["row_count"], 9)
        self.assertEqual(report["meta"]["duplicate_rows"], 1)

        by_name = {c["name"]: c for c in report["columns"]}
        self.assertEqual(by_name["fecha"]["inferred_type"], "datetime")
        self.assertEqual(by_name["sede"]["inferred_type"], "categorical")
        self.assertEqual(by_name["monto"]["inferred_type"], "numeric")
        self.assertEqual(by_name["monto"]["null_count"], 1)
        self.assertTrue(len(report["charts"]) >= 3)

    def test_build_single_file_html_and_theme(self) -> None:
        report = profile_csv(self.csv_path)
        html_out = build_dashboard_html(report, theme="obsidian-bi", title="Prueba Ventas")
        self.assertIn("<!DOCTYPE html>", html_out)
        self.assertIn("Prueba Ventas", html_out)
        self.assertIn("#0b0f17", html_out)
        self.assertIn("application/json", html_out)

    def test_write_dashboard_end_to_end(self) -> None:
        out_file = Path(self.tmpdir.name) / "salida" / "dash.html"
        result = write_dashboard(self.csv_path, out_file, theme="ft-editorial")
        self.assertTrue(result.exists())
        content = result.read_text(encoding="utf-8")
        self.assertIn("#fff1e5", content)
        # Verify embedded JSON parses cleanly
        start = content.index('<script id="profile-data" type="application/json">') + len(
            '<script id="profile-data" type="application/json">'
        )
        end = content.index("</script>", start)
        parsed = json.loads(content[start:end].replace("<\\/", "</"))
        self.assertEqual(parsed["meta"]["row_count"], 9)


if __name__ == "__main__":
    unittest.main()