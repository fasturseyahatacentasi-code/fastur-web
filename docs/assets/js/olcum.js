/* ============================================================
   FAS TUR — ziyaret ölçümü (Google Analytics 4), YALNIZ ziyaretçi onayıyla.
   - Kimlik tek yerde: veri.js > site.olcumKimligi (ozet.js ile gelir). Boşsa bu dosya hiçbir şey yapmaz.
   - Ziyaretçi "Kabul et" demeden Google betiği yüklenmez, Google'a istek gitmez.
   - Reklam ve kişiselleştirme izinleri (ad_storage, ad_user_data, ad_personalization) HEP kapalı.
   - Olaylar: generate_lead (talep formu başarıyla gidince), whatsapp_tikla, telefon_tikla; tur sayfasında tur_adi.
     Ad, telefon, e-posta, form notu, telefon numarası ve WhatsApp mesaj metni Google'a ASLA gönderilmez.
   - Yüklenme: site.js bu dosyayı kendisi ekler; 404 sayfası ayrıca ekler (build_static.py > k404).
   Hilal Hanım 03.12.2026.
   ============================================================ */
(function () {
  'use strict';
  var S = (window.FT && window.FT.site) || {};
  var ID = String(S.olcumKimligi || '').trim();
  window.FT_OLCUM = { olay: function () {} };
  if (!/^G-[A-Z0-9]{6,}$/.test(ID) || /^G-X+$/.test(ID)) return;   /* kimlik yok ya da örnek değer: ölçüm kapalı */

  var ANAHTAR = 'ft-cerez-tercihi';   /* 'kabul' | 'red' (yalnız bu tarayıcıda) */
  var B = document.body;
  var K = B.getAttribute('data-kok') || window.FT_OLCUM_KOK || '/';
  var aktif = false;

  var M = {
    tr: {
      metin: 'Sitemizi nasıl kullandığınızı anlamak için, izin verirseniz Google Analytics çerezlerini kullanırız. Reklam çerezi kullanmayız.',
      ayrinti: 'Ayrıntılar', kabul: 'Kabul et', red: 'Reddet', etiket: 'Çerez tercihi', tercih: 'Çerez tercihleri'
    },
    en: {
      metin: 'With your permission, we use Google Analytics cookies to understand how our site is used. We do not use advertising cookies.',
      ayrinti: 'Details', kabul: 'Accept', red: 'Reject', etiket: 'Cookie preference', tercih: 'Cookie preferences'
    }
  };
  /* dil.js bu dosyadan sonra çalışabilir: önce onun seçimi, yoksa onun kaydı (fastur-dil), yoksa tarayıcı dili */
  function dil() {
    var d = null;
    try { d = window.FT_DIL && window.FT_DIL.dil(); } catch (e) {}
    if (!d) { try { d = localStorage.getItem('fastur-dil'); } catch (e) {} }
    if (!d) d = (navigator.language || 'tr').slice(0, 2);
    return d === 'en' ? 'en' : 'tr';
  }
  function m(k) { return M[dil()][k]; }
  function oku() { try { return localStorage.getItem(ANAHTAR); } catch (e) { return null; } }
  function yaz(v) { try { localStorage.setItem(ANAHTAR, v); } catch (e) {} }

  /* Adresler sorgu kısmı olmadan gönderilir (?tur=, ?text= gibi değerler gitmez) */
  function temiz(u) { try { var x = new URL(u); return x.origin + x.pathname; } catch (e) { return ''; } }

  function baslat() {
    if (aktif) return;
    aktif = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('consent', 'default', {
      analytics_storage: 'granted',
      ad_storage: 'denied', ad_user_data: 'denied', ad_personalization: 'denied',
      functionality_storage: 'denied', personalization_storage: 'denied', security_storage: 'granted'
    });
    window.gtag('set', 'ads_data_redaction', true);
    window.gtag('js', new Date());
    var ayar = {
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      page_location: temiz(location.href),
      page_referrer: document.referrer ? temiz(document.referrer) : ''
    };
    if (B.getAttribute('data-sayfa') === 'tur') {
      var h = document.querySelector('h1');
      if (h) ayar.tur_adi = h.textContent.replace(/\s+/g, ' ').trim().slice(0, 100);
    }
    window.gtag('config', ID, ayar);
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(ID);
    document.head.appendChild(s);
  }

  function olay(ad, p) {
    if (!aktif || !window.gtag) return;
    var g = { sayfa_turu: B.getAttribute('data-sayfa') || 'diger' };
    for (var k in p) if (Object.prototype.hasOwnProperty.call(p, k)) g[k] = p[k];
    window.gtag('event', ad, g);
  }
  window.FT_OLCUM = { olay: olay };

  /* Bağlantının sitedeki yeri: numara ya da mesaj metni DEĞİL, yalnız konum adı */
  function konum(a) {
    if (a.closest('.asistan')) return 'okay_dugmesi';
    if (a.closest('.wa-serit')) return 'alt_serit';   /* 21.12.2026 telefondaki sabit WhatsApp şeridi */
    if (a.closest('.alt-bilgi')) return 'alt_bilgi';
    if (a.closest('.hud, .pano')) return 'menu';
    if (a.closest('form')) return 'form';
    return 'sayfa';
  }
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a) return;
    var h = a.getAttribute('href') || '';
    if (/^https:\/\/(wa\.me|api\.whatsapp\.com)\//i.test(h)) olay('whatsapp_tikla', { konum: konum(a) });
    else if (/^tel:/i.test(h)) olay('telefon_tikla', { konum: konum(a) });
  }, true);

  /* _ga, _ga_XXXX, _gid çerezlerini her olası alan adında siler */
  function gaSil() {
    var h = location.hostname, alanlar = ['', h, '.' + h, '.' + h.replace(/^www\./, '')];
    document.cookie.split(';').forEach(function (c) {
      var ad = c.split('=')[0].trim();
      if (!/^_ga(_|$)|^_gid$|^_gat/.test(ad)) return;
      alanlar.forEach(function (d) {
        document.cookie = ad + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + (d ? '; domain=' + d : '');
      });
    });
  }

  /* ---------- çerez çubuğu ----------
     Görünüm burada (site.css'i yüklemeyen 404 sayfasında da aynı görünsün diye).
     Kabul et / Reddet aynı büyüklükte ve aynı ağırlıkta. Çubuk açıkken WhatsApp/Okay ve müzik düğmesi çubuğun üstüne kayar. */
  var STIL =
    '.cerez-cubuk{position:fixed;left:0;right:0;bottom:0;z-index:95;display:flex;align-items:center;gap:10px 16px;flex-wrap:wrap;justify-content:center;padding:10px 16px calc(10px + env(safe-area-inset-bottom));background:rgba(8,14,36,.94);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border-top:1px solid rgba(255,217,138,.28);color:#e8f0f8;font:400 14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif;text-align:left}' +
    '.cerez-cubuk[hidden]{display:none}' +
    '.cerez-cubuk p{margin:0;max-width:720px;flex:1 1 280px;color:inherit}' +
    '.cerez-cubuk p a{display:inline;margin:0;padding:0;border:0;border-radius:0;background:none;color:#ffd98a;font:inherit;text-decoration:underline}' +
    '.cerez-dugmeler{display:flex;gap:10px;flex:0 0 auto}' +
    '.cerez-dugmeler button{min-width:112px;min-height:40px;margin:0;padding:8px 18px;border-radius:999px;border:1px solid rgba(255,255,255,.55);background:rgba(255,255,255,.08);color:#fff;font:700 14px/1 system-ui,-apple-system,"Segoe UI",sans-serif;cursor:pointer}' +
    '.cerez-dugmeler button:hover,.cerez-dugmeler button:focus-visible{background:rgba(255,255,255,.18);outline:2px solid #ffd98a;outline-offset:2px}' +
    'body.cerez-acik .asistan,body.cerez-acik .mini-muzik{translate:0 calc(-1 * var(--cerez-h,0px))}' +
    '@media (max-width:560px){.cerez-cubuk{font-size:13px;padding:10px 12px calc(10px + env(safe-area-inset-bottom))}.cerez-dugmeler{width:100%}.cerez-dugmeler button{flex:1 1 0}}';
  var cubuk = null;
  function yukseklik() {
    var y = cubuk && !cubuk.hidden ? cubuk.offsetHeight : 0;
    document.documentElement.style.setProperty('--cerez-h', y + 'px');
    B.classList.toggle('cerez-acik', y > 0);
    var dilSec = document.querySelector('select[data-dil-sec][style*="fixed"]');   /* dil.js'in yedek dil düğmesi */
    if (dilSec) dilSec.style.bottom = (12 + y) + 'px';
  }
  function ciz() {
    if (!cubuk) return;
    cubuk.setAttribute('aria-label', m('etiket'));
    cubuk.innerHTML =
      '<p>' + m('metin') + ' <a href="' + K + 'gizlilik-sozlesmesi/">' + m('ayrinti') + '</a></p>' +
      '<div class="cerez-dugmeler">' +
      '<button type="button" data-cerez="red">' + m('red') + '</button>' +
      '<button type="button" data-cerez="kabul">' + m('kabul') + '</button>' +
      '</div>';
    yukseklik();
  }
  function goster() {
    if (!cubuk) {
      var st = document.createElement('style');
      st.textContent = STIL;
      document.head.appendChild(st);
      cubuk = document.createElement('div');
      cubuk.className = 'cerez-cubuk';
      cubuk.setAttribute('role', 'region');
      cubuk.addEventListener('click', function (e) {
        var b = e.target.closest('[data-cerez]');
        if (!b) return;
        sec(b.getAttribute('data-cerez'));
      });
      B.appendChild(cubuk);
      window.addEventListener('resize', yukseklik);
      document.addEventListener('change', function (e) { if (e.target.matches && e.target.matches('[data-dil-sec]')) setTimeout(ciz, 400); });
    }
    cubuk.hidden = false;
    ciz();
  }
  function gizle() { if (cubuk) { cubuk.hidden = true; yukseklik(); } }
  function sec(v) {
    var onceki = oku();
    yaz(v);
    gizle();
    if (v === 'kabul') { baslat(); return; }
    /* Reddet: ölçüm daha önce açıksa durdur, çerezleri sil, sayfayı temiz yükle */
    window['ga-disable-' + ID] = true;
    gaSil();
    if (aktif || onceki === 'kabul') location.reload();
  }

  /* Alt bilgiye "Çerez tercihleri" (site.js alt bilgiyi bu dosyadan önce kurar) */
  var kvkk = document.querySelector('.alt-bilgi a[href$="kisisel-verilerin-korunmasi/"]');
  if (kvkk && !document.querySelector('[data-cerez-tercih]')) {
    var t = document.createElement('a');
    t.href = '#'; t.setAttribute('data-cerez-tercih', ''); t.textContent = m('tercih');
    t.addEventListener('click', function (e) { e.preventDefault(); goster(); });
    kvkk.parentNode.appendChild(t);
  }

  var tercih = oku();
  if (tercih === 'kabul') baslat();
  else if (tercih !== 'red') goster();
})();
