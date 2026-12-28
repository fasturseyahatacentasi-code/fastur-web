"""Gezgin ihtiyacına göre tur sayfaları (25.12.2026, Hilal Hanım onayıyla başlandı; yayın öncesi metin onayı).

Adres: docs/turlar/<slug>/ · Metin: tasarim/kaynak/ihtiyac-sayfalari.json · Üretici: uret_turlar.py çağırır.
Hangi turun hangi sayfada görüneceğine veri.js karar verir; elle tur adı yazılmaz:
  tatil  turun gidiş VE dönüş tarihi verilen aralıkta (satışa kapanan tarih gösterilmez)
  vize   turun "vize" alanı birebir bu değer
  gun    turun gün sayısı en çok bu kadar
  ad     tek tur (adıyla). "notIcermeli" verilmişse turun fiyat notunda bu söz geçmeli; geçmiyorsa üretim durur
         (ör. "20 kişi ve üzeri" notu veri.js'ten kalkarsa sayfa eski bilgiyle yayında kalmasın).
vize/gun sayfalarında her turun yalnız sıradaki tarihi gösterilir. Yalnız güncel (aktif) turlar listelenir.
Metindeki işaretler: {ulkeler} {gunAraligi} {tur} {gun} {guzergah} {tekrar} + kategori_metin işaretleri ({tur:Ad} {gun:Ad} {takvim:yazı} {talep:yazı}).
"""
import html
import json
import os
from urllib.parse import quote

import kategori_metin
import yapisal

DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kaynak', 'ihtiyac-sayfalari.json')
SAYFALAR = json.load(open(DOSYA, encoding='utf-8'))


def _bitti(tanim, bugun):
    return bool(tanim.get('sonTarih')) and bugun > tanim['sonTarih']


def _sec(V, tanim, U):
    """Döner: [(grup başlığı ya da None, [tur, ...])]."""
    kr = tanim['kriter']
    ak = [t for t in U.yakin_sira(V['turlar']) if U.aktif_mi(t) and t.get('takvimDurum') != 'kapali']
    if kr['tur'] == 'tatil':
        return [(d['ad'], [t for t in ak if t.get('baslangic') and t.get('bitis') and d['bas'] <= t['baslangic'] and t['bitis'] <= d['bit']])
                for d in kr['donemler']]
    if kr['tur'] == 'vize':
        sec = [t for t in ak if (t.get('vize') or '') == kr['deger']]
    elif kr['tur'] == 'gun':
        sec = [t for t in ak if t.get('gun') and t['gun'] <= kr['enCok']]
    elif kr['tur'] == 'ad':
        sec = [t for t in ak if t['ad'] == kr['ad']]
        if not sec:
            raise SystemExit(f'ihtiyac-sayfalari.json: "{kr["ad"]}" adlı güncel tur yok; sayfayı güncelleyin.')
        notlar = ' '.join((sec[0].get('fiyatlar') or {}).get('notlar') or [])
        if kr.get('notIcermeli') and kr['notIcermeli'] not in notlar:
            raise SystemExit(f'ihtiyac-sayfalari.json: "{kr["ad"]}" fiyat notunda "{kr["notIcermeli"]}" yok; sayfa metnini güncelleyin.')
    else:
        raise SystemExit(f'ihtiyac-sayfalari.json: bilinmeyen kriter "{kr["tur"]}"')
    gor, tek = set(), []
    for t in sec:                       # aynı turun yalnız sıradaki tarihi
        if t['ad'] not in gor:
            gor.add(t['ad'])
            tek.append(t)
    return [(None, tek)]


def _isaretler(V, gruplar):
    kats = {k['slug']: k['ad'] for k in V['kategoriler']}
    turlar = [t for _, ts in gruplar for t in ts]
    ulkeler = list(dict.fromkeys(kats.get(t['kategori'], '') for t in turlar if kats.get(t['kategori'])))
    gunler = sorted({t['gun'] for t in turlar if t.get('gun')})
    d = {'{ulkeler}': ', '.join(ulkeler[:4]), '{gunAraligi}': (f'{gunler[0]}–{gunler[-1]}' if len(gunler) > 1 else str(gunler[0])) if gunler else ''}
    if len(turlar) == 1:
        t = turlar[0]
        d.update({'{tur}': t['ad'], '{gun}': str(t.get('gun') or ''), '{guzergah}': t.get('guzergah') or '',
                  '{tekrar}': (t.get('tekrar') or '').lower() if t.get('tekrar') else (t.get('baslangic') or '')})
    return d


def _yaz(metin, isaret):
    for a, b in isaret.items():
        metin = metin.replace(a, b)
    return metin


def sayfa(V, slug, U, ASIL, bugun):
    """Döner: (başlık, açıklama, gövde, ek_head, noindex)."""
    tanim = SAYFALAR[slug]
    S = V['site']
    kok = '../../'
    alan = S['alanAdi'].rstrip('/') + '/'
    kats = {k['slug']: k['ad'] for k in V['kategoriler']}
    gruplar = _sec(V, tanim, U)
    isaret = _isaretler(V, gruplar)
    ak = [t for t in V['turlar'] if U.aktif_mi(t)]
    d = lambda x: kategori_metin._doldur(_yaz(x, isaret), ak, U.aktif_mi, kok)
    duz = lambda x: kategori_metin._doldur(_yaz(x, isaret), ak, U.aktif_mi)
    bitti = _bitti(tanim, bugun)

    giris = ''.join(f'<p>{d(p)}</p>' for p in tanim['giris'])
    if tanim.get('kaynak'):
        k = tanim['kaynak']
        giris += f'<p style="font-size:14px;color:var(--soluk)">Kaynak: <a href="{html.escape(k["url"])}" target="_blank" rel="noopener">{html.escape(k["ad"])}</a></p>'
    bloklar = ''
    for baslik, ts in gruplar:
        kartlar = '\n'.join(U.tur_karti(t, kats.get(t['kategori'], ''), kok) for t in ts)
        ic = (f'<div class="izgara g3">{kartlar}</div>' if ts else
              f'<div class="bos" style="margin:8px 0 24px"><strong>Bu aralıkta tamamı tatile denk gelen kalkışımız yok.</strong><br>'
              f'Size uygun bir tarih için <a href="{kok}talep/">talep bırakın</a>; birlikte planlayalım.</div>')
        bloklar += (f'<h2 style="margin-top:28px">{html.escape(baslik)}</h2>' if baslik else '') + ic
    if bitti:
        bloklar = (f'<div class="bos" style="margin:8px 0 24px"><strong>Bu dönemin tatil tarihleri geçti.</strong><br>'
                   f'Güncel tarihler için <a href="{kok}tur-takvimi/">Tur Takvimi</a> sayfasına bakın.</div>')

    # iletişim kutusu (gruba özel sayfada hazır WhatsApp mesajı)
    wa_metin = tanim.get('whatsappMetni') or f'Merhaba, "{tanim["ad"]}" sayfanızdaki turlar hakkında bilgi almak istiyorum.'
    tek = gruplar[0][1][0] if len(gruplar) == 1 and len(gruplar[0][1]) == 1 else None
    talep = f'{kok}talep/' + (f'?tur={html.escape(tek["slug"])}' if tek else '')
    iletisim = (f'<section class="kutu" style="margin:32px 0 8px"><h2>{"Grubunuz için bilgi alın" if tek else "Bilgi alın"}</h2>'
                f'<p style="font-size:15px;color:var(--soluk)">Online ödeme yoktur; talebinize size dönüş yapılır. Tarih, fiyat ve kontenjan değişebilir.</p>'
                f'<div class="iletisim-dugmeler" style="max-width:420px"><a class="btn btn-ana btn-blok" href="{talep}">Bilgi / Rezervasyon Talebi</a>'
                f'<a class="btn btn-wa btn-blok" href="https://wa.me/{S["whatsapp"]}?text={quote(wa_metin)}" target="_blank" rel="noopener">WhatsApp · {html.escape(U.yerel_tel(S["telefonGoster"]))}</a>'
                f'{U.tel2_dugme(S, wa_metin)}</div></section>')
    if tek and not bitti:
        notlar = ''.join(f'<p style="font-size:14px;color:var(--soluk);margin:.3em 0">{html.escape(n)}</p>' for n in (tek.get('fiyatlar') or {}).get('notlar') or [])
        bloklar += notlar

    govde = (U.sayfa_ust(duz(tanim['ad']), duz(tanim['ozet']), [('Turlar', '../'), (duz(tanim['ad']), None)], kok)
             + f'<section class="bolum"><div class="wrap" style="max-width:1100px"><div style="max-width:860px">{giris}</div>{bloklar}{iletisim}</div></section>')

    # yapısal bilgi: sayfa yolu + listelenen turlar (asıl sayfa adresiyle)
    liste = [] if bitti else list(dict.fromkeys((t['ad'], f'tur/{ASIL[t["slug"]]}/') for _, ts in gruplar for t in ts))
    ek_head = yapisal.yol_ld(S, [('Ana sayfa', ''), ('Turlar', 'turlar/'), (duz(tanim['ad']), f'turlar/{slug}/')])
    if liste:
        ek_head += yapisal.liste_ld(S, duz(tanim['ad']), liste)
    return duz(tanim['baslik']), duz(tanim['aciklama'])[:300], govde, ek_head, bitti


def ilgili(V, t, U, bugun):
    """Turun yer aldığı ihtiyaç sayfaları: [(slug, ad)]. Tatil sayfasında turun kendi tarihi, diğerlerinde tur adı aranır. 28.12.2026"""
    cik = []
    for slug, tanim in SAYFALAR.items():
        if _bitti(tanim, bugun):
            continue
        ts = [x for _, l in _sec(V, tanim, U) for x in l]
        if any(x['id'] == t['id'] if tanim['kriter']['tur'] == 'tatil' else x['ad'] == t['ad'] for x in ts):
            cik.append((slug, tanim['ad']))
    return cik


def adresler(bugun):
    """Site haritasına girecek ihtiyaç sayfaları (süresi geçen çıkar)."""
    return [f'turlar/{s}/' for s, t in SAYFALAR.items() if not _bitti(t, bugun)]


def kopru(kok, bugun):
    """/turlar/ sayfasında 'İhtiyacınıza göre' bağlantı satırı."""
    ss = [(s, t['ad']) for s, t in SAYFALAR.items() if not _bitti(t, bugun)]
    if not ss:
        return ''
    return ('<div class="wrap"><nav class="rozetler" aria-label="İhtiyacınıza göre turlar" style="margin:0 0 22px;align-items:center">'
            '<strong style="margin-right:4px">İhtiyacınıza göre:</strong>'
            + ''.join(f'<a class="rozet" href="{kok}turlar/{s}/">{html.escape(ad)}</a>' for s, ad in ss) + '</nav></div>')
