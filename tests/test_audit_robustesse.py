#!/usr/bin/env python3
"""Robustesse de l'audit et garde-fous de la métrique (audit 2026-12-03).

(a) `mvcg audit` sur racine absente/vide : code non nul + message,
    fin du exit 0 silencieux.
(b) Garde-fous : θ ≤ 0 et δ < 0 sont des ValueError, pas des verdicts.
(c) metric_sha256 --content-hash : empreinte déterministe (measured_at
    exclu du corps haché), rétrocompatible avec le mode historique.
"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mvcg.gum import verdict_gum  # noqa: E402
from mvcg.met_lib import main  # noqa: E402
from mvcg.metrics import _adc, audit_metric, build_metric  # noqa: E402
from mvcg.rationalization import UnitSystem  # noqa: E402

U1 = UnitSystem(packet="1", vintage="test", hbar=1.0, c=1.0,
                epsilon0=None, mu0=None)


class TestAuditFailFort(unittest.TestCase):
    def test_racine_absente_code_non_nul(self):
        racine = Path(self._tmpdir()) / "registre-inexistant"
        code = main(["--root", str(racine), "--offline", "audit"])
        self.assertNotEqual(code, 0)

    def test_racine_vide_code_non_nul(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            code = main(["--root", d, "--offline", "audit"])
        self.assertNotEqual(code, 0)

    def test_racine_absente_message(self):
        import contextlib
        import io
        racine = Path(self._tmpdir()) / "nope"
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            main(["--root", str(racine), "--offline", "audit"])
        self.assertIn("absente", err.getvalue())

    @staticmethod
    def _tmpdir():
        import tempfile
        return tempfile.mkdtemp()


class TestGardeFous(unittest.TestCase):
    def test_theta_nul_refuse(self):
        with self.assertRaises(ValueError):
            _adc(0.5, 0.0)

    def test_theta_negatif_refuse(self):
        with self.assertRaises(ValueError):
            _adc(0.5, -1e-3)

    def test_theta_nan_refuse(self):
        with self.assertRaises(ValueError):
            _adc(0.5, float("nan"))

    def test_delta_negatif_refuse(self):
        with self.assertRaises(ValueError):
            _adc(-0.1, 0.05)

    def test_delta_nan_reste_s_moins(self):
        # doctrine inchangée : NaN → verdict le plus sévère
        self.assertEqual(_adc(float("nan"), 0.05), "S-")
        self.assertEqual(_adc(math.inf, 0.05), "S-")

    def test_verdicts_nominal_inchanges(self):
        self.assertEqual(_adc(0.04, 0.05), "S+")
        self.assertEqual(_adc(0.05, 0.05), "S+")   # borne fermée
        self.assertEqual(_adc(0.09, 0.05), "P")
        self.assertEqual(_adc(0.10, 0.05), "P")    # borne fermée
        self.assertEqual(_adc(0.11, 0.05), "S-")

    def test_verdict_gum_theta_nul_refuse(self):
        with self.assertRaises(ValueError):
            verdict_gum(0.1, 0.0, 0.5, 2.0, "theta")

    def test_build_metric_theta_nul_refuse(self):
        with self.assertRaises(ValueError):
            build_metric("F-x", 1.0, 1.0, 0.0, U1, "1", "rel")


class TestContentHash(unittest.TestCase):
    def test_deterministe(self):
        a = build_metric("F-c", 1.01, 1.0, 0.05, U1, "1", "rel",
                         content_hash=True)
        b = build_metric("F-c", 1.01, 1.0, 0.05, U1, "1", "rel",
                         content_hash=True)
        self.assertEqual(a.metric_sha256, b.metric_sha256)
        self.assertEqual(a.hash_mode, "content")

    def test_audit_content_mode_passe(self):
        rec = build_metric("F-c", 1.01, 1.0, 0.05, U1, "1", "rel",
                           content_hash=True)
        self.assertFalse(audit_metric(rec)["kill"])

    def test_retrocompatible_mode_historique(self):
        rec = build_metric("F-h", 1.01, 1.0, 0.05, U1, "1", "rel")
        self.assertIsNone(rec.hash_mode)
        self.assertFalse(audit_metric(rec)["kill"])

    def test_modes_donnent_empreintes_distinctes(self):
        plain = build_metric("F-d", 1.01, 1.0, 0.05, U1, "1", "rel")
        content = build_metric("F-d", 1.01, 1.0, 0.05, U1, "1", "rel",
                               content_hash=True)
        self.assertNotEqual(plain.metric_sha256, content.metric_sha256)

    def test_hash_mode_inconnu_tue(self):
        rec = build_metric("F-k", 1.01, 1.0, 0.05, U1, "1", "rel",
                           content_hash=True)
        from dataclasses import asdict
        doc = asdict(rec)
        doc["hash_mode"] = "bricolé"
        self.assertTrue(audit_metric(doc)["kill"])


if __name__ == "__main__":
    unittest.main()
