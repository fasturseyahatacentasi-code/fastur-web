"""Tur ve kategori sayfalarının arama başlıkları (SEO iş listesi 1. iş, 15.12.2026).

Yalnız <title> ve paylaşım başlığını üretir; sayfada görünen başlık (h1) değişmez.
Yıl ve gün sayısı veri.js'ten gelir, elle yazılmaz:
  - Yıl: turun kalkış tarihinden. Tarihi geçmiş ya da sabit tarihi olmayan turda yıl yazılmaz.
  - Gün: "gun" alanından. Kalkış-dönüş tarihleriyle tutmuyorsa yazılmaz (yanlış bilgi öne çıkmasın).
  - Şehirler: aşağıdaki seçimden; turun "guzergah" alanında geçmeyen şehir yazılmaz.
"""
import datetime
import re

# Tur adına göre başlıkta geçecek şehirler (en çok 3). Boş liste: ülkeler zaten tur adında.
# Listede olmayan turda güzergâhın ilk üç durağı kullanılır.
SEHIRLER = {
    "Fas'ın Renkleri": ['Kazablanka', 'Fes', 'Marakeş'],
    'Büyük Fas Turu': ['Kazablanka', 'Fes', 'Marakeş'],
    'Fas ve İspanya Endülüs Turu': ['Marakeş', 'Sevilla'],
    'Japonya & Güney Kore Turu': ['Tokyo', 'Kyoto', 'Seul'],
    'Büyük Mısır Turu (Nil Nehri Cruise Konaklamalı)': ['Kahire', 'Luxor', 'Hurgada'],
    'Hindistan Turu': ['Delhi', 'Agra', 'Jaipur'],
    'Ürdün Turu': ['Amman', 'Petra', 'Wadi Rum'],
    'Vietnam, Kamboçya, Laos, Tayland Turu': [],
    'Singapur, Malezya ve Bali Turu': [],
    'Bosna Hersek Turu': ['Saraybosna', 'Travnik', 'Mostar'],
    'Dubai ve Abu Dabi Turu': [],
    'Rusya Lapland Kuzey Işıkları Turu': ['Moskova', 'Murmansk'],
    'Büyük Orta Avrupa Turu': ['Viyana', 'Prag'],
    'Büyük Özbekistan Turu': ['Buhara', 'Semerkand', 'Taşkent'],
}

# Uzun adlı turlar: tur sayfasının başlığında şehir yazılmaz, 60 karakteri aşmasın (Hilal Hanım onayı 28.12.2026)
BASLIKTA_SEHIRSIZ = {'Tacikistan ve Özbekistan Turu', 'Rusya Lapland Kuzey Işıkları Turu'}


def gun_sayisi(t):
    """Gün sayısı; tarihlerle tutmuyorsa None."""
    g = t.get('gun')
    if not g:
        return None
    if t.get('baslangic') and t.get('bitis'):
        fark = datetime.date.fromisoformat(t['bitis']) - datetime.date.fromisoformat(t['baslangic'])
        # Programı "Buluşma" ile başlayan tur gece yarısından sonra uçar (örn. Dubai): buluşma akşamı gün sayılmaz
        prog = t.get('program') or []
        bulusma = bool(prog) and prog[0]['x'].strip() == 'Buluşma'
        if fark.days + 1 - int(g) not in ((0, 1) if bulusma else (0,)):
            return None
    return int(g)


def sehirler(t):
    rota = t.get('guzergah') or ''
    if t['ad'] in SEHIRLER:
        return [s for s in SEHIRLER[t['ad']] if s in rota]
    return [s.strip() for s in rota.split(',') if s.strip()][:3]


def _birlestir(ad, yil, gun, sehir):
    bas = f'{ad} {yil}' if yil else ad
    son = ' '.join(x for x in [gun, ', '.join(sehir)] if x)
    return f'{bas} · {son}' if son else bas


def tur_basligi(t, aktif):
    ad = re.sub(r'\s*\(.*?\)', '', t['ad']).strip()
    if not re.search(r'\bTuru?\b', ad):
        ad += ' Turu'
    yil = t['baslangic'][:4] if aktif and t.get('baslangic') else ''
    g = gun_sayisi(t)
    return _birlestir(ad, yil, f'{g} Gün' if g else '', [] if t['ad'] in BASLIKTA_SEHIRSIZ else sehirler(t))


def kategori_basligi(ad, turlar, aktif_mi):
    """Güncel turu olmayan kategoride yalnız 'X Turları' yazar."""
    if not re.search(r'\bTurlar[ıi]?$', ad):
        ad += ' Turları'
    ak = sorted((t for t in turlar if aktif_mi(t)), key=lambda t: t.get('baslangic') or '')
    if not ak:
        return ad
    yillar = sorted({t['baslangic'][:4] for t in ak if t.get('baslangic')})
    yil = yillar[0] if len(yillar) == 1 else (f'{yillar[0]}–{yillar[-1]}' if yillar else '')
    gunler = [gun_sayisi(t) for t in ak]
    if None in gunler:
        gun = ''
    else:
        gun = f'{min(gunler)} Gün' if min(gunler) == max(gunler) else f'{min(gunler)}–{max(gunler)} Gün'
    say = {}
    for t in {t['ad']: t for t in ak}.values():
        for s in sehirler(t):
            say[s] = say.get(s, 0) + 1
    sira = list(say)
    secilen = sorted(sira, key=lambda s: -say[s])[:3]          # en çok turda geçen üç şehir
    return _birlestir(ad, yil, gun, sorted(secilen, key=sira.index))
