#!/usr/bin/env python3
"""Fas Tur site sağlık kontrolü (yalnız standart kütüphane).

Canlı siteyi (fasturtravel.com) dışarıdan denetler, sonucu JSON olarak yazar:
    py tasarim\\saglik_kontrol.py                       -> ekrana özet
    py tasarim\\saglik_kontrol.py --json cikti.json     -> ayrıca JSON dosyası
Müşteri verisine dokunmaz; yalnız herkese açık sayfaları ve depodaki veri.js / kur.json'u okur.
Seviyeler: kritik (site/satış etkileniyor) · uyari (yakında sorun) · bilgi.
"""
import sys, os, re, json, ssl, socket, time, datetime, urllib.request, urllib.error
from urllib.parse import urljoin, urlparse, urldefrag

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://fasturtravel.com/'
ALAN = 'fasturtravel.com'
UA = {'User-Agent': 'FasTur-saglik-kontrol/1.0'}
TR = datetime.timezone(datetime.timedelta(hours=3))
SIMDI = datetime.datetime.now(TR)
BUGUN = SIMDI.date()
bulgular = []


def bulgu(seviye, konu, mesaj, oneri=''):
    bulgular.append({'seviye': seviye, 'konu': konu, 'mesaj': mesaj, 'oneri': oneri})


def getir(u, govde=True, zaman=20):
    t0 = time.time()
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=zaman)
        b = r.read() if govde else b''
        return r.status, r.headers.get('Content-Type', ''), b, time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, '', b'', time.time() - t0
    except Exception:
        return 0, '', b'', time.time() - t0


def veri_oku():
    s = open(os.path.join(KOK, 'docs', 'assets', 'js', 'veri.js'), encoding='utf-8').read()
    i = s.index('{', s.index('*/'))
    return json.loads(s[i:s.rindex('}') + 1])


# 1. Ana sayfalar açılıyor mu, ne kadar hızlı?
def ana_sayfalar():
    sayfalar = ['', 'turlar/', 'tur-takvimi/', 'talep/', 'iletisim/', 'hakkimizda/',
                'kisisel-verilerin-korunmasi/', 'gizlilik-sozlesmesi/', 'sitemap.xml', 'robots.txt',
                'assets/js/veri.js', 'assets/data/kur.json']
    sureler = {}
    for p in sayfalar:
        kod, _, _, sn = getir(SITE + p)
        sureler[p or '/'] = round(sn, 2)
        if kod != 200:
            bulgu('kritik', 'Sayfa açılmıyor', f'{SITE}{p} → {kod or "bağlantı yok"}', 'Siteyi kontrol edip düzeltelim.')
        elif sn > 4:
            bulgu('uyari', 'Yavaş sayfa', f'{SITE}{p} {sn:.1f} sn sürdü', 'Görsel boyutlarına bakalım.')
    return sureler


# 2. Kırık bağlantı / görsel taraması (canlı sitede)
def kirik_tarama(sinir=1500):
    goruldu, kuyruk, kirik, kaynak, sayfa = set(), [SITE], [], {}, 0
    while kuyruk and len(goruldu) < sinir:
        u, _ = urldefrag(kuyruk.pop())
        if u in goruldu:
            continue
        goruldu.add(u)
        html_mi = u.endswith('/') or u.endswith('.html')
        kod, tur, govde, _ = getir(u, govde=html_mi)
        if kod != 200:
            kirik.append((u, kod, kaynak.get(u, '')))
            continue
        if 'text/html' in tur:
            sayfa += 1
            s = govde.decode('utf-8', 'replace')
            s = re.sub(r'<script[^>]*>.*?</script>', lambda m: m.group(0) if 'src=' in m.group(0)[:200] else '', s, flags=re.S)
            for m in re.finditer(r'(?:href|src)="([^"#][^"]*)"', s):
                h = m.group(1)
                if h.startswith(('mailto:', 'tel:', 'javascript:', 'data:', '//')) or '{' in h:
                    continue
                tam = urljoin(u, h if h.endswith('/') else h.split('?')[0])
                if urlparse(tam).netloc != ALAN or tam in goruldu:
                    continue
                kaynak.setdefault(tam, u)
                kuyruk.append(tam)
    for u, k, ks in kirik:
        bulgu('kritik' if u.endswith('/') else 'uyari', 'Kırık bağlantı',
              f'{u} → {k or "bağlantı yok"} (bağlantının olduğu sayfa: {ks})', 'Bağlantıyı düzeltelim ya da kaldıralım.')
    return {'sayfa': sayfa, 'adres': len(goruldu), 'kirik': len(kirik)}


# 3. Güvenlik sertifikası (https) ve alan adı süresi
def sertifika_ve_alan():
    sonuc = {}
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((ALAN, 443), timeout=15) as s:
            with ctx.wrap_socket(s, server_hostname=ALAN) as ss:
                bitis = datetime.datetime.strptime(ss.getpeercert()['notAfter'], '%b %d %H:%M:%S %Y %Z').date()
        kalan = (bitis - BUGUN).days
        sonuc['sertifikaBitis'] = bitis.isoformat()
        if kalan < 14:
            bulgu('kritik', 'Sertifika bitiyor', f'https sertifikası {kalan} gün sonra bitiyor ({bitis})', 'GitHub Pages ayarlarına bakalım.')
        elif kalan < 25:
            bulgu('uyari', 'Sertifika yenilenmedi', f'https sertifikası {kalan} gün sonra bitiyor; GitHub normalde 30 gün kala yeniler.', 'Birkaç gün içinde yenilenmezse bakalım.')
    except Exception as e:
        bulgu('kritik', 'Sertifika okunamadı', f'https bağlantısı kurulamadı: {e}', 'Siteyi kontrol edelim.')
    try:
        _, _, b, _ = getir(f'https://rdap.verisign.com/com/v1/domain/{ALAN}')
        ev = {e['eventAction']: e['eventDate'][:10] for e in json.loads(b).get('events', [])}
        bitis = datetime.date.fromisoformat(ev['expiration'])
        kalan = (bitis - BUGUN).days
        sonuc['alanAdiBitis'] = bitis.isoformat()
        if kalan < 60:
            bulgu('kritik' if kalan < 20 else 'uyari', 'Alan adı süresi', f'{ALAN} {kalan} gün sonra bitiyor ({bitis})', 'Türkticaret.net üzerinden yenileyin.')
    except Exception:
        bulgu('bilgi', 'Alan adı süresi okunamadı', 'Kayıt bilgisine bugün ulaşılamadı.', '')
    return sonuc


# 4. Döviz kuru güncel mi? (hafta içi 09:05–18:00 arası 30 dk'da bir güncellenir)
def kur_kontrol():
    kod, _, b, _ = getir(SITE + 'assets/data/kur.json')
    try:
        k = json.loads(b)
        z = datetime.datetime.fromisoformat(k['zaman']).replace(tzinfo=TR)
    except Exception:
        bulgu('kritik', 'Kur okunamadı', f'kur.json açılamadı ({kod}).', 'Kur botuna bakalım.')
        return {}
    # Son beklenen güncelleme: en yakın geçmiş iş günü saati
    beklenen = SIMDI
    if beklenen.weekday() >= 5 or beklenen.hour < 9 or (beklenen.hour == 9 and beklenen.minute < 35):
        beklenen = beklenen.replace(hour=17, minute=30)
        beklenen -= datetime.timedelta(days=1)
        while beklenen.weekday() >= 5:
            beklenen -= datetime.timedelta(days=1)
    elif beklenen.hour >= 18:
        beklenen = beklenen.replace(hour=17, minute=30)
    gecikme = (beklenen - z).total_seconds() / 3600
    if gecikme > 2:
        bulgu('uyari', 'Kur eski', f'Sitedeki kur {z:%d.%m %H:%M} tarihli; en az {gecikme:.0f} saattir güncellenmedi.',
              'Bilgisayar açık mıydı? Açıksa kur botunun günlüğüne bakalım.')
    return {'zaman': k['zaman'], 'USD': k.get('USD'), 'EUR': k.get('EUR')}


# 5. Tur verisi: yaklaşan / biten kalkışlar, eksik bilgi
def tur_kontrol():
    d = veri_oku()
    gruplar = {}
    for t in d['turlar']:
        if t.get('aktif') is False:
            continue
        gruplar.setdefault(t['ad'], []).append(t)
    ozet = {'tur': len(gruplar), 'kalkis': 0, 'yaklasan': []}
    for ad, ts in gruplar.items():
        gelecek = [t for t in ts if t.get('tekrar') or (t.get('baslangic') and t['baslangic'] >= BUGUN.isoformat())]
        ozet['kalkis'] += len(gelecek)
        acik = [t for t in gelecek if t.get('takvimDurum') == 'musait']
        if not gelecek and any(x.get('talepToplaniyor') for x in ts):
            bulgu('bilgi', 'Talep toplanıyor', f'"{ad}" turunun tarihi yok; sitede "talep toplanıyor" olarak gösteriliyor.', '')
        elif not gelecek:
            bulgu('uyari', 'Tarihi kalmayan tur', f'"{ad}" turunun ileri tarihli kalkışı yok; sitede tarihsiz görünüyor.', 'Yeni tarih ekleyelim ya da turu kapatalım.')
        elif not acik:
            bulgu('bilgi', 'Satışa açık tarih yok', f'"{ad}": ileri tarihlerin hepsi kapalı/sorunuz.', '')
        for t in gelecek:
            if t.get('baslangic') and t.get('takvimDurum') == 'musait':
                gun = (datetime.date.fromisoformat(t['baslangic']) - BUGUN).days
                if gun <= 10:
                    ozet['yaklasan'].append(f'{t["baslangic"]} {ad}')
                    bulgu('uyari', 'Yaklaşan kalkış hâlâ müsait', f'"{ad}" {t["baslangic"]} ({gun} gün kaldı) sitede "müsait" görünüyor.',
                          'Satış sürüyor mu? Sürmüyorsa "kapalı" yapalım.')
        for t in ts[:1]:
            f = (t.get('fiyatlar') or {}).get('yetiskin') or []
            if not f:
                bulgu('uyari', 'Fiyatsız tur', f'"{ad}" turunda yetişkin fiyatı yok.', '')
            if not t.get('program'):
                bulgu('uyari', 'Programsız tur', f'"{ad}" turunda gün gün program yok.', '')
    return ozet


# 6. Ölçüm ve talep formu ayarları yerinde mi?
def ayar_kontrol():
    s = veri_oku()['site']
    if not s.get('olcumKimligi'):
        bulgu('uyari', 'Ölçüm kapalı', 'Google Analytics kimliği boş; ziyaret ölçülmüyor.', '')
    if not s.get('talepAdresi'):
        bulgu('kritik', 'Talep formu adresi yok', 'Talepler panele düşmüyor.', '')
    else:
        kod, _, _, _ = getir(s['talepAdresi'], govde=False)
        if kod not in (200, 302, 405):
            bulgu('kritik', 'Talep kutusu cevap vermiyor', f'Google tablosuna yazan adres {kod or "bağlantı yok"} döndü.', 'Apps Script dağıtımına bakalım.')


def main():
    t0 = time.time()
    sonuc = {'zaman': SIMDI.strftime('%Y-%m-%dT%H:%M'), 'site': SITE}
    sonuc['sayfaSureleri'] = ana_sayfalar()
    sonuc['tarama'] = kirik_tarama()
    sonuc.update(sertifika_ve_alan())
    sonuc['kur'] = kur_kontrol()
    sonuc['turlar'] = tur_kontrol()
    ayar_kontrol()
    sira = {'kritik': 0, 'uyari': 1, 'bilgi': 2}
    sonuc['bulgular'] = sorted(bulgular, key=lambda b: sira[b['seviye']])
    sonuc['sayac'] = {k: sum(1 for b in bulgular if b['seviye'] == k) for k in sira}
    sonuc['durum'] = 'kritik' if sonuc['sayac']['kritik'] else ('uyari' if sonuc['sayac']['uyari'] else 'iyi')
    sonuc['sure'] = round(time.time() - t0)
    if '--json' in sys.argv:
        yol = sys.argv[sys.argv.index('--json') + 1]
        with open(yol, 'w', encoding='utf-8') as f:
            json.dump(sonuc, f, ensure_ascii=False, indent=1)
    c = sonuc['sayac']
    print(f"Durum: {sonuc['durum'].upper()} · kritik {c['kritik']} · uyarı {c['uyari']} · bilgi {c['bilgi']} · "
          f"{sonuc['tarama']['sayfa']} sayfa, {sonuc['tarama']['adres']} adres tarandı ({sonuc['sure']} sn)")
    for b in sonuc['bulgular']:
        print(f"  [{b['seviye']}] {b['konu']}: {b['mesaj']}")
    return 2 if c['kritik'] else 0


if __name__ == '__main__':
    sys.exit(main())
