import json
import tempfile
import unittest
from pathlib import Path

from scripts.analyze_results import numeric_stats, parse_bool, parse_number
from scripts.run_experiment import read_config


class AnalysisUnitTests(unittest.TestCase):
    def test_parse_bool_accepts_expected_true_values(self):
        for value in ("true", "True", "1", "yes"):
            with self.subTest(value=value):
                self.assertTrue(parse_bool(value))

    def test_parse_bool_rejects_false_and_empty_values(self):
        for value in ("false", "0", "no", "", None):
            with self.subTest(value=value):
                self.assertFalse(parse_bool(value))

    def test_parse_number_rejects_missing_invalid_and_non_finite_values(self):
        self.assertIsNone(parse_number(None))
        self.assertIsNone(parse_number(""))
        self.assertIsNone(parse_number("not-a-number"))
        self.assertIsNone(parse_number("NaN"))
        self.assertIsNone(parse_number("Infinity"))
        self.assertEqual(parse_number("12.5"), 12.5)

    def test_numeric_stats_reports_distribution(self):
        result = numeric_stats([1.0, 2.0, 3.0, 4.0, 5.0])
        self.assertEqual(result["count"], 5)
        self.assertEqual(result["mean"], 3.0)
        self.assertEqual(result["median"], 3.0)
        self.assertEqual(result["min"], 1.0)
        self.assertEqual(result["max"], 5.0)
        self.assertEqual(result["p90"], 4.6)

    def test_numeric_stats_empty_population_is_explicit(self):
        result = numeric_stats([])
        self.assertEqual(result["count"], 0)
        self.assertIsNone(result["mean"])
        self.assertIsNone(result["p95"])

    def test_committed_analysis_has_expected_trial_counts_and_guardrails(self):
        root = Path(__file__).resolve().parents[1]
        analysis = json.loads((root / "results/analysis/analysis.json").read_text())
        for label in ("baseline", "hybrid"):
            counts = analysis[label]["trial_counts"]
            self.assertEqual(counts["measured_trials"], 30)
            self.assertEqual(counts["tls_success"], 30)
            self.assertEqual(counts["pcap_pass"], 30)
        guardrails = " ".join(analysis["interpretation_guardrails"])
        self.assertIn("not TLS-only", guardrails)
        self.assertIn("not isolated TLS handshake bytes", guardrails)


class ConfigurationTests(unittest.TestCase):
    def test_baseline_and_hybrid_configs_are_explicit(self):
        root = Path(__file__).resolve().parents[1]
        baseline = read_config(root / "configs/baseline-x25519.yaml")
        hybrid = read_config(root / "configs/hybrid-x25519mlkem768.yaml")
        self.assertEqual(baseline["protocol"], "TLSv1.3")
        self.assertEqual(baseline["group"], "X25519")
        self.assertEqual(hybrid["protocol"], "TLSv1.3")
        self.assertEqual(hybrid["group"], "X25519MLKEM768")
        self.assertEqual(baseline["trials"], 30)
        self.assertEqual(hybrid["warmup_trials"], 3)


if __name__ == "__main__":
    unittest.main()
