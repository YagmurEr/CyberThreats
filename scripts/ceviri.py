#!/usr/bin/env python3
"""Haber başlıklarını ve özetlerini Türkçeye çevirir.

Yalnızca önbellekte olmayan haberleri çevirir. Çeviri sağlayıcısı
ortam değişkenleriyle belirlenir:

  CEVIRI_SAGLAYICI = deepl | google | yok
  DEEPL_API_KEY    = ...

Anahtar tanımlı değilse veya API hata verirse betik 0 ile çıkar;
GitHub Actions akışı kesilmez (continue-on-error: true).
"""
import json
import os
import pathlib
import sys
import time
from datetime import datetime, timedelta, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
ONBELLEK = DATA / "ceviri_onbellek.json"

SAGLAYICI = os.environ.get("CEVIRI_SAGLAYICI", "yok").lower()
CEVIRI_GUN = int(os.environ.get("CEVIRI_GUN", "2"))  # Son kaç günün haberleri çevrilsin


def deepl_cevir(metin, api_key):
    """DeepL Free/Pro API ile İngilizce→Türkçe çeviri."""
    import urllib.request
    import urllib.parse

    url = "https://api-free.deepl.com/v2/translate"
    if not api_key.endswith(":fx"):
        url = "https://api.deepl.com/v2/translate"

    veri = urllib.parse.urlencode({
        "text": metin,
        "target_lang": "TR",
        "source_lang": "EN",
    }).encode()

    istek = urllib.request.Request(url, data=veri)
    istek.add_header("Authorization", f"DeepL-Auth-Key {api_key}")
    with urllib.request.urlopen(istek, timeout=30) as yanit:
        d = json.loads(yanit.read())
    return d["translations"][0]["text"]


def main():
    if SAGLAYICI == "yok":
        print("Çeviri sağlayıcısı tanımlı değil, atlanıyor.")
        return

    api_key = os.environ.get("DEEPL_API_KEY", "")
    if SAGLAYICI == "deepl" and not api_key:
        print("DEEPL_API_KEY tanımlı değil, atlanıyor.")
        return

    # Haberleri yükle
    haber_dosya = DATA / "haberler_otomatik.json"
    if not haber_dosya.exists():
        print("haberler_otomatik.json bulunamadı, atlanıyor.")
        return

    ham_veri = json.loads(haber_dosya.read_text(encoding="utf-8"))
    if isinstance(ham_veri, dict):
        tum_haberler = ham_veri.get("haberler", [])
    else:
        tum_haberler = ham_veri
        ham_veri = {"haberler": tum_haberler}

    # Önbellek
    onbellek = {}
    if ONBELLEK.exists():
        onbellek = json.loads(ONBELLEK.read_text(encoding="utf-8"))

    # Sadece son N günün haberlerini çevir (ama hepsini sakla)
    esik = (datetime.now(timezone.utc) - timedelta(days=CEVIRI_GUN)).strftime("%Y-%m-%d")
    haberler = [h for h in tum_haberler if h.get("tarih", "") >= esik]
    print(f"Son {CEVIRI_GUN} gün filtresi: {len(haberler)} haber çevrilecek (toplam {len(tum_haberler)})")

    ceviri_sayisi = 0
    for h in haberler:
        baslik = h.get("baslik", "")
        ozet = h.get("ozet", "")

        # Başlık çevirisi
        b_key = "b:" + baslik
        if baslik:
            if b_key in onbellek:
                h["baslikTr"] = onbellek[b_key]
            else:
                try:
                    if SAGLAYICI == "deepl":
                        cevirisi = deepl_cevir(baslik, api_key)
                        h["baslikTr"] = cevirisi
                        onbellek[b_key] = cevirisi
                        ceviri_sayisi += 1
                        time.sleep(1.5)
                except Exception as e:
                    print(f"Çeviri hatası (başlık: {baslik[:40]}...): {e}", file=sys.stderr)

        # Özet çevirisi
        o_key = "o:" + ozet
        if ozet:
            if o_key in onbellek:
                h["ozetTr"] = onbellek[o_key]
            else:
                try:
                    if SAGLAYICI == "deepl":
                        cevirisi = deepl_cevir(ozet, api_key)
                        h["ozetTr"] = cevirisi
                        onbellek[o_key] = cevirisi
                        ceviri_sayisi += 1
                        time.sleep(1.5)
                except Exception as e:
                    print(f"Çeviri hatası (özet: {ozet[:40]}...): {e}", file=sys.stderr)

    # Kaydet (orijinal dict yapısını koru)
    ham_veri["haberler"] = tum_haberler
    haber_dosya.write_text(json.dumps(ham_veri, ensure_ascii=False, indent=1), encoding="utf-8")
    ONBELLEK.write_text(json.dumps(onbellek, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ {ceviri_sayisi} haber çevrildi, önbellekte {len(onbellek)} kayıt")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Çeviri hatası (genel): {e}", file=sys.stderr)
        sys.exit(0)  # Akışı kesmemek için 0 ile çık
