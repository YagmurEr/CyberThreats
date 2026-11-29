#!/usr/bin/env python3
"""İzlenen ürünlerin güncel sürüm ve destek sonu (EOL) bilgisini toplar.

Kaynak: endoflife.date API (herkese açık, kimlik doğrulama gerektirmez).
Çıktı: docs/data/surum_katalog.json

Her ürün kaydı:
  etiket   — görüntülenen ad (ör. "NGINX 1.27")
  ad       — endoflife.date slug (ör. "nginx")
  kategori — Ağ, Sunucu, İşletim Sistemi vb.
  dal      — ana sürüm dalı (ör. "1.27")
  surum    — en güncel sürüm numarası
  tarih    — sürüm yayın tarihi
  destek   — aktif destek devam ediyor mu (bool)
  eol      — destek sonu tarihi (YYYY-MM-DD veya null)
  grup     — izleme.json'daki grup adı (eşleşmezse null)
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
CFG = json.loads((ROOT / "config" / "izleme.json").read_text(encoding="utf-8"))
HEADERS = {"User-Agent": "eclipta-tehdit-veri/1.0 (+https://eclipta.tr/sibergundem)"}

# endoflife.date API slug → (görüntülenen ad, kategori, izleme.json grup adı)
URUNLER = [
    # Ağ cihazları
    ("fortigate", "FortiGate", "Güvenlik Duvarı", "Fortinet"),
    ("fortios", "FortiOS", "Ağ İşletim Sistemi", "Fortinet"),
    # Cisco
    ("ios-xe", "Cisco IOS XE", "Ağ İşletim Sistemi", "Cisco"),
    ("ios-xr", "Cisco IOS XR", "Ağ İşletim Sistemi", "Cisco"),
    # Microsoft
    ("windows", "Windows", "İşletim Sistemi", "Microsoft"),
    ("windows-server", "Windows Server", "Sunucu İşletim Sistemi", "Microsoft"),
    ("dotnet", ".NET", "Çalışma Zamanı", "Microsoft"),
    ("mssqlserver", "SQL Server", "Veritabanı", "Microsoft"),
    # Linux
    ("ubuntu", "Ubuntu", "İşletim Sistemi", "Linux Kernel"),
    ("debian", "Debian", "İşletim Sistemi", "Linux Kernel"),
    ("rhel", "Red Hat Enterprise Linux", "İşletim Sistemi", "Linux Kernel"),
    ("almalinux", "AlmaLinux", "İşletim Sistemi", "Linux Kernel"),
    ("linux", "Linux Kernel", "Çekirdek", "Linux Kernel"),
    # Web sunucuları & diller
    ("nginx", "NGINX", "Web Sunucusu", "NGINX"),
    ("apache-http-server", "Apache HTTP Server", "Web Sunucusu", "Apache"),
    ("tomcat", "Apache Tomcat", "Uygulama Sunucusu", "Apache"),
    ("php", "PHP", "Programlama Dili", "PHP"),
    ("nodejs", "Node.js", "Çalışma Zamanı", None),
    ("python", "Python", "Programlama Dili", None),
    # CMS & Araçlar
    ("wordpress", "WordPress", "CMS", "WordPress"),
    ("drupal", "Drupal", "CMS", "Drupal"),
    # Veritabanı
    ("postgresql", "PostgreSQL", "Veritabanı", None),
    ("mysql", "MySQL", "Veritabanı", "Oracle"),
    ("mariadb", "MariaDB", "Veritabanı", None),
    ("mongodb", "MongoDB", "Veritabanı", None),
    # Diğer altyapı
    ("gitlab", "GitLab", "DevOps", "GitLab"),
    ("oracle-jdk", "Oracle JDK", "Çalışma Zamanı", "Oracle"),
    ("openjdk", "OpenJDK", "Çalışma Zamanı", None),
    # Apple
    ("macos", "macOS", "İşletim Sistemi", "Apple"),
    ("ios", "iOS", "Mobil İşletim Sistemi", "Apple"),
    # Tarayıcı
    ("firefox", "Firefox", "Tarayıcı", "Mozilla"),
    # Palo Alto
    ("pan-os", "PAN-OS", "Güvenlik Duvarı", "Palo Alto Networks"),
    # Atlassian
    ("confluence", "Confluence", "Wiki", "Atlassian"),
    ("jira-software", "Jira Software", "Proje Yönetimi", "Atlassian"),
    # Adobe
    ("coldfusion", "ColdFusion", "Uygulama Sunucusu", "Adobe"),
    # Samsung
    ("samsung-mobile", "Samsung Mobile", "Mobil Cihaz", "Samsung"),
    # QNAP
    ("qts", "QNAP QTS", "NAS İşletim Sistemi", "QNAP"),
]


def api_cek(slug, timeout=20, tries=2):
    """endoflife.date API'den ürün sürümlerini çeker."""
    url = f"https://endoflife.date/api/{slug}.json"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={**HEADERS, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(f"  {slug}: 404 — ürün bulunamadı", file=sys.stderr)
                return None
            if i < tries - 1:
                time.sleep(2)
        except Exception as e:
            if i < tries - 1:
                time.sleep(2)
            else:
                print(f"  {slug}: hata — {e}", file=sys.stderr)
                return None
    return None


def main():
    katalog = []
    izlenen_adlar = {g["ad"] for g in CFG["gruplar"]}

    for slug, gorunen_ad, kategori, grup_ad in URUNLER:
        veriler = api_cek(slug)
        if not veriler:
            continue
        time.sleep(0.3)  # rate limit

        for dal_veri in veriler:
            cycle = str(dal_veri.get("cycle", ""))
            surum = str(dal_veri.get("latest", dal_veri.get("latestReleaseDate", "")))
            tarih = dal_veri.get("latestReleaseDate") or dal_veri.get("releaseDate") or ""
            eol = dal_veri.get("eol")
            destek = dal_veri.get("support", True)

            # eol ve destek boolean veya tarih olabilir
            if isinstance(eol, bool):
                eol_tarih = None
                destek_bool = not eol
            elif isinstance(eol, str) and eol:
                eol_tarih = eol
                destek_bool = True  # tarihe kadar destekleniyor
            else:
                eol_tarih = None
                destek_bool = True

            if isinstance(destek, bool):
                destek_bool = destek
            elif isinstance(destek, str) and destek:
                destek_bool = True  # tarihe kadar aktif destek var

            etiket = f"{gorunen_ad} {cycle}" if cycle else gorunen_ad

            katalog.append({
                "etiket": etiket,
                "ad": slug,
                "kategori": kategori,
                "dal": cycle,
                "surum": surum if surum and surum != cycle else "",
                "tarih": tarih,
                "destek": destek_bool,
                "eol": eol_tarih,
                "grup": grup_ad if grup_ad in izlenen_adlar else None,
            })

    # Yaz
    cikis = DATA / "surum_katalog.json"
    with open(cikis, "w", encoding="utf-8") as f:
        json.dump(katalog, f, ensure_ascii=False, indent=1)

    boyut = cikis.stat().st_size
    desteksiz = sum(1 for k in katalog if not k["destek"])
    izlenen = sum(1 for k in katalog if k["grup"])
    print(f"✓ surum_katalog.json: {len(katalog)} kayıt ({boyut:,} bayt), "
          f"{desteksiz} destek bitti, {izlenen} izlenen grupta")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Sürüm kataloğu hatası: {e}", file=sys.stderr)
        sys.exit(0)  # Akışı kesmemek için 0 ile çık
