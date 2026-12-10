import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import build_bundle


class BuildBundleTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data = Path(directory.name)
        data_patch = patch.object(build_bundle, "DATA", self.data)
        data_patch.start()
        self.addCleanup(data_patch.stop)
        self.put("kev.json", {"epssTarih": "2026-12-08", "kayitlar": []})
        self.put("aktif_istismar.json", {"kayitlar": [
            {"cveID": "CVE-2026-1234", "kevDurumu": "yok", "kevBosluk": None}
        ]})
        self.put("kvkk_bildirim.json", {"bildirimler": [
            {"id": "b-1", "tarih": "2026-12-01", "veriSorumlusu": "Örnek",
             "sektor": "Eğitim", "tur": "Oltalama", "etkilenen": None}
        ]})

    def put(self, filename, value):
        (self.data / filename).write_text(json.dumps(value), encoding="utf-8")

    def build(self):
        with contextlib.redirect_stdout(io.StringIO()):
            build_bundle.main()
        return json.loads((self.data / "ecliptagundem-data.json").read_text(encoding="utf-8"))

    def test_builds_canonical_bundle_and_identical_compatibility_copy(self):
        self.build()
        canonical = (self.data / "ecliptagundem-data.json").read_bytes()
        aliases = build_bundle.YAYIN["uyumlulukPaketleri"]
        self.assertTrue(aliases)
        for alias in aliases:
            self.assertEqual((self.data / alias).read_bytes(), canonical)

    def test_uses_root_score_date_and_keeps_both_listings(self):
        data = self.build()
        self.assertEqual(data["meta"]["epssTarih"], "2026-12-08")
        self.assertEqual(len(data["aktif"]), 1)
        self.assertEqual(len(data["kvkk"]), 1)

    def test_accepts_nested_legacy_date(self):
        self.put("kev.json", {"meta": {"epssTarih": "2026-12-07"}, "kayitlar": []})
        self.assertEqual(self.build()["meta"]["epssTarih"], "2026-12-07")

    def test_unknown_date_is_not_guessed(self):
        self.put("kev.json", {"epssTarih": "2026-02-31", "kayitlar": []})
        self.assertEqual(self.build()["meta"]["epssTarih"], "tarih belirtilmedi")

    def test_accepts_supported_wrappers_and_valid_empty_lists(self):
        self.put("aktif_istismar.json", [])
        self.put("kvkk_bildirim.json", {"kayitlar": []})
        data = self.build()
        self.assertEqual((data["aktif"], data["kvkk"]), ([], []))

    def test_missing_source_does_not_replace_last_bundle(self):
        target = self.data / "ecliptagundem-data.json"
        target.write_text("previous bundle", encoding="utf-8")
        (self.data / "aktif_istismar.json").unlink()
        with self.assertRaisesRegex(ValueError, "aktif_istismar.json"):
            self.build()
        self.assertEqual(target.read_text(encoding="utf-8"), "previous bundle")

    def test_wrong_shape_is_rejected(self):
        self.put("kvkk_bildirim.json", {"wrong_key": []})
        with self.assertRaisesRegex(ValueError, "kvkk_bildirim.json"):
            self.build()

    def test_wrong_active_record_is_rejected(self):
        self.put("aktif_istismar.json", {"kayitlar": [None]})
        with self.assertRaisesRegex(ValueError, "aktif_istismar.json.*kayıt 1"):
            self.build()

    def test_wrong_kvkk_type_is_rejected(self):
        self.put("kvkk_bildirim.json", {"bildirimler": [
            {"id": "b-1", "tarih": "2026-12-01", "veriSorumlusu": "Örnek",
             "sektor": "Eğitim", "tur": "Oltalama", "etkilenen": "123"}
        ]})
        with self.assertRaisesRegex(ValueError, "kvkk_bildirim.json.*etkilenen"):
            self.build()


if __name__ == "__main__":
    unittest.main()
