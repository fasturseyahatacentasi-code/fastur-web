#!/usr/bin/env python3
r"""
FAS TUR — ELLE YAZILAN SAYFALARIN ÜRETİCİSİ (ana sayfa, hakkımızda, seyahat ipuçları, haberler + yazıları, iletişim, talep,
hukuki sayfalar, 404, robots.txt). Yalnız Python standart kütüphanesi; kurulum gerekmez.

NE ZAMAN ÇALIŞTIRILIR
  - Ana sayfa / iletişim / talep / kurumsal sayfaların metnini ya da düzenini değiştirmek istediğinizde BU DOSYAYI düzenleyip çalıştırın
    (ya da Claude Code'a "build_static.py'deki ana sayfa metnini şöyle değiştir, sonra çalıştır" deyin).
  - Sayfa kabuğunu (menü, <head>, betik listesi) değiştirdiyseniz: önce bu betik, SONRA uret_turlar.py çalışmalı (ikisi de aynı kabuğu kullanır).
NE YAPMAZ
  - veri.js'i ASLA değiştirmez (tek kaynak veri.js'tir: site bilgisi, turlar, hikâye, anılar, müzik, katmanlar...). Veriyi veri.js'ten OKUR.
  - Tur / kategori / liste sayfalarını üretmez (onları tasarim/uret_turlar.py üretir).
NASIL ÇALIŞTIRILIR (depo klasöründe)
  Windows:  py tasarim\build_static.py        (olmazsa: python tasarim\build_static.py)
  Mac:      python3 tasarim/build_static.py
  Ardından: py tasarim\uret_turlar.py   ve   py tasarim\kirik_link_kontrol.py   (önizleme açıkken)
KAYNAK DOSYALAR
  tasarim/kaynak/sayfalar.json  eski siteden taşınan metinler (hakkımızda, seyahat ipuçları, hukuki metinler, haber gövdeleri)
  tasarim/kaynak/_kazima/       eski siteyi okuyan tek seferlik betikler (kayıt amaçlı; ham veri pakette yok, çalıştırmayın)
"""
import json,re,os,sys,html,importlib.util
from urllib.parse import quote
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yapisal
import kartpostal_pul as KP  # 23.11.2026 Dünya Rotaları pul ve simgeleri
W=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
D=os.path.join(W,'docs')
spec=importlib.util.spec_from_file_location('ut',os.path.join(W,'tasarim','uret_turlar.py')); ut=importlib.util.module_from_spec(spec); spec.loader.exec_module(ut)
V=ut.veri_oku()                                   # veri.js = tek kaynak
P=json.load(open(os.path.join(W,'tasarim','kaynak','sayfalar.json'),encoding='utf-8'))
site=V['site']; rehber=V['rehber']; hikaye=V['hikaye']; kats=V['kategoriler']; haberler=V['haberler']; tours=V['turlar']; yorumlar=V.get('yorumlar',[])
CAT=[(k['slug'],k['ad'],k.get('eskiId')) for k in kats]
SABIT=V.get('sabitSayfalar',[])

kok='../'
def sp(ad_,lead,kr,kk): return ut.sayfa_ust(ad_,lead,kr,kk)
def parcala(h):
    # uzun paragrafları böl
    def f(m):
        x=m.group(1)
        if len(x)<750: return m.group(0)
        cumleler=re.split(r'(?<=[.!?])\s+(?=[A-ZÇĞİÖŞÜ0-9"“])',x); out=[];cur=''
        for c in cumleler:
            if len(cur)+len(c)>520 and cur: out.append(cur); cur=c
            else: cur=(cur+' '+c).strip()
        if cur: out.append(cur)
        return ''.join(f'<p>{o}</p>' for o in out)
    return re.sub(r'<p>(.*?)</p>',f,h,flags=re.S)
def yaz(p,icerik): ut.yaz(p,icerik)

# ---------------- ana sayfa
UMRE=site.get('umreGoster',True)   # Umre şimdilik gizli (Hilal Hanım 13.11.2026); kayıtlar duruyor
GIZLI_KAT=ut.gizli_kat(V)
# Hilal Hanım 14.11.2026: yalnız turu olan kategoriler görünür (Avrupa/Asya/Cruise/Yurtiçi gibi boş başlıklar yok); veri.js'ten otomatik.
# Yeni kategoride tur eklenince build_static.py + uret_turlar.py çalıştırılınca kendiliğinden gelir.
_SAY={}
for _t in V['turlar']:
    if _t.get('aktif'): _SAY[_t['kategori']]=_SAY.get(_t['kategori'],0)+1
DOLU=[(k['slug'],k['ad']) for k in kats if _SAY.get(k['slug']) and k['slug'] not in ut.gizli_kat(V)]
IKON={'fas':'🕌','misir':'🏺','urdun':'🏜️','bosna-hersek':'🌉','vietnam':'🛶','hindistan':'🛕','japonya':'🗻','malezya':'🌴','guney-kore':'🏯','dubai':'🏙️','yurtici-turlar':'🏞️','cruise':'🚢','rusya':'❄️','ozbekistan':'🏛️'}
ust_kat=''.join(f'<a href="turlar/{s}/">{a}</a>' for s,a in DOLU)
kopt=''.join(f'<option value="{s}">{a}</option>' for s,a in DOLU)   # yalnız turu olan kategoriler
bolge=[('5-yildizli-umre-turlari','Umre','umre'),('fas','Fas','fas'),('avrupa','Avrupa','avrupa'),('orta-ve-uzak-asya','Orta ve Uzak Asya','asya'),('yurtici-turlar','Yurtiçi Turlar','yurtici'),('afrika','Afrika','afrika')]
bolge_html=''.join(f'<a class="bolge" href="turlar/{s}/"><img src="assets/img/genel/bolge-{g}.jpg" alt="" loading="lazy" width="480" height="360"><div class="ic"><h3>{a}</h3><span data-sayi-kat="{s}">Turları gör →</span></div></a>' for s,a,g in bolge)
def haber_kart(h,kk):
    return f'<article class="kart"><div class="gorsel"><img src="{kk}{h["gorsel"]}" alt="{html.escape(h["baslik"])}" loading="lazy" width="440" height="275"></div><div class="ic"><div class="meta"><span>{ut.tarih_tr(h["tarih"])}</span></div><h3><a href="{kk}haberler/{h["slug"]}/">{html.escape(h["baslik"])}</a></h3><p style="font-size:15px;color:var(--soluk);margin:0">{html.escape(h["ozet"])}</p><div class="alt"><span class="git">Devamını oku →</span></div></div></article>'
son_h=sorted(haberler,key=lambda h:h['tarih'],reverse=True)[:3]
yor_html=''.join(f'<figure class="yorum" style="margin:0"><div class="yildiz" aria-label="5 yıldız">★★★★★</div><h3>{html.escape(y["baslik"])}</h3><p>{html.escape(y["metin"])}</p><div class="kim">{html.escape(y["ad"])} · {html.escape(y["tur"])}</div></figure>' for y in yorumlar)
ld=json.dumps({"@context":"https://schema.org","@type":"TravelAgency","name":"Fas Tur","url":site['alanAdi'],"telephone":[x for x in (site['telefonGoster'],site.get('telefon2Goster')) if x],"email":site['eposta'],"address":{"@type":"PostalAddress","streetAddress":"Güven Mahallesi İnönü Caddesi No:38/106","addressLocality":"Güngören","addressRegion":"İstanbul","addressCountry":"TR"},"foundingDate":"2016","sameAs":["https://www.instagram.com/fasturtravel/","https://www.youtube.com/@Fasturtravel"]},ensure_ascii=False)
ORB=[(s,a,IKON.get(s,'✈️')) for s,a in DOLU]
# 18.11.2026 Hilal Hanım: çarkın gezegenlerinde bizim ürettiğimiz fotoğraflar (Fas = Şafşavan); fotoğraf yoksa ikon
ORB_FOTO={'fas':'assets/img/turlar/buyuk-fas-safsavan.jpg'}
def orb_foto(s_): return ORB_FOTO.get(s_) or next((t['gorsel'] for t in V['turlar'] if t['kategori']==s_ and t.get('aktif') and '/turlar/' in t['gorsel'] and not t['gorsel'].split('/')[-1].startswith('tur_')),'')
uydu=''.join(f'<div class="kol" style="--a:{round(i*360/len(ORB),2)}deg"><div class="uydu"><a href="turlar/{s_}/" style="--r:210px">'+(f'<i class="foto" style="background-image:url({orb_foto(s_)})"></i>' if orb_foto(s_) else f'<i>{ic_}</i>')+f'{ad_}</a></div></div>' for i,(s_,ad_,ic_) in enumerate(ORB))
uydu=uydu.replace('<div class="uydu"><a','<div class="uydu"><a')
seritler=''.join(f'<a href="turlar/{s_}/">'+(f'<span class="ik foto" style="background-image:url({orb_foto(s_)})"></span>' if orb_foto(s_) else f'<span class="ik">{ic_}</span>')+f'{ad_}</a>' for s_,ad_,ic_ in ORB)
IMG='assets/img/karakter/'
def konus(i,img,pos='50% 12%',kapat=''):
    h=[x for x in hikaye if x['id']==i][0]
    return f'<div class="rehber-konus"><span class="foto" style="--p:{pos}"><img src="{IMG}{img}" alt="" loading="lazy" width="120" height="120"></span><div class="balon"><small data-rehber-ad>Yol arkadaşınız</small><p data-hikaye="{i}">{html.escape(h["cumle"])}</p></div></div>'
KATLINK=lambda s_,a_,k: f'<a class="bolge" href="turlar/{s_}/"><img src="assets/img/genel/bolge-{k}.jpg" alt="" loading="lazy" width="480" height="360"><div class="ic"><h3>{a_}</h3><span data-sayi-kat="{s_}">Turları gör →</span></div></a>'
# Hilal Hanım 14.11.2026: karşılığı (turu) olmayan başlık yok. Kart görseli o kategorinin ilk turunun kapağı.
def TURKART(s_):
    ad_=dict(DOLU).get(s_)
    if not ad_: return ''
    g_=next((t['gorsel'] for t in V['turlar'] if t['kategori']==s_ and t.get('aktif')),'')   # Mısır: piramitli Kahire (tur kapağı deniz gemisi)
    return f'<a class="bolge" href="turlar/{s_}/"><img src="{g_}" alt="" loading="lazy" width="480" height="360">{KP.pul(s_,g_)}<div class="ic"><h3>{ad_}</h3><span data-sayi-kat="{s_}">Turları gör →</span></div></a>'   # 23.11.2026: kartpostal pulu + ülke simgeleri (tasarim/kartpostal_pul.py)
# 18.11.2026 Hilal Hanım: ayrı 'Fas ve Kuzey Afrika' bölümü kaldırıldı; Fas ve Mısır Dünya rotalarında, en başta
DUNYA_KART=''.join(TURKART(s_) for s_ in ['fas','misir']+[k for k,_ in DOLU if k not in ('fas','misir')])
umre_k=''.join(f'<a class="mini-kat" href="turlar/{s_}/"><b>{a_}</b><span data-sayi-kat="{s_}">Turları gör →</span></a>' for s_,a_ in [('ekonomik-umre-turlari','Ekonomik umre'),('yurume-mesafeli-umre-turlari','Yürüme mesafeli umre'),('5-yildizli-umre-turlari','5 yıldızlı umre')])
# Hikâye durakları (zoom-through parallax, assets/js/derinlik.js): data-durak olan bölüm 3 derinlik katmanı alır.
# data-arka = arka sahne görseli (veri.js > katmanlar.bolumler.<id>.arka doluysa o kullanılır); data-arka-mobil = telefonda daha hafif sürüm.
def durak(arka='',mobil=''):
    s=' data-durak'
    if arka: s+=f' data-arka="{arka}"'
    if mobil: s+=f' data-arka-mobil="{mobil}"'
    return s
G='assets/img/genel/'
umre_bolum=(f'''<section class="bolum" id="umre" data-tema="altin"{durak(G+'bolge-umre.jpg')}><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket" data-bolum="umre">Bölüm 3 · Umre ve manevi yolculuk</span><h2>Umre ve <em>manevi yolculuk</em></h2></div></div>
{konus('umre','karakter-ifade-3.png','50% 18%')}
<div class="izgara g3" style="margin-top:26px">{umre_k}</div>
</div></section>''' if UMRE else '')   # Umre bölümü (gizliyken boş)
# 06.12.2026 TASLAK (Hilal Hanım onayı bekliyor): Fas önde, yaklaşan turlar yukarıda, "size özel tur" kutusu.
# Fas kartları veri.js'ten: fas kategorisinde, satışı açık her tur adının en yakın kalkışı; fiyat notu turun ilk fiyat notundan.
def fas_one_kartlar():
    sec = {}
    for t in sorted([t for t in tours if t['kategori'] == 'fas' and ut.aktif_mi(t) and t.get('takvimDurum') != 'kapali'], key=lambda t: t.get('baslangic') or ''):
        sec.setdefault(t['ad'], t)
    h = []
    for t in list(sec.values())[:3]:
        k = ut.tur_karti(t, 'Fas', '')
        n = next(iter((t.get('fiyatlar') or {}).get('notlar') or []), '')
        n = n.lstrip('* ').split(';')[0].replace('Fiyatlar ', '').strip()
        if n: n = n[0].upper() + n[1:]
        if n and ut.en_dusuk_fiyat(t):
            k = k.replace('<div class="alt">', f'<p class="kart-not">* {html.escape(n)}</p><div class="alt">', 1)
        h.append(k)
    return ''.join(h)
FAS_ONE = f'''<section class="bolum fas-one" id="fas"><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket">Öne çıkan rota · 2016'dan beri</span><h2>Fas <em>Turları</em></h2><p>Kazablanka'dan Marakeş'e, Fes'ten Şafşavan'a. Türk vatandaşlarına vizesiz, Türkçe rehberli Fas turları.</p></div><a class="btn btn-hat btn-kucuk" href="turlar/fas/">Tüm Fas turları</a></div>
<div class="izgara g3">{fas_one_kartlar()}</div>
</div></section>'''
OZEL_TUR = f'''<section class="bolum"><div class="wrap">
<div class="yakinda ozel-tur"><span class="etiket">Size özel tur</span><h3>Tarihi siz seçin, <em>rotayı birlikte çizelim</em></h3><p>Aileniz, arkadaşlarınız ya da kurumunuz için; Fas'ta ya da dilediğiniz ülkede, istediğiniz tarihte ve sürede butik bir tur planlıyoruz. Kişi sayısını, tarihi ve gitmek istediğiniz yerleri yazmanız yeterli; programı ve fiyatı size özel hazırlayalım.</p>
<div class="dugmeler"><a class="btn btn-ana" href="talep/">Size özel tur isteyin</a><a class="btn btn-wa" href="https://wa.me/{site['whatsapp']}?text=Merhaba%2C%20size%20%C3%B6zel%20tur%20planlamak%20istiyorum." target="_blank" rel="noopener">WhatsApp'tan yazın</a></div></div>
</div></section>'''
home=f'''<section class="kahraman" id="yola-cikis"{durak()}><div class="harita" data-harita aria-label="Fas turu rotası haritası"><canvas aria-hidden="true"></canvas><div class="etiketler"></div></div><div class="slaytlar" aria-hidden="true">
<!-- İLERİDE VİDEO: karakter konuşan Flow/Codex videosu gelince .rehber-hero içindeki görselin yerine bir video etiketi konur (dosya: assets/video/rehber-hero.mp4, sessiz başlar, poster = karakter-tam-boy.png). Arka plan videosu için: assets/video/hero.mp4. -->
<div class="slayt" style="background-image:url(assets/img/genel/hero-fas.jpg)"></div><div class="slayt" style="background-image:url(assets/img/genel/hero-asya.jpg)"></div><div class="slayt" style="background-image:url(assets/img/genel/hero-avrupa.jpg)"></div><div class="slayt" style="background-image:url(assets/img/genel/hero-rusya.jpg)"></div></div>
<div class="wrap"><div>
<span class="etiket" data-bolum="yola-cikis">Bölüm 1 · Yola çıkış</span>
<h1>Dünyayı Keşfetmenin<em>Butik Yolu</em></h1>
<p class="alt" data-i18n="ana.alt">{"Umre • " if UMRE else ""}Afrika • Avrupa • Asya • Amerika</p>
<p class="ic-p" data-i18n="ana.ic">Herkese uygun tatil seçenekleri. Yol arkadaşınız sizi rotaya götürsün.</p>
<form class="arama" action="turlar/" method="get" role="search">
<input type="search" name="q" placeholder="Nereye gitmek istersiniz?" data-i18n-attr="placeholder:ana.arama" aria-label="Tur veya şehir ara">
<select name="k" aria-label="Kategori"><option value="" data-i18n="ana.tumkat">Tüm kategoriler</option>{kopt}</select>
<button class="btn btn-ana" type="submit" data-i18n="ana.ara">Tur ara</button></form>
<div class="hizli">{ust_kat}</div></div>
<div class="rehber-hero"><div class="balon ust"><small data-rehber-ad>Yol arkadaşınız</small><p data-hikaye="harita">{html.escape(hikaye[1]['cumle'])}</p><div class="rota-sec" data-rota-sec role="group" aria-label="Haritada rota seçin" hidden></div></div>
<div class="sahne-kisi"><img src="{IMG}karakter-tam-boy.webp" alt="Fas Tur yol arkadaşı" width="560" height="1632" fetchpriority="high"><i class="golge" aria-hidden="true"></i></div></div></div>
<span class="kaydir">Kaydır · yola çık</span></section>
{FAS_ONE}
<section class="bolum kum"><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket">Yaklaşan tarihler</span><h2>Yaklaşan <em>Turlar</em></h2><p>Yerinizi şimdiden ayırtmak için talebinizi bırakın.</p></div><a class="btn btn-hat btn-kucuk" href="turlar/">Tüm turlar</a></div>
<!--yaklasan--><div class="takvim gizli" data-yaklasan></div>
<div class="yakinda" data-yakinda><span class="etiket">Yeni dönem</span><h3>Yeni dönem tarihleri <em>yakında</em></h3><p>Güncel tarih, fiyat ve kontenjan bilgisi için ekibimize ulaşın; ilgilendiğiniz rotayı yazın, size dönüş yapalım. Önceki dönem programlarını incelemek için Turlar sayfasına göz atabilirsiniz.</p>
<div class="dugmeler"><a class="btn btn-ana" href="talep/">Talep Bırakın</a><a class="btn btn-wa" data-wa href="https://wa.me/{site['whatsapp']}" target="_blank" rel="noopener">WhatsApp</a><a class="btn btn-hat" href="turlar/">Önceki dönem programları</a></div></div><!--/yaklasan-->
</div></section>
{OZEL_TUR}
<section class="bolum koyu-bolum" id="yorunge"{durak()}><canvas class="harita-zemin" data-harita-zemin aria-hidden="true"></canvas><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket" data-bolum="yorunge">Bölüm 2 · Rotanı seç</span><h2>Hangi <em>Rotaya</em> Gidiyoruz?</h2></div></div>
<div class="yorunge-duzen"><div><div class="sistem" aria-label="Destinasyonlar">
<div class="halka"></div><div class="halka ic"></div><div class="yorunge">{uydu}</div>
<a class="merkez portre" href="turlar/" aria-label="Tüm turlar"><img src="{IMG}karakter-portre-2.webp" alt="" width="320" height="370" loading="lazy" decoding="async"></a></div>
<div class="seritler" aria-label="Destinasyonlar">{seritler}</div></div>
<div>{konus('yorunge','karakter-ifade-2.png','50% 18%')}<p class="soluk-p">Gezegenlere dokunun; her biri o bölgenin tur listesini açar.</p><a class="btn btn-hat btn-kucuk" href="turlar/">Tüm turlar</a></div></div>
</div></section>
<section class="bolum" id="dunya" data-tema="turkuaz"{durak(G+'hero-avrupa.jpg',G+'bolge-avrupa.jpg')}><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket" data-bolum="dunya">Bölüm 3 · Dünya Rotaları</span><h2>Dünya <em>Rotaları</em></h2></div></div>
{konus('dunya','karakter-portre-4.png','50% 14%')}
<div class="izgara g3" style="margin-top:26px">{DUNYA_KART}</div>
</div></section>
<section class="bolum takvim-bant-bolum"><div class="wrap"><a class="takvim-bant" href="tur-takvimi/">
<span class="tb-kolaj" aria-hidden="true"><i style="background-image:url(assets/img/turlar/buyuk-fas-safsavan.jpg)"></i><i style="background-image:url(assets/img/turlar/misir-nil.jpg)"></i><i style="background-image:url(assets/img/turlar/urdun-petra.jpg)"></i><i style="background-image:url(assets/img/turlar/japonya-fuji.jpg)"></i><i style="background-image:url(assets/img/turlar/bosna-mostar.jpg)"></i><i style="background-image:url(assets/img/turlar/rusya-lapland-kuzey-isiklari.jpg)"></i></span>
<span class="tb-ic"><span class="tb-etiket">KALKIŞLAR · TARİHLER · FİYATLAR</span><b class="tb-baslik">TUR TAKVİMİ</b><span class="tb-dugme">Tüm turlar için tıklayın <span aria-hidden="true">→</span></span></span>
</a></div></section>
{umre_bolum}
<section class="bolum kum" id="rota-sesleri" data-tema="mor"{durak(G+'hero-asya.jpg',G+'bolge-asya.jpg')}><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket" data-bolum="muzik">Bölüm 4 · Rota sesleri</span><h2>Yolculuk <em>Müzikleri</em></h2><p>Her rotanın bir ruh hâli var. Dinlemek için bir parçaya dokunun; ses yalnız siz başlatınca çalar.</p></div></div>
{konus('muzik','karakter-ifade-2.png','50% 18%')}
<div class="muzik-izgara" data-muzik-kartlar></div>
</div></section>
<section class="bolum kum"><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket">Süreç</span><h2>Talep bırakın, <em>size dönelim</em></h2><p>Sitede online ödeme ve üyelik yoktur; bilgi ve rezervasyon talebiniz ekibimize ulaşır.</p></div></div>
<div class="izgara g3 adimlar">
<div class="adim"><h3>Turu seçin</h3><p>Turlar sayfasından rotanıza ve süreye göre filtreleyin, programı inceleyin.</p></div>
<div class="adim"><h3>Talebinizi gönderin</h3><p>Formu doldurun ya da WhatsApp / telefonla ulaşın. Kişi sayısı ve tarih tercihinizi yazmanız yeterli.</p></div>
<div class="adim"><h3>Size dönüş yapalım</h3><p>Güncel tarih, fiyat ve kontenjan bilgisini ekibimiz sizinle paylaşır.</p></div>
</div></div></section>
<section class="bolum"><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket">Hakkımızda</span><h2>2016&#039;dan beri <em>butik tur anlayışı</em></h2><p>Fas turlarıyla yola çıktık; bugün farklı kıtalara kişisel ve grup turları düzenliyoruz. Her rotayı titizlikle planlıyor, her ayrıntıyı özenle düşünüyoruz.</p></div><a class="btn btn-hat btn-kucuk" href="hakkimizda/">Bizi tanıyın</a></div>
<div class="izgara g4">
<div class="deger"><h3>Müşteri odaklılık</h3><p>Her adımda misafir memnuniyetini ön planda tutarız.</p></div>
<div class="deger"><h3>Şeffaflık</h3><p>Rezervasyon ve ücretlendirmede açık olmayı ilke ediniriz.</p></div>
<div class="deger"><h3>Kalite</h3><p>Seçtiğimiz ortaklar ve hizmetlerle kaliteyi gözetiriz.</p></div>
<div class="deger"><h3>Güven</h3><p>Veri güvenliği ve seyahat emniyeti önceliğimizdir.</p></div>
</div></div></section>
<section class="bolum kum"><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket">Gezi notları</span><h2>Haberler ve <em>Rehberler</em></h2></div><a class="btn btn-hat btn-kucuk" href="haberler/">Tüm yazılar</a></div>
<div class="izgara g3">{''.join(haber_kart(h,'') for h in son_h)}</div></div></section>
<section class="bolum" id="anilar"><div class="wrap">
<div class="bolum-baslik"><div><span class="etiket">Misafir anıları</span><h2>Yolculuk <em>Anıları</em></h2></div></div>
<div class="ani-duvar gizli" data-anilar></div>
<div class="yakinda ani-cagri" data-ani-cagri><span class="etiket">Anılarınızı bekliyoruz</span><h3>Fas Tur ile yolculuk ettiniz mi?<br><em>Anınızı paylaşın</em></h3><p>Fotoğraflı anılar ve yorumlar, misafirimizin izniyle burada yer alacak. Anınızı bize WhatsApp&#039;tan ya da talep formundan iletebilirsiniz; ayrıca Instagram hesabımızda da yolculuk karelerimizi bulabilirsiniz.</p>
<div class="dugmeler"><a class="btn btn-ana" href="talep/">Anımı paylaşmak istiyorum</a><a class="btn btn-wa" data-wa href="https://wa.me/{site['whatsapp']}" target="_blank" rel="noopener">WhatsApp</a><a class="btn btn-hat" href="https://www.instagram.com/fasturtravel/" target="_blank" rel="noopener">Instagram</a></div></div>
</div></section>
<section class="bolum kum" id="sira-sizde"{durak(G+'hero-fas.jpg',G+'bolge-fas.jpg')}><div class="wrap"><div class="cagri"><div><span class="etiket" data-bolum="sira-sizde">Bölüm 5 · Sıra sizde</span><h2>Hayalinizdeki turu birlikte <em>planlayalım</em></h2>{konus('sira-sizde','karakter-ifade-1.png','50% 18%')}</div>
<div class="dugmeler"><a class="btn btn-ana" href="talep/">Talep Bırakın</a><a class="btn btn-wa" data-wa href="https://wa.me/{site['whatsapp']}" target="_blank" rel="noopener">WhatsApp</a></div></div></div></section>'''
yaz('index.html',ut.kabuk(V,'Fas Tur Seyahat Acentesi | '+('Umre, ' if UMRE else '')+'Fas, Mısır, Avrupa ve Asya Turları','TÜRSAB A Grubu (Belge No 9165). Her perşembe Fas turu, Nil cruise\'lu Büyük Mısır, Japonya, Özbekistan ve daha fazlası. WhatsApp 0532 356 69 59.','./','',home,sayfa='ana',ek_script='<script defer src="assets/img/harita/harita-veri.js"></script>\n<script defer src="assets/js/harita.js"></script>\n<script defer src="assets/js/ucus.js"></script>\n',ek_head=f'<script type="application/ld+json">{ld}</script>'))

# ---------------- hakkımızda
hk=P['sayfalar']['hakkimizda']
hk=hk.split('<h2>Kurumsal Bilgiler</h2>')[0]
hk=hk.replace('<h2>Değerlerimiz</h2>','<h2>Değerlerimiz</h2><ul><li><strong>Müşteri odaklılık:</strong> Her adımda misafir memnuniyetini ön planda tutarız.</li><li><strong>Şeffaflık:</strong> Rezervasyon ve ücretlendirmede tam şeffaflık sağlarız.</li><li><strong>Kalite:</strong> Seçtiğimiz ortaklar ve hizmetlerle yüksek kaliteyi gözetiriz.</li><li><strong>Güven:</strong> Veri güvenliği ve seyahat emniyeti önceliğimizdir.</li><li><strong>Yenilikçilik:</strong> Sürekli gelişimle sektöre değer katan çözümler üretiriz.</li></ul>')
hk=hk.replace('<h3>Güvenilir ve İnovatif Ortak</h3>','<h2>Vizyonumuz</h2><h3>Güvenilir ve İnovatif Ortak</h3>').replace('<h3>Kişiye Özel Deneyimler</h3>','<h2>Misyonumuz</h2><h3>Kişiye Özel Deneyimler</h3>')
kurumsal=f'''<h2>Kurumsal bilgiler</h2>
<ul><li><strong>Şirket unvanı:</strong> {site['unvanTam']}</li><li><strong>Adres:</strong> {site['adres']}</li><li><strong>Telefon:</strong> <a href="tel:{site['telefon']}">{site['telefonGoster']}</a>{(' · <a href="https://wa.me/'+site['whatsapp2']+'?text=Merhaba%2C%20bilgi%20almak%20istiyorum." target="_blank" rel="noopener">WhatsApp: '+site['telefon2Goster']+'</a>') if site.get('whatsapp2') else ''}</li><li><strong>E-posta:</strong> <a href="mailto:{site['eposta']}">{site['eposta']}</a></li><li><strong>Vergi dairesi / no:</strong> Güngören Vergi Dairesi · 6400301337</li><li data-tursab><strong>TÜRSAB belge no:</strong> <span data-tursab-no>{html.escape(site.get('tursab') or '[?]')}</span></li></ul>
<!-- TÜRSAB belge no: firmadan alınacak, veri.js > site.tursab alanına yazılacak; "[?]" iken sitede gizli kalır (site.js). -->
<p><a class="btn btn-ana" href="../talep/">Bilgi / Rezervasyon Talebi</a></p>'''
yaz('hakkimizda/index.html',ut.kabuk(V,'Hakkımızda','Fas Tur, 2016\'dan beri butik hizmet anlayışıyla tur düzenliyor. Vizyonumuz, misyonumuz ve değerlerimiz.','../','hakkimizda/',
 sp('Hakkımızda','Butik hizmet anlayışıyla, her seyahati unutulmaz bir anıya dönüştürüyoruz.',[('Hakkımızda',None)],'../')+f'<div class="dar"><div class="metin">{hk}{kurumsal}</div></div>',sayfa='hakkimizda'))

# ---------------- seyahat ipuçları
si=P['sayfalar']['seyahat_ipuclari'].split('<h3>İçindekiler</h3>')[0]
si=si.replace('Kampanyaları takip etmek için bültenimize abone olabilirsiniz: <strong>fasturtravel.com</strong>.','Kampanyaları takip etmek için sitemizi ve Instagram hesabımızı izleyebilirsiniz.')
si=si.replace(' Fırsatları kaçırmamak için e-bültenimize abone olmayı unutmayın.','')
si=si.replace(f'Size en uygun uçuş ve kampanyalar için bizimle iletişime geçin: <strong>{site["eposta"]}</strong> veya iletişim sayfamızdan.',f'Size en uygun uçuş ve kampanyalar için bizimle iletişime geçin: <strong>{site["eposta"]}</strong> veya <a href="../iletisim/">iletişim sayfamızdan</a>.')   # 25.12.2026: adres koda yazılmaz, veri.js site.eposta'dan gelir
si='<!-- Eski sitedeki "bülten aboneliği" cümleleri çıkarıldı (yeni sitede bülten yok). -->\n'+si
yaz('seyahat-ipuclari/index.html',ut.kabuk(V,'Seyahat İpuçları','Uçuşu daha konforlu ve bütçe dostu yapmak için pratik öneriler: bilet, uçuş öncesi hazırlık, uçuş sırası ve varış.','../','seyahat-ipuclari/',
 sp('Seyahat İpuçları',P['sayfalar']['seyahat_ipuclari_lead'],[('Seyahat İpuçları',None)],'../')+f'<div class="dar"><div class="metin">{si}</div></div>',sayfa='ipuclari'))

# ---------------- haberler
liste=''.join(haber_kart(h,'../') for h in sorted(haberler,key=lambda h:h['tarih'],reverse=True))
yaz('haberler/index.html',ut.kabuk(V,'Haberler ve Gezi Rehberleri','Fas, Rusya, Japonya ve daha fazlası: Fas Tur\'dan gezi rehberleri, rota notları ve sık sorulan sorular.','../','haberler/',
 sp('Haberler','Gezi rehberleri, rota notları ve sık sorulan sorular.',[('Haberler',None)],'../')+f'<div class="wrap" style="padding:36px 0 64px"><div class="izgara g3">{liste}</div></div>',sayfa='haberler'))
orig={h['id']:h for h in P['haberler']}
def yazi_ld(h, govde):
    # Gezi notları SEO (14.11.2026): makale + sık sorulan sorular yapısal verisi (Google zengin sonuç)
    alan=site['alanAdi'].rstrip('/')+'/'
    d=[{"@context":"https://schema.org","@type":"BlogPosting","headline":h['baslik'],"description":h.get('ozet',''),"datePublished":h['tarih'],"dateModified":h.get('guncelleme',h['tarih']),
        "image":alan+h['gorsel'],"author":{"@type":"Organization","name":h.get('yazar','Fas Tur')},"publisher":{"@type":"Organization","name":"Fas Tur","logo":{"@type":"ImageObject","url":alan+"assets/img/genel/logo/fastur-logo-kare.png"}},
        "mainEntityOfPage":alan+'haberler/'+h['slug']+'/',"inLanguage":"tr-TR"}]
    sss=re.findall(r'<details class="sss"><summary>(.*?)</summary><p>(.*?)</p></details>',govde,re.S) or yapisal.numarali_sss(govde)   # "20 soru" yazısı: numaralı başlıklar (16.12.2026)
    if sss: d.append({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":re.sub('<[^>]+>','',q),"acceptedAnswer":{"@type":"Answer","text":re.sub('<[^>]+>','',a)}} for q,a in sss]})
    return ''.join('<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False)+'</script>\n' for x in d)
for h in haberler:
    if h.get('govdeDosya'):   # yeni yazılar: tasarim/kaynak/yazilar/<slug>.html (elle yazılır)
        govde=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'kaynak','yazilar',h['govdeDosya']),encoding='utf-8').read()
    else:
        govde=parcala(orig[h['eskiId']]['govde'])
    diger=[x for x in sorted(haberler,key=lambda x:x['tarih'],reverse=True) if x['slug']!=h['slug']][:3]
    body=f'''{sp(h['baslik'],'',[('Haberler','../'),(h['baslik'],None)],'../../')}
<div class="dar"><div class="haber-kapak"><img src="../../{h['gorsel']}" alt="{html.escape(h['baslik'])}" width="1100" height="550"></div>
<div class="metin makale"><div class="meta-satir">{ut.tarih_tr(h['tarih'])} · {html.escape(h['yazar'])}</div>{govde}
<p style="margin-top:2em">{f'<a class="btn btn-ana" href="../../tur/{h["tur"]}/">Tur programını inceleyin</a> ' if h.get('tur') else ''}<a class="btn {'btn-hat' if h.get('tur') else 'btn-ana'}" href="../../talep/">Bu rota için bilgi alın</a></p></div></div>
<section class="bolum kum"><div class="wrap"><h2>Diğer yazılar</h2><div class="izgara g3">{''.join(haber_kart(x,'../../') for x in diger)}</div></div></section>'''
    # seoBaslik/seoAciklama: yalnız Google'da görünen başlık/açıklama; sayfadaki başlık (h1) ve kart özeti değişmez (24.12.2026)
    yaz(f'haberler/{h["slug"]}/index.html',ut.kabuk(V,h.get('seoBaslik') or h['baslik'],h.get('seoAciklama') or h['ozet'] or h['baslik'],'../../',f'haberler/{h["slug"]}/',body,sayfa='haberler',og_gorsel=h['gorsel'],ek_head=yazi_ld(h,govde)))

# ---------------- iletişim
S=site
def satir(ic,b,x): return f'<div class="iletisim-satir"><div>{ic}</div><div><b>{b}</b>{x}</div></div>'
ilet=f'''<div class="wrap form-duzen" style="grid-template-columns:1fr 1fr">
<div class="kutu"><h2>Fas Tur</h2>
{satir('📞','Telefon',f'<a href="tel:{S["telefon"]}">{S["telefonGoster"]}</a>')}
{satir('💬','WhatsApp',f'<a data-wa href="https://wa.me/{S["whatsapp"]}" target="_blank" rel="noopener">{S["telefonGoster"]}</a>'+(f'<br><a href="https://wa.me/{S["whatsapp2"]}?text=Merhaba%2C%20bilgi%20almak%20istiyorum." target="_blank" rel="noopener">{S["telefon2Goster"]}</a>' if S.get('whatsapp2') else ''))}
{satir('✉️','E-posta',f'<a href="mailto:{S["eposta"]}">{S["eposta"]}</a>')}
{satir('📍','Adres',S['adres'])}
{satir('🕘','Çalışma saatleri',S['calisma']+' arasında yanıtlıyoruz')}
{satir('📷','Instagram','<a href="https://www.instagram.com/fasturtravel/" target="_blank" rel="noopener">@fasturtravel</a>')}
{satir('▶️','YouTube','<a href="https://www.youtube.com/@Fasturtravel" target="_blank" rel="noopener">@Fasturtravel</a>')}
</div>
<div class="kutu"><h2>Hızlı talep</h2><p style="color:var(--soluk)">Tur, tarih ve kişi sayısını yazdığınız talep formu ile bize ulaşın; ekibimiz size dönüş yapsın. Sitede online ödeme alınmaz.</p>
<a class="btn btn-ana btn-blok" href="../talep/">Bilgi / Rezervasyon Talebi</a><div style="height:10px"></div>
<a class="btn btn-wa btn-blok" data-wa href="https://wa.me/{S['whatsapp']}" target="_blank" rel="noopener">WhatsApp ile yazın</a></div></div>'''
yaz('iletisim/index.html',ut.kabuk(V,'İletişim','Fas Tur iletişim: telefon, WhatsApp, e-posta ve adres. Bilgi ve rezervasyon talebi için bize ulaşın.','../','iletisim/',
 sp('İletişim','Her türlü görüş, talep ve öneriniz için buradayız.',[('İletişim',None)],'../')+ilet,sayfa='iletisim'))

# ---------------- talep formu
talep=f'''<div class="wrap form-duzen">
<form class="kutu" data-talep novalidate>
<h2 data-i18n="talep.baslik">Bilgi / Rezervasyon Talebi</h2>
<p style="color:var(--soluk)" data-i18n="talep.aciklama">Talebiniz ekibimize ulaşır; size telefon, WhatsApp veya e-posta ile dönüş yapılır. Bu form ödeme almaz; rezervasyon, bilgi verildikten sonra netleşir.</p>
<div class="alan"><label for="t-tur" data-i18n="talep.tur">İlgilendiğiniz tur</label><select id="t-tur" name="tur"><option value="" data-i18n="talep.tur0">Henüz karar vermedim / genel bilgi</option></select></div>
<div class="iki"><div class="alan"><label for="t-ad" data-i18n="talep.ad">Ad soyad *</label><input id="t-ad" name="ad" required autocomplete="name"></div>
<div class="alan"><label for="t-tel" data-i18n="talep.tel">Telefon *</label><input id="t-tel" name="telefon" type="tel" required autocomplete="tel" placeholder="05xx xxx xx xx"></div></div>
<div class="alan"><label for="t-eposta" data-i18n="talep.eposta">E-posta</label><input id="t-eposta" name="eposta" type="email" autocomplete="email"></div>
<div class="iki"><div class="alan"><label for="t-yet" data-i18n="talep.yetiskin">Yetişkin sayısı</label><input id="t-yet" name="yetiskin" type="number" min="0" max="50" value="1"></div>
<div class="alan"><label for="t-coc" data-i18n="talep.cocuk">Çocuk sayısı</label><input id="t-coc" name="cocuk" type="number" min="0" max="50" value="0"></div></div>
<div class="alan"><label for="t-tarih" data-i18n="talep.tarih">Tercih ettiğiniz tarih / dönem</label><input id="t-tarih" name="tarih" placeholder="Örn. Mart 2027 ya da fark etmez"></div>
<div class="alan"><label for="t-not" data-i18n="talep.not">Notunuz</label><textarea id="t-not" name="not" placeholder="Sorularınızı yazabilirsiniz. Lütfen sağlık durumu, din/mezhep gibi özel nitelikli kişisel bilgi yazmayın."></textarea></div>
<input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none" aria-hidden="true">
<div class="alan onay"><input id="t-kvkk" name="kvkk" type="checkbox" required><label for="t-kvkk" style="margin:0;font-weight:400">Kişisel verilerimin talebime dönüş yapılması amacıyla işlenmesine ilişkin <a href="../kisisel-verilerin-korunmasi/" target="_blank" rel="noopener">Kişisel Verilerin Korunması Politikası</a>&#039;nı okudum, açık rıza veriyorum. *</label></div>
<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:6px"><button class="btn btn-ana" type="submit" data-gonder data-i18n="talep.gonder">Talebi gönder</button><button class="btn btn-wa" type="button" data-wa-gonder>WhatsApp ile gönder</button></div>
<div class="durum gizli" role="status" aria-live="polite" data-durum></div>
</form>
<aside class="yan"><div class="kutu"><h3>Doğrudan ulaşın</h3>
{satir('📞','Telefon',f'<a href="tel:{S["telefon"]}">{S["telefonGoster"]}</a>')}{satir('💬','WhatsApp',f'<a data-wa href="https://wa.me/{S["whatsapp"]}" target="_blank" rel="noopener">{S["telefonGoster"]}</a>'+(f'<br><a href="https://wa.me/{S["whatsapp2"]}?text=Merhaba%2C%20bilgi%20almak%20istiyorum." target="_blank" rel="noopener">{S["telefon2Goster"]}</a>' if S.get('whatsapp2') else ''))}{satir('🕘','Çalışma saatleri',S['calisma'])}</div>
<div class="kutu" style="font-size:14px;color:var(--soluk)">Formda yalnız ad, telefon, e-posta, tur, kişi sayısı, tarih ve notunuz istenir. Verileriniz yalnız talebinize dönüş yapmak için kullanılır.</div></aside></div>
<!-- Form yöntemi: Formsubmit (ajax) -> veri.js site.formEposta; ilk gönderimde Formsubmit bu adrese bir ONAY e-postası yollar, firma onaylamalı. Yedek: WhatsApp düğmesi (sunucu gerektirmez). -->'''
yaz('talep/index.html',ut.kabuk(V,'Bilgi / Rezervasyon Talebi','Fas Tur bilgi ve rezervasyon talep formu: tur, kişi sayısı ve tarih tercihinizi bırakın, size dönüş yapalım.','../','talep/',
 sp('Bilgi / Rezervasyon Talebi','Tur, kişi sayısı ve tarih tercihinizi bırakın; size dönüş yapalım.',[('Talep formu',None)],'../').replace('<h1>','<h1 data-i18n="talep.baslik">').replace('<p>Tur, kişi','<p data-i18n="talep.ozet">Tur, kişi')+talep,sayfa='talep'))

# ---------------- hukuki sayfalar
HK='<!-- FİRMA VE HUKUKÇU KONTROLÜ BEKLİYOR: bu metin eski fasturtravel.com sitesinden aynen taşındı (12.11.2026). Yayından önce firma ve hukukçu gözden geçirmelidir. -->\n'
legal=[('kisisel_verilerin_korunmasi','kisisel-verilerin-korunmasi','Kişisel Verilerin Korunması','','Fas Tur kişisel verilerin korunması (KVKK) politikası: işlenen veriler, amaçlar, saklama süresi ve haklarınız.'),
 ('gizlilik_sozlesmesi','gizlilik-sozlesmesi','Gizlilik Sözleşmesi','','Fas Tur gizlilik sözleşmesi: verilerinizin toplanması, kullanılması ve korunmasına ilişkin esaslar.'),
 ('kullanici_sozlesmesi','kullanici-sozlesmesi','Kullanıcı Sözleşmesi','<!-- DİKKAT: eski metinde "kayıt ve hesap" maddeleri var; yeni sitede üyelik/oturum açma YOK. Hukukçu bu maddeleri sadeleştirmeli. -->\n','Fas Tur kullanıcı sözleşmesi: siteyi kullanırken geçerli koşullar.'),
 ('tur_ve_otel_satis_sozlesmesi','tur-ve-otel-satis-sozlesmesi','Tur ve Otel Satış Sözleşmesi','','Fas Tur paket tur / tur ve otel satış sözleşmesi örneği.')]
for f,slug,ad_,ek,desc in legal:
    g=P['sayfalar'][f]
    g=re.split(r'<h3>(İçindekiler|Veri Sorumlusu|Site Sahibi)</h3>',g)[0]
    body=sp(ad_,P['sayfalar'][f+'_lead'],[(ad_,None)],'../')+f'<div class="dar"><div class="metin">{HK}{ek}{g}</div></div>'
    yaz(f'{slug}/index.html',ut.kabuk(V,ad_,desc,'../',f'{slug}/',body,sayfa='hukuki'))

# ---------------- 404, robots, favicon
ROBOTS_METNI = '# Fas Tur — fasturtravel.com\n# Sitedeki metin, görsel ve video içerikleri Okyay Turizmcilik Ltd. Şti.\'ye aittir.\n# "Okay" karakteri gerçek bir kişinin izniyle üretilmiş dijital ikizdir; görselleri/videoları\n# kopyalanamaz, çoğaltılamaz, yapay zekâ eğitiminde ya da üretiminde kullanılamaz.\n# (Firma kuralı, 13.11.2026 — yalnız Hilal Hanım\'ın açık talimatıyla değişir.)\n\nUser-agent: *\nContent-Signal: search=yes, ai-train=no, ai-input=no\nAllow: /\nDisallow: /assets/img/karakter/\nDisallow: /assets/video/\n\n# Görsel arama botları: görseller listelenmesin\nUser-agent: Googlebot-Image\nDisallow: /\nUser-agent: msnbot-media\nDisallow: /\nUser-agent: YandexImages\nDisallow: /\n\n# Yapay zekâ ARAMA botları (Hilal Hanım, 26.12.2026): yalnız yazı sayfaları açık;\n# görsel, video ve Okay dosyaları kapalı; eğitimde kullanılamaz (ai-train=no)\nUser-agent: OAI-SearchBot\nUser-agent: ChatGPT-User\nUser-agent: Claude-SearchBot\nUser-agent: Claude-User\nUser-agent: PerplexityBot\nUser-agent: Perplexity-User\nContent-Signal: search=yes, ai-input=yes, ai-train=no\nDisallow: /assets/img/\nDisallow: /assets/video/\nAllow: /\n\n# Yapay zekâ eğitim / içerik toplama botları\nUser-agent: GPTBot\nDisallow: /\nUser-agent: ClaudeBot\nDisallow: /\nUser-agent: Claude-Web\nDisallow: /\nUser-agent: anthropic-ai\nDisallow: /\nUser-agent: CCBot\nDisallow: /\nUser-agent: Google-Extended\nDisallow: /\nUser-agent: GoogleOther\nDisallow: /\nUser-agent: Google-CloudVertexBot\nDisallow: /\nUser-agent: Applebot-Extended\nDisallow: /\nUser-agent: Bytespider\nDisallow: /\nUser-agent: Amazonbot\nDisallow: /\nUser-agent: meta-externalagent\nUser-agent: meta-externalfetcher\nUser-agent: FacebookBot\n# Tek istisna (Hilal Hanım, 21.12.2026): WhatsApp/Meta bağlantı önizlemesi için yalnız paylaşım resmi\nAllow: /assets/img/genel/fastur-paylasim-fes.jpg\nDisallow: /\nUser-agent: cohere-ai\nDisallow: /\nUser-agent: cohere-training-data-crawler\nDisallow: /\nUser-agent: Diffbot\nDisallow: /\nUser-agent: omgili\nDisallow: /\nUser-agent: omgilibot\nDisallow: /\nUser-agent: MistralAI-User\nDisallow: /\nUser-agent: DuckAssistBot\nDisallow: /\nUser-agent: YouBot\nDisallow: /\nUser-agent: AI2Bot\nDisallow: /\nUser-agent: Ai2Bot-Dolma\nDisallow: /\nUser-agent: ImagesiftBot\nDisallow: /\nUser-agent: Timpibot\nDisallow: /\nUser-agent: Kangaroo Bot\nDisallow: /\nUser-agent: PetalBot\nDisallow: /\nUser-agent: img2dataset\nDisallow: /\n\nSitemap: https://fasturtravel.com/sitemap.xml\n'
k404='''<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sayfa bulunamadı | Fas Tur</title><meta name="robots" content="noindex">
<style>
body{margin:0;min-height:100vh;display:grid;place-items:center;background:#fffaf3;color:#1f2a37;font:400 17px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;text-align:center;padding:24px}
h1{font:600 clamp(34px,7vw,64px)/1.1 Georgia,serif;color:#12385a;margin:12px 0}
p{color:#5b6776;max-width:480px;margin:0 auto 24px}
a{display:inline-block;padding:13px 24px;border-radius:999px;background:#f08a1c;color:#fff;text-decoration:none;font-weight:700;margin:4px}
a.g{background:none;border:2px solid #12385a;color:#12385a}
.logo{width:150px;height:auto}
</style></head>
<body><div>
<img class="logo" id="lg" alt="Fas Tur" src="">
<h1>Bu sayfa taşınmış olabilir</h1>
<p id="msj">Aradığınız sayfa yeni sitemizde bulunamadı ya da adresi değişti. Ana sayfadan veya turlar listesinden devam edebilirsiniz.</p>
<a id="ev" href="/">Ana sayfa</a><a id="tr" class="g" href="/turlar/">Turlar</a><a id="tl" class="g" href="/talep/">Talep formu</a>
</div>
<script>
/* Eski .php adreslerini yeni adrese yönlendirir. GitHub test adresinde (…github.io/fastur-web/) kök klasör farklıdır, alan adında '/' dir. */
(function(){
  var p=location.pathname, base=location.hostname.slice(-10)==='github.io' ? '/'+p.split('/')[1]+'/' : '/';
  document.getElementById('ev').href=base; document.getElementById('tr').href=base+'turlar/'; document.getElementById('tl').href=base+'talep/';
  document.getElementById('lg').src=base+'assets/img/genel/logo/fastur-logo-koyu.svg';
  var rel=p.slice(base.length), q=new URLSearchParams(location.search);
  var s=document.createElement('script'); s.src=base+'assets/js/eski-adresler.js';
  s.onload=function(){
    var E=window.ESKI||{}, hedef=null;
    if(rel==='tur_detay.php') hedef=E.tur[q.get('id')];
    else if(rel==='turlar.php') hedef=q.get('kategori_id') ? E.kategori[q.get('kategori_id')] : 'turlar/';
    else if(rel==='haber_detay.php') hedef=E.haber[q.get('id')] || 'haberler/';
    else if(E.sayfa && rel in E.sayfa) hedef=E.sayfa[rel];
    if(hedef!==null && hedef!==undefined) location.replace(base+hedef);
  };
  document.head.appendChild(s);
  /* Ziyaret ölçümü (03.12.2026): bu sayfa site.js kullanmaz; kimlik için ozet.js, sonra olcum.js ayrıca yüklenir. Onaysız Google'a istek gitmez. */
  window.FT_OLCUM_KOK=base;
  var o=document.createElement('script'); o.src=base+'assets/js/ozet.js';
  o.onload=function(){ var g=document.createElement('script'); g.src=base+'assets/js/olcum.js?v=dae6f609'; document.body.appendChild(g); };
  document.head.appendChild(o);
})();
</script></body></html>
'''
# ---------------- YZ Film & Animasyon (Hilal Hanım 19.11.2026): Hill ve Aşçı Oğuz
# Videolar YouTube'dan gelir: Hilal Hanım "videoları çek" deyince veri.js > yzFilm.karakterler[].videolar[] {baslik, youtubeId, tarih} doldurulur.
YZ = V.get('yzFilm') or {}
YZ_AD = YZ.get('menu', 'YZ Film & Animasyon')


def yz_gorsel(k, kk):
    g = kk + k['gorsel']
    return (f'<picture><source type="image/webp" srcset="{g}.webp">'
            f'<img src="{g}.jpg" alt="{ut.e(k["ad"])}" width="720" height="1280" loading="lazy"></picture>')


YZ_HALKA = '<svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="96"/><circle cx="100" cy="100" r="80" class="ince"/><g class="cizgi"><line x1="100" y1="6" x2="100" y2="16" transform="rotate(0 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(6 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(12 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(18 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(24 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(30 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(36 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(42 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(48 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(54 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(60 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(66 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(72 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(78 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(84 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(90 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(96 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(102 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(108 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(114 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(120 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(126 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(132 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(138 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(144 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(150 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(156 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(162 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(168 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(174 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(180 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(186 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(192 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(198 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(204 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(210 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(216 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(222 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(228 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(234 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(240 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(246 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(252 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(258 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(264 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(270 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(276 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(282 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(288 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(294 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(300 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(306 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(312 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(318 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(324 100 100)"/><line x1="100" y1="6" x2="100" y2="16" transform="rotate(330 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(336 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(342 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(348 100 100)"/><line x1="100" y1="6" x2="100" y2="11" transform="rotate(354 100 100)"/></g><g class="rakam"><text x="100" y="32" transform="rotate(0 100 100)">XII</text><text x="100" y="32" transform="rotate(30 100 100)">I</text><text x="100" y="32" transform="rotate(60 100 100)">II</text><text x="100" y="32" transform="rotate(90 100 100)">III</text><text x="100" y="32" transform="rotate(120 100 100)">IV</text><text x="100" y="32" transform="rotate(150 100 100)">V</text><text x="100" y="32" transform="rotate(180 100 100)">VI</text><text x="100" y="32" transform="rotate(210 100 100)">VII</text><text x="100" y="32" transform="rotate(240 100 100)">VIII</text><text x="100" y="32" transform="rotate(270 100 100)">IX</text><text x="100" y="32" transform="rotate(300 100 100)">X</text><text x="100" y="32" transform="rotate(330 100 100)">XI</text></g></svg>'


def yz_afis(k, kk, etiket_h='b'):
    """Kapak (afiş) görünümü: tam boy görsel, üstte küçük etiket, altta büyük ad + alt başlık + Çok yakında."""
    yakinda = '' if k.get('videolar') else '<span class="yz-yakinda">Çok yakında</span>'
    return (f'{yz_gorsel(k, kk)}<span class="yz-afis-ust">FAS TUR · YZ DİZİSİ</span>'
            f'<span class="yz-afis-alt"><{etiket_h} class="yz-afis-ad">{ut.e(k["ad"])}</{etiket_h}><span class="yz-afis-slogan">{ut.e(k.get("alt", ""))}</span>{yakinda}</span>')


def yz_video(v, kk):
    """Tıklayınca yüklenen YouTube (Hilal Hanım 04.12.2026): ziyaretçi "oynat"a basmadan YouTube/Google'a istek gitmez.
    Kapak yerel dosyadan: assets/img/karakter/kapak-<youtubeId>.webp/.jpg (yoksa düz koyu zemin). Oynatma site.js > yz-oynat."""
    vid = ut.e(v.get('youtubeId', ''))
    bas = ut.e(v.get('baslik', ''))
    kapak = ''
    if os.path.exists(os.path.join(D, 'assets', 'img', 'karakter', f'kapak-{v.get("youtubeId", "")}.jpg')):
        g = f'{kk}assets/img/karakter/kapak-{vid}'
        kapak = f'<picture><source type="image/webp" srcset="{g}.webp"><img src="{g}.jpg" alt="" width="540" height="960" loading="lazy"></picture>'
    return (f'<figure class="yz-video"><div class="yz-oran"><button type="button" class="yz-oynat" data-yt="{vid}" data-baslik="{bas}" aria-label="{bas} — videoyu oynat">'
            f'{kapak}<span class="yz-oynat-ikon" aria-hidden="true"></span><span class="yz-oynat-not">Oynatınca YouTube’dan yüklenir</span></button></div>'
            f'<figcaption>{bas}</figcaption></figure>')


def yz_resim(g, kk, alt='', w=540, h=960):
    return (f'<picture><source type="image/webp" srcset="{kk}{g}.webp">'
            f'<img src="{kk}{g}.jpg" alt="{ut.e(alt)}" width="{w}" height="{h}" loading="lazy"></picture>')


def yz_seri(k, kk):
    """Zaman yolculuğu bölümleri (Hill, Hilal Hanım 21.11.2026): tanıtım, zaman şeridi, bölüm kartları, bugün, sıradaki duraklar."""
    if not k.get('bolumler'):
        return ''
    h = ''
    if k.get('motto') or k.get('tanitim'):
        h += (f'<section class="yz-tanitim"><p class="yz-motto">{ut.e(k.get("motto", ""))}</p>'
              f'<p>{ut.e(k.get("tanitim", ""))}</p></section>')
    seri = k['bolumler'] + ([{'sehir': 'Bugün', 'cag': '', 'bugun': True}] if k.get('bugun') else [])
    h += '<ol class="yz-zaman" aria-label="Zaman rotası">' + ''.join(
        f'<li class="{"simdi" if b.get("bugun") else ""}"><b>{ut.e(b.get("cag") or "Bugün")}</b><span>{ut.e(b["sehir"] if not b.get("bugun") else "Fas")}</span></li>'
        for b in seri) + '</ol>'
    kartlar = ''
    for b in k['bolumler']:
        kartlar += (f'<article class="yz-bolum"><div class="yz-bolum-g">{yz_resim(b["gorsel"], kk, k["ad"] + " · " + b["sehir"])}'
                    f'<span class="yz-bolum-no">Bölüm {b["no"]}</span></div>'
                    f'<div class="yz-bolum-ic"><span class="yz-bolum-cag">{ut.e(b["sehir"])} · {ut.e(b["cag"])}</span>'
                    f'<p>{ut.e(b["metin"])}</p><p class="yz-imza">“{ut.e(b["imza"])}”</p>'
                    f'<div class="yz-bolum-alt"><span class="yz-yakinda">Çok yakında</span>'
                    f'<a href="{kk}{ut.e(b["link"])}">{ut.e(b["sehir"])} bugün →</a></div></div></article>')
    h += f'<div class="yz-bolumler">{kartlar}</div>'
    bg = k.get('bugun')
    if bg:
        h += (f'<section class="yz-bugun"><div class="yz-bugun-g">{yz_resim(bg["gorsel"], kk, k["ad"] + " bugün")}</div>'
              f'<div class="yz-bugun-ic"><span class="yz-etiket2">Geçmişten bugüne</span><h2>{ut.e(bg["baslik"])}</h2>'
              f'<p>{ut.e(bg["metin"])}</p><a class="btn btn-ana" href="{kk}{ut.e(bg["link"])}">{ut.e(bg["linkAd"])}</a></div></section>')
    if k.get('duraklar'):
        h += ('<section class="yz-duraklar"><h2>Sıradaki duraklar</h2><div class="yz-durak-izgara">' + ''.join(
            f'<figure class="yz-durak">{yz_resim(d["gorsel"], kk, k["ad"] + " · " + d["ad"])}<figcaption><b>{ut.e(d["ad"])}</b><span>Hazırlanıyor</span></figcaption></figure>'
            for d in k['duraklar']) + '</div></section>')
    return h


def yz_fragman(f, kk='../'):
    """yzFilm.fragman {baslik, aciklama, youtubeId, tarih(YYYY-AA-GG), sure(PT22S)} — youtubeId boşsa hiçbir şey basmaz (Hilal Hanım 28.11.2026)."""
    if not (f and f.get('youtubeId')):
        return '', ''
    vid = f['youtubeId']
    html = (f'<section class="yz-fragman"><h2>{ut.e(f.get("baslik", "Fragman"))}</h2>'
            f'<p>{ut.e(f.get("aciklama", ""))}</p>{yz_video(f, kk)}</section>')
    ld = {"@context": "https://schema.org", "@type": "VideoObject", "name": f.get('baslik', ''),
          "description": f.get('aciklama', ''), "thumbnailUrl": [f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"],
          "uploadDate": f.get('tarih', ''), "duration": f.get('sure', ''), "inLanguage": "tr",
          "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}", "contentUrl": f"https://www.youtube.com/watch?v={vid}",
          "publisher": {"@type": "Organization", "name": "Fas Tur", "url": V['site']['alanAdi']}}
    return html, '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>'


if YZ.get('karakterler'):
    kartlar = ''.join(f'<a class="yz-afis" href="{k["id"]}/">{yz_afis(k, "../")}</a>' for k in YZ['karakterler'])
    fr_html, fr_ld = ('', '')   # 25.12.2026 Hilal Hanım: fragman kaldırıldı, sayfa doğrudan Hill ve Oğuz ile açılır (geri açmak: yz_fragman(YZ.get('fragman')))
    yaz('yz-film/index.html', ut.kabuk(V, YZ_AD, YZ.get('aciklama', ''), '../', 'yz-film/',
        sp(YZ_AD, YZ.get('aciklama', ''), [(YZ_AD, None)], '../') + f'<div class="wrap">{fr_html}<div class="yz-izgara">{kartlar}</div></div><div style="height:56px"></div>',
        sayfa='yz-film', noindex=not YZ.get('indeksle'), ek_head=fr_ld))
    for k in YZ['karakterler']:
        vids = k.get('videolar') or []
        if vids:
            alt_icerik = '<div class="yz-videolar">' + ''.join(yz_video(v, '../../') for v in vids) + '</div>'
        else:
            alt_icerik = '' if k.get('seriSayfada') else '<p class="yz-bos-p">İlk bölümler hazırlanıyor. Yayınlandıkça burada izleyebileceksiniz.</p>'
        portal = f'<div class="yz-portal"><span class="yz-halka" aria-hidden="true">{YZ_HALKA}</span>' if (k.get('bolumler') or k.get('saat')) else '<div>'
        govde = (f'<section class="yz-kapak-sayfa"><div class="wrap">'
                 f'<nav class="kirinti" aria-label="Sayfa yolu"><a href="../../">Ana sayfa</a><span>/</span>'
                 f'<a href="../">{ut.e(YZ_AD)}</a><span>/</span>{ut.e(k["ad"])}</nav>'
                 f'{portal}<div class="yz-afis yz-afis-buyuk">{yz_afis(k, "../../", "h1")}</div></div>'
                 f'{yz_seri(k, "../../") if k.get("seriSayfada") else ""}<div class="yz-sayfa-alt">{alt_icerik}<p class="yz-not">Bu karakter ve videolar yapay zekâ ile üretilmiştir.</p></div>'
                 f'</div></section>')
        yaz(f'yz-film/{k["id"]}/index.html', ut.kabuk(V, k.get('seoBaslik') or k['ad'], k.get('seoAciklama') or k['ad'] + ': ' + k.get('alt', ''), '../../',
            f'yz-film/{k["id"]}/', govde, sayfa='yz-film', noindex=not YZ.get('indeksle')))

yaz('404.html',k404)
yaz('robots.txt',ROBOTS_METNI)   # 🔒 görsel/Okay koruması — Hilal Hanım 13.11.2026; yalnız onun açık talimatıyla gevşetilir
yaz('.nojekyll','')
yaz('assets/img/genel/favicon.svg','<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512"><rect width="512" height="512" rx="110" fill="#ffffff"/><path d="M256.0,256.0 L205.2,133.4 L256.0,42.0 L306.8,133.4 Z" fill="#13a89e" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><path d="M256.0,256.0 L306.8,133.4 L407.3,104.7 L378.6,205.2 Z" fill="#ff7a1a" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><path d="M256.0,256.0 L378.6,205.2 L470.0,256.0 L378.6,306.8 Z" fill="#f6c137" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><path d="M256.0,256.0 L378.6,306.8 L407.3,407.3 L306.8,378.6 Z" fill="#1f4fa3" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><path d="M256.0,256.0 L306.8,378.6 L256.0,470.0 L205.2,378.6 Z" fill="#e8475f" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><path d="M256.0,256.0 L205.2,378.6 L104.7,407.3 L133.4,306.8 Z" fill="#13a89e" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><path d="M256.0,256.0 L133.4,306.8 L42.0,256.0 L133.4,205.2 Z" fill="#ff7a1a" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><path d="M256.0,256.0 L133.4,205.2 L104.7,104.7 L205.2,133.4 Z" fill="#f6c137" stroke="#ffffff" stroke-width="5.35" stroke-linejoin="round"/><circle cx="256.0" cy="256.0" r="79.2" fill="#ffffff"/><g transform="translate(260.3,256.0) rotate(-35)" fill="#1f4fa3"><path d="M23,0 Q22,-2 15,-2.2 L7,-12 L3.5,-12 L8,-2.2 L-5,-2.2 L-8.5,-6.5 L-11,-6.5 L-9,0 L-11,6.5 L-8.5,6.5 L-5,2.2 L8,2.2 L3.5,12 L7,12 L15,2.2 Q22,2 23,0 Z" transform="translate(-34.0,0) scale(3.526)"/></g></svg>')   # 19.11.2026 yeni logo: Fas yıldızı
ut.surum_damgala()   # css/js adreslerine ?v= (telefon eski dosyayi karistirmasin)
print('statik sayfalar yazıldı')
