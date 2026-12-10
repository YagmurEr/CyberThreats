"""Editorial classification and selection for the staging news feed."""
import re
import unicodedata
from collections import Counter
from urllib.parse import urlsplit


def normalized(value):
    value = unicodedata.normalize('NFKD', str(value or '').casefold().replace('ı', 'i'))
    return ''.join(c for c in value if not unicodedata.combining(c))


def pattern(s):
    return re.compile(s, re.I)


VULN = pattern(r'\bcve-\d{4}-\d+\b|\bvulnerabilit|\bzero.day\b|\bsecurity (?:flaw|update)|\b(?:zafiyet|acik|exploita|exploited)|guvenlik acig|yama salisi|patch tuesday')
CORE = pattern(r'\b(?:nemesiis|owa|outlook web access|outlook on the web|outlook web app|(?:microsoft )?exchange(?: server| online)?|active directory|ad ds)\b')
SEV = pattern(r'\b(?:critical|high.severity|high severity|en yuksek (?:ciddiyet|onem)|kritik|yuksek onem|actively exploited|in.the.wild|aktif.{0,15}istismar|zero.day|actively exploiting)\b')
RANSOM = pattern(r'\b(?:ransomware|fidye(?: yazilimi)?|ransom demand)\b')
PRIVACY = pattern(r'\b(?:kvkk|gdpr|data protection authority|personal data breach|data breach|veri ihlali|veri sizintisi|personal data leak)\b')
INCIDENT = pattern(r'\b(?:cyber.?attack|cyber.?incident|security incident|security breach|mass breach|data theft|siber saldiri|siber olay|guvenlik olayi|guvenlik ihlali|yetkisiz erisim|hacked|account takeover|ddos|phishing|oltalama|credential theft|cyber espionage|malware campaign|infostealer campaign|distribute malware|with malware|zararli yazilim kampanyasi)\b')
SECURITY = pattern(r'\b(?:cyber.?security|information security|siber guvenlik|patch tuesday|antivirus|malware|infostealer|endpoint security|post.quantum|kriptografi|cryptography|guvenlik acigi|data exposure|sandbox escape|prompt injection|threat intelligence|privacy|perimeter security|cve-\d|vulnerabilit|quishing|vishing|password reuse|kimlik guvenligi|zararli yazilim|supply chain attack)\b')
ENTERTAINMENT = pattern(r'\b(?:game awards|steamdb|path of exile|gameplay trailer|video game leaks|rockstar games|square enix)\b')
CLICKBAIT = pattern(r'best .{0,70}(?:antivirus|vpn)|\btop 10 .{0,70}(?:antivirus|vpn)|en iyi .{0,70}(?:antivirus|vpn)')
OFFICIAL = {'Microsoft Security Update Guide', 'CERT-EU'}
SECURITY_PUBLISHERS = {'SecurityWeek', 'The Hacker News', 'BleepingComputer', 'Help Net Security',
                       'Dark Reading', 'GBHackers', 'Cyber Security News', 'Cybersecurity Dive', 'Hackread', 'SOC Prime',
                       'Schneier on Security', 'SANS Internet Storm Center'}
PIN_URL = 'https://www.securityweek.com/microsoft-nemesiis-vulnerability-exploited-within-hours-of-disclosure/'


def label_news(item):
    out = dict(item)
    title = normalized(item.get('baslik') or item.get('baslikTr'))
    summary = normalized(item.get('ozet') or item.get('ozetTr'))
    category = item.get('kategori')
    source = item.get('kaynak')
    rank, section, reason = 0, 'dijital', ''
    score = item.get('cvss')
    explicit_score = re.search(r'\bcvss(?:\s*v?\s*[234](?:\.\d)?)?\s*(?:(?:base )?score\s*)?[:=]?\s+(10(?:[.,]0)?|[0-9][.,][0-9])\b', title+' '+summary)
    if not isinstance(score, (int, float)) and explicit_score:
        score = float(explicit_score.group(1).replace(',', '.'))
    severe_score = isinstance(score, (int, float)) and 7.0 <= score <= 10.0
    if title and not CLICKBAIT.search(title):
        if category in {'KVKK','GDPR'} or PRIVACY.search(title):
            rank, section, reason = 110, 'siber', 'Veri koruma veya ihlal bildirimi'
            if category not in {'KVKK','GDPR','Veri İhlali'}:
                out['kategori'] = 'KVKK' if re.search(r'\bkvkk\b',title) else 'GDPR' if re.search(r'\bgdpr\b',title) else 'Veri İhlali'
        elif RANSOM.search(title) or (category == 'Fidye Yazılımı' and RANSOM.search(summary) and not ENTERTAINMENT.search(title)):
            rank, section, reason = 110, 'siber', 'Fidye yazılımı'
            out['kategori'] = 'Fidye Yazılımı'
        elif CORE.search(title) and (VULN.search(title+' '+summary) or 'nemesiis' in title):
            rank, section, reason = 120, 'siber', 'Öncelikli ürün zafiyeti'
            out['kategori'] = 'Zafiyet'
        elif (VULN.search(title) and (SEV.search(title) or severe_score)) or source in OFFICIAL:
            rank, section, reason = 105, 'siber', 'Önemli zafiyet veya resmî güvenlik duyurusu'
            out['kategori'] = 'Zafiyet'
        elif INCIDENT.search(title) or (source in SECURITY_PUBLISHERS and re.search(r'\b(?:malware|infostealer|botnet|trojan|ddos|zararli yazilim)\b',title)):
            rank, section, reason = 100, 'siber', 'Bildirilen siber tehdit veya olay'
            if category == 'Genel' and re.search(r'\b(?:cyber.?attack|siber saldiri|hacked)\b',title):
                out['kategori'] = 'Siber Saldırı'
        elif not ENTERTAINMENT.search(title) and (
            VULN.search(title) or SECURITY.search(title) or source in SECURITY_PUBLISHERS or
            (category == 'Veri İhlali' and SECURITY.search(summary))
        ):
            rank, section = 50, 'siber'
    # Gaming-product leaks are not personal-data breaches; preserve genuine security news above.
    if section == 'dijital' and category != 'Genel':
        out['kategori'] = 'Genel'
    out.update(akis=section, oncelik=rank)
    if reason:
        out['oncelikNedeni'] = reason
    else:
        out.pop('oncelikNedeni',None)
    return out


def story_key(item):
    title = normalized(item.get('baslik') or item.get('baslikTr'))
    if 'nemesiis' in title:
        return 'story:nemesiis-2026'
    # Canonical URL only: no merging different reports merely for sharing a CVE or company name.
    u = urlsplit(item['url'])
    return (u.hostname or '').removeprefix('www.') + u.path.rstrip('/')


def selection(candidates, per_source=0, general_budget=40):
    ranked = sorted((label_news(h) for h in candidates if h.get('baslik') and h.get('url')),
        key=lambda h:(h['url']==PIN_URL,h['oncelik'],h.get('yayinZamani') or h['tarih'],h.get('id','')),reverse=True)
    output = []
    counts = Counter()
    used = set()
    general = 0
    for h in ranked:
        try:
            key = story_key(h)
        except ValueError:
            continue
        if key in used:
            continue
        source = h['kaynak']
        general_item = h.get('grup') == 'Genel' or h['akis'] == 'dijital'
        if h['oncelik'] < 100:
            if per_source > 0 and counts[source] >= per_source:
                continue
            if general_item and general_budget >= 0 and general >= general_budget:
                continue
        used.add(key)
        counts[source] += 1
        if general_item:
            general += 1
        output.append(h)
    return output
