#!/usr/bin/env python3
"""
build_bundle.py — EcliptaGündem birleşik veri paketi oluşturucusu

Pipeline'ın docs/data/ altında ürettiği parçalı JSON dosyalarını ve
config/izleme.json grup tanımlarını birleştirip tek bir
docs/data/ecliptagundem-data.json dosyası oluşturur.

Kullanım:
    python scripts/build_bundle.py

Giriş dosyaları (repo kökünden):
    docs/data/kev.json              — KEV kayıtları + meta
    docs/data/aktif_istismar.json   — KEV dışı aktif istismar
    docs/data/kvkk_bildirim.json    — KVKK veri ihlali bildirimleri
    docs/data/haberler.json         — RSS haberler
    docs/data/haberler_manuel.json  — Manuel haberler (varsa)
    docs/data/surum_katalog.json    — Sürüm/EOL verileri (varsa)
    config/izleme.json              — Grup tanımları

Çıkış:
    docs/data/ecliptagundem-data.json
    config/yayin.json içindeki uyumluluk adreslerinde aynı paket
"""

import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

if __package__:
    from .ai_radar import haber_etiketle, radar_ozeti
else:
    from ai_radar import haber_etiketle, radar_ozeti

# Repo kökünü bul (scripts/ içinden çalıştırıldığında)
REPO = Path(__file__).resolve().parent.parent
DATA = REPO / "docs" / "data"
CONFIG = REPO / "config"
YAYIN = json.loads((CONFIG / "yayin.json").read_text(encoding="utf-8"))


def yukle(dosya, varsayilan=None):
    """JSON dosyasını yükle; yoksa varsayılan döndür."""
    yol = DATA / dosya if not str(dosya).startswith("config") else REPO / dosya
    if yol.exists():
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    if varsayilan is not None:
        return varsayilan
    print(f"UYARI: {yol} bulunamadı, boş liste kullanılıyor", file=sys.stderr)
    return []


def iso_tarih(deger):
    if not isinstance(deger, str):
        return None
    try:
        tarih = date.fromisoformat(deger)
    except ValueError:
        return None
    return deger if tarih.isoformat() == deger else None


def zorunlu_kayitlar(dosya, anahtarlar, metin_alanlari):
    """Eksik veya bozuk kaynakların sessizce boş paket üretmesini engelle."""
    if not (DATA / dosya).is_file():
        raise ValueError(f"{dosya}: zorunlu kaynak dosyası bulunamadı")

    veri = yukle(dosya)
    if isinstance(veri, dict):
        for anahtar in anahtarlar:
            if anahtar in veri:
                veri = veri[anahtar]
                break
    if not isinstance(veri, list):
        raise ValueError(f"{dosya}: beklenen kayıt dizisi yok ({', '.join(anahtarlar)})")

    for i, kayit in enumerate(veri, 1):
        etiket = f"{dosya}: kayıt {i}"
        if not isinstance(kayit, dict):
            raise ValueError(f"{etiket}: JSON nesnesi bekleniyor")
        for alan in metin_alanlari:
            deger = kayit.get(alan)
            if not isinstance(deger, str) or not deger.strip():
                raise ValueError(f"{etiket}: {alan} boş veya geçersiz")
        if dosya == "aktif_istismar.json":
            if kayit["kevDurumu"] not in {"var", "yok"}:
                raise ValueError(f"{etiket}: kevDurumu var/yok olmalı")
            if "kevBosluk" not in kayit or (
                kayit["kevBosluk"] is not None and type(kayit["kevBosluk"]) is not int
            ):
                raise ValueError(f"{etiket}: kevBosluk tam sayı veya null olmalı")
            if not isinstance(kayit.get("kaynaklar", []), list):
                raise ValueError(f"{etiket}: kaynaklar bir dizi olmalı")
        if dosya == "kvkk_bildirim.json":
            if not iso_tarih(kayit["tarih"]):
                raise ValueError(f"{etiket}: tarih YYYY-MM-DD biçiminde olmalı")
            etkilenen = kayit.get("etkilenen")
            if etkilenen is not None and (type(etkilenen) is not int or etkilenen < 0):
                raise ValueError(f"{etiket}: etkilenen sıfır veya pozitif tam sayı ya da null olmalı")
    return veri


def main():
    # ── Temel veriler ────────────────────────────────────────────
    kev_veri = yukle("kev.json")

    # fetch_kev.py, EPSS skor dosyasının tarihini kökte yazar.
    # Eski paketler meta nesnesini veya düz kayıt dizisini kullanabilir.
    if isinstance(kev_veri, dict):
        kaynak_meta = kev_veri.get("meta")
        meta = dict(kaynak_meta) if isinstance(kaynak_meta, dict) else {}
        kayitlar = kev_veri.get("kayitlar", [])
        epss_tarih = iso_tarih(kev_veri.get("epssTarih")) or iso_tarih(meta.get("epssTarih"))
    else:
        kayitlar = kev_veri
        meta = {}
        epss_tarih = None

    # Gerçek skor tarihi yoksa paket üretim tarihini tarihmiş gibi göstermeyin.
    meta["epssTarih"] = epss_tarih or "tarih belirtilmedi"

    aktif = zorunlu_kayitlar("aktif_istismar.json", ("kayitlar",), ("cveID", "kevDurumu"))
    kvkk = zorunlu_kayitlar(
        "kvkk_bildirim.json",
        ("bildirimler", "kayitlar"),
        ("id", "tarih", "veriSorumlusu", "sektor", "tur"),
    )

    haberler_ham = yukle("haberler_otomatik.json", [])
    if isinstance(haberler_ham, dict):
        haberler = haberler_ham.get("haberler", [])
    else:
        haberler = haberler_ham

    # Eski haberlerde kategori alanı yoksa fallback uygula
    KATEGORI_KURALLAR = [
        ("Fidye Yazılımı", ["ransomware", "fidye", "ransom", "lockbit", "blackcat", "clop"]),
        ("Veri İhlali",    ["breach", "leak", "ihlal", "sızıntı", "data leak", "exposed", "data breach"]),
        ("Zafiyet",        ["vulnerability", "cve-", "zero-day", "0-day", "exploit", "rce",
                            "zafiyet", "patch", "security update", "critical flaw", "actively exploited"]),
        ("Zararlı Yazılım",["malware", "trojan", "botnet", "backdoor", "infostealer", "spyware", "rootkit"]),
        ("APT / Tehdit Aktörü", ["apt", "threat actor", "nation-state", "lazarus", "sandworm",
                                  "fancy bear", "turla", "volt typhoon", "cyberespionage"]),
        ("Kimlik Avı",     ["phishing", "oltalama", "kimlik avı"]),
        ("DDoS",           ["ddos", "denial of service"]),
        ("Regülasyon",     ["kvkk", "gdpr", "regulation", "compliance", "ceza"]),
    ]
    for h in haberler:
        if not h.get("kategori"):
            b = (h.get("baslik") or "").lower()
            h["kategori"] = "Genel"
            for kat, kelimeler in KATEGORI_KURALLAR:
                if any(k in b for k in kelimeler):
                    h["kategori"] = kat
                    break
    haberler_manuel = yukle("haberler_manuel.json", [])
    if isinstance(haberler_manuel, dict):
        haberler_manuel = haberler_manuel.get("haberler", haberler_manuel.get("kayitlar", []))
    surum_katalog = yukle("surum_katalog.json", [])

    # ── Grup tanımları ───────────────────────────────────────────
    izleme = yukle("config/izleme.json", [])
    if isinstance(izleme, dict):
        gruplar = izleme.get("gruplar", izleme.get("markalar", []))
    else:
        gruplar = izleme

    # ── Türetilmiş veriler ───────────────────────────────────────
    bugun = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    bugun_dt = datetime.now(timezone.utc)

    # Üretim tarihi
    guncelleme = meta.get("guncelleme", bugun_dt.isoformat())

    # Aylık KEV istatistikleri (son 24 ay)
    aylik = {}
    izlenen_adlar = {g.get("ad", "") for g in gruplar}
    for r in kayitlar:
        tarih = r.get("eklenme", "")
        if len(tarih) >= 7:
            ay = tarih[:7]
            if ay not in aylik:
                aylik[ay] = {"ay": ay, "eklenen": 0, "izlenen": 0}
            aylik[ay]["eklenen"] += 1
            if r.get("grup") in izlenen_adlar:
                aylik[ay]["izlenen"] += 1

    aylik_liste = sorted(aylik.values(), key=lambda x: x["ay"])[-24:]

    # KVKK aylık
    kvkk_aylik = {}
    for k in kvkk:
        ay = k.get("ay", "")
        if not ay and k.get("tarih", ""):
            ay = k["tarih"][:7]
        if ay:
            if ay not in kvkk_aylik:
                kvkk_aylik[ay] = {"ay": ay, "bildirim": 0, "kisi": 0, "ilan": 0}
            kvkk_aylik[ay]["bildirim"] += 1
            kvkk_aylik[ay]["kisi"] += k.get("etkilenen") or 0
            kvkk_aylik[ay]["ilan"] += 1

    kvkk_aylik_liste = sorted(kvkk_aylik.values(), key=lambda x: x["ay"])[-2:]

    # İzlenmeyen gruplar ("diger" listesi)
    izlenen_set = {g.get("ad", "") for g in gruplar}
    diger_say = {}
    for r in kayitlar:
        g = r.get("grup", "")
        if g and g not in izlenen_set:
            if g not in diger_say:
                diger_say[g] = {"ad": g, "n": 0, "y90": 0, "fidye": 0, "son": ""}
            diger_say[g]["n"] += 1
            # Son 90 gün
            eklenme = r.get("eklenme", "")
            if eklenme:
                try:
                    ek_dt = datetime.strptime(eklenme, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    if (bugun_dt - ek_dt).days <= 90:
                        diger_say[g]["y90"] += 1
                except ValueError:
                    pass
                if not diger_say[g]["son"] or eklenme > diger_say[g]["son"]:
                    diger_say[g]["son"] = eklenme
            if r.get("fidye") not in (None, "Bilinmiyor", "Hayır"):
                diger_say[g]["fidye"] += 1

    diger = sorted(diger_say.values(), key=lambda x: -x["n"])

    # Haber penceresi
    haber_tarihleri = [h.get("tarih", "") for h in haberler if h.get("tarih")]
    haber_pencere = [min(haber_tarihleri), max(haber_tarihleri)] if haber_tarihleri else []

    # Haber kaynak sayısı
    haber_kaynaklar = {h.get("kaynak", "") for h in haberler if h.get("kaynak")}

    # Meta tamamlama
    if "toplam" not in meta:
        meta["toplam"] = len(kayitlar)
    if "izlenenToplam" not in meta:
        meta["izlenenToplam"] = sum(1 for r in kayitlar if r.get("grup") in izlenen_set)
    if "guncelleme" not in meta:
        meta["guncelleme"] = guncelleme

    # Sürüm kaynak bilgisi
    surum_kaynak = {
        "ad": "endoflife.date",
        "tarih": bugun,
        "adet": len(surum_katalog)
    }

    # Kategoriye dokunmadan AI etiketini eski ve yeni haberlerde tamamla.
    haberler = [haber_etiketle(h) for h in haberler]
    haberler_manuel = [haber_etiketle(h) for h in haberler_manuel] if isinstance(haberler_manuel, list) else []
    ai_radar = radar_ozeti(
        yukle("config/ai_radar.json"), kayitlar, aktif, haberler, bugun, epss_tarih
    )

    # ── Paket oluştur ────────────────────────────────────────────
    paket = {
        "uretim": bugun,
        "ai_radar": ai_radar,
        "meta": meta,
        "gruplar": [{"ad": g["ad"], "renk": g["renk"], "altBaslik": g.get("altBaslik", ""), "tip": g.get("tip", "")} for g in gruplar],
        "aylik": aylik_liste,
        "kayitlar": kayitlar,
        "aktif": aktif,
        "kvkk": kvkk,
        "kvkkAylik": kvkk_aylik_liste,
        "haberler": haberler if isinstance(haberler, list) else haberler.get("haberler", []),
        "haberlerManuel": haberler_manuel if isinstance(haberler_manuel, list) else [],
        "haberKota": 4,
        "haberKaynakSayi": len(haber_kaynaklar),
        "haberPencere": haber_pencere,
        "surumKaynak": surum_kaynak,
        "surumBilgi": {"surum": "0.14.0", "tarih": "2026-11-29"},
        "surumKatalog": surum_katalog if isinstance(surum_katalog, list) else [],
        "kuratorToplam": len(gruplar),
        "diger": diger,
    }

    # ── Yaz ──────────────────────────────────────────────────────
    cikis = DATA / YAYIN["veriPaketi"]
    icerik = json.dumps(paket, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    cikis.write_bytes(icerik)
    for dosya in YAYIN.get("uyumlulukPaketleri", []):
        (DATA / dosya).write_bytes(icerik)

    boyut = len(icerik)
    print(f"✓ {cikis.name} üretildi: {boyut:,} bayt, "
          f"{len(kayitlar)} KEV, {len(kvkk)} KVKK, "
          f"{len(paket['haberler'])} haber, {len(gruplar)} grup")


if __name__ == "__main__":
    main()
