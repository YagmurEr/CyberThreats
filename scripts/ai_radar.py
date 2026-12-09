"""Savunma odaklı, mevcut paketle uyumlu AI güvenliği özeti."""
from datetime import date, timedelta
from math import isfinite
import re
import unicodedata

ETIKET = "AI & Agentic"
_KESIN = re.compile(
    r"(?<!\w)(prompt[- ]injection|komut enjeksiyonu|tool[- ]poisoning|"
    r"araç zehirlenmesi|slopsquatting|memory[- ]poisoning|bellek zehirlenmesi)(?!\w)"
)
_AI = re.compile(
    r"(?<!\w)(model context protocol|mcp (server|sdk|sunucu\w*)|langchain|langgraph|llamaindex|"
    r"ollama|vllm|copilot|claude cowork|n8n|dify|llms?|large language model\w*|"
    r"ai[- ]agents?|agentic|yapay zek[aâ]|büyük dil modeli\w*)(?!\w)"
)
_GUVENLIK = re.compile(
    r"(?<!\w)(cve[- ]\d+|vulnerabilit\w*|security (flaw|bug|advisory|patch)\w*|exploit\w*|"
    r"attack\w*|breach\w*|poison\w*|authorization|access control|identity (security|management|governance)|identity|sandbox[- ]escape|jailbreak\w*|"
    r"güvenlik (açığı|zafiyeti|yaması)|zafiyet\w*|saldırı\w*|istismar\w*|ihlal\w*|yama\w*)(?!\w)"
)


def _metin(deger):
    return unicodedata.normalize("NFKC", str(deger or "")).casefold()


def _tarih(deger):
    if not isinstance(deger, str):
        return None
    try:
        gun = date.fromisoformat(deger)
        return gun if gun.isoformat() == deger else None
    except ValueError:
        return None


def ai_haberi_mi(haber):
    baslik = " ".join(_metin(haber.get(k)) for k in ("baslik", "baslikTr"))
    ozet = " ".join(_metin(haber.get(k)) for k in ("ozet", "ozetTr"))
    return bool(
        _KESIN.search(baslik)
        or (_AI.search(baslik) and (_GUVENLIK.search(baslik) or _GUVENLIK.search(ozet) or _KESIN.search(ozet)))
        or (_GUVENLIK.search(baslik) and _KESIN.search(ozet))
    )


def haber_etiketle(haber):
    sonuc = dict(haber)
    ham = haber.get("etiketler")
    etiketler = list(dict.fromkeys(s for s in ham if isinstance(s, str))) if isinstance(ham, list) else []
    etiketler = list(dict.fromkeys(ETIKET if s == "AI / Agentic" else s for s in etiketler))
    if ai_haberi_mi(haber) and ETIKET not in etiketler:
        etiketler.append(ETIKET)
    if etiketler:
        sonuc["etiketler"] = etiketler
    return sonuc


def _urun_eslesir(kayit, urun):
    alanlar = {_metin(kayit.get(k)).strip() for k in ("urun", "marka", "uretici")}
    eslesmeler = {_metin(x).strip() for x in urun["eslesmeler"]}
    return bool(alanlar & eslesmeler)


def _cve(kayit):
    deger = str(kayit.get("cveID") or "").strip().upper()
    return deger if re.fullmatch(r"CVE-\d{4}-\d{4,}", deger) else None


def _epss(kayit):
    deger = kayit.get("epssYuzde")
    return deger if type(deger) in (float, int) and isfinite(deger) and 0 <= deger <= 100 else None


def radar_ozeti(config, kev, aktif, haberler, uretim, epss_tarih):
    bugun = _tarih(uretim)
    if not bugun:
        raise ValueError("Radar için üretim tarihi YYYY-MM-DD olmalı")
    baslangic = bugun - timedelta(days=1)
    tum_kev = {_cve(r) for r in kev if _cve(r)}
    kev_disi = [r for r in aktif if _cve(r) and _cve(r) not in tum_kev
                and r.get("kevDurumu") == "yok" and r.get("durum") == "aktif_istismar"]
    toplam_kev, toplam_aktif = set(), set()
    kartlar = []
    for urun in config["urunler"]:
        k = [r for r in kev if _cve(r) and _urun_eslesir(r, urun)]
        a = [r for r in kev_disi if _urun_eslesir(r, urun)]
        ids_k, ids_a = {_cve(r) for r in k}, {_cve(r) for r in a}
        toplam_kev |= ids_k
        toplam_aktif |= ids_a
        puanlar = [p for r in k + a if (p := _epss(r)) is not None]
        tarihli = [(gun, _cve(r), "KEV’e giriş") for r in k if (gun := _tarih(r.get("eklenme")))]
        tarihli += [(gun, _cve(r), "İlk doğrulanan istismar") for r in a
                    if (gun := _tarih(r.get("ilkIstismar")))]
        son = max(tarihli, default=None)
        kartlar.append({
            "id": urun["id"], "ad": urun["ad"], "rol": urun["rol"],
            "kev": len(ids_k), "aktifKevDisi": len(ids_a),
            "epssMaks": max(puanlar, default=None) if _tarih(epss_tarih) else None,
            "sonKayit": {"tarih": son[0].isoformat(), "cve": son[1], "tur": son[2]} if son else None,
        })
    kartlar.sort(key=lambda kart: -(kart["kev"] + kart["aktifKevDisi"]))
    haber_kimlikleri = {h.get("id") or h.get("url") for h in haberler
                       if ETIKET in (h.get("etiketler") or [])
                       and (gun := _tarih(h.get("tarih"))) and baslangic <= gun <= bugun}
    return {
        "surum": 1, "kapsam": "CISA KEV ve mevcut aktif istismar listesi",
        "epssTarih": epss_tarih if _tarih(epss_tarih) else None,
        "haberBaslangic": baslangic.isoformat(), "haberBitis": bugun.isoformat(),
        "toplam": {"kev": len(toplam_kev), "aktifKevDisi": len(toplam_aktif),
                   "haber": len(haber_kimlikleri - {None})},
        "urunler": kartlar,
    }
