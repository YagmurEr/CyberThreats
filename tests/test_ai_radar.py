import unittest

from scripts.ai_radar import ETIKET, ai_haberi_mi, haber_etiketle, radar_ozeti


class RadarTest(unittest.TestCase):
    def test_context_and_categories(self):
        h = {"baslik": "Ollama vulnerability disclosure", "kategori": "Zafiyet", "etiketler": ["İnceleme"]}
        self.assertEqual(haber_etiketle(h)["kategori"], "Zafiyet")
        self.assertEqual(haber_etiketle(h)["etiketler"], ["İnceleme", ETIKET])
        self.assertNotIn(ETIKET, h["etiketler"])
        self.assertTrue(ai_haberi_mi({"baslik": "MCP server update", "ozet": "Resolves an authentication vulnerability"}))
        self.assertTrue(ai_haberi_mi({"baslik": "AI agent authorization and identity governance"}))
        self.assertTrue(ai_haberi_mi({"baslik": "Dolaylı prompt injection için savunma rehberi"}))

    def test_unrelated_ambiguous_terms(self):
        for title in ("Microsoft MCP certification changes", "The iPhone jailbreak returns",
                      "Copilot gets a new dashboard", "MCP logistics security update", "AI product launch"):
            with self.subTest(title=title):
                self.assertFalse(ai_haberi_mi({"baslik": title}))
        self.assertFalse(ai_haberi_mi({"baslik": "Network vulnerability fixed", "ozet": "Other AI products also announced"}))

    def test_scope_and_deduplication(self):
        cfg = {"urunler": [
            {"id": "a", "ad": "Ollama", "rol": "Sunucu", "eslesmeler": ["Ollama"]},
            {"id": "b", "ad": "MCP", "rol": "SDK", "eslesmeler": ["MCP Python SDK"]},
        ]}
        kev = [{"cveID": "CVE-2026-1001", "urun": "Ollama", "eklenme": "2026-12-08", "epssYuzde": 0}]
        a = {"kevDurumu": "yok", "marka": "Ollama", "durum": "aktif_istismar", "ilkIstismar": "2026-12-09"}
        aktif = [dict(a, cveID="CVE-2026-1001"), dict(a, cveID="CVE-2026-1002"),
                 dict(a, cveID="CVE-2026-1002"), dict(a, cveID="CVE-2026-1003", durum="poc_mevcut")]
        news = [{"id": x, "tarih": d, "etiketler": [ETIKET]} for x, d in
                (("1","2026-12-09"), ("1","2026-12-09"), ("2","2026-12-07"), ("3","2026-12-10"))]
        out = radar_ozeti(cfg, kev, aktif, news, "2026-12-09", "2026-12-09")
        self.assertEqual(out["toplam"], {"kev": 1, "aktifKevDisi": 1, "haber": 1})
        self.assertEqual(out["urunler"][0]["epssMaks"], 0)
        self.assertEqual(out["urunler"][0]["sonKayit"]["cve"], "CVE-2026-1002")
        self.assertIsNone(out["urunler"][1]["epssMaks"])
        self.assertIsNone(out["urunler"][1]["sonKayit"])
        self.assertIsNone(radar_ozeti(cfg, kev, aktif, [], "2026-12-09", None)["urunler"][0]["epssMaks"])

    def test_products_sort_by_total_confirmed_exploitation(self):
        def cfg(name):
            return {"id": name.lower(), "ad": name, "rol": "Test", "eslesmeler": [name]}
        config = {"urunler": [cfg("LangChain"), cfg("Ollama"), cfg("MCP"), cfg("n8n")]}
        kev = [{"cveID": "CVE-2026-1001", "urun": "n8n"},
               {"cveID": "CVE-2026-1002", "urun": "Ollama"}]
        active = [{"cveID": "CVE-2026-1003", "marka": "n8n", "kevDurumu": "yok",
                   "durum": "aktif_istismar"}]
        cards = radar_ozeti(config, kev, active, [], "2026-12-09", None)["urunler"]
        self.assertEqual([p["ad"] for p in cards], ["n8n", "Ollama", "LangChain", "MCP"])
