"""Arama motorları için yapılandırılmış bilgi (SEO iş listesi 3. iş, 16.12.2026). Sayfada görünmez.

tur_ld: tur sayfasına schema.org TouristTrip. Yalnız sayfada zaten yazan bilgi kullanılır:
  - Fiyat ve tarih yalnız güncel turda yazılır (önceki dönem fiyatı sayfada da gizli).
  - Fiyat notları (örn. "20 kişi ve üzeri gruplar içindir") teklifin açıklamasına eklenir.
numarali_sss: "1. Soru?" biçimindeki h2 başlıkları ile altındaki cevaplar.
"""
import html
import json
import re


def _script(veri):
    return '<script type="application/ld+json">' + json.dumps(veri, ensure_ascii=False).replace('</', '<\\/') + '</script>'


def tur_ld(site, t, aktif, aciklama, asil_slug):
    alan = site['alanAdi'].rstrip('/') + '/'
    url = f'{alan}tur/{asil_slug}/'
    acente = {'@type': 'TravelAgency', 'name': 'Fas Tur', 'url': alan}
    d = {'@context': 'https://schema.org', '@type': 'TouristTrip', 'name': t['ad'], 'description': aciklama,
         'url': url, 'image': alan + t['gorsel'], 'provider': acente}
    if aktif and t.get('baslangic'):
        d['departureTime'] = t['baslangic']
        if t.get('bitis'):
            d['arrivalTime'] = t['bitis']
    gunler = [b['x'] for b in t.get('program') or [] if b['t'] == 'h' and re.match(r'\d+\. Gün', b['x'])]
    if gunler:
        d['itinerary'] = {'@type': 'ItemList', 'numberOfItems': len(gunler), 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': g} for i, g in enumerate(gunler, 1)]}
    f = t.get('fiyatlar') or {}
    if aktif and not t.get('fiyatOnceki') and f.get('yetiskin'):
        en = min(f['yetiskin'], key=lambda r: r['tutar'])
        tutar = en['tutar']
        kapali = t.get('takvimDurum') == 'kapali'
        d['offers'] = {'@type': 'Offer', 'url': url, 'price': int(tutar) if float(tutar).is_integer() else tutar,
                       'priceCurrency': {'TL': 'TRY'}.get(en['para'], en['para']),
                       'description': ' '.join([en['etiket'] + '.'] + [n.lstrip('* ') for n in f.get('notlar') or []]),
                       'seller': acente}
        if t.get('takvimDurum') in ('musait', 'kapali'):   # "sorunuz" ise yer durumu belirtilmez
            d['offers']['availability'] = 'https://schema.org/' + ('SoldOut' if kapali else 'InStock')
    return _script(d)


def yol_ld(site, adimlar):
    """Sayfa yolu (schema.org BreadcrumbList), sayfadaki 'Ana sayfa / Turlar / ...' satırının aynısı. adimlar: [(ad, yol)]."""
    alan = site['alanAdi'].rstrip('/') + '/'
    return _script({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': ad, 'item': alan + yol} for i, (ad, yol) in enumerate(adimlar, 1)]})


def liste_ld(site, ad, ogeler):
    """Sayfada listelenen turlar (schema.org ItemList). ogeler: [(tur adı, yol)], sayfadaki sırayla."""
    alan = site['alanAdi'].rstrip('/') + '/'
    return _script({'@context': 'https://schema.org', '@type': 'ItemList', 'name': ad, 'numberOfItems': len(ogeler), 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'name': n, 'url': alan + y} for i, (n, y) in enumerate(ogeler, 1)]})


def numarali_sss(govde):
    """[(soru, cevap)]; numaralı soru başlığı yoksa boş liste."""
    duz = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()
    parca = re.split(r'<h2[^>]*>\s*\d+\.\s*(.*?)</h2>', govde, flags=re.S)
    if len(parca) > 2:   # son sorudan sonra yazının kapanış paragrafı gelir; yalnız ilk paragraf cevaptır
        parca[-1] = parca[-1].split('</p>')[0]
    return [(duz(s), duz(c)) for s, c in zip(parca[1::2], parca[2::2]) if duz(s).endswith('?') and duz(c)]
