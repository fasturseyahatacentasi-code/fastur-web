"""Kategori sayfası giriş metni + sık sorulanlar (SEO iş listesi 2. iş, 15.12.2026).

Metin: tasarim/kaynak/kategori-metin.json. Metindeki işaretler:
  {gun:Tur Adı}  turun veri.js'teki gün sayısı      {tur:Tur Adı}  tur adı, sıradaki tarihin sayfasına bağlantı
  {takvim:yazı}  tur takvimi bağlantısı              {talep:yazı}   talep formu bağlantısı
Turun güncel kaydı yoksa üretim durur (eski bilgi yayında kalmasın).
"""
import html
import json
import os
import re

DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kaynak', 'kategori-metin.json')
METINLER = json.load(open(DOSYA, encoding='utf-8'))


def _doldur(metin, turlar, aktif_mi, kok=None):
    """kok verilirse HTML (bağlantılı), verilmezse düz yazı döner."""
    def bul(ad):
        ak = sorted((t for t in turlar if t['ad'] == ad and aktif_mi(t)), key=lambda t: t.get('baslangic') or '')
        if not ak:   # tarihi olmayan, talep toplanan tur da geçerli (27.12.2026, Vietnam)
            ak = [t for t in turlar if t['ad'] == ad and t.get('talepToplaniyor')]
        if not ak:
            raise SystemExit(f'kategori-metin.json: "{ad}" adlı güncel tur yok; metni güncelleyin.')
        return ak[0]

    def yerine(m):
        tur, deger = m.group(1), html.unescape(m.group(2))
        if tur == 'gun':
            return str(bul(deger)['gun'])
        if kok is None:
            return deger
        yol = {'takvim': 'tur-takvimi/', 'talep': 'talep/'}.get(tur) or f'tur/{bul(deger)["slug"]}/'
        return f'<a href="{kok}{yol}">{html.escape(deger)}</a>'
    return re.sub(r'\{(gun|tur|takvim|talep):([^}]+)\}', yerine, html.escape(metin) if kok is not None else metin)


def seo_baslik(slug):
    """Google'da görünen başlık (isteğe bağlı "seoBaslik"); yoksa None."""
    return (METINLER.get(slug) or {}).get('seoBaslik')


def aciklama(slug, turlar, aktif_mi):
    """Arama sonucundaki açıklama; metni olmayan kategoride None."""
    m = METINLER.get(slug)
    return _doldur(m['aciklama'], turlar, aktif_mi) if m else None


def govde(slug, turlar, aktif_mi, kok):
    m = METINLER.get(slug)
    if not m:
        return ''
    d = lambda x: _doldur(x, turlar, aktif_mi, kok)
    giris = ''.join(f'<p>{d(p)}</p>' for p in m['giris'])
    sss = ''.join(f'<details{" open" if i == 0 else ""}><summary>{d(s)}</summary><div class="gun-ic"><p>{d(c)}</p></div></details>'
                  for i, (s, c) in enumerate(m['sss']))
    return (f'\n<section class="bolum"><div class="wrap" style="max-width:860px"><h2>{html.escape(m["baslik"])}</h2>{giris}'
            f'<div class="program" style="margin-top:36px"><h2>{html.escape(m["sssBaslik"])}</h2>{sss}</div></div></section>')


def yapisal(slug, turlar, aktif_mi):
    """Sayfada görünen soru-cevapların aynısı (schema.org FAQPage)."""
    m = METINLER.get(slug)
    if not m:
        return ''
    d = lambda x: _doldur(x, turlar, aktif_mi)
    veri = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': d(s), 'acceptedAnswer': {'@type': 'Answer', 'text': d(c)}} for s, c in m['sss']]}
    return '<script type="application/ld+json">' + json.dumps(veri, ensure_ascii=False).replace('</', '<\\/') + '</script>'
