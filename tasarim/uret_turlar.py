#!/usr/bin/env python3
"""
FAS TUR — tur sayfası üretici (yalnız Python standart kütüphanesi, kurulum gerekmez)

NE YAPAR
  docs/assets/js/veri.js dosyasındaki tur verisinden şunları ÜRETİR (üzerine yazar):
    docs/turlar/index.html            tüm turlar (filtreli)
    docs/turlar/<kategori>/index.html kategori sayfaları
    docs/tur/<tur-adi-id>/index.html  her tur için ayrı sayfa (arama motorları için)
    docs/assets/js/ozet.js            her sayfanın kullandığı hafif özet (menü, iletişim bilgisi, yaklaşan turlar)
    docs/assets/js/eski-adresler.js   eski site adreslerini yeni adrese yönlendirir (404 sayfası kullanır)
    docs/sitemap.xml                  site haritası

NE ZAMAN ÇALIŞTIRILIR
  veri.js içinde bir şey değişince (tur ekle/çıkar, tarih, fiyat, telefon, WhatsApp...).

NASIL ÇALIŞTIRILIR  (depo klasöründe, terminalde)
  Windows:  py tasarim\\uret_turlar.py        (olmazsa:  python tasarim\\uret_turlar.py)
  Mac:      python3 tasarim/uret_turlar.py

DOKUNMAZ: ana sayfa, hakkımızda, haberler, iletişim, talep formu, hukuki sayfalar (bunlar elle düzenlenen HTML'dir).
"""
import json, os, re, sys, html, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from basliklar import tur_basligi, kategori_basligi   # arama başlıkları: yıl + gün + şehirler (15.12.2026)
import yapisal                                        # TouristTrip işaretlemesi (16.12.2026)
import kategori_metin                                 # kategori giriş metni + SSS (kaynak/kategori-metin.json)
import ihtiyac                                        # ihtiyaca göre tur sayfaları (kaynak/ihtiyac-sayfalari.json, 25.12.2026)

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'docs'))
BUGUN = datetime.date.today().isoformat()


# ---------------------------------------------------------------- veri
def veri_oku():
    p = os.path.join(KOK, 'assets', 'js', 'veri.js')
    s = open(p, encoding='utf-8').read()
    i = s.index('window.FT')
    i = s.index('{', i)
    j = s.rindex('}')
    try:
        return json.loads(s[i:j + 1])
    except json.JSONDecodeError as e:
        sys.exit(f'veri.js okunamadı (JSON hatası): {e}\n'
                 'İpucu: veri.js içinde yorum satırı (//), sondaki fazladan virgül ve tek tırnak OLMAMALI.')


def e(x):
    return html.escape(str(x), quote=True)


def tarih_tr(iso):
    try:
        y, m, d = iso.split('-')
        return f'{d}.{m}.{y}'
    except Exception:
        return ''


SEMBOL = {'USD': '$', 'EUR': '€', 'TL': '₺'}


def para_tr(t, para):
    if float(t).is_integer():
        s = f'{int(t):,}'.replace(',', '.')
    else:
        s = f'{t:,.2f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    return f'{SEMBOL.get(para, para + " ")}{s}'


def aktif_mi(t):
    # Hilal Hanım 14.11.2026: tarihli tur kalkış günü geçince güncel sayılmaz (kalkış günü dahil güncel); haftalık turlar bitişe bakar
    if t.get('baslangic'):
        return bool(t.get('aktif')) and t['baslangic'] >= BUGUN
    return bool(t.get('aktif')) and (t.get('bitis') or '9999') >= BUGUN


def en_dusuk_fiyat(t):
    f = (t.get('fiyatlar') or {}).get('yetiskin') or []
    if not f:
        return None
    m = min(f, key=lambda r: r['tutar'])
    return para_tr(m['tutar'], m['para'])


def en_dusuk_ham(t):   # 19.11.2026 TL karşılığı için sayı ve para birimi
    f = (t.get('fiyatlar') or {}).get('yetiskin') or []
    if not f:
        return None, ''
    m = min(f, key=lambda r: r['tutar'])
    return m['tutar'], m['para']


def yol(kok, p):
    return kok + p


# ---------------------------------------------------------------- sayfa kabuğu
# tek zemin: koyu dünya haritası her sayfada sabit arka plan (Hilal Hanım 15.11.2026)
HARITA_ZEMIN = ('<script defer src="{k}assets/img/harita/harita-veri.js"></script>' + chr(10) +
                '<script defer src="{k}assets/js/harita.js"></script>' + chr(10))


# ---------------------------------------------------------------- ham HTML (06.12.2026, satış iyileştirmesi 1)
# Botlar ve JS'siz okuyucular da görsün diye JS'in çizdiği bölümler üretimde ham HTML'e yazılır.
# Görünüm aynıdır; sayfa açılınca site.js / takvim.js aynısını yeniden çizer (kalkışı geçen tur tarayıcıda düşer).
AYLAR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']


def yaklasan_satirlar(V, kok):
    """site.js 'yaklaşan turlar' ile aynı: güncel turlar, kalkışa göre, en çok 8."""
    liste = sorted([t for t in V['turlar'] if aktif_mi(t)], key=lambda t: t.get('baslangic') or '')[:8]
    h = []
    for t in liste:
        if t.get('baslangic'):
            y, m, d = t['baslangic'].split('-')
            ttar = f'{int(d)}<small>{AYLAR[int(m) - 1]} {y}</small>'
        else:
            ttar = f'<span aria-hidden="true">↻</span><small>{e(t.get("tekrar") or "Tarih için sorun")}</small>'
        alt = (f'{t["gun"]} gün · ' if t.get('gun') else '') + e(t.get('guzergah') or '')
        # 06.12.2026 (Hilal Hanım): satışa kapanan tarih kalkışa kadar listede kalır, Talep yerine "Satışa kapandı" yazar
        kapali = (t.get('takvimTarihDurum') or {}).get(t.get('baslangic') or '', t.get('takvimDurum')) == 'kapali'
        sag = ('<span class="tk-durum tk-kapali">Satışa kapandı</span>' if kapali
               else f'<a class="btn btn-ana btn-kucuk" href="{kok}talep/?tur={e(t["slug"])}">Talep</a>')
        h.append(f'<div class="takvim-satir"><div class="takvim-tarih">{ttar}</div>'
                 f'<a class="takvim-ad" href="{kok}tur/{e(t["slug"])}/">{e(t["ad"])}<small>{alt}</small></a>'
                 f'{sag}</div>')
    return ''.join(h)


def ana_sayfa_yaklasan(V):
    """docs/index.html içindeki <!--yaklasan--> … <!--/yaklasan--> arasını günceller (build_static işaretleri koyar)."""
    p = os.path.join(KOK, 'index.html')
    if not os.path.exists(p):
        return
    s = open(p, encoding='utf-8').read()
    m = re.search(r'<!--yaklasan-->(.*?)<!--/yaklasan-->', s, re.S)
    if not m:
        return
    rows = yaklasan_satirlar(V, '')
    blok = m.group(1)
    blok = re.sub(r'<div class="takvim[^"]*" data-yaklasan>.*?</div>(?=\s*<div class="yakinda)',
                  lambda _: f'<div class="takvim{"" if rows else " gizli"}" data-yaklasan>{rows}</div>', blok, count=1, flags=re.S)
    blok = re.sub(r'<div class="yakinda[^"]*" data-yakinda>', f'<div class="yakinda{" gizli" if rows else ""}" data-yakinda>', blok, count=1)
    yeni = s[:m.start(1)] + blok + s[m.end(1):]
    if yeni != s:
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(yeni)


TAKVIM_DURUM = {'musait': ('Müsait', 'tk-musait'), 'yakin': ('Müsaitliği sorunuz', 'tk-sorunuz'), 'kapali': ('Satışa kapandı', 'tk-kapali'), 'sorunuz': ('Sorunuz', 'tk-sorunuz')}
GUN_NO = [('cumartesi', 5), ('carsamba', 2), ('çarşamba', 2), ('persembe', 3), ('perşembe', 3), ('pazartesi', 0), ('sali', 1), ('salı', 1), ('cuma', 4), ('pazar', 6)]   # Python: pazartesi=0


def takvim_govde(V, kok):
    """takvim.js ile aynı satırlar (filtresiz)."""
    bugun = datetime.date.fromisoformat(BUGUN)
    yakin = (bugun + datetime.timedelta(days=14)).isoformat()
    satirlar = []
    for t in V['turlar']:
        if not t.get('aktif'):
            continue
        d = t.get('takvimDurum') if t.get('takvimDurum') in TAKVIM_DURUM else 'sorunuz'
        td = t.get('takvimTarihDurum') or {}
        def ekle(g, b):
            du = td.get(g) if td.get(g) in TAKVIM_DURUM else d
            if du == 'musait' and g <= yakin:   # 23.12.2026 (Hilal Hanım): kalkışa 14 gün kala "Müsaitliği sorunuz"
                du = 'yakin'
            satirlar.append((g, b, t, du))
        if t.get('baslangic'):
            if t['baslangic'] >= BUGUN:
                ekle(t['baslangic'], t.get('bitis') or '')
            continue
        if t.get('tekrar') and re.search('hafta', t['tekrar'], re.I):
            low = t['tekrar'].replace('I', 'ı').replace('İ', 'i').lower()
            gn = next((n for a, n in GUN_NO if a in low), None)
            if gn is None:
                continue
            x = bugun + datetime.timedelta(days=(gn - bugun.weekday()) % 7)
            for n in range(12):
                y = x + datetime.timedelta(days=7 * n)
                ekle(y.isoformat(), (y + datetime.timedelta(days=max(0, int(t.get('gun') or 1) - 1))).isoformat())
    satirlar.sort(key=lambda r: (r[0], r[2]['ad']))
    if not satirlar:
        return '<tr><td colspan="8" class="tk-bos">Yeni dönem tarihleri yakında. Güncel kalkışlar için bize WhatsApp\'tan ya da telefonla ulaşın.</td></tr>'

    def tr_(s):
        y, m, g = s.split('-'); return f'{int(g)} {AYLAR[int(m) - 1]} {y}'

    def sure(g):
        g = int(g or 0); return (f'{g - 1} Gece ' if g > 1 else '') + f'{g} Gün' if g else '—'
    h, ay = [], ''
    for g, b, t, du in satirlar:
        if g[:7] != ay:
            ay = g[:7]; h.append(f'<tr class="tk-ay"><th colspan="8" scope="rowgroup">{AYLAR[int(g[5:7]) - 1]} {g[:4]}</th></tr>')
        fy = None if t.get('fiyatOnceki') else en_dusuk_fiyat(t)
        ham = None if t.get('fiyatOnceki') else en_dusuk_ham(t)
        tl = f' data-tl="{ham[0]}|{e(ham[1])}"' if ham and ham[0] else ''
        u = f'{kok}tur/{e(t["slug"])}/'
        h.append(f'<tr class="tk-satir"><td class="tk-gorsel"><a href="{u}" tabindex="-1" aria-hidden="true"><img src="{kok}{e(t.get("gorsel") or "")}" alt="" loading="lazy" width="96" height="64"></a></td>'
                 f'<td data-e="Gidiş">{tr_(g)}</td><td data-e="Dönüş">{tr_(b) if b else "—"}</td>'
                 f'<td data-e="Tur" class="tk-ad"><a href="{u}">{e(t["ad"])}</a></td><td data-e="Süre">{sure(t.get("gun"))}</td>'
                 f'<td data-e="Fiyat" class="tk-fiyat"{tl}>{(e(fy) + "<small>&#39;dan</small>") if fy else "Sorunuz"}</td>'
                 f'<td data-e="Durum"><span class="tk-durum {TAKVIM_DURUM[du][1]}">{TAKVIM_DURUM[du][0]}</span></td>'
                 f'<td class="tk-git"><a class="btn btn-hat btn-kucuk" href="{u}">Tur detayı</a></td></tr>')
    return ''.join(h)


def alt_bilgi_ham(V, kok):
    """site.js alt bilgiyi sayfa açılınca çizer; bu sade sürüm yalnız ham HTML'de durur (iletişim + TÜRSAB)."""
    S = V['site']
    ts = S.get('tursab') if S.get('tursab') and S.get('tursab') != '[?]' else ''
    satir = [f'<a class="ab-satir" href="tel:{e(S["telefon"])}"><b>Telefon</b><span>{e(S["telefonGoster"])}</span></a>',
             f'<a class="ab-satir" href="https://wa.me/{e(S["whatsapp"])}" target="_blank" rel="noopener"><b>WhatsApp</b><span>{e(S["telefonGoster"])}</span></a>']
    if S.get('whatsapp2'):
        satir.append(f'<a class="ab-satir" href="https://wa.me/{e(S["whatsapp2"])}" target="_blank" rel="noopener"><b>WhatsApp</b><span>{e(S["telefon2Goster"])}</span></a>')
    satir.append(f'<a class="ab-satir" href="mailto:{e(S["eposta"])}"><b>E-posta</b><span>{e(S["eposta"])}</span></a>')
    return (f'<footer class="alt-bilgi"><div class="wrap"><div class="izgara"><div><p>Fas Tur Seyahat Acentesi · {e(S["adres"])}</p></div>'
            f'<div><h4>Yardıma mı ihtiyacınız var?</h4>{"".join(satir)}<div style="padding:3px 0">{e(S.get("calisma") or "")}</div></div></div>'
            f'<div class="alt-son">{("<span>A Grubu TÜRSAB belgeli seyahat acentası · Belge No " + e(ts) + "</span>") if ts else ""}<span>© Fas Tur</span></div></div></footer>')


_OG_BOYUT = {}
def _resim_olcu(yol):
    """JPEG/PNG/WEBP türü ve ölçüsü, kütüphanesiz. Döner: (mime, genişlik, yükseklik); tanınmazsa hata."""
    import struct
    b = open(yol, 'rb').read()
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        w, h = struct.unpack('>II', b[16:24])
        return 'image/png', w, h
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        if b[12:16] == b'VP8X':
            return 'image/webp', 1 + int.from_bytes(b[24:27], 'little'), 1 + int.from_bytes(b[27:30], 'little')
        if b[12:16] == b'VP8 ':
            w, h = struct.unpack('<HH', b[26:30])
            return 'image/webp', w & 0x3fff, h & 0x3fff
        if b[12:16] == b'VP8L':
            v = int.from_bytes(b[21:25], 'little')
            return 'image/webp', (v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1
    if b[:2] == b'\xff\xd8':
        i = 2
        while i < len(b):
            while b[i] == 0xff:
                i += 1
            m = b[i]; i += 1
            if m in (0xd8, 0x01) or 0xd0 <= m <= 0xd7:
                continue
            n = struct.unpack('>H', b[i:i + 2])[0]
            if m in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
                h, w = struct.unpack('>HH', b[i + 3:i + 7])
                return 'image/jpeg', w, h
            i += n
    raise ValueError('tanınmayan resim')


def og_boyut_etiketi(rel):
    """21.12.2026 (Hilal Hanım onayı): WhatsApp/Instagram bağlantı önizlemesi net çıksın diye paylaşım görselinin
    tür ve boyut etiketleri. Görsel okunamazsa boş döner (sayfa yine üretilir)."""
    if rel not in _OG_BOYUT:
        ek = ''
        try:
            from PIL import Image
            with Image.open(os.path.join(KOK, rel)) as im:
                w, h = im.size
                tur = {'JPEG': 'image/jpeg', 'PNG': 'image/png', 'WEBP': 'image/webp'}.get(im.format, '')
            ek = (f'\n<meta property="og:image:type" content="{tur}">' if tur else '') + \
                 f'\n<meta property="og:image:width" content="{w}">\n<meta property="og:image:height" content="{h}">'
        except Exception:
            ek = ''
        if not ek:   # PIL yüklenemezse (27.12.2026: Windows uygulama denetimi PIL DLL'ini engelledi) kütüphanesiz oku
            try:
                tur, w, h = _resim_olcu(os.path.join(KOK, rel))
                ek = f'\n<meta property="og:image:type" content="{tur}">\n<meta property="og:image:width" content="{w}">\n<meta property="og:image:height" content="{h}">'
            except Exception:
                ek = ''
        _OG_BOYUT[rel] = ek
    return _OG_BOYUT[rel]


def kabuk(V, baslik, aciklama, kok, yol_canonical, govde, sayfa='', ek_head='', noindex=False, og_gorsel=None, ek_script=''):
    S = V['site']
    alan = S['alanAdi'].rstrip('/') + '/'
    can = alan + yol_canonical
    og_rel = og_gorsel or 'assets/img/genel/fastur-paylasim-fes.jpg'
    og = alan + og_rel
    og_ek = og_boyut_etiketi(og_rel)
    tam_baslik = baslik if (baslik.endswith('Fas Tur') or baslik.startswith('Fas Tur Seyahat Acentesi')) else f'{baslik} | Fas Tur'
    return f'''<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noai, noimageai, noimageindex"><!-- 🔒 görsel/Okay koruması (Hilal Hanım 13.11.2026); yalnız onun açık talimatıyla kaldırılır -->
<meta name="google-site-verification" content="QKkzhw4heKZkrJXOIo4LE-Le7b59ULu16LrXUyww87M"><!-- Google Search Console doğrulaması (06.12.2026); silinirse doğrulama düşer -->
<meta name="color-scheme" content="dark light"><style>html{{background:#070b24}}html[data-mod="gunduz"]{{background:#b6dcf6}}</style><!-- Samsung/Android açılış titremesi: zorla karanlık mod ve beyaz ilk kare olmasın (13.11.2026) -->
<title>{e(tam_baslik)}</title>
<meta name="description" content="{e(aciklama)}">
<link rel="canonical" href="{e(can)}">
{'<meta name="robots" content="noindex, follow">' if noindex else ''}
<meta property="og:type" content="website">
<meta property="og:locale" content="tr_TR">
<meta property="og:site_name" content="Fas Tur">
<meta property="og:title" content="{e(tam_baslik)}">
<meta property="og:description" content="{e(aciklama)}">
<meta property="og:image" content="{e(og)}">
<meta property="og:url" content="{e(can)}">{og_ek}
<meta name="theme-color" content="#12385a">
<script>/* tek zemin, hep gece (Hilal Hanım 15.11.2026: gece/gündüz kafa karıştırıyor) */document.documentElement.setAttribute('data-mod','gece');if(!/[?&]zemin=eski/.test(location.search)){{document.documentElement.setAttribute('data-zemin','tek');document.documentElement.classList.add('video-zemin')}}try{{localStorage.removeItem('ft_mod');localStorage.removeItem('ft_zemin')}}catch(e){{}}</script>
<link rel="icon" href="{kok}assets/img/genel/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{kok}manifest.webmanifest">
<link rel="apple-touch-icon" href="{kok}assets/img/pwa/apple-touch-180.png">
<link rel="stylesheet" href="{kok}assets/fonts/fontlar.css">
<link rel="stylesheet" href="{kok}assets/css/site.css">
{ek_head}
</head>
<body data-kok="{kok}" data-sayfa="{e(sayfa)}">
<a class="atla" href="#icerik">İçeriğe geç</a>
<div id="ust"></div>
<noscript><p class="wrap" style="padding:12px 0"><a href="{kok}">Ana sayfa</a> · <a href="{kok}turlar/">Turlar</a> · <a href="{kok}hakkimizda/">Hakkımızda</a> · <a href="{kok}haberler/">Haberler</a> · <a href="{kok}iletisim/">İletişim</a> · <a href="{kok}tur-bul/">Bana Uygun Turu Bul</a>{'' if gizli_kat(V) else ' · <a href="' + kok + 'umre-rehberi/">Umre rehberi</a>'} · <a href="{kok}talep/">Bilgi / Rezervasyon Talebi</a></p></noscript>
<main id="icerik">
{govde}
</main>
<div id="alt">{alt_bilgi_ham(V, kok)}</div>
<script src="{kok}assets/js/ozet.js"></script>
{ek_script}{'' if 'assets/js/harita.js' in ek_script else HARITA_ZEMIN.format(k=kok)}<script src="{kok}assets/js/site.js"></script><script defer src="{kok}assets/js/kur.js"></script>
<script src="{kok}assets/js/zemin.js"></script>
<script src="{kok}assets/js/pano.js"></script>
<script src="{kok}assets/js/muzik.js"></script>
<script src="{kok}assets/js/katman.js"></script>
<script defer src="{kok}assets/js/derinlik.js"></script>
<script src="{kok}assets/js/dil.js"></script>
<script src="{kok}assets/js/pwa.js"></script>
</body>
</html>
'''


# Kategori başlığının arka sahne görseli (derinlik.js; yalnız sitede zaten olan firma görselleri)
KAT_ARKA = {'fas': 'hero-fas.jpg', 'avrupa': 'hero-avrupa.jpg', 'orta-avrupa': 'hero-avrupa.jpg', 'orta-ve-uzak-asya': 'hero-asya.jpg', 'rusya': 'hero-rusya.jpg',
            'ekonomik-umre-turlari': 'bolge-umre.jpg', 'yurume-mesafeli-umre-turlari': 'bolge-umre.jpg', '5-yildizli-umre-turlari': 'bolge-umre.jpg', 'hac': 'bolge-umre.jpg',
            'yurtici-turlar': 'bolge-yurtici.jpg', 'afrika': 'bolge-afrika.jpg'}


TAKVIM_HTML = '''<section class="bolum takvim-bolum"><div class="wrap" data-takvim>
<form class="tk-filtre kutu" onsubmit="return false" aria-label="Takvim filtreleri">
<label for="tk-tur">Tur adı<select id="tk-tur"><option value="">Tüm turlar</option></select></label>
<label for="tk-sure">Süre<select id="tk-sure"><option value="">Tüm süreler</option></select></label>
<label for="tk-durum">Durum<select id="tk-durum"><option value="">Tüm durumlar</option></select></label>
<button type="button" class="btn btn-hat" data-takvim-temizle>Filtreleri temizle</button>
</form>
<div class="tk-tablo-kap"><table class="tk-tablo"><thead><tr><th scope="col" class="tk-gorsel-bas">Görsel</th><th scope="col">Gidiş</th><th scope="col">Dönüş</th><th scope="col">Tur adı</th><th scope="col">Süre</th><th scope="col">Fiyat</th><th scope="col">Durum</th><th scope="col">Tur detayı</th></tr></thead>
<tbody data-takvim-govde><tr><td colspan="7" class="tk-bos">Takvim yükleniyor…</td></tr></tbody></table></div>
<div class="tk-ust" style="margin-top:16px"><span data-takvim-say></span><span class="kur-not" data-kur-not hidden></span><span class="tk-not">Fiyatlar kişi başı başlangıç fiyatıdır; tarih, fiyat ve yer durumu değişebilir. Yer durumu için bize ulaşın.</span></div>
<noscript><p>Takvimi görmek için tarayıcınızda JavaScript açık olmalı. <a href="../turlar/">Tüm turlar</a></p></noscript>
</div></section>'''


def gizli_kat(V):
    """Umre şimdilik yapılmıyor (Hilal Hanım 13.11.2026): veri.js site.umreGoster false iken 'Hac ve Umre' grubu gizlenir.
    Sayfalar silinmez (noindex), menü/arama/sitemap'te görünmez. Geri açmak: umreGoster true + iki üretici."""
    if V['site'].get('umreGoster', True):
        return set()
    return {k['slug'] for k in V['kategoriler'] if k.get('grup') == 'Hac ve Umre'}


def gorunur_kat(V):
    g = gizli_kat(V)
    return [k for k in V['kategoriler'] if k['slug'] not in g]


def sayfa_ust(baslik, ozet, kirintilar, kok, arka=''):
    k = f'<a href="{kok}">Ana sayfa</a>'
    for ad, href in kirintilar:
        k += f'<span>/</span>' + (f'<a href="{href}">{e(ad)}</a>' if href else e(ad))
    da = f' data-arka="assets/img/genel/{e(arka)}"' if arka else ''
    return f'''<section class="sayfa-ust" data-durak data-giris{da}><div class="wrap">
<nav class="kirinti" aria-label="Sayfa yolu">{k}</nav>
<h1>{e(baslik)}</h1>
{f'<p>{e(ozet)}</p>' if ozet else ''}
</div></section>'''


# ---------------------------------------------------------------- tur kartı
def tur_karti(t, kat_ad, kok):
    aktif = aktif_mi(t)
    f = en_dusuk_fiyat(t)
    tarih = ''
    if t.get('baslangic'):
        tarih = tarih_tr(t['baslangic']) + (' – ' + tarih_tr(t['bitis']) if t.get('bitis') else '')
    elif t.get('tekrar'):                      # düzenli kalkış (örn. "Her hafta perşembe"): sabit tarih yok
        tarih = t['tekrar']
    rozet = '<span class="arsiv canli">Güncel</span>' if aktif else ('<span class="arsiv canli">Talep toplanıyor</span>' if t.get('talepToplaniyor') else '<span class="arsiv">Önceki dönem</span>')
    if aktif and f and not t.get('fiyatOnceki'):   # fiyatOnceki: tur güncel ama fiyat eski dönemden; kartta gösterilmez
        _tt, _tp = en_dusuk_ham(t)
        fiyat = f'<div class="fiyat" data-tl="{_tt}|{e(_tp)}"><small>kişi başı</small>{e(f)}&#039;dan</div>'
    elif t.get('talepToplaniyor'):   # 14.12.2026 Hilal Hanım: tarihi olmayan turda talep toplama
        fiyat = '<div class="fiyat"><small>Yeni dönem için</small>tarih isteği bırakın</div>'
    else:
        fiyat = '<div class="fiyat"><small>Güncel tarih ve fiyat</small>için arayın</div>'
    rota = f'<div class="rota">{e(t["guzergah"])}</div>' if t.get('guzergah') else ''
    gun = f'<span>{t["gun"]} gün</span>' if t.get('gun') else ''
    vize = f'<span>{e(t["vize"])}</span>' if t.get('vize') else ''
    return f'''<article class="kart" data-ad="{e((t['ad'] + ' ' + (t.get('guzergah') or '')).lower())}" data-kat="{e(' '.join(tur_katlari(t)))}" data-vize="{e((t.get('vize') or '').lower())}" data-gun="{t.get('gun') or 0}" data-aktif="{1 if aktif else 0}" data-tarih="{e(t.get('baslangic') or '')}">
<div class="gorsel"><img src="{kok}{e(t['gorsel'])}" alt="{e(t['ad'])}" loading="lazy" width="440" height="275"><span class="serit-etiket">{e(kat_ad)}</span>{rozet}</div>
<div class="ic">
<h3><a href="{kok}tur/{e(t['slug'])}/">{e(t['ad'])}</a></h3>
<div class="meta">{f'<span>{tarih}</span>' if tarih else ''}{gun}{vize}</div>
{rota}
<div class="alt">{fiyat}<span class="git">İncele →</span></div>
</div></article>'''


# ---------------------------------------------------------------- turlar listesi / kategori
# Üst / komşu kategoriler (Hilal Hanım onayı 28.12.2026, SEO): turun ülke kategorisi kıta sayfasında da listelenir.
# Yalnız kategori SAYFASINI doldurur; menü ve ana sayfa turun kendi "kategori" alanına bakar, değişmez.
UST_KATEGORI = {
    'fas': ['afrika'], 'misir': ['afrika'], 'dubai': ['orta-dogu'], 'urdun': ['orta-dogu'],
    'bosna-hersek': ['avrupa', 'balkan'], 'orta-avrupa': ['avrupa'],
    'vietnam': ['orta-ve-uzak-asya'], 'hindistan': ['orta-ve-uzak-asya'], 'japonya': ['orta-ve-uzak-asya'],
    'malezya': ['orta-ve-uzak-asya'], 'ozbekistan': ['orta-ve-uzak-asya'],
}
# Çok ülkeli turlar: tur adına göre, programda gerçekten gidilen ülkeler
AD_KATEGORI = {
    'Fas ve İspanya Endülüs Turu': ['ispanya'],
    'Japonya & Güney Kore Turu': ['guney-kore'],
    'Singapur, Malezya ve Bali Turu': ['bali'],
}


def tur_katlari(t):
    """Turun listelendiği bütün kategoriler; ilki kendi kategorisi."""
    return list(dict.fromkeys([t['kategori']] + (t.get('ekKategoriler') or []) + UST_KATEGORI.get(t['kategori'], []) + AD_KATEGORI.get(t['ad'], [])))


def kat_turlari(V, slug):
    return [t for t in V['turlar'] if slug in tur_katlari(t)]


def yakin_sira(turlar):
    """18.11.2026 Hilal Hanım: tarihi yakın olan önce. Güncel turlar yakından uzağa, geçmiş (önceki dönem) programlar en sonda, en yeniden eskiye."""
    ak = sorted([t for t in turlar if aktif_mi(t)], key=lambda t: t.get('baslangic') or '')
    gc = sorted([t for t in turlar if not aktif_mi(t)], key=lambda t: t.get('baslangic') or '', reverse=True)
    return ak + gc


def liste_govde(V, turlar, kok, kategori=None):
    kats = {k['slug']: k['ad'] for k in V['kategoriler']}
    sirali = yakin_sira(turlar)
    kartlar = '\n'.join(tur_karti(t, kats.get(t['kategori'], ''), kok) for t in sirali)
    secenek = ''.join(f'<option value="{e(k["slug"])}"{" selected" if kategori == k["slug"] else ""}>{e(k["ad"])}</option>' for k in gorunur_kat(V)
                      if any(t['kategori'] == k['slug'] for t in V['turlar']) or kategori == k['slug'])   # turu olmayan başlık listelenmez (14.11.2026)
    aktif_say = sum(1 for t in turlar if aktif_mi(t))
    if aktif_say == 0:
        bilgi = ('<div class="not-kutu"><strong>Yeni dönem tarihleri için bizi arayın.</strong> '
                 'Aşağıdaki turlar önceki dönemde yayınlanan programlardır; rota ve program fikri vermek için burada tutulur. '
                 'Güncel tarih, fiyat ve kontenjan bilgisi için '
                 f'<a href="{kok}talep/">talep formunu</a> doldurabilir, WhatsApp veya telefonla ulaşabilirsiniz.</div>')
    else:
        bilgi = ''
    bos = '<div class="bos gizli" data-bos><strong>Bu filtrelere uyan tur bulunamadı.</strong><br>Filtreleri temizleyin ya da bize yazın, size uygun programı birlikte bulalım.</div>'
    return f'''<div class="wrap">
{bilgi}
<div class="liste-duzen" data-liste>
<aside class="filtre" aria-label="Turları filtrele">
<h2>Turları filtrele</h2>
<form data-filtre onsubmit="return false">
<div class="alan"><label for="f-q">Ara</label><input id="f-q" name="q" type="search" placeholder="Tur adı veya şehir"></div>
<div class="alan"><label for="f-k">Kategori</label><select id="f-k" name="k"><option value="">Hepsi</option>{secenek}</select></div>
<div class="alan"><label for="f-v">Vize</label><select id="f-v" name="v"><option value="">Fark etmez</option><option value="vizeli">Vizeli</option><option value="vizesiz">Vizesiz</option></select></div>
<div class="alan"><label for="f-g">Süre</label><select id="f-g" name="g"><option value="">Fark etmez</option><option value="1-5">5 güne kadar</option><option value="6-9">6 – 9 gün</option><option value="10-15">10 – 15 gün</option><option value="16-99">16 gün ve üzeri</option></select></div>
<div class="alan onay"><input id="f-a" name="a" type="checkbox"><label for="f-a" style="margin:0;font-weight:600">Yalnız güncel turlar</label></div>
<div class="alan"><label for="f-s">Sırala</label><select id="f-s" name="s"><option value="yakin">Tarih: yakın olan önce</option><option value="yeni">Tarih: yeniden eskiye</option><option value="eski">Tarih: eskiden yeniye</option><option value="gun">Gün sayısı: çoktan aza</option><option value="ad">Ad (A-Z)</option></select></div>
<button type="reset" class="btn btn-hat btn-kucuk btn-blok" data-temizle>Filtreleri temizle</button>
</form>
</aside>
<div>
<div class="izgara g3" data-kartlar>
{kartlar}
</div>
{bos}
<p style="text-align:center;margin-top:24px"><button class="btn btn-hat gizli" type="button" data-daha>Daha fazla göster</button></p>
<div class="sonuc-bilgi" style="margin-top:18px"><strong data-sayi>{len(sirali)} tur</strong><span>Kartlara tıklayarak programı ve fiyat bilgisini görün.</span></div><p class="kur-not" data-kur-not hidden></p>
</div>
</div>
</div>
<div style="height:48px"></div>'''


# ---------------------------------------------------------------- Fas sahnesi (Hilal Hanım 15.11.2026)
# Fas sayfasında turlar solda alt alta, cellabalı Okay sağda; zemin Hilal Hanım'ın avlu görseli (R11/R12).
# Görsel /assets/img/karakter/ altında (robots.txt kapalı, GÖRSEL KORUMA geçerli).
def fas_sahne(V, turlar, kok, kat):
    sirali = yakin_sira(turlar)
    satirlar = []
    for t in sirali:
        aktif = aktif_mi(t)
        f = en_dusuk_fiyat(t)
        if t.get('baslangic'):
            tarih = tarih_tr(t['baslangic'])
        else:
            tarih = t.get('tekrar') or ''
        bilgi = ' · '.join(x for x in [f'{t["gun"]} gün' if t.get('gun') else '', e(tarih)] if x)
        if aktif and f and not t.get('fiyatOnceki'):
            bilgi += f' · <span class="f">{e(f)}&#039;dan</span>'
        elif not aktif:
            bilgi += ' · <span class="f">' + ('talep toplanıyor' if t.get('talepToplaniyor') else 'önceki dönem') + '</span>'
        rota = f'<small>{e(t["guzergah"])}</small>' if t.get('guzergah') else ''
        satirlar.append(f'<a class="fs-tur" href="{kok}tur/{e(t["slug"])}/"><img src="{kok}{e(t["gorsel"])}" alt="" loading="lazy" width="70" height="52">'
                        f'<span class="fs-ic"><b>{e(t["ad"])}</b><small>{bilgi}</small>{rota}</span></a>')
    g = f'{kok}assets/img/karakter/okay-fas-avlu'
    kirinti = f'<a href="{kok}">Ana sayfa</a><span>/</span><a href="{kok}turlar/">Turlar</a><span>/</span>{e(kat["ad"])}'
    return f'''<section class="fas-sahne" aria-label="{e(kat["ad"])} turları">
<picture><source media="(max-width:760px)" type="image/webp" srcset="{g}-telefon-720.webp"><source media="(max-width:760px)" srcset="{g}-telefon-720.jpg">
<source type="image/webp" srcset="{g}-1280.webp 1280w, {g}-1920.webp 1920w" sizes="100vw">
<img src="{g}-1280.jpg" alt="" width="1280" height="720" fetchpriority="high"></picture>
<div class="fs-liste">
<nav class="kirinti" aria-label="Sayfa yolu">{kirinti}</nav>
<h1>{e(kat["ad"])}</h1>
<p class="fs-ozet">{e(kat.get("aciklama") or "")}</p>
<span class="fs-balon">Hangisiyle yola çıkalım?</span>
{chr(10).join(satirlar)}
<a class="fs-tumu" href="{kok}talep/">Bilgi ve talep →</a>
</div>
</section>'''


# ---------------------------------------------------------------- tur detay
def program_html(prog):
    if not prog:
        return '<p>Bu tur için ayrıntılı program yakında eklenecek. Bilgi için bizi arayın ya da talep formunu doldurun.</p>'
    gruplar, baslik, govde = [], None, []
    for b in prog:
        if b['t'] == 'h':
            if baslik is not None or govde:
                gruplar.append((baslik, govde))
            baslik, govde = b['x'], []
        else:
            govde.append(b['x'])
    if baslik is not None or govde:
        gruplar.append((baslik, govde))
    if all(g[0] is None for g in gruplar):
        return ''.join(f'<p>{e(p)}</p>' for g in gruplar for p in g[1])
    out = []
    gn = 0
    for i, (b, g) in enumerate(gruplar):
        if b is None:
            out.append(''.join(f'<p>{e(p)}</p>' for p in g))
            continue
        gn += 1
        out.append(f'<details id="gun-{gn}"{" open" if i == 0 else ""}><summary>{e(b)}</summary><div class="gun-ic">'
                   + ''.join(f'<p>{e(p)}</p>' for p in g) + '</div></details>')
    return ''.join(out)


def fiyat_tablosu(baslik, satirlar):
    if not satirlar:
        return ''
    r = ''.join(f'<tr><th scope="row">{e(s["etiket"])}</th><td data-tl="{s["tutar"]}|{e(s["para"])}">{e(para_tr(s["tutar"], s["para"]))}</td></tr>' for s in satirlar)
    return f'<table class="fiyat-tablo"><caption>{e(baslik)}</caption>{r}</table>'


def tel2_dugme(S, metin=''):   # ikinci numara (Hilal Hanım 13.11.2026: iki numara her yerde birlikte)
    from urllib.parse import quote
    if not S.get('whatsapp2'):   # ikinci numara yalnız WhatsApp (arama yok) — Hilal Hanım 13.11.2026
        return ''
    return '<a class="btn btn-wa btn-blok" target="_blank" rel="noopener" href="https://wa.me/' + e(S['whatsapp2']) + '?text=' + quote(metin or 'Merhaba, bilgi almak istiyorum.') + '">WhatsApp · ' + e(yerel_tel(S['telefon2Goster'])) + '</a>'


def yerel_tel(g):   # "+90 531 765 99 69" -> "0531 765 99 69"
    return '0' + g[4:] if g.startswith('+90 ') else g


def one_cikanlar_html(t):
    # 25.12.2026 Hilal Hanım: tur sayfasının başında öne çıkanlar kutuları. veri.js tur kaydında "oneCikanlar": [["✈️", "Türk Hava Yolları ile"], ...]
    # İlk kutu havayolu (havayolu[0]), son kutu vize durumu (vizeKisa; yoksa vize alanı) kendiliğinden eklenir.
    oc = list(t.get('oneCikanlar') or [])
    if not oc:
        return ''
    hy = (t.get('havayolu') or [''])[0]
    if hy and not any('ile' in m and hy in m for _, m in oc):
        oc.insert(0, ['✈️', f'{hy} ile'])
    vz = t.get('vizeKisa') or ('Vize Gerekmez' if t.get('vize') == 'Vizesiz' else t.get('vize'))
    if vz:
        oc.append(['🛂', vz])
    return '<ul class="one-cikanlar">' + ''.join(f'<li><span aria-hidden="true">{e(i)}</span>{e(m)}</li>' for i, m in oc) + '</ul>'


def galeri_html(t, kok):
    # İsteğe bağlı fotoğraf galerisi (14.11.2026): veri.js tur kaydında "galeri": [{"src": "assets/img/...", "alt": "..."}]
    g = t.get('galeri') or []
    if not g:
        return ''
    ogeler = ''.join(f'<figure><img src="{kok}{e(x["src"])}" alt="{e(x.get("alt", ""))}" loading="lazy" width="800" height="500"><figcaption>{e(x.get("alt", ""))}</figcaption></figure>' for x in g)
    return f'<section class="kutu bolum-ic tur-galeri"><h2>Fotoğraflar</h2><div class="galeri-izgara">{ogeler}</div></section>'


def rehber_yazi_html(V, t, kok):
    """Tur sayfasından ilgili gezi yazısına bağlantı (27.12.2026). veri.js tur kaydında "rehberYazi": "<haber slug>"."""
    slug = t.get('rehberYazi')
    if not slug:
        return ''
    h = next((x for x in V.get('haberler') or [] if x['slug'] == slug), None)
    if not h:
        raise SystemExit(f'Tur {t["id"]}: rehberYazi "{slug}" adlı yazı veri.js haberler içinde yok.')
    return (f'<section class="kutu bolum-ic"><h2>Bu rotanın gezi rehberi</h2>'
            f'<p><a href="{kok}haberler/{e(slug)}/">{e(h["baslik"])}</a></p></section>')


# Tur sayfasının altındaki "Bunlara da bakın" satırı (28.12.2026, SEO): gezi yazıları kategoriye / tur adına göre
KAT_YAZI = {
    'fas': ['fas-turu-hakkinda-en-cok-sorulan-20-soru', 'kazablanka-turu-tarih-kultur-gece-hayati', 'karaviyyin-universitesi-fes-in-ilmi-ve-kulturel-kalbi'],
    'misir': ['nil-nehri-cruise-rehberi-luksor-aswan'], 'urdun': ['petra-wadi-rum-urdun-gezi-rehberi'],
    'japonya': ['japonya-gezi-rehberi-sehirler-lezzetler-ve-tum-detaylar'], 'hindistan': ['hindistan-altin-ucgen-delhi-agra-jaipur'],
    'bosna-hersek': ['saraybosna-mostar-gezi-rehberi'],
}
AD_YAZI = {'Fas ve İspanya Endülüs Turu': ['fas-turu-hakkinda-en-cok-sorulan-20-soru', 'cebelitarik-bogazi']}


def bakin_html(V, t, kats, kok):
    """İlgili kategori, ihtiyaç sayfası ve gezi yazısı bağlantıları."""
    gizli = gizli_kat(V)
    bag = [(f'turlar/{s}/', f'{kats[s]} Turları') for s in tur_katlari(t) if s in kats and s not in gizli]
    bag += [(f'turlar/{s}/', ad) for s, ad in ihtiyac.ilgili(V, t, sys.modules[__name__], BUGUN)]
    haber = {h['slug']: h['baslik'] for h in V.get('haberler') or []}
    yazi = [(f'haberler/{s}/', haber[s]) for s in AD_YAZI.get(t['ad'], KAT_YAZI.get(t['kategori'], [])) if s in haber and s != t.get('rehberYazi')]
    satir = lambda ad, l: (f'<div class="rozetler" style="margin:8px 0;align-items:center"><strong style="margin-right:4px">{ad}:</strong>'
                           + ''.join(f'<a class="rozet" href="{kok}{u}">{e(a)}</a>' for u, a in l) + '</div>') if l else ''
    ic = satir('Bunlara da bakın', bag) + satir('Gezi yazıları', yazi)
    return f'<div class="wrap" style="padding-top:20px;padding-bottom:32px"><nav class="kutu" aria-label="İlgili sayfalar">{ic}</nav></div>' if ic else ''


def asil_sayfalar(V):
    """12.12.2026 (Hilal Hanım onayı, SEO): aynı turun her tarihi ayrı sayfa; programı aynı olan tarihler
    tek bir 'asıl sayfa'ya canonical ile bağlanır, site haritasında yalnız asıl sayfa olur. Asıl sayfa:
    sıradaki güncel tarih (yoksa en son tarih). Sayfaların görünüşü değişmez. Döner: {slug: asıl slug}."""
    gruplar = {}
    for t in V['turlar']:
        anahtar = (t['ad'], t.get('gun'), t.get('guzergah'), t['kategori'], json.dumps(t.get('program'), ensure_ascii=False, sort_keys=True))
        gruplar.setdefault(anahtar, []).append(t)
    asil = {}
    for ts in gruplar.values():
        aktifler = sorted((x for x in ts if aktif_mi(x)), key=lambda x: (x.get('baslangic') or '', x['id']))
        secilen = aktifler[0] if aktifler else max(ts, key=lambda x: (x.get('baslangic') or '', x['id']))
        if not aktifler:   # 01.01.2027: programı değişmiş biten tarih, aynı turun güncel tarihine bağlanır
            guncel = [x for x in V['turlar'] if aktif_mi(x) and (x['ad'], x.get('guzergah'), x['kategori']) == (secilen['ad'], secilen.get('guzergah'), secilen['kategori'])]
            if guncel:
                secilen = min(guncel, key=lambda x: (x.get('baslangic') or '', x['id']))
        for x in ts:
            asil[x['slug']] = secilen['slug']
    return asil


HAVAYOLU_KISA = {'Türk Hava Yolları': 'THY'}


def baslik_ekleri(V, ASIL):
    """Programı farklı iki asıl sayfanın arama başlığı aynıysa havayolu eklenir (ör. Dubai: THY / Air Arabia). 28.12.2026
    Döner: {asıl slug: ek}. Havayolu ayırt etmiyorsa ek yazılmaz."""
    gruplar = {}
    for t in V['turlar']:
        if ASIL[t['slug']] == t['slug']:
            gruplar.setdefault(tur_basligi(t, aktif_mi(t)), []).append(t)
    ek = {}
    for ts in gruplar.values():
        adlar = [', '.join(HAVAYOLU_KISA.get(h, h) for h in (t.get('havayolu') or [])) for t in ts]
        if len(ts) > 1 and all(adlar) and len(set(adlar)) == len(ts):
            ek.update({t['slug']: a for t, a in zip(ts, adlar)})
    return ek


AYLAR_TR = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']


# Uzun güzergâhlı turlarda Google açıklamasına yazılacak şehirler (Hilal Hanım onayı 28.12.2026); güzergâhta olmayan şehir yazılmaz
ACIKLAMA_SEHIR = {
    'Büyük Orta Avrupa Turu': ['Budapeşte', 'Bratislava', 'Viyana', 'Prag', 'Berlin'],
    'Fas ve İspanya Endülüs Turu': ['Marakeş', 'Tanca', 'Sevilla', 'Kurtuba', 'Gırnata'],
    'Tacikistan ve Özbekistan Turu': ['Duşanbe', 'Tirmiz', 'Semerkand', 'Buhara', 'Taşkent'],
    'Singapur, Malezya ve Bali Turu': ['Singapur', 'Melaka', 'Kuala Lumpur', 'Bali'],
    'Hindistan Turu': ['Delhi', 'Jaipur', 'Agra', 'Fatehpur Sikri'],
    'Büyük Mısır Turu (Nil Nehri Cruise Konaklamalı)': ['Kahire', 'Aswan', 'Luxor', 'Hurgada'],
    'Vietnam, Kamboçya, Laos, Tayland Turu': ['Hanoi', 'Ha Long Bay', 'Siem Reap', 'Luang Prabang', 'Bangkok'],
}


def tur_aciklamasi(t, aktif, talep_topla, asil, S):
    """Google'da görünen açıklama (Hilal Hanım onayı 24.12.2026): ad + gün + güzergâh + kalkış bilgisi + WhatsApp.
    Kalkış bilgisi veri.js'ten gelir, elle yazılmaz."""
    ad = re.sub(r'\s*\(.*?\)', '', t['ad']).strip()
    bas = f'{ad} {t["gun"]} gün' if t.get('gun') else ad
    duraklar = [s.strip() for s in (t.get('guzergah') or '').split(',') if s.strip()]
    if len(duraklar) > 7:   # uzun güzergâhta ilk 5 durak + son durak
        duraklar = duraklar[:5] + duraklar[-1:]
    kisa = t['ad'] in ACIKLAMA_SEHIR
    if kisa:
        duraklar = [s for s in ACIKLAMA_SEHIR[t['ad']] if s in (t.get('guzergah') or '')]
    rota = ', '.join(duraklar)
    cumle = [f'{bas}: {rota}.' if rota else f'{bas}.']
    if aktif and t.get('baslangic'):
        y, m, d = t['baslangic'].split('-')
        cumle.append(f'{"Sıradaki kalkış" if asil else "Kalkış"} {int(d)} {AYLAR_TR[int(m) - 1]} {y}.')
    elif aktif and t.get('tekrar'):
        cumle.append(re.sub(r'^Her hafta ', 'Her ', t['tekrar']) + ' kalkış.')
    elif talep_topla:
        cumle.append('Tarih isteğinizi bırakın.' if kisa else 'Yeni dönem planlanıyor, tarih isteğinizi bırakın.')
    else:
        cumle.append('Yeni dönem tarihleri için bilgi alın.')
    tel = S.get('telefon2Goster') or S.get('telefonGoster') or ''
    onek = '' if kisa and talep_topla and not aktif else 'Program ve fiyatlar; ' if kisa else 'Program, tarih ve fiyatlar; '
    cumle.append(f'{onek}WhatsApp {yerel_tel(tel)}.' if tel else 'Program, tarih ve fiyatlar.')
    return ' '.join(cumle)[:300]


def detay_sayfasi(V, t, kats, kok, asil_slug=None, baslik_eki=None):
    S = V['site']
    aktif = aktif_mi(t)
    kat_ad = kats.get(t['kategori'], '')
    tarih = ''
    if t.get('baslangic'):
        tarih = tarih_tr(t['baslangic']) + (' – ' + tarih_tr(t['bitis']) if t.get('bitis') else '')
    elif t.get('tekrar'):                      # düzenli kalkış (örn. "Her hafta perşembe"): sabit tarih yok
        tarih = t['tekrar']
    rozetler = ''.join(f'<span class="rozet">{e(x)}</span>' for x in [kat_ad, f'{t["gun"]} gün' if t.get('gun') else '', t.get('vize') or '', 'Güncel' if aktif else ('Talep toplanıyor' if t.get('talepToplaniyor') else 'Önceki dönem programı')] if x)
    ozet = []
    for et, de in [('Son program tarihi' if not aktif else ('Kalkış' if t.get('tekrar') and not t.get('baslangic') else 'Tarih'), tarih), ('Süre', f'{t["gun"]} gün' if t.get('gun') else ''), ('Güzergâh', t.get('guzergah')),
                   ('Otel', t.get('otel')), ('Vize', t.get('vize')), ('Ulaşım', ', '.join(t.get('ulasim') or [])), ('Havayolu', ', '.join(t.get('havayolu') or []))]:
        if de:
            ozet.append(f'<div><dt>{e(et)}</dt><dd>{e(de)}</dd></div>')
    f = t.get('fiyatlar') or {}
    fiyat_guncel = aktif and not t.get('fiyatOnceki')
    fiyat_baslik = 'Yetişkin fiyatları' if fiyat_guncel else 'Yetişkin fiyatları (önceki dönem, güncel değildir)'
    fiyat_notlar = ''.join(f'<p style="font-size:14px;color:var(--soluk);margin:.3em 0">{e(n)}</p>' for n in (f.get('notlar') or []))
    fiyatlar = ''
    if (t.get('talepToplaniyor') and not aktif):   # 14.12.2026 Hilal Hanım: tarihi olmayan turda talep toplanır
        fiyatlar = ('<section class="kutu bolum-ic talep-topla"><h2>Bu tur için talep topluyoruz</h2><p style="font-size:15px">'
                    + e(t['talepToplaniyor'] if isinstance(t['talepToplaniyor'], str) else 'Bu programın yeni dönem tarihlerini planlıyoruz. Gitmek istediğiniz tarihi ve kişi sayısını bırakın; tarihler belli olduğunda size haber verelim.')
                    + f'</p><p><a class="btn btn-ana" href="{kok}talep/?tur={e(t["slug"])}">Tarih isteğimi bırak</a></p></section>')
    elif not fiyat_guncel:   # 19.11.2026 Hilal Hanım: önceki dönem turlarında fiyat tablosu gizli
        fiyatlar = ('<section class="kutu bolum-ic"><h2>Fiyatlar</h2><p style="font-size:15px;color:var(--soluk)">Bu program önceki döneme aittir. '
                    'Güncel tarih, fiyat ve kontenjan için bize ulaşın; size en uygun seçeneği birlikte planlayalım.</p></section>')
    elif f.get('yetiskin') or f.get('cocuk'):
        fiyatlar = ('<section class="kutu bolum-ic"><h2>Fiyatlar</h2>'
                    + ('<p style="font-size:15px;color:var(--soluk)">Aşağıdaki fiyatlar önceki dönem içindir. Güncel fiyat, tarih ve kontenjan için bizi arayın.</p>' if not fiyat_guncel else '')
                    + '<div class="izgara g2">' + fiyat_tablosu(fiyat_baslik, f.get('yetiskin')) + fiyat_tablosu('Çocuk fiyatları', f.get('cocuk')) + '</div>' + fiyat_notlar + '<p class="kur-not" data-kur-not hidden></p></section>')
    dahil = ''.join(f'<li>{e(x)}</li>' for x in t.get('dahil') or [])
    haric = ''.join(f'<li>{e(x)}</li>' for x in t.get('haric') or [])
    dh = ''
    if dahil or haric:
        dh = '<div class="izgara g2 bolum-ic">' + (f'<section class="kutu"><h2>Fiyata dahil olanlar</h2><ul class="liste-ok">{dahil}</ul></section>' if dahil else '') + (f'<section class="kutu"><h2>Fiyata dahil olmayanlar</h2><ul class="liste-x">{haric}</ul></section>' if haric else '') + '</div>'
    benzer = [x for x in V['turlar'] if x['kategori'] == t['kategori'] and x['id'] != t['id']]
    benzer = yakin_sira(benzer)
    gor = set(); b2 = []
    for x in benzer:
        if x['ad'] in gor or x['ad'] == t['ad']:
            continue
        gor.add(x['ad']); b2.append(x)
    benzer_html = ''
    if b2:
        benzer_html = ('<section class="bolum kum"><div class="wrap"><h2>Benzer turlar</h2><div class="izgara g3">'
                       + '\n'.join(tur_karti(x, kat_ad, kok) for x in b2[:3]) + '</div></div></section>')
    talep = f'{kok}talep/?tur={e(t["slug"])}'
    talep_topla = bool((t.get('talepToplaniyor') and not aktif))
    wa_metin = f'Merhaba, "{t["ad"]}" turu hakkında bilgi almak istiyorum.'
    from urllib.parse import quote
    wa = f'https://wa.me/{S["whatsapp"]}?text={quote(wa_metin)}'
    yan = f'''<aside class="yan">
<div class="kutu"><h3>{'Gitmek istediğiniz tarihi yazın' if talep_topla else 'Bu tur için bilgi alın'}</h3>
<p style="font-size:15px;color:var(--soluk)">{'Yeni dönem tarihlerini birlikte planlayalım. Online ödeme yoktur; talebinize size dönüş yapılır.' if talep_topla else 'Güncel tarih, fiyat ve kontenjan için bize ulaşın. Online ödeme yoktur; talebinize size dönüş yapılır.'}</p>
<div class="iletisim-dugmeler"><a class="btn btn-ana btn-blok" href="{talep}">{'Tarih isteğimi bırak' if talep_topla else 'Bilgi / Rezervasyon Talebi'}</a>
<a class="btn btn-wa btn-blok" href="{wa}" target="_blank" rel="noopener">WhatsApp · {e(yerel_tel(S['telefonGoster']))}</a>{tel2_dugme(S, wa_metin)}
<a class="btn btn-hat btn-blok" href="tel:{e(S['telefon'])}">Ara · {e(yerel_tel(S['telefonGoster']))}</a></div></div>
<div class="kutu" style="font-size:14px;color:var(--soluk)">Tarih, fiyat ve kontenjan değişebilir. Güncel bilgi için lütfen bizimle iletişime geçin.</div>
</aside>'''
    aciklama = tur_aciklamasi(t, aktif, talep_topla, asil_slug in (None, t['slug']), S)
    govde = f'''<!-- tur id: {t['id']} · eski adres: {e(t.get('eskiAdres', ''))} · teyit: {e(t.get('teyit', ''))} -->
<section class="tur-kapak" data-durak data-giris data-kalkis="{e(t.get('baslangic') or '')}" data-gorsel="{e(t.get('gorsel') or '')}">{'' if t.get('kapakFoto') is False else f'<img src="{kok}{e(t["gorsel"])}" alt="" width="1100" height="620">'}<div class="wrap">
<nav class="kirinti" aria-label="Sayfa yolu"><a href="{kok}">Ana sayfa</a><span>/</span><a href="{kok}turlar/">Turlar</a><span>/</span><a href="{kok}turlar/{e(t['kategori'])}/">{e(kat_ad)}</a></nav>
<h1>{e(t['ad'])}</h1>{'' if aktif else (f'<div class="rozetler">{rozetler}</div>' if not t.get('oneCikanlar') else '<div class="rozetler"><span class="rozet">' + ('Talep toplanıyor' if t.get('talepToplaniyor') else 'Önceki dönem programı') + '</span></div>')}{one_cikanlar_html(t)}</div></section>
<div class="wrap tur-duzen"><div>
<section class="kutu bolum-ic"><h2>Tur bilgileri</h2><dl class="ozet">{''.join(ozet)}</dl></section>
<section class="kutu bolum-ic harita-kutu" data-tur-harita data-guzergah="{e(t.get('guzergah') or '')}" hidden><h2>Rota haritası</h2><p class="harita-not">Şehir etiketine dokunun; programın o günü açılsın.</p><div class="harita-sahne"><canvas aria-hidden="true"></canvas><div class="etiketler"></div></div></section>
{fiyatlar}
<section class="bolum-ic program"><h2>Tur programı</h2><p data-program-notu hidden class="harita-not"></p>{program_html(t.get('program'))}</section>
{galeri_html(t, kok)}
{dh}{rehber_yazi_html(V, t, kok)}
</div>{yan}</div>
{benzer_html}{bakin_html(V, t, kats, kok)}'''
    yol_ld = yapisal.yol_ld(S, [('Ana sayfa', ''), ('Turlar', 'turlar/'), (kat_ad, f'turlar/{t["kategori"]}/'), (t['ad'], f'tur/{asil_slug or t["slug"]}/')])   # 25.12.2026
    return kabuk(V, tur_basligi(t, aktif) + (f' · {baslik_eki}' if baslik_eki else ''), aciklama, kok, f'tur/{asil_slug or t["slug"]}/', govde, sayfa='tur', og_gorsel=t['gorsel'], ek_head=yapisal.tur_ld(S, t, aktif, aciklama, asil_slug or t['slug']) + yol_ld,
                 ek_script=f'<script src="{kok}assets/js/sehirler.js"></script>\n<script src="{kok}assets/img/harita/harita-dunya.js"></script>\n<script defer src="{kok}assets/js/tur-harita.js"></script>\n')


def kat_ld(S, k, ts, ASIL):
    """Kategori sayfası: sayfa yolu + listelenen turlar (asıl sayfa adresleri, sayfadaki sırayla). 25.12.2026"""
    ld = yapisal.yol_ld(S, [('Ana sayfa', ''), ('Turlar', 'turlar/'), (k['ad'], f'turlar/{k["slug"]}/')])
    ogeler = list(dict.fromkeys((t['ad'], f'tur/{ASIL[t["slug"]]}/') for t in yakin_sira(ts)))
    return ld + (yapisal.liste_ld(S, f'{k["ad"]} turları', ogeler) if ogeler else '')


# ---------------------------------------------------------------- ana akış
def yaz(yol_rel, icerik):
    p = os.path.join(KOK, yol_rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:   # Windows'ta da LF: Mac/Windows aynı dosyayı üretir, sahte "değişti" olmaz
        f.write(icerik)


def surum_damgala():
    """Tüm HTML'lerde assets/css|js bağlantılarına ?v=<içerik özeti> ekler (14.11.2026).
    Telefon eski stil/kod dosyasını saklayıp yeni sayfayla karıştırmasın: dosya değişince adresi de değişir.
    Elle yazılan sayfalarda yalnız bu ?v= parçası değişir. En sonda çalışır (ozet.js yazıldıktan sonra)."""
    import hashlib, glob as _g
    ozetler = {}
    def ozet(rel):
        if rel not in ozetler:
            p = os.path.join(KOK, rel)
            ozetler[rel] = hashlib.md5(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else ''
        return ozetler[rel]
    desen = re.compile(r'((?:\.\./|\./)*)(assets/(?:css|js|img/harita)/[\w.-]+\.(?:css|js))(?:\?v=[0-9a-f]*)?(["\'])')
    for p in _g.glob(os.path.join(KOK, '**', '*.html'), recursive=True):
        s = open(p, encoding='utf-8', newline='').read()
        y = desen.sub(lambda m: m.group(1) + m.group(2) + ('?v=' + ozet(m.group(2)) if ozet(m.group(2)) else '') + m.group(3), s)
        if y != s:
            open(p, 'w', encoding='utf-8', newline='').write(y)


def main():
    V = veri_oku()
    S = V['site']
    kats = {k['slug']: k['ad'] for k in V['kategoriler']}
    uyarilar = []
    gorulen = set()
    for t in V['turlar']:
        if t['slug'] in gorulen:
            uyarilar.append(f'Aynı slug iki kez: {t["slug"]}')
        gorulen.add(t['slug'])
        if t['kategori'] not in kats:
            uyarilar.append(f'Tur {t["id"]}: bilinmeyen kategori "{t["kategori"]}"')
        if not os.path.exists(os.path.join(KOK, t['gorsel'])):
            uyarilar.append(f'Tur {t["id"]}: görsel yok -> {t["gorsel"]}')
        if t.get('aktif') and (t.get('bitis') or '9999') < BUGUN:
            uyarilar.append(f'Tur {t["id"]} aktif:true ama bitiş tarihi geçmiş ({t["bitis"]}); sitede güncel gösterilmez.')

    ASIL = asil_sayfalar(V)

    # tüm turlar
    toplam = len(V['turlar'])
    govde = sayfa_ust('Turlar', ('Umre, ' if not gizli_kat(V) else '') + 'Fas, Mısır, Avrupa, Asya ve daha fazlası. Tur kartına tıklayın, programı inceleyin, talebinizi bırakın.', [('Turlar', None)], '../') \
        + ihtiyac.kopru('../', BUGUN) + liste_govde(V, V['turlar'], '../')
    yaz('turlar/index.html', kabuk(V, 'Turlar', f'Fas Tur tur kataloğu: {"Umre, " if not gizli_kat(V) else ""}Fas, Mısır, Avrupa, Orta ve Uzak Asya, Cruise ve yurtiçi turlar. {toplam} tur programı.', '../', 'turlar/', govde, sayfa='turlar'))

    # kategoriler
    for k in V['kategoriler']:
        # ekKategoriler (27.12.2026): çok ülkeli tur diğer ülke sayfalarında da listelenir (ör. Vietnam turu → Kamboçya, Laos, Tayland)
        ts = kat_turlari(V, k['slug'])
        if ts and k['slug'] == 'fas':
            g = None
        elif ts:
            g = liste_govde(V, ts, '../../', kategori=k['slug'])
        else:
            g = (f'<div class="wrap"><div class="bos" style="margin:40px 0 64px"><strong>Bu kategoride şu an yayında tur yok.</strong><br>'
                 f'Yeni programlar için bizi arayın ya da <a href="../../talep/">talep formunu</a> doldurun.<br><br><a class="btn btn-hat" href="../">Tüm turlara dön</a></div></div>')
        yaz(f'turlar/{k["slug"]}/index.html', kabuk(
            V, kategori_metin.seo_baslik(k['slug']) or kategori_basligi(k['ad'], ts, aktif_mi), kategori_metin.aciklama(k['slug'], ts, aktif_mi) or f'{k["ad"]} turları: programlar, güzergâhlar ve bilgi / rezervasyon talebi. Fas Tur.','../../', f'turlar/{k["slug"]}/',
            (fas_sahne(V, ts, '../../', k) if g is None else sayfa_ust(f'{k["ad"]}', k.get('aciklama') or f'{k["ad"]} kategorisindeki turlar.', [('Turlar', '../'), (k['ad'], None)], '../../', KAT_ARKA.get(k['slug'], '')) + g) + kategori_metin.govde(k['slug'], ts, aktif_mi, '../../'), sayfa='turlar',
            ek_head=kategori_metin.yapisal(k['slug'], ts, aktif_mi) + kat_ld(S, k, ts, ASIL), noindex=not ts or k['slug'] in gizli_kat(V)))   # turu olmayan kategori Google'a kapalı; tur eklenince kendiliğinden açılır (28.12.2026)

    # ihtiyaca göre sayfalar (25.12.2026): /turlar/<slug>/; kategori adresiyle çakışmasın
    for slug in ihtiyac.SAYFALAR:
        if slug in kats:
            raise SystemExit(f'ihtiyac-sayfalari.json: "{slug}" bir kategori adresiyle aynı; başka ad seçin.')
        b, a, g, h, ni = ihtiyac.sayfa(V, slug, sys.modules[__name__], ASIL, BUGUN)
        yaz(f'turlar/{slug}/index.html', kabuk(V, b, a, '../../', f'turlar/{slug}/', g, sayfa='turlar', ek_head=h, noindex=ni))

    # tur detayları
    EK = baslik_ekleri(V, ASIL)
    for t in V['turlar']:
        yaz(f'tur/{t["slug"]}/index.html', detay_sayfasi(V, t, kats, '../../', ASIL[t['slug']], EK.get(ASIL[t['slug']])))

    # özet (her sayfa yükler)
    sayac = {}
    for t in V['turlar']:
        sayac[t['kategori']] = sayac.get(t['kategori'], 0) + 1
    ozet_t = []
    for t in V['turlar']:
        ozet_t.append({k: t.get(k) for k in ('id', 'slug', 'ad', 'kategori', 'baslangic', 'bitis', 'tekrar', 'takvimDurum', 'takvimTarihDurum', 'gun', 'vize', 'guzergah', 'gorsel', 'aktif')} | {'fiyat': None if t.get('fiyatOnceki') else en_dusuk_fiyat(t), 'fiyatHam': None if t.get('fiyatOnceki') else list(en_dusuk_ham(t))})
    ozet = {'site': S, 'kategoriler': [dict(k, sayi=sayac.get(k['slug'], 0)) for k in gorunur_kat(V)], 'turlar': ozet_t,
            'rehber': V.get('rehber', {}), 'hikaye': V.get('hikaye', []), 'heroMod': V.get('heroMod', 'harita'), 'haritaRotalari': V.get('haritaRotalari', []), 'muzik': V.get('muzik', []), 'anilar': V.get('anilar', []), 'katmanlar': V.get('katmanlar', {}), 'haberler': V.get('haberler', []), 'yorumlar': V.get('yorumlar', []), 'bolgeler': V.get('bolgeler', []), 'yzFilm': V.get('yzFilm', {})}
    yaz('assets/js/ozet.js', '/* OTOMATİK ÜRETİLDİ (tasarim/uret_turlar.py). Elle değiştirmeyin; veri.js\'i değiştirip üreticiyi çalıştırın. */\nwindow.FT = '
        + json.dumps(ozet, ensure_ascii=False, separators=(',', ':')) + ';\n')

    # eski adresler
    eski = {'tur': {str(t['id']): f'tur/{t["slug"]}/' for t in V['turlar']},
            'kategori': {str(k['eskiId']): f'turlar/{k["slug"]}/' for k in V['kategoriler'] if k.get('eskiId')},
            'haber': {str(h['eskiId']): f'haberler/{h["slug"]}/' for h in V.get('haberler', []) if h.get('eskiId')},
            'sayfa': V.get('eskiSayfalar', {})}
    yaz('assets/js/eski-adresler.js', '/* OTOMATİK ÜRETİLDİ. 404.html eski .php adreslerini bu tabloyla yeni adrese yönlendirir. */\nwindow.ESKI = '
        + json.dumps(eski, ensure_ascii=False) + ';\n')

    # sitemap
    alan = S['alanAdi'].rstrip('/') + '/'
    # Tur takvimi (Hilal Hanım 13.11.2026): tablo takvim.js ile ozet.js'ten çizilir
    yaz('tur-takvimi/index.html', kabuk(V, 'Tur Takvimi', 'Fas Tur tur takvimi: tüm kalkışlar tarih sırasıyla; gidiş, dönüş, süre, fiyat ve durum.', '../', 'tur-takvimi/',
        sayfa_ust('Tur Takvimi', 'Tüm kalkışlar tarih sırasıyla. Bir tura tıklayın, programı inceleyin; yer durumu için bize ulaşın.', [('Tur takvimi', None)], '../', 'hero-fas.jpg') + TAKVIM_HTML.replace('<tr><td colspan="7" class="tk-bos">Takvim yükleniyor…</td></tr>', takvim_govde(V, '../')),
        sayfa='takvim', ek_script='<script defer src="../assets/js/takvim.js"></script>\n'))
    adresler = ['', 'turlar/', 'tur-takvimi/', 'tur-bul/'] + (['umre-rehberi/'] if not gizli_kat(V) else []) + [f'turlar/{k["slug"]}/' for k in gorunur_kat(V) if kat_turlari(V, k['slug'])] + ihtiyac.adresler(BUGUN) + [f'tur/{s}/' for s in dict.fromkeys(ASIL[t['slug']] for t in V['turlar'])] \
        + V.get('sabitSayfalar', []) + [f'haberler/{h["slug"]}/' for h in V.get('haberler', [])]
    YZF = V.get('yzFilm') or {}
    if YZF.get('yayinda') and YZF.get('indeksle'):   # Hill ve Aşçı Oğuz sayfaları Google'a açık (Hilal Hanım 28.11.2026)
        adresler += ['yz-film/'] + [f'yz-film/{k["id"]}/' for k in YZF.get('karakterler', [])]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' \
        + ''.join(f'  <url><loc>{e(alan + a)}</loc></url>\n' for a in adresler) + '</urlset>\n'
    yaz('sitemap.xml', xml)
    ana_sayfa_yaklasan(V)   # 06.12.2026: ana sayfadaki yaklaşan turlar ham HTML'de
    surum_damgala()

    print(f'Tamam: {len(V["turlar"])} tur sayfası, {len(V["kategoriler"])} kategori sayfası, turlar/ listesi, sitemap.xml ({len(adresler)} adres).')
    for u in uyarilar:
        print('UYARI:', u)


if __name__ == '__main__':
    main()
