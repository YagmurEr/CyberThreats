#!/usr/bin/env python3
"""Izlenen urunlerin guncel surum ve destek sonu (EOL) bilgisini toplar.

Kaynak: endoflife.date API (herkese acik, kimlik dogrulama gerektirmez).
Cikti: docs/data/surum_katalog.json
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "data"
CFG = json.loads((ROOT / "config" / "izleme.json").read_text(encoding="utf-8"))
HEADERS = {"User-Agent": "eclipta-tehdit-veri/1.0 (+https://eclipta.tr/sibergundem)"}

URUNLER = [
    ("fortigate", "FortiGate", "Guvenlik Duvari", "Fortinet"),
    ("fortios", "FortiOS", "Ag Isletim Sistemi", "Fortinet"),
    ("ios-xe", "Cisco IOS XE", "Ag Isletim Sistemi", "Cisco"),
    ("ios-xr", "Cisco IOS XR", "Ag Isletim Sistemi", "Cisco"),
    ("windows", "Windows", "Isletim Sistemi", "Microsoft"),
    ("windows-server", "Windows Server", "Sunucu Isletim Sistemi", "Microsoft"),
    ("dotnet", ".NET", "Calisma Zamani", "Microsoft"),
    ("mssqlserver", "SQL Server", "Veritabani", "Microsoft"),
    ("ubuntu", "Ubuntu", "Isletim Sistemi", "Linux Kernel"),
    ("debian", "Debian", "Isletim Sistemi", "Linux Kernel"),
    ("rhel", "Red Hat Enterprise Linux", "Isletim Sistemi", "Linux Kernel"),
    ("almalinux", "AlmaLinux", "Isletim Sistemi", "Linux Kernel"),
    ("linux", "Linux Kernel", "Cekirdek", "Linux Kernel"),
    ("nginx", "NGINX", "Web Sunucusu", "NGINX"),
    ("apache-http-server", "Apache HTTP Server", "Web Sunucusu", "Apache"),
    ("tomcat", "Apache Tomcat", "Uygulama Sunucusu", "Apache"),
    ("php", "PHP", "Programlama Dili", "PHP"),
    ("nodejs", "Node.js", "Calisma Zamani", None),
    ("python", "Python", "Programlama Dili", None),
    ("wordpress", "WordPress", "CMS", "WordPress"),
    ("drupal", "Drupal", "CMS", "Drupal"),
    ("postgresql", "PostgreSQL", "Veritabani", None),
    ("mysql", "MySQL", "Veritabani", "Oracle"),
    ("mariadb", "MariaDB", "Veritabani", None),
    ("mongodb", "MongoDB", "Veritabani", None),
    ("gitlab", "GitLab", "DevOps", "GitLab"),
    ("oracle-jdk", "Oracle JDK", "Calisma Zamani", "Oracle"),
    ("openjdk", "OpenJDK", "Calisma Zamani", None),
    ("macos", "macOS", "Isletim Sistemi", "Apple"),
    ("ios", "iOS", "Mobil Isletim Sistemi", "Apple"),
    ("firefox", "Firefox", "Tarayici", "Mozilla"),
    ("pan-os", "PAN-OS", "Guvenlik Duvari", "Palo Alto Networks"),
    ("confluence", "Confluence", "Wiki", "Atlassian"),
    ("jira-software", "Jira Software", "Proje Yonetimi", "Atlassian"),
    ("coldfusion", "ColdFusion", "Uygulama Sunucusu", "Adobe"),
    ("openssl", "OpenSSL", "Kriptografi", None),
    ("qts", "QNAP QTS", "NAS Isletim Sistemi", "QNAP"),
]


def api_cek(slug, timeout=20, tries=2):
    url = f"https://endoflife.date/api/{slug}.json"
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={**HEADERS, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print(f"  {slug}: 404", file=sys.stderr)
                return None
            if i < tries - 1:
                time.sleep(2)
        except Exception as e:
            if i < tries - 1:
                time.sleep(2)
            else:
                print(f"  {slug}: hata - {e}", file=sys.stderr)
                return None
    return None


def guncel_mi(eol_tarih, destek_bool):
    """Yalnizca guncel ve alakali surumleri tut:
    - Destek devam edenler (destek_bool=True)
    - Destegi son 365 gun icinde bitenler
    """
    if destek_bool:
        return True
    if eol_tarih:
        try:
            eol_dt = datetime.strptime(eol_tarih, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            bugun = datetime.now(timezone.utc)
            return (bugun - eol_dt).days <= 365
        except ValueError:
            pass
    return False


def main():
    katalog = []
    izlenen_adlar = {g["ad"] for g in CFG["gruplar"]}

    for slug, gorunen_ad, kategori, grup_ad in URUNLER:
        veriler = api_cek(slug)
        if not veriler:
            continue
        time.sleep(0.3)

        for dal_veri in veriler:
            cycle = str(dal_veri.get("cycle", ""))
            surum = str(dal_veri.get("latest", dal_veri.get("latestReleaseDate", "")))
            tarih = dal_veri.get("latestReleaseDate") or dal_veri.get("releaseDate") or ""
            eol = dal_veri.get("eol")
            destek = dal_veri.get("support", True)

            if isinstance(eol, bool):
                eol_tarih = None
                destek_bool = not eol
            elif isinstance(eol, str) and eol:
                eol_tarih = eol
                destek_bool = True
            else:
                eol_tarih = None
                destek_bool = True

            if isinstance(destek, bool):
                destek_bool = destek
            elif isinstance(destek, str) and destek:
                destek_bool = True

            etiket = f"{gorunen_ad} {cycle}" if cycle else gorunen_ad

            if not guncel_mi(eol_tarih, destek_bool):
                continue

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

    cikis = DATA / "surum_katalog.json"
    with open(cikis, "w", encoding="utf-8") as f:
        json.dump(katalog, f, ensure_ascii=False, indent=1)

    boyut = cikis.stat().st_size
    desteksiz = sum(1 for k in katalog if not k["destek"])
    izlenen = sum(1 for k in katalog if k["grup"])
    print(f"surum_katalog.json: {len(katalog)} kayit ({boyut:,} bayt), "
          f"{desteksiz} destek bitti, {izlenen} izlenen grupta")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Surum katalogu hatasi: {e}", file=sys.stderr)
        sys.exit(0)
