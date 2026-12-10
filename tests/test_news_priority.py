import unittest
from scripts.news_priority import PIN_URL, label_news, selection


def item(title, n, category='Genel', publisher='Test', **kwargs):
    return dict(id=str(n),baslik=title,kaynak=publisher,kategori=category,
                tarih='2026-12-10',grup='Genel',url=f'https://example.org/{n}',**kwargs)


class TestPriority(unittest.TestCase):
    def test_decide_before_source_and_general_quotas(self):
        digital=item('New laptop has a faster screen',99)
        exchange=item('OWA vulnerability affects Outlook Web App',1)
        incident=item('Retailer publishes GDPR data breach notice',2)
        ransom=item('Ransomware group targets a manufacturer',3)
        attack=item('Regional company confirms cyberattack',4)
        other=item('Security training event dates',5,publisher='Another')
        rows=selection([digital,exchange,incident,ransom,attack,other],per_source=1,general_budget=1)
        self.assertEqual([h['id'] for h in rows],['1','3','2','4'])
        self.assertTrue(all(h['akis']=='siber' for h in rows))
        self.assertEqual(rows[-1]['kategori'],'Siber Saldırı')

    def test_fake_leaks_and_apt_labels_do_not_gain_priority(self):
        for row in (item('Rockstar Games trailer leaks before Game Awards',1,'Veri İhlali','Wccftech'),
                    item('ASRock ships support for Raptor Lake',2,'APT / Tehdit Aktörü','Wccftech')):
            x=label_news(row)
            self.assertEqual((x['akis'],x['kategori'],x['oncelik']),('dijital','Genel',0))

    def test_priority_cves_and_unrelated_office_title(self):
        self.assertEqual(label_news(item('Exchange Server vulnerability',1))['oncelik'],120)
        self.assertEqual(label_news(item('Outlook on the Web vulnerability',2))['oncelik'],120)
        self.assertEqual(label_news(item('Outlook on the Web receives a new calendar',3))['akis'],'dijital')
        self.assertEqual(label_news(item('A vulnerability in application X',4,cvss=8.2))['oncelik'],105)
        self.assertEqual(label_news(item('A vulnerability in application X',5,cvss=5.5))['oncelik'],50)
        self.assertEqual(label_news(item('Another vulnerability CVE-2026-10001',6,ozet='CVSS score: 8.4'))['oncelik'],105)

    def test_cyber_security_news_uses_standard_security_priority_and_quotas(self):
        row = item('NGINX Vulnerability Could Expose Web Server Memory',1,'Zafiyet','Cyber Security News',cvss=6.9)
        got = label_news(row)
        self.assertEqual((got['akis'],got['oncelik']),('siber',50))
        self.assertEqual(selection([row],per_source=5,general_budget=60)[0]['id'],'1')
        self.assertEqual(selection([row],per_source=5,general_budget=0),[])

    def test_canonical_nemesiis_pin_and_url_dedup(self):
        pinned={**item('NemesIIS vulnerability exploited',1,publisher='SecurityWeek'),'url':PIN_URL}
        copy=item('Critical NemesIIS vulnerability gets security update',2,'Zafiyet','Second source')
        digital=item('New hardware announced',4)
        tracked={**digital,'url':digital['url']+'?utm_source=a'}
        rows=selection([digital,tracked,copy,pinned])
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['url'],PIN_URL)


if __name__ == '__main__':
    unittest.main()
