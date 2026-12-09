# EcliptaGündem — Open Threat Intelligence Portal

**EcliptaGündem** is an open-source, daily-updated cyber threat intelligence dashboard built for organizations in Turkey. It consolidates vulnerability data from CISA KEV, FIRST EPSS, and endoflife.date with KVKK (Turkish GDPR) breach notifications and curated cybersecurity news — all in a single, filterable page.

🔗 **Live:** [eclipta.tr/gundem](https://eclipta.tr/gundem)

![EcliptaGundem Dashboard](screenshot.png)

---

## What You'll Find

| Section | Description |
|---------|-------------|
| **Risk-scored vulnerability table** | 1,800+ CISA KEV records ranked by a composite score (exploitation probability, ransomware usage, catalog recency) — not raw CVSS alone |
| **Product status board** | 43 curated vendor groups (Fortinet, Cisco, Microsoft, Palo Alto Networks, etc.) with per-product vulnerability counts, severity breakdown, and version/EOL tracking |
| **Pre-KEV exploit tracking** | Vulnerabilities actively exploited in the wild *before* entering the KEV catalog, with measured detection-gap windows |
| **KVKK breach notifications** | Turkish data breach disclosures classified by sector and attack type |
| **Cybersecurity news** | Headlines from 14 configured RSS/Atom sources, translated into Turkish when available; includes the **AI & Agentic** filter |
| **AI & Agent Security Radar (v1)** | LangChain, Ollama, selected MCP components, vLLM, and n8n, ranked by confirmed exploitation records |
| **EPSS top-10** | Highest exploitation-probability CVEs surfaced daily |
| **Version & EOL tracking** | Current release and end-of-life dates for tracked products via endoflife.date |

---

## AI & Agent Security Radar (v1)

[Open the live radar](https://eclipta.tr/gundem#secAi).

- Product cards show CISA KEV counts, confirmed exploitation outside KEV, the highest available EPSS score in those records, and the latest dated entry. Cards are sorted by the sum of KEV and confirmed non-KEV records, without double-counting a CVE. No record is not proof of safety; missing scores are shown as unavailable.
- The **AI & Agentic** tag is applied to relevant security news without replacing its category. The filter shows all tagged items retained in the feed; the radar summary counts only the last two calendar days.
- An OWASP ASI quick reference covers four defensive controls. The radar uses existing data sources and does not scan systems.

The RSS collector currently retains up to five items per source across the retained feed, not per day. The proposed priority-based daily news quota is not part of v1.

---

## Why Use It

- **Risk-first prioritization.** Vulnerabilities are ordered by real-world exploitation likelihood, not just severity scores.
- **Pre-KEV visibility.** See actively exploited CVEs days or weeks before they appear in the CISA catalog.
- **Turkey-focused.** KVKK breach data and Turkish-language interface designed for Turkish security teams.
- **Always current.** GitHub Actions pipeline runs 4× daily — no manual updates needed.
- **Open data.** All JSON data files and production scripts are open-source. Build your own integrations.

---

## Architecture

```
┌─────────────────────────────────────────────────┐
│              GitHub Actions (4×/day)             │
│                                                 │
│  fetch_kev.py ─→ CISA KEV + EPSS + CVSS        │
│  fetch_news.py ─→ 14 RSS/Atom sources           │
│  ceviri.py ────→ EN→TR translation (DeepL)      │
│  fetch_surum.py → endoflife.date versions       │
│  build_rss.py ─→ RSS feed                       │
│  build_bundle.py → sibergundem-data.json        │
│                                                 │
│  Commit to docs/data/ → GitHub Pages            │
└────────────────────┬────────────────────────────┘
                     │ fetch()
┌────────────────────▼────────────────────────────┐
│         eclipta.tr/gundem (Sites)               │
│                                                 │
│  Single-page dashboard (HTML/JS)                │
│  Fetches sibergundem-data.json from GH Pages    │
│  Client-side rendering, no backend              │
└─────────────────────────────────────────────────┘
```

---

## Data Sources

| Source | What It Provides | Update Frequency |
|--------|-----------------|------------------|
| [CISA KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) | Known exploited vulnerabilities catalog | Daily |
| [FIRST EPSS](https://www.first.org/epss/) | Exploitation probability scores | Daily |
| [NVD / CVSS](https://nvd.nist.gov/) | Vulnerability severity scores | Daily |
| [endoflife.date](https://endoflife.date/) | Product version & EOL information | Daily |
| [KVKK](https://kvkk.gov.tr/) | Turkish data breach notifications | As published |
| RSS/Atom feeds | Includes Microsoft Security Update Guide (selected Microsoft products), CERT-EU advisories, and SANS ISC. See [`config/kaynaklar.json`](config/kaynaklar.json) for the active sources and retention settings | 4×/day |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Data pipeline** | Python 3.12, GitHub Actions |
| **Translation** | DeepL API (EN → TR) with persistent cache |
| **Data format** | Single bundled JSON (`sibergundem-data.json`) |
| **Frontend** | Vanilla HTML/CSS/JS — no framework, no build step |
| **Hosting** | Public dashboard on Sites; data and repository dashboard on GitHub Pages |
| **Charts** | Inline SVG, CSS-driven visualizations |
| **SEO** | JSON-LD structured data, OpenGraph, sitemap, robots.txt, llms.txt |
| **Privacy** | The AI radar adds no cookies or tracking scripts |

---

## Repository Structure

```
├── scripts/
│   ├── fetch_kev.py         # CISA KEV + EPSS + CVSS aggregator
│   ├── fetch_news.py        # RSS feed aggregator (per-source limits)
│   ├── ai_radar.py          # AI news tagging and radar aggregation
│   ├── ceviri.py            # DeepL translation with caching
│   ├── fetch_surum.py       # endoflife.date version fetcher
│   ├── build_rss.py         # RSS feed generator
│   └── build_bundle.py      # Merges all JSON into one data bundle
├── config/
│   ├── kaynaklar.json       # RSS source definitions & retention config
│   ├── izleme.json          # Tracked vendor/product group definitions
│   └── ai_radar.json        # Radar products and exact-match aliases
├── docs/data/               # Published JSON (served via GitHub Pages)
├── docs/index.html           # Repository dashboard (client-rendered)
├── tests/                    # Data bundle and radar unit tests
├── robots.txt
├── sitemap.xml
├── ai.txt                   # AI crawling policy
├── llms.txt                 # LLM-readable site summary
└── .github/workflows/
    └── veri-guncelle.yml    # Scheduled pipeline (4×/day)
```

---

## Getting Started

1. **Clone the repository**
   ```bash
   git clone https://github.com/YagmurEr/CyberThreats.git
   cd CyberThreats
   ```

2. **Install dependencies**
   ```bash
   pip install defusedxml
   ```

3. **Run the pipeline manually**
   ```bash
   python scripts/fetch_kev.py
   python scripts/fetch_news.py
   python scripts/build_rss.py
   python scripts/build_bundle.py
   ```

4. **Run the unit tests:** `python -m unittest discover -s tests -v`.

5. **Preview the repository dashboard:** run `python -m http.server 8000 --bind 127.0.0.1 --directory docs`, then open [localhost:8000](http://localhost:8000/) and check the radar and news filter.

---

## Data Endpoints

All data is publicly available via GitHub Pages:

```
https://yagmurer.github.io/CyberThreats/data/sibergundem-data.json
https://yagmurer.github.io/CyberThreats/data/kev.json
https://yagmurer.github.io/CyberThreats/data/aktif_istismar.json
https://yagmurer.github.io/CyberThreats/data/kvkk_bildirim.json
https://yagmurer.github.io/CyberThreats/data/haberler_otomatik.json
https://yagmurer.github.io/CyberThreats/rss.xml
```

---

## License

Code, configuration, and documentation written by Eclipta are licensed under the [MIT License](https://github.com/YagmurEr/EcliptaCyberThreats/blob/main/LICENSE).

Output files under `docs/data/` are derived from third-party sources such as CISA KEV, FIRST EPSS, and the CVE Program. Each source's own license and terms of use apply; this repository does not grant any additional license over them. News records contain the title, link, date, source, classification, and a short excerpt when available.

---

## Publisher

**[Eclipta Siber Güvenlik](https://eclipta.tr)** — Cybersecurity, information security, and KVKK compliance consulting.

*"Gölgede kalan riskleri birlikte aydınlatalım"*
*— Let's illuminate the risks that remain in the shadows, together.*
