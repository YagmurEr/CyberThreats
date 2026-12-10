# EcliptaGündem — Open Threat Intelligence Portal

**EcliptaGündem** is an open-source, daily-updated cyber threat intelligence dashboard built for organizations in Turkey. It consolidates vulnerability data from CISA KEV, FIRST EPSS, and endoflife.date with KVKK (Turkish GDPR) breach notifications and curated cybersecurity news — all in a single, filterable page.

🔗 **Live:** [eclipta.tr/gundem](https://eclipta.tr/gundem)

![EcliptaGündem Dashboard](screenshot.png)

---

## What You'll Find

| Section | Description |
|---------|-------------|
| **Risk-scored vulnerability table** | 1,800+ CISA KEV records ranked by a composite score (exploitation probability, ransomware usage, catalog recency) — not raw CVSS alone |
| **Product status board** | 43 curated vendor groups (Fortinet, Cisco, Microsoft, Palo Alto Networks, etc.) with per-product vulnerability counts, severity breakdown, and version/EOL tracking |
| **Pre-KEV exploit tracking** | Vulnerabilities actively exploited in the wild *before* entering the KEV catalog, with measured detection-gap windows |
| **KVKK breach notifications** | Turkish data breach disclosures classified by sector and attack type |
| **GDPR Enforcement Decisions** | 2026 sanctions, country map and searchable decision table ([live view](https://eclipta.tr/gundem#secGdpr)) |
| **Cybersecurity news** | Headlines from 15 configured RSS/Atom sources, translated into Turkish when available; includes the **AI & Agentic** filter |
| **AI Radar (AI & Agent Security)** | LangChain, Ollama, selected MCP components, vLLM and n8n, ranked by confirmed exploitation records ([live view](https://eclipta.tr/gundem#secAi)) |
| **EPSS top-10** | Highest exploitation-probability CVEs surfaced daily |
| **Version & EOL tracking** | Current release and end-of-life dates for tracked products via endoflife.date |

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
│  fetch_news.py ─→ 15 RSS/Atom sources           │
│  ceviri.py ────→ EN→TR translation (DeepL)      │
│  fetch_surum.py → endoflife.date versions       │
│  build_rss.py ─→ RSS feed                       │
│  build_bundle.py → ecliptagundem-data.json        │
│                                                 │
│  Commit to docs/data/ → GitHub Pages            │
└────────────────────┬────────────────────────────┘
                     │ fetch()
┌────────────────────▼────────────────────────────┐
│         eclipta.tr/gundem (Sites)               │
│                                                 │
│  Single-page dashboard (HTML/JS)                │
│  Fetches ecliptagundem-data.json from GH Pages    │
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
| **Data format** | Single bundled JSON (`ecliptagundem-data.json`) |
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
│   ├── news_priority.py     # Editorial priority and news selection
│   ├── ceviri.py            # DeepL translation with caching
│   ├── fetch_surum.py       # endoflife.date version fetcher
│   ├── build_rss.py         # RSS feed generator
│   └── build_bundle.py      # Merges all JSON into one data bundle
├── config/
│   ├── kaynaklar.json       # RSS source definitions & retention config
│   ├── izleme.json          # Tracked vendor/product group definitions
│   ├── ai_radar.json        # Radar products and exact-match aliases
│   └── yayin.json           # Canonical publication URL and bundle names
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

Data is publicly available via GitHub Pages. Use the EcliptaGündem bundle address below for new integrations. The old data address remains available as a compatibility alias so existing dashboards keep working.

```
https://yagmurer.github.io/CyberThreats/data/ecliptagundem-data.json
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

---

## GDPR Enforcement Decisions

[Open GDPR Yaptırım Kararları](https://eclipta.tr/gundem#secGdpr).

- The live dashboard shows **2026 GDPR enforcement decisions**, with a European country map and a searchable decision table.
- Filter by country and search by company, country or supervisory authority. Entries link to their source where available.
- Source: [CMS Law Enforcement Tracker](https://www.enforcementtracker.com/). These are published enforcement decisions, not a GDPR breach notification feed. The live dashboard supplies this view; the repository's combined JSON does not currently export these decisions.

## AI Radar (AI & Agent Security)

[Open the live AI Radarı](https://eclipta.tr/gundem#secAi).

- Tracks LangChain, Ollama, selected MCP components, vLLM and n8n. Cards show CISA KEV entries, separately confirmed exploitation outside KEV, the highest available EPSS score, and the latest dated entry. Ranking uses the combined count without double-counting CVEs. Missing data does not indicate safety.
- The **AI & Agentic** filter shows tagged security stories without replacing their original category. The radar's headline count covers the last two calendar days.
- Includes an [OWASP Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/) quick reference. The radar uses existing data sources and does not scan systems.
