# -*- coding: utf-8 -*-
"""Генератор на сайта-каталог за акваристика.
Данните са извадени от PDF каталога (Google Drive, file ID 1CCXfuz749-Y1Kili_O4Iod19ih_tAbcI,
последно обновен 1 декември 2026 г.). При обновяване на PDF-а: извади текста наново
(pdftotext -layout katalog.pdf katalog.txt), обнови списъците ENTRIES по-долу и
пусни:  python3 build.py
"""
import html, re

PDF_URL = "https://drive.google.com/file/d/1CCXfuz749-Y1Kili_O4Iod19ih_tAbcI/view?usp=drive_link"

# ---- SEO: публикуван адрес на сайта (GitHub Pages) ----
SITE_URL = "https://jordan4ovt.github.io/akvaristika-katalog/"
HERO_URL = SITE_URL + "images/hero.jpg"
TITLE = "Магазини за акваристика в България — аквариумен каталог"
META_DESC = "Аквариумен каталог с магазини за акваристика в България: зоомагазини, развъдчици на рибки и растения, оборудване, аксесоари, филтри, канистри, камъни, корени, азалия, мангров корен, нагреватели, осветление, качествена храна — суха, замразена, артемия, изработка и поддръжка на аквариуми — с адреси, телефони и навигация."

# ---- Оценки със звезди (19.12.2026) ----
# Гласовете се пазят в Supabase (безплатен план): таблица ratings + изглед
# rating_stats (вж. ratings.sql). Докато няма попълнен проект, сайтът работи
# в демо режим — гласът се пази само в браузъра на гласувалия и не се вижда
# от другите. Един глас на браузър за позиция (без регистрация).
SUPABASE_URL = "https://asbdjerxrnglmpnnhiqe.supabase.co"
SUPABASE_ANON_KEY = "sb_publishable_NYGzmzaRqOITlNQX_98Glg_eJN1fYVp"

RATING_SCRIPT = '''<script>
(function(){
  var SB_URL = "__SB_URL__";
  var SB_KEY = "__SB_KEY__";
  var DEMO = !SB_URL;
  var VOTER_LS = "akv-rating-voter";
  function voterId(){
    try{
      var v = localStorage.getItem(VOTER_LS);
      if(!v){
        v = (window.crypto && crypto.randomUUID) ? crypto.randomUUID() : ("v-" + Date.now() + "-" + Math.floor(Math.random()*1000000000));
        localStorage.setItem(VOTER_LS, v);
      }
      return v;
    }catch(e){ return "anon-" + Math.floor(Math.random()*1000000000); }
  }
  function lsGet(entry){
    try{ return JSON.parse(localStorage.getItem("akv-rating:" + entry) || "null"); }catch(e){ return null; }
  }
  function lsSet(entry, n){
    try{ localStorage.setItem("akv-rating:" + entry, JSON.stringify(n)); }catch(e){}
  }
  function voteWord(n){ return n === 1 ? "глас" : "гласа"; }
  function paint(box, avg, votes, mine){
    var btns = box.querySelectorAll(".stars button");
    var info = box.querySelector(".rating-info");
    btns.forEach(function(b, i){ b.classList.toggle("on", avg !== null && i < Math.round(avg)); });
    box.setAttribute("data-avg", avg === null ? "" : String(avg));
    box.setAttribute("data-mine", mine === null ? "" : String(mine));
    if(avg === null){
      info.textContent = "Още няма оценки — бъдете първи!";
    } else {
      info.textContent = avg.toFixed(1) + " · " + votes + " " + voteWord(votes) + (mine ? " · Вашата оценка: " + mine + " ★" : "");
    }
    if(DEMO) info.textContent += " (демо)";
  }
  function restore(box){
    var avg = box.getAttribute("data-avg");
    var btns = box.querySelectorAll(".stars button");
    btns.forEach(function(b, i){ b.classList.toggle("on", avg !== "" && i < Math.round(Number(avg))); });
  }
  function sbFetch(path, opts){
    opts = opts || {};
    opts.headers = Object.assign({"apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY, "Content-Type": "application/json"}, opts.headers || {});
    return fetch(SB_URL + path, opts);
  }
  function loadStats(){
    if(DEMO){
      document.querySelectorAll(".rating").forEach(function(box){
        var mine = lsGet(box.getAttribute("data-entry"));
        paint(box, mine, mine ? 1 : 0, mine);
      });
      return;
    }
    sbFetch("/rest/v1/rating_stats?select=entry_id,avg,votes")
      .then(function(r){ if(!r.ok) throw new Error("stats " + r.status); return r.json(); })
      .then(function(rows){
        var map = {};
        rows.forEach(function(r){ map[r.entry_id] = r; });
        document.querySelectorAll(".rating").forEach(function(box){
          var s = map[box.getAttribute("data-entry")];
          paint(box, s ? Number(s.avg) : null, s ? Number(s.votes) : 0, lsGet(box.getAttribute("data-entry")));
        });
      })
      .catch(function(){
        document.querySelectorAll(".rating").forEach(function(box){
          box.querySelector(".rating-info").textContent = "Оценките временно не са налични.";
        });
      });
  }
  function vote(box, n){
    var entry = box.getAttribute("data-entry");
    var info = box.querySelector(".rating-info");
    if(DEMO){ lsSet(entry, n); paint(box, n, 1, n); return; }
    info.textContent = "Записване…";
    sbFetch("/rest/v1/ratings?on_conflict=entry_id,voter_id", {
      method: "POST",
      headers: {"Prefer": "resolution=merge-duplicates"},
      body: JSON.stringify({entry_id: entry, voter_id: voterId(), stars: n, updated_at: new Date().toISOString()})
    }).then(function(r){
      if(!r.ok) throw new Error("vote " + r.status);
      lsSet(entry, n);
      return sbFetch("/rest/v1/rating_stats?entry_id=eq." + encodeURIComponent(entry) + "&select=avg,votes");
    }).then(function(r){ return r.json(); })
      .then(function(rows){
        var s = rows && rows[0];
        paint(box, s ? Number(s.avg) : n, s ? Number(s.votes) : 1, n);
      })
      .catch(function(){ info.textContent = "Гласът не се записа — опитайте пак."; });
  }
  document.querySelectorAll(".rating").forEach(function(box){
    var btns = box.querySelectorAll(".stars button");
    btns.forEach(function(b, i){
      b.addEventListener("mouseenter", function(){
        btns.forEach(function(x, j){ x.classList.toggle("on", j <= i); });
      });
      b.addEventListener("mouseleave", function(){ restore(box); });
      b.addEventListener("click", function(){ vote(box, i + 1); });
    });
  });
  loadStats();
})();
</script>'''

# Брояч на посещенията: при всяко отваряне на сайта се записва по един
# ред в таблица visits (вж. visits.sql) и във футъра се показва общият
# брой („Посетен N пъти"). Брои общо зареждания, не уникални посетители.
VISIT_SCRIPT = '''<script>
(function(){
  var SB_URL = "__SB_URL__";
  var SB_KEY = "__SB_KEY__";
  var line = document.getElementById("visit-line");
  if(!SB_URL || !line){ if(line) line.style.display = "none"; return; }
  function sbFetch(path, opts){
    opts = opts || {};
    opts.headers = Object.assign({"apikey": SB_KEY, "Authorization": "Bearer " + SB_KEY, "Content-Type": "application/json"}, opts.headers || {});
    return fetch(SB_URL + path, opts);
  }
  sbFetch("/rest/v1/visits", {method: "POST", headers: {"Prefer": "return=minimal"}, body: "{}"})
    .then(function(){ return sbFetch("/rest/v1/visit_stats?select=total"); })
    .then(function(r){ if(!r.ok) throw new Error("visits " + r.status); return r.json(); })
    .then(function(rows){
      var n = rows && rows[0] ? Number(rows[0].total) : null;
      if(n === null || isNaN(n)) throw new Error("no total");
      document.getElementById("visit-count").textContent = n.toLocaleString("bg-BG");
    })
    .catch(function(){ line.style.display = "none"; });
})();
</script>'''

# Секция „Случайни продукти от магазините на всеки от каталога"
# (пробна версия, 19.12.2026): списъкът е в products.json (55 продукта
# от 11 магазина, снимки локално в images/products/), генериран от
# random-products.json. При всяко отваряне JS показва 6 случайни
# продукта, разбъркани между магазините; бутонът показва други 6.
# Цените са в евро — както са обявени в магазините (България е в
# еврозоната от 1 януари 2026 г.). Където страницата показва и лева,
# еврото е по фиксирания курс 1 € = 1,95583 лв.
PRODUCTS_CSS = '''
.products{max-width:1100px;margin:1.5rem auto 0;padding:0 1rem}
.products h2{border:none;margin-bottom:.2rem}
.product-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:.7rem}
.product-card{display:block;background:#fff;border:1px solid var(--line);border-radius:.6rem;overflow:hidden;text-decoration:none;color:var(--ink)}
.product-card img{width:100%;height:150px;object-fit:contain;background:#fff;padding:.4rem;display:block}
.product-name{display:block;font-size:.9rem;font-weight:600;padding:.45rem .6rem 0;min-height:3.4rem}
.product-price{display:block;color:var(--teal-dark);font-weight:700;padding:.2rem .6rem 0}
.product-shop{display:block;font-size:.82rem;color:var(--muted);padding:.15rem .6rem .55rem}
.products-more{text-align:center;margin:.9rem 0 0}
.products-more button{background:var(--teal);color:#fff;border:none;border-radius:2rem;padding:.6rem 1.2rem;font-size:.95rem;font-weight:700;cursor:pointer}
.products-more button:hover{background:var(--teal-dark)}
.products-note{color:var(--muted);font-size:.85rem;text-align:center}
'''

PRODUCTS_SCRIPT = r'''<script>
(function(){
  var PRODUCTS = __PRODUCTS_JSON__;
  var grid = document.getElementById('product-grid');
  if(!grid || !PRODUCTS || !PRODUCTS.length) return;
  function esc(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
  function fmt(n){ return n.toFixed(2).replace('.', ',').replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ' €'; }
  function shuffle(a){ for(var i=a.length-1;i>0;i--){ var j=Math.floor(Math.random()*(i+1)); var t=a[i];a[i]=a[j];a[j]=t; } return a; }
  function render(){
    var picked = shuffle(PRODUCTS.slice()).slice(0, 6);
    grid.innerHTML = picked.map(function(p){
      var img = p.img ? '<img src="images/products/' + esc(p.img) + '" alt="" loading="lazy">' : '';
      var price = (p.price_from ? 'от ' : '') + fmt(p.price_eur);
      return '<a class="product-card" href="' + esc(p.url) + '" target="_blank" rel="noopener">'
        + img
        + '<span class="product-name">' + esc(p.name) + '</span>'
        + '<span class="product-price">' + price + '</span>'
        + '<span class="product-shop">' + esc(p.shop) + '</span></a>';
    }).join('');
  }
  render();
  var btn = document.getElementById('products-shuffle');
  if(btn) btn.addEventListener('click', render);
})();
</script>'''

# Снимки на участниците (папка в Drive: 1rdBSBXmXRNPTEw4eFnBFllHFiu5E30Zp,
# изтеглени на 17.12.2026, оптимизирани в images/ — макс. 1000 px, JPEG q80).
# Ключът е точното име на записа; стойността — файлът в images/.
# Само 17 уникални файла за 45-те записа (25 записа имат снимка — някои файлове
# се ползват за няколко записа). Снимката стои като малък тъмбнайл
# накрая на картата; записите без снимка и без лого започват направо с името.
# Бележки по съпоставянето (виж и README.md):
# - Aquadream / Akvatika / Kuks Aqua се срещат в два раздела — една и съща снимка и за двата записа.
# - Zoocentar_Zoohrani.jpg е на бизнеса zoohrani.com — запис „Зоомагазин Зооцентър" (раздел 1)
#   и запис „Фирма зоохрани" (раздел 2) са един и същ бизнес, снимката е и за двата.
# - Akvariumni_Ribki.jpg е съпоставена на Николай Кайджиев по името на Facebook страницата му
#   („Аквариумни рибки") — средна увереност, Йордан да потвърди.
# - euforia.png от Drive е RGB снимка без прозрачност — качена като euforia.jpg.
PHOTOS = {
 "Зоомагазин Аквадрийм": "Aquadream.jpg",
 "Зоомагазин Кукс Аква": "KuksAqua.jpg",
 "Зоомагазин Воден свят – Waterworld": "Waterworld.jpg",
 "Воден свят – Waterworld": "Waterworld.jpg",
 "Зоомагазин „Акватика“": "Akvatika.jpg",
 "Зоомагазин ЛЮСИ / Lusizoo": "ZoomagazinLusi.jpg",
 "Зоомагазин Зооцентър": "Zoocentar_Zoohrani.jpg",
 "Зоомагазин Aqua Life": "AquaLife.jpg",
 "Зоомагазин Еуфория": "euforia.jpg",
 "Фирма Аквадрийм": "Aquadream.jpg",
 "Фирма „Акватика“": "Akvatika.jpg",
 "Фирма Кукс Аква": "KuksAqua.jpg",
 "Фирма КУКС АКВА ЕООД": "KuksAqua.jpg",  # същият бизнес, името в раздел 3 е изписано с ЕООД
 "„Valchev farm pleco breeding“": "ValchevFarm.jpg",
 "„Аквариумни растения“ / „Растението“": "Rastenieto.jpg",
 "Aquarium Boutique": "Aquarium_Boutique.jpg",
 "Зоомагазин Aquarium Boutique and Pet Shop": "Aquarium_Boutique.jpg",
 "Фирма зоохрани": "Zoocentar_Zoohrani.jpg",
 "Храни „МАКСИМА“": "Maxima.jpg",
 "Ферма за африкански цихлиди на Васил Василев": "VasilVasilev_Farm.jpg",
 "Светлан Николов": "SvNikolovMedakaLilly.jpg",
 "Николай Кайджиев": "Akvariumni_Ribki.jpg",
 "Фирма AQUA CARE": "AquaCare1.jpg",
 "Карбон Аква": "KarbonAqua.jpg",
}

# Лога, извадени от самия PDF каталог (PyMuPDF, 17.12.2026) — точно тези,
# които Йордан е сложил отстрани на записите. Извън PDF-а е взето само
# логото на Зоохрани — от официалния им сайт zoohrani.com (в PDF-а то е
# отрязано по същия начин, а сайтът дава по-едър и ясен вариант).
# НЕ са теглени лога от Facebook.
# Ключът е точното име на записа; стойността — файлът в images/logos/.
# Логото се показва в началото на картата, по-малко и центрирано, на бял фон.
# Източници (xref в PDF-а):
# - aquarium-bg.png — лого „AQUARIUM“ (x3093), стр. 1, 7 и 12
# - fish-pets-zone.png — лого „ЗООМАГАЗИН FISH & PETS ZONE“ (x7), стр. 3
# - akva-zona.png — лого „akva zona“ (x110), стр. 3, 7 и 13
# - aquav-bg.png — лого „AQUAV.BG“ (x24), стр. 5
# - niagara.png — лого „ЗООМАГАЗИН НИАГАРА“ (x113), стр. 6, 9 и 14
# - go-akvarist.png — лого „GO Akvarist“ (x84), стр. 11
# - aquadream.png — лого „AquaDream“ (x105), стр. 2, 8 и 13
# - kuks-aqua.png — лого „Kuks AQUA“ (x106), стр. 2, 9 и 13
# - akvatika.png — лого „АКВАТИКА“ с кои (x14), стр. 4, 8 и 13
# - lusi.png — лого „ЗООМАГАЗИН ЛЮСИ“ (x21), стр. 5
# - zoocenter.png — лого „ЗООЦЕНТЪР — ПРАВИЛНИЯТ ИЗБОР“ (x25), стр. 5
# - aqualife.png — лого „AQUA LIFE EST.1998“ (x33), стр. 6
# - euforia.png — лого „ZE ЗООМАГАЗИН EUFORIA“ (x41), стр. 7
# - valchev-farm.png — лого „VALCHEV FARM PLECO BREEDING“ (x59), стр. 9
# - zoohrani.png — лого „ZOOHRANI“ от zoohrani.com (в PDF-а е x66, стр. 10)
# - aquarium-boutique.png — лого „AQUARIUM BOUTIQUE“ (x68), стр. 10
# - rastenieto.png — лого „РАСТЕНИЕТО“ (x72), стр. 10
# - neo-shrimps.png — лого „Neo Shrimps“ (x76), стр. 10
# - maxima.png — лого „М“ на Храни МАКСИМА (x80), стр. 11
# - svetlan-nikolov.png — лога „Romantic water garden“ + „Medaka Fish“ (x89), стр. 12
# - aqua-care.png — лого „AQUA CARE“ (x98), стр. 14
# - karbon-akva.png — лого „КАРБОН АКВА“ (x101), стр. 14
# Логата с маска за прозрачност са композирани върху бял фон. Старите файлове
# go-akvarist.png и niagara.png бяха с черен фон (грешка при първото извличане)
# и са заменени с правилно извадените версии.
# Записи без снимка и без лого (нямат лого в каталога и нямат официален сайт):
# Killiman Ltd, Diskus Fish Bulgaria,
# Милчо Василев, Станислав Великов Желев, Тоньо Тонев, Димитър Дерменджиев.
# Логото на Зоомагазин Пираня е направено от Йордан (17.12.2026) — piranya.jpg.
LOGOS = {
 "Зоомагазини AquariumBG": "aquarium-bg.png",
 "Зоомагазин Пираня": "piranya.png",  # ново лого от 18.12.2026 (прозрачен PNG, заглавие на 2 реда) — старото е в archive/piranya-old.jpg
 "Фирма AquariumBG": "aquarium-bg.png",
 "Зоомагазин Fish & Pets zone": "fish-pets-zone.png",
 "Зоомагазини на „Аква Зона“": "akva-zona.png",
 "База на фирма „Аква Зона“": "akva-zona.png",
 "Фирма Аквазона": "akva-zona.png",
 "Зоомагазин Aquav": "aquav-bg.png",
 "Зоомагазин Ниагара": "niagara.png",
 "Цветомир Канев": "go-akvarist.png",
 "Зоомагазин Аквадрийм": "aquadream.png",
 "Фирма Аквадрийм": "aquadream.png",
 "Зоомагазин Кукс Аква": "kuks-aqua.png",
 "Фирма Кукс Аква": "kuks-aqua.png",
 "Фирма КУКС АКВА ЕООД": "kuks-aqua.png",
 "Зоомагазин „Акватика“": "akvatika.png",
 "Фирма „Акватика“": "akvatika.png",
 "Зоомагазин ЛЮСИ / Lusizoo": "lusi.png",
 "Зоомагазин Зооцентър": "zoocenter.png",
 "Зоомагазин Aqua Life": "aqualife.png",
 "Зоомагазин Еуфория": "euforia.png",
 "„Valchev farm pleco breeding“": "valchev-farm.png",
 "Фирма зоохрани": "zoohrani.png",
 "Aquarium Boutique": "aquarium-boutique.jpg",
 "Зоомагазин Aquarium Boutique and Pet Shop": "aquarium-boutique.jpg",
 "Diskus Fish Bulgaria": "diskus-fish-bulgaria.jpg",  # червеният дискус от тяхна снимка, с надпис — одобрено от Йордан 17.12.2026; тъмният от профилната им снимка е запазен в drafts/diskus-profile-photo-dark.jpg
 "Милчо Василев": "milcho-vasilev.jpg",  # реалистичен анциструс с надпис — одобрено 17.12.2026
 "Димитър Дерменджиев": "dermendzhiev.jpg",  # реалистично зеброво L-сомче с надпис — одобрено 17.12.2026
 "Станислав Великов Желев": "zhelev.jpg",  # реалистична гупа с надпис — одобрено 17.12.2026
 "Тоньо Тонев": "tonev.jpg",  # реалистична червена скарида с надпис — одобрено 17.12.2026
 "Ферма за африкански цихлиди на Васил Василев": "vasil-vasilev.jpg",  # реалистична синьо-жълта цихлида с надпис — одобрено 17.12.2026
 "Николай Кайджиев": "kaydjiev.jpg",  # реалистична аулонокара с надпис — одобрено 17.12.2026
 "Killiman Ltd": "killiman.jpg",  # реалистична кили рибка с надпис — одобрено 17.12.2026
 "Зоомагазин Воден свят – Waterworld": "waterworld.jpg",
 "Воден свят – Waterworld": "waterworld.jpg",  # рисувана синя цихлида с надпис — одобрено 17.12.2026
 "„Аквариумни растения“ / „Растението“": "rastenieto.png",
 "Neo srimps and plants BG": "neo-shrimps.png",
 "Храни „МАКСИМА“": "maxima.png",
 "Светлан Николов": "svetlan-nikolov.png",
 "Фирма AQUA CARE": "aqua-care.png",
 "Карбон Аква": "karbon-akva.png",
}

# Връзки за навигация — извадени от самия PDF каталог (линк анотациите,
# 17.12.2026; допълнени от новия PDF на 18.12.2026). Всеки запис, който в документа има „Навигирай с Google maps
# или Навигирай с Waze“, получава същите две връзки. Общо 30 двойки:
# 18 към записи и 12 към подзаписи (магазини към родителски запис).
# Ключ NAV: (номер на раздел, точно име на записа) -> (Google Maps, Waze).
NAV = {
 (1, 'Зоомагазин Aqua Life'): ('https://maps.app.goo.gl/SZT4THHt7kU6GiQf6', 'https://ul.waze.com/ul?place=ChIJw01X6MCUpkARFfQvtTdrf_U&ll=42.49482870%2C27.47406480&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Aquav'): ('https://maps.app.goo.gl/ZYrL7CzpvhvFENk99', 'https://ul.waze.com/ul?place=ChIJexovmVhVpEARFywe7VQUDZE&ll=43.21340430%2C27.90220320&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Fish & Pets zone'): ('https://maps.app.goo.gl/hanWJ3QFLE12kEyM8', 'https://ul.waze.com/ul?place=ChIJtU_GFTWHqkARdPZnn3ki0yc&ll=42.64303120%2C23.38063900&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Аквадрийм'): ('https://maps.app.goo.gl/A44iQbX8C73H37Sm8', 'https://ul.waze.com/ul?place=ChIJw6QLYmKbqkARnvqEsOwgKBU&ll=42.70292650%2C23.28859030&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Еуфория'): ('https://maps.app.goo.gl/uwowveTw7LYhVYA2A', 'https://ul.waze.com/ul?place=ChIJ08b9AQAPr0ARRtmYC888FDE&ll=43.53109190%2C26.52512980&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Зооцентър'): ('https://maps.app.goo.gl/SRqeCa7aUaZy6EpA9', 'https://ul.waze.com/ul?place=ChIJG-Ls49cnpkARaZXttz6Odig&ll=42.67882390%2C26.32394560&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Кукс Аква'): ('https://maps.app.goo.gl/n6DuhFibZF6Z1UjM8', 'https://ul.waze.com/ul?place=ChIJFYoXQQCFqkARc2zXu2vWLsE&ll=42.70245520%2C23.30674440&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Ниагара'): ('https://maps.app.goo.gl/aZsXVkEfNU9g3tGL9', 'https://ul.waze.com/ul?place=ChIJu-W15NYpqUARIv_c7rgK2hc&ll=43.12292830%2C25.69025290&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Пираня'): ('https://maps.app.goo.gl/og8HjpAzfCCe62UZ7', 'https://ul.waze.com/ul?place=ChIJRf2_73VpqEARJSdixF_GPro&ll=42.42446390%2C25.63440880&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин „Акватика“'): ('https://maps.app.goo.gl/mduWhcwEb4REHy6i7', 'https://ul.waze.com/ul?place=ChIJz1RYi8bRrBQRwmOF29H5TTk&ll=42.14789820%2C24.73349920&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (1, 'Зоомагазин Aquarium Boutique and Pet Shop'): ('https://maps.app.goo.gl/f2Ey3Jj4LGU4TFEW9', 'https://ul.waze.com/ul?place=ChIJUdeabLRVpEARhhVCMaAuqEE&ll=43.21968810%2C27.91936740&navigate=yes&utm_campaign=live_map&utm_source=waze_website&utm_medium=lm_share_location'),
 (2, 'Diskus Fish Bulgaria'): ('https://maps.app.goo.gl/bQ7h6z8HQ3FzMKLw6', 'https://ul.waze.com/ul?place=EkPQti7Qui4g0JzQu9Cw0LTQvtGB0YIgNE1sYWRvc3QsIHVsLiAiTm92IGRlbiIsIDE3MTUgU29maWEsIEJ1bGdhcmlhIi4qLAoUChIJvSXSSc-GqkARR7FWStCS4b0SFAoSCfV7McuChqpAEWBev2kSoAAE&ll=42.63154070%2C23.37709620&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (2, 'Killiman Ltd'): ('https://maps.app.goo.gl/qbLtT5Sfm2AuRrfd7', 'https://ul.waze.com/ul?ll=42.65893556%2C23.24166298&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (2, 'База на фирма „Аква Зона“'): ('https://maps.app.goo.gl/MBV7hWUP8F79r2yF6', 'https://ul.waze.com/ul?place=ChIJK7zyn7XdqUARBKNFeiddiYs&ll=42.36785350%2C24.59428350&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (2, 'Зоомагазин Ниагара'): ('https://maps.app.goo.gl/aZsXVkEfNU9g3tGL9', 'https://ul.waze.com/ul?place=ChIJu-W15NYpqUARIv_c7rgK2hc&ll=43.12292830%2C25.69025290&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (2, 'Фирма Аквадрийм'): ('https://maps.app.goo.gl/A44iQbX8C73H37Sm8', 'https://ul.waze.com/ul?place=ChIJw6QLYmKbqkARnvqEsOwgKBU&ll=42.70292650%2C23.28859030&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (2, 'Фирма Кукс Аква'): ('https://maps.app.goo.gl/n6DuhFibZF6Z1UjM8', 'https://ul.waze.com/ul?place=ChIJFYoXQQCFqkARc2zXu2vWLsE&ll=42.70245520%2C23.30674440&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 (2, 'Храни „МАКСИМА“'): ('https://maps.app.goo.gl/RcBtVMaNSUQa3xaQ7', 'https://ul.waze.com/ul?ll=43.40404300%2C24.61587700&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
}
# Ключ SUBNAV: (име на родителския запис, име на подзаписа, начало на адреса
# за различаване на еднакви подзаписи) -> (Google Maps, Waze).
SUBNAV = {
 ('Зоомагазин ЛЮСИ / Lusizoo', 'Магазин 1', 'гр. Варна, кв. Младост 1'): ('https://maps.app.goo.gl/4Dub6Jv3T7enEum4A', 'https://ul.waze.com/ul?place=ChIJxT8nfBBVpEARTTgeFhz-ahk&ll=43.23393380%2C27.87313090&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазин ЛЮСИ / Lusizoo', 'Магазин 2', 'гр. Варна, кв. Трошево'): ('https://maps.app.goo.gl/mL8fTJc1bma6AgtX7', 'https://ul.waze.com/ul?ll=43.22375407%2C27.88047910&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазин ЛЮСИ / Lusizoo', 'Магазин 3', 'гр. Варна, Цветен квартал'): ('https://maps.app.goo.gl/hCHveAmBx2ReK3bJ7', 'https://ul.waze.com/ul?ll=43.22189145%2C27.91450127&navigate=yes&utm_campaign=live_map&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини AquariumBG', 'Магазин Люлин', ''): ('https://maps.app.goo.gl/DCR2qNqCzw6AQxAh6', 'https://ul.waze.com/ul?place=ChIJl6W_C0ubqkAReBFi_UKvPqM&ll=42.72036300%2C23.25323230&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини AquariumBG', 'Магазин Младост', ''): ('https://maps.app.goo.gl/1piZePEwhbmeTyeX9', 'https://ul.waze.com/ul?place=ChIJAQDcvpCGqkARRcL7nogDJf0&ll=42.64893130%2C23.37226450&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини AquariumBG', 'Магазин Пазарджик', ''): ('https://maps.app.goo.gl/iHoTqXfFgzFMmKBP6', 'https://ul.waze.com/ul?place=ChIJR5TDFIylrBQRsa2aMoH1PDY&ll=42.18998240%2C24.32069040&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини AquariumBG', 'Магазин Пловдив', ''): ('https://maps.app.goo.gl/iebYAt5otUGEtHYz5', 'https://ul.waze.com/ul?place=ChIJCx0RKxXRrBQR8lrB-UsBMRs&ll=42.13860590%2C24.72237860&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини AquariumBG', 'Магазин Южен парк', ''): ('https://maps.app.goo.gl/yHFtJWhCmBAPrqmo9', 'https://ul.waze.com/ul?place=ChIJ9UPhwe-EqkARwS354tLV4QI&ll=42.66705020%2C23.29999440&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини на „Аква Зона“', 'Аква Зона 2', ''): ('https://maps.app.goo.gl/fyySPrFtt6jXJ6cp9', 'https://ul.waze.com/ul?place=ChIJFdAEB63RrBQRFTw3KBgRGeY&ll=42.14189600%2C24.74210410&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини на „Аква Зона“', 'Аква Зоо Център', 'гр. Пловдив, ж.к. Тракия, блок 144'): ('https://maps.app.goo.gl/LWBmZhRcX9Ea3CLy8', 'https://ul.waze.com/ul?place=ChIJRWrEmyLRrBQRy3jbUymojsk&ll=42.13283780%2C24.78787010&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини на „Аква Зона“', 'Аква Зоо Център', 'гр. Пловдив, ул. Перущица 23'): ('https://maps.app.goo.gl/UmaK2vqajz3XqcWJ6', 'https://ul.waze.com/ul?place=ChIJaxnrvtTRrBQR0hHZpbFtiGo&ll=42.14069280%2C24.71874340&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
 ('Зоомагазини на „Аква Зона“', 'Магазин за домашни любимци', ''): ('https://maps.app.goo.gl/mvPwWJoMTgHugvEs7', 'https://ul.waze.com/ul?place=ChIJqd459yfRrBQRVb2JH6_UgPs&ll=42.13964630%2C24.76219760&navigate=yes&utm_campaign=default&utm_source=waze_website&utm_medium=lm_share_location'),
}

# Вътрешни връзки в описанията — извадени от самия PDF каталог
# (линк анотациите, 17.12.2026). В PDF-а отделни думи в описанията са
# хипервръзки — напр. 'корени' води към корени в сайта на участника,
# а име на рибка — към пример в Google Снимки. Тук са пренесени като
# (фраза, URL) върху първото срещане на фразата в описанието;
# (фраза, URL, n) — върху n-тото срещане (напр. при слети фрази).
# URL-ите са точно тези от PDF-а, само със session/tracking параметрите
# махнати (при Google търсенията се пазят q и udm=2 за търсене на снимки).
# Ръчно съпоставени (PDF фразата я няма дословно в текста на сайта):
# - Зоомагазин Воден свят – Waterworld: 'Малави, Виктория' — PDF: 'Цихлиди от езерото Малави и Виктория'; в сайта фразата е слета: 'цихлиди от езерата Малави, Виктория и Танганика'
# - Зоомагазин Воден свят – Waterworld: 'Танганика' — PDF: 'Цихлиди от езерото Танганика'; в сайта: 'цихлиди от езерата Малави, Виктория и Танганика'
# - Зоомагазин Воден свят – Waterworld: 'южноамерикански' — PDF: 'Южноамерикански Тетри'; в сайта двете тетри са слети в 'южноамерикански и африкански тетри' — 2-ро срещане на думата
# - Зоомагазин Воден свят – Waterworld: 'южноамерикански' (2-ро срещане) — PDF: 'Южноамерикански Тетри';
#   'Африкански Тетри' е покрита от автоматичния котва 'африкански тетри' в същото изречение
# - Фирма КУКС АКВА ЕООД: 'акваскейпинг' — PDF: 'Aquascaping'; в сайта думата е на български: 'акваскейпинг'
# - Карбон Аква: 'акваскейпинг' — PDF: '(Aquascaping)'; в сайта: '(акваскейпинг)'
# Общо: 199 връзки в 32 записа (186 в 31 записа на 17.12.2026; +13 на 18.12.2026
# от новия PDF — 12 в новия физически магазин на Aquarium Boutique и 1 нова
# връзка „оборудване“ в онлайн магазина им).
INLINE_LINKS = {
 (1, 'Зоомагазин Аквадрийм', None): [
  ('риби,', 'https://aquadream.bg/product-category/%d1%80%d0%b8%d0%b1%d0%b8/'),
  ('растения,', 'https://aquadream.bg/product-category/%d0%b0%d0%ba%d0%b2%d0%b0%d1%80%d0%b8%d1%83%d0%bc%d0%bd%d0%b8-%d1%80%d0%b0%d1%81%d1%82%d0%b5%d0%bd%d0%b8%d1%8f/'),
  ('торове и препарати,', 'https://aquadream.bg/product-category/%d1%82%d0%b5%d1%81%d1%82%d0%be%d0%b2%d0%b5-%d0%bf%d1%80%d0%b5%d0%bf%d0%b0%d1%80%d0%b0%d1%82%d0%b8-%d0%bb%d0%b5%d0%ba%d0%b0%d1%80%d1%81%d1%82%d0%b2%d0%b0-%d0%b8-%d0%b2%d0%b8%d1%82%d0%b0%d0%bc%d0%b8/'),
  ('храни,', 'https://aquadream.bg/product-category/%d1%85%d1%80%d0%b0%d0%bd%d0%b8/'),
  ('корени,', 'https://aquadream.bg/product-category/%d0%b4%d0%b5%d0%ba%d0%be%d1%80%d0%b0%d1%86%d0%b8%d0%b8%d1%85%d0%b0%d1%80%d0%b4%d1%81%d0%ba%d0%b5%d0%b9%d0%bf%d0%ba%d0%be%d1%80%d0%b5%d0%bd%d0%b8-%d0%b8-%d0%ba%d0%b0%d0%bc%d1%8a%d0%bd%d0%b8/%d0%ba%d0%be%d1%80%d0%b5%d0%bd%d0%b8/'),
  ('камъни', 'https://aquadream.bg/product-category/%d0%b4%d0%b5%d0%ba%d0%be%d1%80%d0%b0%d1%86%d0%b8%d0%b8%d1%85%d0%b0%d1%80%d0%b4%d1%81%d0%ba%d0%b5%d0%b9%d0%bf%d0%ba%d0%be%d1%80%d0%b5%d0%bd%d0%b8-%d0%b8-%d0%ba%d0%b0%d0%bc%d1%8a%d0%bd%d0%b8/%d0%ba%d0%b0%d0%bc%d1%8a%d0%bd%d0%b8/'),
 ],
 (1, 'Зоомагазин Кукс Аква', None): [
  ('аквариумни рибки', 'https://kuksaqua.com/produkt-kategoriya/ribi/'),
  ('растения,', 'https://kuksaqua.com/produkt-kategoriya/rasteniya/'),
  ('сухи и замразени храни', 'https://kuksaqua.com/produkt-kategoriya/hrana-za-ribki/'),
  ('Аквариуми', 'https://kuksaqua.com/produkt-kategoriya/akvarium/'),
  ('оборудване,', 'https://kuksaqua.com/produkt-kategoriya/tehnika/'),
  ('декорация', 'https://kuksaqua.com/produkt-kategoriya/keramichni-dekoraczii/'),
  ('L-сомчета', 'https://www.google.com/search?udm=2&q=L+plecos'),
  ('наше, родно производство', 'https://www.facebook.com/reel/3060668690941872'),
 ],
 (1, 'Зоомагазин Fish & Pets zone', None): [
  ('декоративни рибки,', 'https://aquapetshop.com/dekorativni-ribki.html'),
  ('аквариумни растения', 'https://aquapetshop.com/akvariumni-rasteniia.html'),
  ('аксесоари,', 'https://aquapetshop.com/bg-catalog-details-37.html'),
  ('камъни.', 'https://aquapetshop.com/estestveni-kamani.html'),
  ('аквариуми', 'https://aquapetshop.com/bg-catalog-details-108.html'),
  ('осветление,', 'https://aquapetshop.com/bg-catalog-details-112.html'),
  ('филтри,', 'https://aquapetshop.com/bg-catalog-details-110.html'),
  ('канистри', 'https://aquapetshop.com/bg-catalog-details-38.html'),
  ('храни за рибки', 'https://aquapetshop.com/hrana-za-dekorativni-ribki.html'),
 ],
 (1, 'Зоомагазин Воден свят – Waterworld', None): [
  ('лабиринтови рибки,', 'https://www.google.com/search?q=all+labyrinth+fishes&udm=2'),
  ('южноамерикански цихлиди,', 'https://www.google.com/search?q=SOUTH+AMERICAN+DWARF+CICHLIDS+&udm=2'),
  ('скалария,', 'https://www.google.com/search?q=all+freshwater+angelfish+tupes&udm=2'),
  ('дискус,', 'https://www.google.com/search?q=all+diskus+fish+tupes&udm=2'),
  ('африкански цихлиди-джуджета,', 'https://www.google.com/search?q=AFRICAN+DWARF+CICHLIDS&udm=2'),
  ('африкански тетри,', 'https://www.google.com/search?q=AFRICAN+TETRA&udm=2'),
  ('кили рибки,', 'https://www.google.com/search?q=all+KILLY+FISH&udm=2'),
  ('барбуси,', 'https://www.google.com/search?q=all+BARBS+fish&udm=2'),
  ('алгояди,', 'https://www.google.com/search?q=LOACHES+AND+ALGAE+EATERS&udm=2'),
  ('видове оранда,', 'https://www.google.com/search?q=all+oranda+fishes&udm=2'),
  ('Rainbow,', 'https://www.google.com/search?q=all+RAINBOW+FISH&udm=2'),
  ('живородки,', 'https://www.google.com/search?q=%D0%96%D0%B8%D0%B2%D0%BE%D1%80%D0%BE%D0%B4%D0%BA%D0%B8+&udm=2'),
  ('южноамерикански и африкански сомове', 'https://www.google.com/search?q=SOUTH+AMERICAN+CATFISH++%2B+african+catfishes&udm=2'),
  ('скатове,', 'https://www.google.com/search?q=Potamotrygon%0D%0A&udm=2'),
  ('скариди,', 'https://www.google.com/search?q=all+freshwater+aquarium+shrimps&udm=2'),
  ('соленоводни', 'https://www.google.com/search?q=all+saltwater+aquarium+fishes+and+corals&udm=2'),
  ('Малави, Виктория', 'https://www.google.com/search?q=LAKE+MALAWI+%2B+VICTORIA+CICHLIDS+&udm=2'),
  ('Танганика', 'https://www.google.com/search?q=LAKE+TANGANYIKA+CICHLIDS+++++++++++++++++&udm=2'),
  ('южноамерикански', 'https://www.google.com/search?q=SOUTH+AMERICAN+TETRA&udm=2', 2),
 ],
 (2, 'Воден свят – Waterworld', None): [
  ('лабиринтови рибки,', 'https://www.google.com/search?q=all+labyrinth+fishes&udm=2'),
  ('южноамерикански цихлиди,', 'https://www.google.com/search?q=SOUTH+AMERICAN+DWARF+CICHLIDS+&udm=2'),
  ('скалария,', 'https://www.google.com/search?q=all+freshwater+angelfish+tupes&udm=2'),
  ('дискус,', 'https://www.google.com/search?q=all+diskus+fish+tupes&udm=2'),
  ('африкански цихлиди-джуджета,', 'https://www.google.com/search?q=AFRICAN+DWARF+CICHLIDS&udm=2'),
  ('африкански тетри,', 'https://www.google.com/search?q=AFRICAN+TETRA&udm=2'),
  ('кили рибки,', 'https://www.google.com/search?q=all+KILLY+FISH&udm=2'),
  ('барбуси,', 'https://www.google.com/search?q=all+BARBS+fish&udm=2'),
  ('алгояди,', 'https://www.google.com/search?q=LOACHES+AND+ALGAE+EATERS&udm=2'),
  ('видове оранда,', 'https://www.google.com/search?q=all+oranda+fishes&udm=2'),
  ('Rainbow,', 'https://www.google.com/search?q=all+RAINBOW+FISH&udm=2'),
  ('живородки,', 'https://www.google.com/search?q=%D0%96%D0%B8%D0%B2%D0%BE%D1%80%D0%BE%D0%B4%D0%BA%D0%B8+&udm=2'),
  ('южноамерикански и африкански сомове', 'https://www.google.com/search?q=SOUTH+AMERICAN+CATFISH++%2B+african+catfishes&udm=2'),
  ('скатове,', 'https://www.google.com/search?q=Potamotrygon%0D%0A&udm=2'),
  ('скариди,', 'https://www.google.com/search?q=all+freshwater+aquarium+shrimps&udm=2'),
  ('соленоводни', 'https://www.google.com/search?q=all+saltwater+aquarium+fishes+and+corals&udm=2'),
  ('Малави, Виктория', 'https://www.google.com/search?q=LAKE+MALAWI+%2B+VICTORIA+CICHLIDS+&udm=2'),
  ('Танганика', 'https://www.google.com/search?q=LAKE+TANGANYIKA+CICHLIDS+++++++++++++++++&udm=2'),
  ('южноамерикански', 'https://www.google.com/search?q=SOUTH+AMERICAN+TETRA&udm=2', 2),
 ],
 (1, 'Зоомагазини на „Аква Зона“', None): [
  ('тропически рибки,', 'https://akvazona.eu/produkt-kategoriya/sladkovodni-obitateli/fish/'),
  ('аквариумни растения,', 'https://akvazona.eu/produkt-kategoriya/plants/pozicia-v-oformlenieto/'),
  ('аквариуми', 'https://akvazona.eu/produkt-kategoriya/aquarium/'),
  ('всичко свързано с акваристиката.', 'https://akvazona.eu/produkt-kategoriya/promo/'),
  ('акваристика,', 'https://akvazona.eu/produkt-kategoriya/promo/'),
  ('тераристика', 'https://akvazona.eu/produkt-kategoriya/terrariatic/'),
  ('домашни любимци.', 'https://akvazona.eu/porachka/'),
 ],
 (1, 'Зоомагазин „Акватика“', None): [
  ('декоративните езера.', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0-%D0%B8-%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8-%D1%80%D0%B8%D0%B1%D0%B8'),
  ('оборудване за аквариуми,', 'https://www.aquatica-bg.com/oborudvane'),
  ('професионални филтри,', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0-%D0%B8-%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8-%D1%80%D0%B8%D0%B1%D0%B8/%D0%95%D0%B7%D0%B5%D1%80%D0%BD%D0%B8-%D1%84%D0%B8%D0%BB%D1%82%D1%80%D0%B8'),
  ('препарати за езера', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0-%D0%B8-%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8-%D1%80%D0%B8%D0%B1%D0%B8/%D0%95%D0%B7%D0%B5%D1%80%D0%BD%D0%B8-%D0%BF%D1%80%D0%B5%D0%BF%D0%B0%D1%80%D0%B0%D1%82%D0%B8'),
  ('храни за езерни риби.', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0-%D0%B8-%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8-%D1%80%D0%B8%D0%B1%D0%B8/%D0%A5%D1%80%D0%B0%D0%BD%D0%B8-%D0%B7%D0%B0-%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8-%D1%80%D0%B8%D0%B1%D0%B8'),
  ('кои.', 'https://www.google.com/search?q=%D1%80%D0%B8%D0%B1%D0%B8+%D0%BA%D0%BE%D0%B8&udm=2'),
  ('морски екземпляри,', 'https://www.google.com/search?q=%D0%BC%D0%BE%D1%80%D1%81%D0%BA%D0%B8+%D1%80%D0%B8%D0%B1%D0%BA%D0%B8+%D0%B7%D0%B0+%D0%B0%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC&udm=2'),
 ],
 (1, 'Зоомагазин Aquav', None): [
  ('аквариуми,', 'https://aquav.bg/product-category/akvariumi/'),
  ('оборудване,', 'https://aquav.bg/product-category/tehnika-za-akvariumi/'),
  ('декорация,', 'https://aquav.bg/product-category/dekoraciq-za-akvariumi/'),
 ],
 (1, 'Зоомагазин Aquarium Boutique and Pet Shop', None): [
  # Връзките са от новия PDF (18.12.2026). Връзката върху думата „Viber“ е
  # ОПРАВЕНА спрямо PDF-а: в документа е viber://chat/?number=+359898454145
  # (с наклонена черта след chat и с некодиран +), а така Viber мълчаливо не
  # отваря чата — правилният вид е viber://chat?number=%2B359898454145
  # (без черта след chat, + кодиран като %2B). Йордан да оправи и линка в PDF-а.
  ('оборудване', 'https://aquarium-boutique.com/bg/collections/aquarium-equipment'),
  ('осветление,', 'https://aquarium-boutique.com/bg/collections/aquarium-lighting'),
  ('филтри', 'https://aquarium-boutique.com/bg/collections/aquarium-filter'),
  ('CO2 системи.', 'https://aquarium-boutique.com/bg/collections/co2-equipment-1'),
  ('торове', 'https://aquarium-boutique.com/bg/collections/fertilizers'),
  ('субстрати,', 'https://aquarium-boutique.com/bg/collections/substrates'),
  ('камъни и корени', 'https://aquarium-boutique.com/bg/collections/aquarium-decoration'),
  ('камъни и корени', 'https://aquarium-boutique.com/bg/collections/aquarium-decoration', 2),
  ('живи растения', 'https://aquarium-boutique.com/bg/collections/aquarium-plants'),
  ('храни за риби и скариди.', 'https://aquarium-boutique.com/bg/collections/fish-shrimp-food'),
  ('аквариуми.', 'https://aquarium-boutique.com/bg/collections/aquariums'),
  ('Viber', 'viber://chat?number=%2B359898454145'),
 ],
 (1, 'Зоомагазин Зооцентър', None): [
  ('оборудване,', 'https://zoohrani.com/ribi/ribi-oborudvane'),
  ('декорации,', 'https://zoohrani.com/ribi/aksesoari-dekoratsiya'),
  ('керамични укрития', 'https://zoohrani.com/ribi/ribi-keramichni-ukritiya-i-hoteli'),
  ('DR. BASSLEER BIOFISH', 'https://bassleer.com/'),
 ],
 (1, 'Зоомагазин Aqua Life', None): [
  ('акваристиката', 'https://aqualife.bg/%D0%B0%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0-1822.html'),
  ('тераристиката,', 'https://aqualife.bg/%D1%82%D0%B5%D1%80%D0%B0%D1%80%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0-912.html'),
  ('сладководни риби', 'https://aqualife.bg/%D1%81%D0%BB%D0%B0%D0%B4%D0%BA%D0%BE%D0%B2%D0%BE%D0%B4%D0%BD%D0%B8_%D0%B0%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC%D0%BD%D0%B8_%D1%80%D0%B8%D0%B1%D0%B8-1832.html'),
  ('Аквариуми,', 'https://aqualife.bg/%D0%B0%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC%D0%B8-1852.html'),
  ('храна,', 'https://aqualife.bg/%D1%85%D1%80%D0%B0%D0%BD%D0%B8_%D0%B7%D0%B0_%D0%B4%D0%B5%D0%BA%D0%BE%D1%80%D0%B0%D1%82%D0%B8%D0%B2%D0%BD%D0%B8_%D1%80%D0%B8%D0%B1%D0%B8-1882.html'),
  ('професионално оборудване', 'https://aqualife.bg/%D0%BD%D0%B0%D0%B3%D1%80%D0%B5%D0%B2%D0%B0%D1%82%D0%B5%D0%BB%D0%B8_%D1%82%D0%B5%D1%80%D0%BC%D0%BE%D0%BC%D0%B5%D1%82%D1%80%D0%B8_%D0%B8_%D0%BE%D1%81%D0%B2%D0%B5%D1%82%D0%BB%D0%B5%D0%BD%D0%B8%D0%B5_%D0%B7%D0%B0_%D0%B0%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC-1872.html'),
  ('аксесоари за всеки аквариум.', 'https://aqualife.bg/%D1%87%D0%B5%D1%82%D0%BA%D0%B8_%D0%B8_%D0%BC%D0%B0%D0%B3%D0%BD%D0%B8%D1%82%D0%B8_%D0%B8_%D1%81%D0%B8%D1%84%D0%BE%D0%BD%D0%B8_%D0%B7%D0%B0_%D0%BF%D0%BE%D1%87%D0%B8%D1%81%D1%82%D0%B2%D0%B0%D0%BD%D0%B5-2312.html'),
  ('терариумни животни,', 'https://aqualife.bg/%D1%82%D0%B5%D1%80%D0%B0%D1%80%D0%B8%D1%83%D0%BC%D0%BD%D0%B8_%D0%B6%D0%B8%D0%B2%D0%BE%D1%82%D0%BD%D0%B8-1032.html'),
  ('терариуми,', 'https://aqualife.bg/%D1%82%D0%B5%D1%80%D0%B0%D1%80%D0%B8%D1%83%D0%BC%D0%B8-1042.html'),
  ('аксесоари', 'https://aqualife.bg/%D1%82%D0%B5%D1%80%D0%BC%D0%BE%D0%BC%D0%B5%D1%82%D1%80%D0%B8_%D0%B2%D0%BB%D0%B0%D0%B3%D0%BE%D0%BC%D0%B5%D1%82%D1%80%D0%B8_%D0%BD%D0%B0%D0%B3%D1%80%D1%8F%D0%B2%D0%B0%D1%89%D0%B8_%D0%BF%D0%BE%D0%B4%D0%BB%D0%BE%D0%B6%D0%BA%D0%B8-2342.html', 2),  # 2-ро срещане — накрая на описанието
 ],
 (1, 'Зоомагазин Ниагара', None): [
  ('акваристика,', 'https://aqua-zooshop.com/produkt-kategoriya/akvaristika/'),
  ('гризачи', 'https://aqua-zooshop.com/produkt-kategoriya/grizachi/'),
  ('папагали.', 'https://aqua-zooshop.com/produkt-kategoriya/papagali/'),
  ('аквариуми', 'https://aqua-zooshop.com/produkt-kategoriya/akvaristika/%d0%b0%d0%ba%d0%b2%d0%b0%d1%80%d0%b8%d1%83%d0%bc%d0%b8/'),
  ('рибки', 'https://aqua-zooshop.com/produkt-kategoriya/akvaristika/decorativni-ribki/'),
  ('естествени растения,', 'https://aqua-zooshop.com/produkt-kategoriya/akvaristika/estestweni-rastenia/'),
 ],
 (1, 'Зоомагазин Еуфория', None): [
  ('акваристика', 'https://zooeuforia.bg/category/94/akvaristika.html'),
  ('декоративни рибки,', 'https://zooeuforia.bg/category/95/ribi.html'),
  ('аквариуми,', 'https://zooeuforia.bg/category/66/akvariumi.html'),
  ('храни за риби,', 'https://zooeuforia.bg/category/226/hrani-za-ribi.html'),
  ('декорация,', 'https://zooeuforia.bg/category/252/dekoratsia-za-akvariumi.html'),
  ('препарати', 'https://zooeuforia.bg/category/227/preparati-za-akvariumi.html'),
  ('оборудване за аквариуми.', 'https://zooeuforia.bg/category/225/oborudvne-za-akvariumi.html'),
  ('кучета,', 'https://zooeuforia.bg/category/20/kucheta.html'),
  ('котки,', 'https://zooeuforia.bg/category/180/kotki.html'),
  ('гризачи', 'https://zooeuforia.bg/category/189/grizachi.html'),
  ('птици.', 'https://zooeuforia.bg/category/197/ptitsi.html'),
 ],
 (2, 'Фирма AquariumBG', None): [
  ('тераристика.', 'https://aquarium.bg/teraristika-bg'),
 ],
 (2, 'База на фирма „Аква Зона“', None): [
  ('акваристика,', 'https://akva-zona.com/c/akvaristika/'),
  ('тераристика,', 'https://akva-zona.com/c/teraristika/'),
  ('храни и аксесоари за кучета,', 'https://akva-zona.com/c/kucheta/'),
  ('котки,', 'https://akva-zona.com/c/kotki/'),
  ('птици', 'https://akva-zona.com/c/ptitsi/'),
  ('гризачи.', 'https://akva-zona.com/c/grizachi/'),
 ],
 (2, 'Фирма Аквадрийм', None): [
  ('декоративни риби', 'https://aquadream.bg/product-category/%d1%80%d0%b8%d0%b1%d0%b8/'),
  ('охлюви,', 'https://aquadream.bg/product-category/%d1%80%d0%b8%d0%b1%d0%b8/%d0%be%d1%85%d0%bb%d1%8e%d0%b2%d0%b8/'),
  ('скариди', 'https://aquadream.bg/product-category/%d1%81%d0%ba%d0%b0%d1%80%d0%b8%d0%b4%d0%b8-2/'),
  ('аквариумни растения', 'https://aquadream.bg/product-category/%d0%b0%d0%ba%d0%b2%d0%b0%d1%80%d0%b8%d1%83%d0%bc%d0%bd%d0%b8-%d1%80%d0%b0%d1%81%d1%82%d0%b5%d0%bd%d0%b8%d1%8f/'),
  ('храни,', 'https://aquadream.bg/product-category/%d1%85%d1%80%d0%b0%d0%bd%d0%b8/'),
  ('торове за растения,', 'https://aquadream.bg/product-category/%d1%82%d0%b5%d1%81%d1%82%d0%be%d0%b2%d0%b5-%d0%bf%d1%80%d0%b5%d0%bf%d0%b0%d1%80%d0%b0%d1%82%d0%b8-%d0%bb%d0%b5%d0%ba%d0%b0%d1%80%d1%81%d1%82%d0%b2%d0%b0-%d0%b8-%d0%b2%d0%b8%d1%82%d0%b0%d0%bc%d0%b8/'),
  ('препарати за вода,', 'https://aquadream.bg/product-category/%d1%82%d0%b5%d1%81%d1%82%d0%be%d0%b2%d0%b5-%d0%bf%d1%80%d0%b5%d0%bf%d0%b0%d1%80%d0%b0%d1%82%d0%b8-%d0%bb%d0%b5%d0%ba%d0%b0%d1%80%d1%81%d1%82%d0%b2%d0%b0-%d0%b8-%d0%b2%d0%b8%d1%82%d0%b0%d0%bc%d0%b8/%d0%ba%d0%be%d0%bd%d0%b4%d0%b8%d1%86%d0%b8%d0%be%d0%bd%d0%b5%d1%80%d0%b8-%d0%b8-%d0%bf%d0%be%d0%b4%d0%be%d0%b1%d1%80%d0%b8%d1%82%d0%b5%d0%bb%d0%b8-%d0%bd%d0%b0-%d0%b2%d0%be%d0%b4%d0%be%d1%82%d0%b0/'),
  ('аксесоари', 'https://aquadream.bg/product-category/%d0%b0%d0%ba%d1%81%d0%b5%d1%81%d0%be%d0%b0%d1%80%d0%b8/'),
 ],
 (2, 'Фирма „Акватика“', None): [
  ('кои.', 'https://www.google.com/search?q=%D1%80%D0%B8%D0%B1%D0%BA%D0%B8+%D0%BA%D0%BE%D0%B8&udm=2'),
  ('морски екземпляри.', 'https://www.google.com/search?q=%D0%BC%D0%BE%D1%80%D1%81%D0%BA%D0%B8+%D1%80%D0%B8%D0%B1%D0%BA%D0%B8+%D0%B7%D0%B0+%D0%B0%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC&udm=2'),
  ('лакомства за кучета,', 'https://www.aquatica-bg.com/%D0%9A%D1%83%D1%87%D0%B5%D1%82%D0%B0/%D0%A5%D1%80%D0%B0%D0%BD%D0%B8'),
  ('декорации за аквариум,', 'https://www.aquatica-bg.com/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0/%D0%94%D0%B5%D0%BA%D0%BE%D1%80%D0%B0%D1%86%D0%B8%D1%8F'),
  ('езерни', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0%20%D0%B8%20%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D1%80%D0%B8%D0%B1%D0%B8/%D0%95%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D0%BF%D1%80%D0%B5%D0%BF%D0%B0%D1%80%D0%B0%D1%82%D0%B8'),
  ('аквариумни препарати,', 'https://www.aquatica-bg.com/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0/%D0%9F%D1%80%D0%B5%D0%BF%D0%B0%D1%80%D0%B0%D1%82%D0%B8'),
  ('филтри', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0%20%D0%B8%20%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D1%80%D0%B8%D0%B1%D0%B8/%D0%95%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D1%84%D0%B8%D0%BB%D1%82%D1%80%D0%B8'),
  ('аксесоари.', 'https://www.aquatica-bg.com/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0/%D0%90%D0%BA%D1%81%D0%B5%D1%81%D0%BE%D0%B0%D1%80%D0%B8'),
 ],
 (2, 'Фирма Кукс Аква', None): [
  ('L046,', 'https://www.google.com/search?udm=2&q=L046'),
  ('L183,', 'https://www.google.com/search?q=L183+pleco&udm=2'),
  ('L168,', 'https://www.google.com/search?q=l168+pleco&udm=2'),
  ('L260,', 'https://www.google.com/search?q=L260+pleco&udm=2'),
  ('L262,', 'https://www.google.com/search?q=L262+pleco&udm=2'),
  ('L397,', 'https://www.google.com/search?q=L397+pleco&udm=2'),
  ('L333A,', 'https://www.google.com/search?q=L333A+pleco&udm=2'),
  ('L471,', 'https://www.google.com/search?q=L471+pleco&udm=2'),
  ('L236,', 'https://www.google.com/search?q=L236+pleco&udm=2'),
  ('L201,', 'https://www.google.com/search?q=l201+pleco&udm=2'),
  ('Ancistrus Wabenmuster,', 'https://www.google.com/search?udm=2&q=Ancistrus+Wabenmuster'),
  ('Andinoacara rivulatus,', 'https://www.google.com/search?q=Andinoacara+rivulatus+pleco&udm=2'),
  ('Hypselacara temporalis,', 'https://www.google.com/search?q=Hypselacara+temporalis&udm=2'),
  ('Frontosa Blue Zaire.', 'https://www.google.com/search?udm=2&q=Frontosa+Blue+Zaire'),
  ('аквариумни рибки', 'https://kuksaqua.com/produkt-kategoriya/ribi/'),
  ('растения,', 'https://kuksaqua.com/produkt-kategoriya/rasteniya/'),
  ('Tropica', 'http://tropica.com/'),
  ('Dennerle.', 'https://dennerle.com/en'),
 ],
 (2, '„Valchev farm pleco breeding“', None): [
  ('L046,', 'https://www.google.com/search?q=L046&udm=2'),
  ('L236sw,', 'https://www.google.com/search?q=L236sw&udm=2'),
  ('L333,', 'https://www.google.com/search?q=L333&udm=2'),
  ('L183', 'https://www.google.com/search?q=L183&udm=2'),
  ('плекоси.', 'https://www.google.com/search?q=pleco+fish&udm=2'),
 ],
 (2, 'Aquarium Boutique', None): [
  ('храни за декоративни риби,', 'https://aquarium-boutique.com/bg/collections/premium-fish-food'),
  ('оборудване', 'https://aquarium-boutique.com/bg/collections/equipment'),
  ('аксесоари и декорации за акваристика,', 'https://aquarium-boutique.com/bg/collections/aquarium-decoration'),
  ('торове и препарати за растения.', 'https://aquarium-boutique.com/bg/collections/fertilizers'),
 ],
 (2, 'Фирма зоохрани', None): [
  ('Храни', 'https://zoohrani.com/ribi/ribi-hrani'),
  ('натурални продукти за вода,', 'https://zoohrani.com/ribi/preparati-za-ribi'),
  ('декорация,', 'https://zoohrani.com/ribi/naturalni-produkti'),
  ('оборудване,', 'https://zoohrani.com/ribi/ribi-oborudvane'),
  ('инкубатори', 'https://zoohrani.com/ribi/ribi-oborudvane/inkubatori-za-hayver'),
 ],
 (2, 'Храни „МАКСИМА“', None): [
  ('Артемията', 'https://aquariumbg.com/article/53'),
  ('дафния,', 'https://aquariumbg.com/article/150'),
 ],
 (2, 'Ферма за африкански цихлиди на Васил Василев', None): [
  ('африкански цихлиди', 'https://www.google.com/search?q=%D0%90%D1%84%D1%80%D0%B8%D0%BA%D0%B0%D0%BD%D1%81%D0%BA%D0%B8+%D1%86%D0%B8%D1%85%D0%BB%D0%B8%D0%B4%D0%B8&udm=2'),
  ('Малави', 'https://www.google.com/search?q=%D0%90%D1%84%D1%80%D0%B8%D0%BA%D0%B0%D0%BD%D1%81%D0%BA%D0%B8+%D1%86%D0%B8%D1%85%D0%BB%D0%B8%D0%B4%D0%B8+%D0%BC%D0%B0%D0%BB%D0%B0%D0%B2%D0%B8&udm=2'),
  ('Танганика,', 'https://www.google.com/search?q=%D0%90%D1%84%D1%80%D0%B8%D0%BA%D0%B0%D0%BD%D1%81%D0%BA%D0%B8+%D1%86%D0%B8%D1%85%D0%BB%D0%B8%D0%B4%D0%B8+%D1%82%D0%B0%D0%BD%D0%B3%D0%B0%D0%BD%D0%B8%D0%BA%D0%B0&udm=2'),
 ],
 (2, 'Милчо Василев', None): [
  ('L107,', 'https://www.google.com/search?q=l107+pleco&udm=2'),
  ('L201,', 'https://www.google.com/search?q=L201+pleco&udm=2'),
  ('L333,', 'https://www.google.com/search?q=L333+pleco&udm=2'),
  ('L183 (Звезден анциструс),', 'https://www.google.com/search?q=L183+pleco&udm=2'),
  ('L260,', 'https://www.google.com/search?q=L260+pleco&udm=2'),
  ('L046,', 'https://www.google.com/search?q=L046+pleco&udm=2'),
  ('Super Red,', 'https://www.google.com/search?q=ancistrus+Super+Red&udm=2'),
  ('Super Red – Long fin,', 'https://www.google.com/search?q=ancistrus+Super+Red-Long+fin&udm=2'),
 ],
 (2, 'Светлан Николов', None): [
  ('с водни лилии', 'https://www.google.com/search?q=%D0%B2%D0%BE%D0%B4%D0%BD%D0%B8+%D0%BB%D0%B8%D0%BB%D0%B8%D0%B8&udm=2'),
  ('оризови японски рибки медака,', 'https://www.google.com/search?q=medaka+japan+fish&udm=2'),
 ],
 (2, 'Тоньо Тонев', None): [
  ('каридини.', 'https://www.google.com/search?q=%D0%BA%D0%B0%D1%80%D0%B8%D0%B4%D0%B8%D0%BD%D0%B8&udm=2'),
 ],
 (2, 'Николай Кайджиев', None): [
  ('аулонокари', 'https://www.google.com/search?q=%D0%B0%D1%83%D0%BB%D0%BE%D0%BD%D0%BE%D0%BA%D0%B0%D1%80%D0%B8&udm=2'),
  ('цихлиди.', 'https://www.google.com/search?q=%D1%86%D0%B8%D1%85%D0%BB%D0%B8%D0%B4%D0%B8&udm=2'),
 ],
 (2, 'Димитър Дерменджиев', None): [
  ('L260 Queen Arabesque,', 'https://www.google.com/search?q=L260+Queen+Arabesque&udm=2'),
  ('L397 Alenquer Tiger Pleco,', 'https://www.google.com/search?q=L397+alenquer+tiger+pleco+&udm=2'),
  ('L134 Frog Leopard Pleco,', 'https://www.google.com/search?q=L134+pleco&udm=2'),
 ],
 (3, 'Фирма Аквазона', None): [
  ('изработка на аквариуми и терариуми по индивидуални размери', 'https://akvazona.eu/akvariumi-po-poruchka/'),
 ],
 (3, 'Фирма Аквадрийм', None): [
  ('декоративни риби,', 'https://aquadream.bg/product-category/%d1%80%d0%b8%d0%b1%d0%b8/'),
  ('охлюви,', 'https://aquadream.bg/product-category/%d1%80%d0%b8%d0%b1%d0%b8/%d0%be%d1%85%d0%bb%d1%8e%d0%b2%d0%b8/'),
  ('скариди', 'https://aquadream.bg/product-category/%d1%81%d0%ba%d0%b0%d1%80%d0%b8%d0%b4%d0%b8-2/'),
  ('аквариумни растения.', 'https://aquadream.bg/product-category/%d0%b0%d0%ba%d0%b2%d0%b0%d1%80%d0%b8%d1%83%d0%bc%d0%bd%d0%b8-%d1%80%d0%b0%d1%81%d1%82%d0%b5%d0%bd%d0%b8%d1%8f/'),
  ('храни,', 'https://aquadream.bg/product-category/%d1%85%d1%80%d0%b0%d0%bd%d0%b8/'),
  ('торове за растения,', 'https://aquadream.bg/product-category/%d1%82%d0%b5%d1%81%d1%82%d0%be%d0%b2%d0%b5-%d0%bf%d1%80%d0%b5%d0%bf%d0%b0%d1%80%d0%b0%d1%82%d0%b8-%d0%bb%d0%b5%d0%ba%d0%b0%d1%80%d1%81%d1%82%d0%b2%d0%b0-%d0%b8-%d0%b2%d0%b8%d1%82%d0%b0%d0%bc%d0%b8/'),
  ('препарати за вода,', 'https://aquadream.bg/product-category/%d1%82%d0%b5%d1%81%d1%82%d0%be%d0%b2%d0%b5-%d0%bf%d1%80%d0%b5%d0%bf%d0%b0%d1%80%d0%b0%d1%82%d0%b8-%d0%bb%d0%b5%d0%ba%d0%b0%d1%80%d1%81%d1%82%d0%b2%d0%b0-%d0%b8-%d0%b2%d0%b8%d1%82%d0%b0%d0%bc%d0%b8/%d0%ba%d0%be%d0%bd%d0%b4%d0%b8%d1%86%d0%b8%d0%be%d0%bd%d0%b5%d1%80%d0%b8-%d0%b8-%d0%bf%d0%be%d0%b4%d0%be%d0%b1%d1%80%d0%b8%d1%82%d0%b5%d0%bb%d0%b8-%d0%bd%d0%b0-%d0%b2%d0%be%d0%b4%d0%be%d1%82%d0%b0/'),
  ('аксесоари', 'https://aquadream.bg/product-category/%d0%b0%d0%ba%d1%81%d0%b5%d1%81%d0%be%d0%b0%d1%80%d0%b8/'),
 ],
 (3, 'Фирма КУКС АКВА ЕООД', None): [
  ('изработка,', 'https://kuksaqua.com/akvarium-po-porachka/'),
  ('аквариуми,', 'https://kuksaqua.com/produkt-kategoriya/akvarium/'),
  ('естествени корени,', 'https://kuksaqua.com/produkt-kategoriya/koreni/'),
  ('живи растения.', 'https://kuksaqua.com/produkt-kategoriya/rasteniya/'),
  ('акваскейпинг', 'https://www.google.com/search?udm=2&q=Aquascaping'),
 ],
 (3, 'Фирма „Акватика“', None): [
  ('аквариуми,', 'https://www.aquatica-bg.com/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC%D0%B8/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC%D0%B8-%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC-%D0%9A%D0%BE%D0%BB%D0%B1%D0%B0-%D0%94%D0%B5%D0%BA%D0%BE%D1%80%D0%B0%D1%82%D0%B8%D0%B2%D0%BD%D0%B8%20%D1%80%D0%B8%D0%B1%D0%B8'),
  ('Гара Руфа;', 'https://bg.wikipedia.org/wiki/%D0%93%D0%B0%D1%80%D0%B0_%D0%A0%D1%83%D1%84%D0%B0'),
  ('шкафове за аквариуми и терариуми;', 'https://www.aquatica-bg.com/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%81%D1%82%D0%B8%D0%BA%D0%B0/%D0%90%D0%BA%D0%B2%D0%B0%D1%80%D0%B8%D1%83%D0%BC%D0%B8/%D0%A8%D0%BA%D0%B0%D1%84%D0%BE%D0%B2%D0%B5'),
  ('Предлагаме езерно оборудване,', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0%20%D0%B8%20%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D1%80%D0%B8%D0%B1%D0%B8/%D0%95%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D0%BF%D1%80%D0%B5%D0%BF%D0%B0%D1%80%D0%B0%D1%82%D0%B8'),
  ('езерни препарати', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0%20%D0%B8%20%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D1%80%D0%B8%D0%B1%D0%B8/%D0%95%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D0%BF%D1%80%D0%B5%D0%BF%D0%B0%D1%80%D0%B0%D1%82%D0%B8'),
  ('храни за езерни риби.', 'https://www.aquatica-bg.com/%D0%95%D0%B7%D0%B5%D1%80%D0%B0%20%D0%B8%20%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D1%80%D0%B8%D0%B1%D0%B8/%D0%A5%D1%80%D0%B0%D0%BD%D0%B8%20%D0%B7%D0%B0%20%D0%B5%D0%B7%D0%B5%D1%80%D0%BD%D0%B8%20%D1%80%D0%B8%D0%B1%D0%B8'),
 ],
 (3, 'Карбон Аква', None): [
  ('акваскейпинг', 'https://www.google.com/search?q=Aquascaping'),
 ],
}

SEC_NUM = {"razdel-1": 1, "razdel-2": 2, "razdel-3": 3}

def nav_links(nav):
    if not nav:
        return ""
    maps, waze = nav
    return (f'<a href="{esc(maps)}" target="_blank" rel="noopener">Google Maps</a>'
            f' | <a href="{esc(waze)}" target="_blank" rel="noopener">Waze</a>')

def sub_nav(parent_name, sub):
    for (p, n, addr), nav in SUBNAV.items():
        if p == parent_name and n == sub["name"] and (not addr or (sub.get("addr") or "").startswith(addr)):
            return nav
    return None

# Всеки запис: name, desc, addr, hours, phone, email, fb, links[(label, url)], subs[{name,addr,hours,phone}]
S1 = [
 dict(name="Зоомагазини AquariumBG",
  desc="5 физически магазина, както и онлайн магазин + склад. Работим с клиенти на едро и на дребно. Риби могат да се купуват само във физическите ни магазини. Всичко останало можем да изпратим с куриер (вкл. и растения).",
  fb="Aquarium.bg", links=[("YouTube","https://www.youtube.com/@aquariumbulgaria"),("Уебсайт","https://aquarium.bg/")],
  subs=[
   dict(name="Онлайн магазин", addr="гр. София, Дружба 2, бул. Проф. Цветан Лазаров 90", hours="Пон – Петък: 09:00 – 18:00; Събота и Неделя: почивни дни", phone="0700 200 13; 0888 982362"),
   dict(name="Магазин Люлин", addr="бул. Царица Йоанна, бл. 387", hours="Понеделник – Неделя: 10:00 – 19:00, без почивни дни", phone="0882 507 780"),
   dict(name="Магазин Южен парк", addr="бул. Гоце Делчев 150 (бл. 1Б)", hours="Понеделник – Неделя: 10:00 – 19:00, без почивен ден", phone="+359 884 199 608"),
   dict(name="Магазин Младост", addr="бул. Андрей Ляпчев, бл. 261Г", hours="Понеделник – Неделя: 10:00 – 19:00, без почивен ден", phone="0885 510 595"),
   dict(name="Магазин Пловдив", addr="бул. Пещерско шосе 38", hours="Понеделник – Неделя: 10:00 – 19:00, без почивен ден", phone="0888 944 598"),
   dict(name="Магазин Пазарджик", addr="ул. Константин Величков 64 (срещу пожарната)", hours="Понеделник – Петък: 9:30 – 19:00; Събота: 9:30 – 18:30; Неделя: почивен ден", phone="0882 853 065"),
  ]),
 dict(name="Зоомагазин Аквадрийм",
  addr="гр. София, кв. Илинден, ул. „Тодораки Пешев“",
  desc="Предлага: риби, растения, торове и препарати, храни, корени, камъни и др. – на място и чрез транспортиране, като минималната сума за живи същества е 50 лв. Аквадрийм предлага изграждане, аранжировка и поддръжка на нови и вече съществуващи аквариумни проекти.",
  fb="AquaDream Bulgaria", links=[("Уебсайт","https://www.aquadream.bg")], phone="0885 976 164"),
 dict(name="Зоомагазин Кукс Аква",
  addr="гр. София, ул. „Българска морава“ 99",
  desc="Физически и онлайн магазин Кукс Аква, предлага разнообразие от над 150 вида аквариумни рибки и повече от 50 вида растения, сухи и замразени храни за аквариумни обитатели. Аквариуми и цялото необходимо оборудване, аксесоари и декорация за тях. Магазинът зарежда рибки два пъти седмично от Чехия и Словакия, а два пъти в месеца зареждаме пълна гама нови растения. Специализирана селекция от L-сомчета – наше, родно производство.",
  fb="Kuks Aqua", links=[("Уебсайт","https://kuksaqua.com")], phone="0894 896 948", email="kuksaqua@gmail.com"),
 dict(name="Зоомагазин Fish & Pets zone",
  addr="гр. София, ж.к. Младост 3, ул. „полк. Владимир Серафимов“, бл. 378, магазин 6, до църквата, 1712",
  desc="Разнообразие от декоративни рибки, аквариумни растения и аксесоари, включително грунд, корени и камъни. В асортимента ни ще откриете готови аквариуми в различни размери, както и възможност за изработка по индивидуални размери. Осигуряваме висококачествено оборудване – осветление, филтри, канистри – както и широка гама храни за рибки (сухи и замразени).",
  fb="Зоомагазин Fish & Pets zone", links=[("Уебсайт","https://aquapetshop.com")], phone="087 750 4078", email="fishandpetszone@gmail.com"),
 dict(name="Зоомагазин Воден свят – Waterworld",
  addr="гр. Перник, кв. Мошино, ул. Архитект Йордан Миланов 16",
  desc="Голямо разнообразие на декоративни рибки, сухи и замразени храни за тях. Доставяне по заявка на екзотични, интересни и редки видове риби и храни, сред които: лабиринтови рибки, южноамерикански цихлиди, скалария, дискус, цихлиди от езерата Малави, Виктория и Танганика, африкански цихлиди-джуджета, южноамерикански и африкански тетри, кили рибки, барбуси, алгояди, видове оранда, Rainbow, живородки, южноамерикански и африкански сомове (много видове „L“ сомове), скатове, скариди, соленоводни и други. Изпращам за цялата страна, след предварителна уговорка!",
  fb="Воден свят – Waterworld", phone="0897 032 343 – Артур"),
 dict(name="Зоомагазини на „Аква Зона“",
  desc="„Аква Зона“ е специализирана във вноса и търговията с тропически рибки, аквариумни растения, аквариуми и всичко свързано с акваристиката. С дългогодишен опит и четири магазина в град Пловдив, предлагаме богато разнообразие от продукти за акваристика, тераристика и домашни любимци.",
  subs=[
   dict(name="Аква Зона 2", addr="гр. Пловдив, ул. Цар Иван Александър 16А (срещу Синдикалния дом)", desc="Специализиран магазин за акваристика. Онлайн магазин: akvazona.eu – доставки в цяла България.", phone="0893 064 334"),
   dict(name="Аква Зоо Център", addr="гр. Пловдив, ул. Перущица 23 (срещу Мол Пловдив)", desc="Продукти за акваристика и домашни любимци.", phone="0876 163 334"),
   dict(name="Магазин за домашни любимци", addr="гр. Пловдив, ул. Тодор Влайков 16"),
   dict(name="Аква Зоо Център", addr="гр. Пловдив, ж.к. Тракия, блок 144, вх. В", desc="Специализиран в стоки за тераристика, акваристика и домашни любимци.", phone="0893 064 341"),
  ]),
 dict(name="Зоомагазин „Акватика“",
  addr="гр. Пловдив, бул. Шести септември 112",
  hours="От понеделник до петък: 09:00 – 19:00; събота и неделя: 10:00 – 17:00",
  desc="„Акватика“ е специализирана във вноса и търговията на всичко свързано с акваристиката и декоративните езера. Предлагаме както оборудване за аквариуми, така и професионални филтри, препарати за езера и висококачествени храни за езерни риби. Имаме физически магазин в град Пловдив, онлайн магазин и складова база. Работим както с клиенти на дребно, така и с клиенти на едро. Риби могат да се купуват както от физическия ни магазин, така и от склада ни, където разполагаме с вносни породисти езерни риби кои. Приемаме и заявки за всякакви морски екземпляри, тъй като имаме доставчици от цял свят.",
  fb="aquatica-bg", links=[("Уебсайт","https://aquatica-bg.com")], phone="0884 402 222", email="office@aquatica-bg.com",
  subs=[dict(name="Онлайн магазин Акватика — доставки в цяла България", hours="От понеделник до петък: 09:00 – 18:00; събота: 10:00 – 15:00; неделя: почивен ден", phone="0884 999 929")]),
 dict(name="Зоомагазин ЛЮСИ / Lusizoo",
  desc="Ние сме зоомагазин „Люси“. Предлагаме всичко свързано с акваристиката – рибки, земноводни, охлюви, растения, храни, аксесоари, препарати, декорации, аквариуми и терариуми. Доставяме и по индивидуални заявки на клиента, има вариант за транспортиране на всичко до всички точки на България!",
  fb="Зоомагазин ЛЮСИ / Lusizoo", phone="0889 872 579 – Ана Мутафова, управител на фирма Коко-Ан ООД", email="zoomagazincheto_na_lusi@abv.bg",
  subs=[
   dict(name="Магазин 1", addr="гр. Варна, кв. Младост 1, пазар „Панелчето“, между бл. 107 и 108", hours="10:00 – 19:00 ч.; събота: 10:00 – 15:00 ч.; неделя: почивен ден"),
   dict(name="Магазин 2", addr="гр. Варна, кв. Трошево, ул. Радост (гаражите под ОУ Д. Чинтулов)", hours="10:30 – 18:00 ч.; събота: 10:30 – 15:00 ч.; неделя: почивен ден"),
   dict(name="Магазин 3", addr="гр. Варна, Цветен квартал, ул. Роза, къща номер 17", hours="Понеделник – Петък: 10:00 – 18:00 ч.; събота: 10:00 – 15:00 ч.; неделя: почивен ден"),
  ]),
 dict(name="Зоомагазин Aquarium Boutique and Pet Shop",
  addr="гр. Варна, бул. „Братя Бъкстон“ 30",
  hours="Сряда – неделя: 10:00 – 19:00; понеделник и вторник: почивни",
  desc="Aquarium Boutique and Pet Shop е бутиков магазин на два етажа за акваристи и домашните Ви любимци. Горният етаж е аквариумен шоурум с готови засадени аквариуми и пълна гама оборудване – осветление, филтри и CO2 системи. Премиум торове и субстрати, камъни и корени за акваскейп, живи растения и храни за риби и скариди. В магазина има акваскейп маса, на която можете да пробвате подредбата на камъни и корени преди покупка. Живи рибки по седмичен каталог във Viber – с резервация и вземане от магазина. Предлагаме монтаж и стартиране на аквариуми. На долния етаж – храни и аксесоари за кучета и котки. Тук можете да вземете и поръчките си от онлайн магазина.",
  fb="Aquarium Boutique", phone="0898 454 145", email="info@aquarium-boutique.com"),
 dict(name="Зоомагазин Aquav",
  addr="гр. Варна, бул. „Владислав Варненчик“ 110",
  desc="Изработка и продажба на дребно на аквариуми, рибки, растения, оборудване, декорация, храни – на място и чрез транспортиране.",
  fb="Aquav.bg", links=[("Електронен магазин","https://aquav.bg/"),("OLX","https://www.olx.bg/ads/user/8BkW/")], phone="0876 000 993"),
 dict(name="Зоомагазин Зооцентър",
  addr="гр. Сливен, бул. Цар Освободител 45А",
  desc="Продажба на декоративни рибки, аквариуми, оборудване, декорации, керамични укрития и всичко необходимо в акваристиката. Представител на висококачествена, пълноценна храна за рибки DR. BASSLEER BIOFISH FOOD – продажба на дребно и едро. Декоративните рибки се взимат само на място от магазина, всяка друга стока може да се изпраща по куриер.",
  fb="Зооцентър", links=[("Уебсайт","https://zoohrani.com/"),("zoocenter.bazar.bg","https://zoocenter.bazar.bg/")], phone="0877 838 860"),
 dict(name="Зоомагазин Aqua Life",
  addr="гр. Бургас, ул. Георги Кирков 16",
  hours="Понеделник – Събота: 10:00 – 19:00 ч.; Неделя: 10:00 – 18:00 ч.",
  desc="Aqua Life – вече 30 години специализираме в акваристиката и тераристиката, като винаги залагаме на високо качество и голямо разнообразие. Имаме физически и онлайн магазин. Риби могат да се купуват само от физическия ни магазин. Богат избор от сладководни риби – над 300 вида здрави и добре адаптирани екземпляри. Аквариуми, храна, професионално оборудване и аксесоари за всеки аквариум. Ще намерите и всичко свързано с тераристиката – терариумни животни, терариуми, аксесоари.",
  fb="Aqua Life", links=[("Онлайн магазин","https://aqualife.bg/")], phone="089 248 9804", email="aqualifebg@abv.bg"),
 dict(name="Зоомагазин Пираня",
  addr="гр. Стара Загора, ул. „Генерал Гурко“ 97",
  desc="Изработка и продажба на дребно на аквариуми, рибки, растения, оборудване, декорация, храни – само на място и лично. Съветите са безплатни!",
  fb="Румяна Бинева", phone="0898 548 134"),
 dict(name="Зоомагазин Ниагара",
  addr="гр. Горна Оряховица, ул. Черни Връх 4",
  hours="Понеделник – Петък: 10:00 – 19:00; Събота: 10:00 – 16:00; Неделя: почивен ден",
  desc="Нашият зоомагазин предлага всичко необходимо за акваристика, гризачи и папагали. Произвеждаме аквариуми по поръчка с размери според Вашите нужди, предлагаме голямо разнообразие от рибки за сладководни аквариуми и предостатъчен избор от естествени растения, разполагаме и с онлайн магазин.",
  fb="Зоомагазин Ниагара", links=[("Уебсайт","https://aqua-zooshop.com")], phone="0869 311 577"),
 dict(name="Зоомагазин Еуфория",
  addr="гр. Разград, ул. Васил Левски 26Б",
  hours="Понеделник – Петък: 09:00 – 17:00",
  desc="Всичко за акваристика – декоративни рибки, растения, аквариуми, храни за риби, декорация, препарати и оборудване за аквариуми. Предлагаме и домашни любимци – папагали, канарчета, финки, както и морски свинчета, декоративни зайчета и други. Също така предлагаме храни и аксесоари за кучета, котки, гризачи и птици. Разполагаме с физически и онлайн магазин. Извършваме продажби на дребно – на място и онлайн с куриер. По куриер изпращаме всичко, освен животни!",
  fb="Зоомагазин Еуфория", links=[("Онлайн магазин","https://www.zooeuforia.bg")], phone="0878 263 025; 0894 648 114"),
]

S2 = [
 dict(name="Фирма AquariumBG",
  desc="Внос и продажба на продукти за акваристика и тераристика."),
 dict(name="База на фирма „Аква Зона“",
  addr="с. Любен, ул. Първа",
  desc="Базата на фирмата е център за внос и разпространение на аквариумни рибки на едро и дребно. Освен това предлагаме голям избор от стоки за акваристика, тераристика, храни и аксесоари за кучета, котки, птици и гризачи.",
  links=[("Уебсайт","https://akva-zona.com")], phone="0899 163 336"),
 dict(name="Фирма Аквадрийм",
  addr="гр. София, кв. Илинден, ул. „Тодораки Пешев“",
  desc="Аквадрийм е лицензиран вносител от повече от 20 години на декоративни риби и аквариумни растения с произход от Азия, Европа и Южна Америка. Работим само с доказани доставчици на световния пазар на премиум качество – диви и контролирано развъдени декоративни риби, охлюви, скариди и аквариумни растения. Освен това имаме и собствено производство на много видове аквариумни растения, както и по-популярни аквариумни риби. При нас може да откриете и доказани на световния пазар храни, торове за растения, препарати за вода, аксесоари и др.",
  fb="AquaDream Bulgaria", links=[("Уебсайт","https://www.aquadream.bg")], phone="0885 976 164"),
 dict(name="Фирма „Акватика“",
  desc="„Акватика“ работи с клиенти на дребно и едро. Риби могат да се купуват както от физическия ни магазин, така и от склада, където имаме вносни рибки кои. Може и да се правят заявки и за морски екземпляри. Правим редовни вносове от цял свят. Също така сме вносители на лакомства за кучета, декорации за аквариум, широка гама езерни и аквариумни препарати, филтри и аксесоари.",
  fb="aquatica-bg", links=[("Уебсайт","https://aquatica-bg.com")], phone="0884 402 222; 0884 999 929", email="office@aquatica-bg.com"),
 dict(name="Фирма Кукс Аква",
  addr="гр. София, ул. „Българска морава“ 99",
  desc="Развъждаме: L046, L183, L168, L260, L262, L397, L333A, L471, L236, L201, Ancistrus Wabenmuster, Andinoacara rivulatus, Hypselacara temporalis, Frontosa Blue Zaire. Внасяме 150 вида аквариумни рибки два пъти седмично от Чехия и Словакия. А два пъти месечно получаваме повече от 50 вида растения, предлагайки ги на най-ниските цени в страната, с качество от Tropica и Dennerle. Продаваме на дребно и едро. Изпращаме по куриер с наложен платеж, след предварителна уговорка и плащане.",
  fb="Kuks Aqua", links=[("Уебсайт","https://kuksaqua.com")], phone="0894 896 948", email="kuksaqua@gmail.com"),
 dict(name="Воден свят – Waterworld",
  addr="гр. Перник, кв. Мошино, ул. Архитект Йордан Миланов 16",
  desc="Голямо разнообразие на декоративни рибки, сухи и замразени храни за тях. Доставяне по заявка на екзотични, интересни и редки видове риби и храни, сред които: лабиринтови рибки, южноамерикански цихлиди, скалария, дискус, цихлиди от езерата Малави, Виктория и Танганика, африкански цихлиди-джуджета, южноамерикански и африкански тетри, кили рибки, барбуси, алгояди, видове оранда, Rainbow, живородки, южноамерикански и африкански сомове (много видове „L“ сомове), скатове, скариди, соленоводни и други. Развъждаме много видове „L“ сомове. Изпращам за цялата страна, след предварителна уговорка!",
  fb="Воден свят – Waterworld", phone="0897 032 343 – Артур"),
 dict(name="Killiman Ltd",
  addr="гр. София, бул. Цар Борис III 367, последната спирка на трамваи 5 и 11 в Княжево",
  hours="Понеделник – Петък: 10:00 – 12:00; 16:30 – 18:30 ч. Събота и неделя – само с предварителна уговорка.",
  desc="Търговия с декоративни рибки. Търговия на едро и дребно, най-добрите цени в София, здрави риби! Въпреки че има обявено работно време, възможно е да имам ангажименти и да не съм в магазина. Желателно е, ако имате желание да ме посетите, да се чуем предварително, за да си спестим евентуално неразбирателство.",
  fb="Vasko Gogov", links=[("Моментна наличност и цени (Bazar.bg)","https://bazar.bg/ads/user/1325011")], phone="0898 445 393"),
 dict(name="Зоомагазин Ниагара",
  addr="гр. Горна Оряховица",
  desc="Ние от Зоомагазин Ниагара се занимаваме с развъждане на много видове декоративни рибки и продажба на едро и дребно.",
  fb="Зоомагазин Ниагара", links=[("Уебсайт","https://aqua-zooshop.com")], phone="0869 311 577"),
 dict(name="„Valchev farm pleco breeding“",
  addr="гр. София, квартал Мусагеница",
  desc="Внос по заявка и развъждане на различни редки тропически риби, сред които редовно налични L046, L236sw, L333, L183 и други плекоси. Възможност за търговия на дребно и едро. Могат да се видят и купят на място или да ги изпратя с куриер. Приемам и поръчки за внос на различни редки тропически риби!",
  fb="Valchev FARM Pleco Breeding; Валентин Вълчев", phone="0892 789 094 – Валентин Вълчев"),
 dict(name="Neo srimps and plants BG",
  addr="гр. Търговище",
  desc="Висококачествени селекции аквариумни скариди. Оборудване за скаридарници, аквариуми, храни, стартови бактерии, сетове за хранене, специализирани филтри и всичко по темата скариди. Аквариумни растения, торове и субстрати. Работим както с куриер за цяла България и Европа, така също и на място чрез предварителна уговорка.",
  fb="Neo srimps and plants BG"),
 dict(name="„Аквариумни растения“ / „Растението“",
  addr="София, Дружба 1, след предварителна уговорка",
  desc="Развъждане на аквариумни растения. Мангрови корени, торове, грундове и всички необходимо за тяхното отглеждане. Лампи, филтри, канистри, поставки за колби, системи за CO2 и др. На място или по Еконт.",
  fb="Аквариумни Растения; Растението; Жоро Химчев", links=[("Уебсайт","https://rastenieto.kingeshop.com")], phone="0897 728 266 – Жоро Химчев"),
 dict(name="Aquarium Boutique",
  addr="гр. Варна, бул. „Братя Бъкстон“ 30",
  desc="Висококачествени храни за декоративни риби, водещи марки оборудване, аксесоари и декорации за акваристика, торове и препарати за растения. Изпраща по всички куриери.",
  fb="Aquarium Boutique", phone="0895 532 829"),
 dict(name="Diskus Fish Bulgaria",
  addr="ж.к. Младост 4, ул. „Нов ден“",
  desc="База за риби. На едро и дребно. Изпращане може и с куриер след уговорка.",
  fb="Diskus Fish Bulgaria"),
 dict(name="Фирма зоохрани",
  desc="Храни и аксесоари за домашни любимци. Храни, натурални продукти за вода, декорация, оборудване, инкубатори и всичко необходимо за правилното отглеждане на декоративни рибки.",
  fb="Zoohrani.com", links=[("Уебсайт","https://zoohrani.com")]),
 dict(name="Милчо Василев",
  addr="гр. София, ж.к. Хиподрума",
  desc="Развъждам доста видове L-сомчета, като: L107, L201, L333, L183 (Звезден анциструс), L260, L046, Super Red, Super Red – Long fin, скоро и други! Продавам и храна за дънни риби. Предпочитам лично предаване, но след уговорка мога да изпратя и по автобус.",
  fb="Милчо Василев", phone="0876 552 123 – Милчо Василев"),
 dict(name="Храни „МАКСИМА“",
  addr="гр. Плевен, ул. Пирот 8, ет. 1",
  desc="Внос на храни за декоративни и езерни риби с високо качество. Храната се пакетира по желание на клиента в грамажи по Ваш избор. Артемията е внос от Китай с най-високо качество. От Германия – люспи, дафния, гранули и таблетки с доказан произход и без компромиси в качеството, с две години срок на годност. Може на място, както и да се изпратят с куриер след предварителна уговорка.",
  fb="Акваристи от Плевен", phone="098 897 7781 – Илиан", email="maksifokus@gmail.com"),
 dict(name="Ферма за африкански цихлиди на Васил Василев",
  addr="гр. Търговище",
  desc="Собствено производство Африкански цихлиди от езерата Малави и Танганика, както и храни за тяхната диета! Работя всеки ден! Рибите могат да се видят на място, както и да се изпратят с куриер или автобус!",
  fb="Vasil Vasilev", phone="0896 230 209 – Васил Василев"),
 dict(name="Цветомир Канев",
  addr="гр. Горна Оряховица",
  desc="Любителско развъждане и търговия с рибки на дребно и едро, на място и чрез куриер.",
  fb="Цветомир Канев", links=[("Уебсайт","https://go-akvarist.com/")], phone="0898 506 758 – Цветомир Канев", email="go.akvarist@gmail.com"),
 dict(name="Станислав Великов Желев",
  addr="гр. Бургас, ж.к. Меден Рудник",
  desc="Развъдчик на риби, като хоби.",
  fb="Станислав Великов Желев", phone="0899 849 422 – Станислав Желев"),
 dict(name="Светлан Николов",
  addr="гр. Дулово",
  desc="Комфорт и спокойствие за теб с водни лилии – рядкост в света, оризови японски рибки медака, също така и NPK таблетки-пирамидки за вашите цветя и аквариумни растения – на едро и дребно, на място и чрез куриер.",
  fb="Светлан Николов", phone="0883 479 737 – Светлан Николов"),
 dict(name="Тоньо Тонев",
  addr="гр. Стара Загора",
  desc="Производител любителски на аквариумни растения, отглежда и скариди каридини. Изпраща само след предварителна уговорка.",
  fb="Tonyo Tonev", phone="0886 299 026 – Тоньо Тонев"),
 dict(name="Николай Кайджиев",
  addr="гр. Банкя, ул. „Персенк“ № 15",
  desc="Развъждам аулонокари и други цихлиди. Мога да Ви предложа перфектни пъстри и цветни риби. Тези риби никога не са виждали лекарство – здрави, издръжливи, калени. Болните се премахват. Продавам и на едро и на дребно. Предпочитам вземане от място – разглеждаш, харесваш, посочваш, пазарим се и ти хващам рибите.",
  fb="Аквариумни рибки", phone="0888 703 123 – Николай Кайджиев", email="nkaidjiev@abv.bg"),
 dict(name="Димитър Дерменджиев",
  addr="гр. Панагюрище, лично предаване след уговорка",
  desc="Развъждане на L-сомове: L260 Queen Arabesque, L397 Alenquer Tiger Pleco, L134 Frog Leopard Pleco, скоро и други.",
  fb="Димитър Дерменджиев"),
]

S3 = [
 dict(name="Фирма AquariumBG",
  desc="Аквариуми и водни стени по поръчка. Стартиране, аранжиране и поддръжка на аквариуми. Проектирането на един аквариум не е никак лека задача, особено ако се сблъсквате с това за първи път – затова сме насреща и можете да ни потърсите по телефон, на който може да получите професионална консултация или да запазите час за среща в нашия офис, където на чаша кафе да обсъдим всички аспекти на вашата идея за аквариум. Ако имате вече готов проект и Ви е нужна оферта за реализацията му, можете да попълните формата в линка по-долу.",
  fb="Aquarium.bg", links=[("Уебсайт","https://aquarium.bg/")], phone="0700 200 13"),
 dict(name="Фирма Аквазона",
  desc="„Аква Зона“ – гр. Пловдив, предлага изработка на аквариуми и терариуми по индивидуални размери на клиента. Независимо дали става въпрос за стандартен аквариум или уникално решение за Вашия дом или офис, ние ще създадем идеалния продукт, който да отговори на Вашите изисквания.",
  links=[("Уебсайт","https://akvazona.eu")], phone="0893 064 334"),
 dict(name="Фирма Аквадрийм",
  desc="AquaDream – гр. София, предлага изграждане, аранжировка и поддръжка на нови и вече съществуващи аквариумни проекти. Възможност за предоставяне от нас на диви и контролирано развъдени декоративни риби, охлюви, скариди и аквариумни растения. Освен това имаме и собствено производство на много видове аквариумни растения, както и на по-популярни аквариумни риби. При нас може да откриете и доказани на световния пазар храни, торове за растения, препарати за вода, аксесоари и др.",
  fb="AquaDream Bulgaria", links=[("Уебсайт","https://www.aquadream.bg")], phone="0885 976 164"),
 dict(name="Фирма КУКС АКВА ЕООД",
  desc="Kuks Aqua предлага цялостни услуги по проектиране, изработка, оборудване и професионално аранжиране на аквариуми, включително акваскейпинг – създаване на впечатляващи подводни пейзажи с естествени корени, камъни и живи растения. Работим по индивидуални проекти – от компактни домашни аквариуми до мащабни инсталации за офиси и бизнес пространства. Предлагаме еднократна и абонаментна поддръжка на аквариуми, включваща почистване, смяна на вода, грижа за растенията и обслужване на техниката.",
  fb="Kuks Aqua", links=[("Уебсайт","https://kuksaqua.com")], phone="0894 896 948", email="kuksaqua@gmail.com"),
 dict(name="Фирма „Акватика“",
  desc="„Акватика“ предлага изработка по индивидуални размери на клиента на: аквариуми, терариуми, системи за омари, Гара Руфа; шкафове за аквариуми и терариуми; изграждаме цели езера и предлагаме всичко за правилното им функциониране. Извършваме консултации на място на съоръжението при нужда. Предлагаме езерно оборудване, езерни препарати и храни за езерни риби. Преместването на аквариум/терариум, стартирането на такъв или месечната поддръжка са само част от професионалните услуги, които предлагаме.",
  links=[("Уебсайт","https://aquatica-bg.com")], phone="0884 402 222; 0884 999 929", email="office@aquatica-bg.com"),
 dict(name="Зоомагазин Ниагара",
  addr="гр. Горна Оряховица",
  desc="Зоомагазин Ниагара – град Горна Оряховица – изработваме аквариуми и терариуми по индивидуални размери на клиента.",
  fb="Зоомагазин Ниагара", links=[("Уебсайт","https://aqua-zooshop.com")], phone="0869 311 577"),
 dict(name="Фирма AQUA CARE",
  desc="Основна дейност: изработване, аранжиране, монтаж, поддръжка, рестартиране и преместване на аквариуми. Изработка на терариуми и шкафове по поръчка. Също така търговия с храни, препарати, техника, риби и растения – на дребно, с или без куриер. Работи в цялата страна, след предварителна уговорка.",
  fb="Aqua Care", phone="0885 958 155", email="aquacarebg@gmail.com"),
 dict(name="Карбон Аква",
  desc="Основна дейност: професионално изграждане, аранжиране, рестартиране и поддръжка на сладководни и морски аквариуми. Предлагаме: изграждане на нови аквариуми, професионално аранжиране (акваскейпинг), рестартиране на стари аквариуми, редовна поддръжка, почистване и обслужване, монтаж на техника, CO₂ системи и осветление, консултации и решения според нуждите на клиента. Работим с домашни и офис аквариуми в София.",
  fb="Карбон Аква", phone="0898 614 562", email="carbon.aqua.co2@gmail.com"),
]

# Facebook страници на участниците — извадени от самия PDF каталог
# (линк анотациите, 17.12.2026). Ключ: име на записа (без раздел — една
# фирма се среща в няколко раздела със същата страница). Стойност: списък
# (етикет, URL); първият е основната страница (ред „Facebook“), останалите
# са допълнителни страници/профили на същия участник. URL-ите са почистени
# от tracking параметри (?locale, ?sk, mibextid, rdid и т.н.).
FB_URLS = {
 "Зоомагазини AquariumBG": [("Aquarium.bg", "https://www.facebook.com/Aquarium.bg")],
 "Фирма AquariumBG": [("Aquarium.bg", "https://www.facebook.com/Aquarium.bg")],
 "Зоомагазин Аквадрийм": [("AquaDream Bulgaria", "https://www.facebook.com/AquaDreamBG")],
 "Фирма Аквадрийм": [("AquaDream Bulgaria", "https://www.facebook.com/AquaDreamBG")],
 "Зоомагазин Кукс Аква": [("Kuks Aqua", "https://www.facebook.com/profile.php?id=61582248255165")],
 "Фирма Кукс Аква": [("Kuks Aqua", "https://www.facebook.com/profile.php?id=61582248255165")],
 "Фирма КУКС АКВА ЕООД": [("Kuks Aqua", "https://www.facebook.com/profile.php?id=61582248255165")],
 "Зоомагазин Fish & Pets zone": [("Зоомагазин Fish & Pets zone", "https://www.facebook.com/profile.php?id=100070484604749")],
 "Зоомагазин Воден свят – Waterworld": [("Воден свят – Waterworld", "https://www.facebook.com/profile.php?id=100063605200639")],
 "Воден свят – Waterworld": [("Воден свят – Waterworld", "https://www.facebook.com/profile.php?id=100063605200639")],
 "Зоомагазин „Акватика“": [("aquatica-bg", "https://www.facebook.com/aquaticabg/")],
 "Фирма „Акватика“": [("aquatica-bg", "https://www.facebook.com/aquaticabg/")],
 "Зоомагазин ЛЮСИ / Lusizoo": [("Зоомагазин ЛЮСИ / Lusizoo", "https://www.facebook.com/Lusizoo")],
 "Зоомагазин Aquav": [("Aquav.bg", "https://www.facebook.com/profile.php?id=100076154714800")],
 "Зоомагазин Зооцентър": [("Зооцентър", "https://www.facebook.com/profile.php?id=100057567964591")],
 "Зоомагазин Aqua Life": [("Aqua Life", "https://www.facebook.com/aqualifebg1/")],
 "Зоомагазин Пираня": [("Румяна Бинева", "https://www.facebook.com/profile.php?id=61579821680982")],
 "Зоомагазин Ниагара": [("Зоомагазин Ниагара", "https://www.facebook.com/profile.php?id=100063334773113")],
 "Зоомагазин Еуфория": [("Зоомагазин Еуфория", "https://www.facebook.com/profile.php?id=100070425447134")],
 "Killiman Ltd": [("Vasko Gogov", "https://www.facebook.com/killimanbg"),
                  ("Killiman Ltd", "https://www.facebook.com/profile.php?id=100057667230265")],
 "„Valchev farm pleco breeding“": [("Valchev FARM Pleco Breeding", "https://www.facebook.com/profile.php?id=100086531467674"),
                                    ("Valentin Valchev", "https://www.facebook.com/valentin.valchev.3348/")],
 "Neo srimps and plants BG": [("Neo srimps and plants BG", "https://www.facebook.com/NeoShrimpsBG/")],
 "„Аквариумни растения“ / „Растението“": [("Аквариумни растения", "https://www.facebook.com/profile.php?id=100082917357891"),
                                            ("Растението", "https://www.facebook.com/profile.php?id=61557443643207"),
                                            ("Жоро Химчев", "https://www.facebook.com/georgi.himchev")],
 "Aquarium Boutique": [("Aquarium Boutique", "https://www.facebook.com/aquariumboutique.eshop")],
 "Зоомагазин Aquarium Boutique and Pet Shop": [("Aquarium Boutique", "https://www.facebook.com/aquariumboutique.eshop")],
 "Diskus Fish Bulgaria": [("Diskus Fish Bulgaria", "https://www.facebook.com/groups/296232185599945/user/61565444466960/")],
 "Фирма зоохрани": [("Zoohrani.com", "https://www.facebook.com/profile.php?id=61552819869171")],
 "Храни „МАКСИМА“": [("„МАКСИМА“ Храни", "https://www.facebook.com/AquaristicsPleven")],
 "Ферма за африкански цихлиди на Васил Василев": [("Васил Василев", "https://www.facebook.com/profile.php?id=100036114766137")],
 "Милчо Василев": [("Милчо Василев", "https://www.facebook.com/profile.php?id=100035129732280")],
 "Цветомир Канев": [("Цветомир Канев", "https://www.facebook.com/rimotevst/")],
 "Станислав Великов Желев": [("Станислав Великов Желев", "https://www.facebook.com/stanislav.jelev/")],
 "Светлан Николов": [("Светлан Николов", "https://www.facebook.com/profile.php?id=100000289562145")],
 "Тоньо Тонев": [("Тоньо Тонев", "https://www.facebook.com/tonyo.tonev.5")],
 "Николай Кайджиев": [("Николай Кайджиев", "https://www.facebook.com/profile.php?id=100068507681048"),
                       ("Аквариумни рибки", "https://www.facebook.com/Ribkite/")],
 "Димитър Дерменджиев": [("Димитър Дерменджиев", "https://www.facebook.com/profile.php?id=100001437876700")],
 "Фирма AQUA CARE": [("Aqua Care", "https://www.facebook.com/profile.php?id=61569383690264")],
 "Карбон Аква": [("Карбон Аква", "https://www.facebook.com/profile.php?id=61590568990091")],
}

# Допълнителни връзки в картите — всички останали видове връзки от PDF-а
# (линк анотациите, 17.12.2026), които не са нито вътрешни връзки в
# описанията, нито навигация, нито вече наличните редове Уебсайт/Facebook:
# Търговски регистър (papagal.bg — огледало на Търговския регистър; към
# 17.12.2026 връща 403 при автоматична проверка, в браузър се отваря),
# Instagram, TikTok, YouTube, Google Business профил, конкретни страници
# от сайтовете им и втори имейл. Ключ: име на записа, или (име на записа,
# име на подзаписа) за подзапис. Ако записът вече има същия URL в друг ред,
# дублирането се премахва при изобразяването.
EXTRA_LINKS = {
 "Фирма Аквадрийм": [("Търговски регистър", "https://papagal.bg/eik/206711755/cbcc")],
 "Зоомагазин Аквадрийм": [("Търговски регистър", "https://papagal.bg/eik/206711755/cbcc")],
 "Фирма „Акватика“": [("Търговски регистър", "https://papagal.bg/eik/115900234/9ec1")],
 "Зоомагазин „Акватика“": [("Търговски регистър", "https://papagal.bg/eik/115900234/9ec1")],
 "Фирма Кукс Аква": [("Търговски регистър", "https://papagal.bg/eik/208637773/cef1")],
 "Фирма КУКС АКВА ЕООД": [("Търговски регистър", "https://papagal.bg/eik/208637773/cef1")],
 "Фирма AquariumBG": [("Търговски регистър", "https://papagal.bg/eik/200349705/22a9"),
                       ("Уебсайт — производство на аквариуми", "https://aquarium.bg/proizvodctvo-na-akvariumi-html")],
 "Зоомагазини AquariumBG": [("Търговски регистър", "https://papagal.bg/eik/200349705/22a9")],
 "Фирма Аквазона": [("Търговски регистър", "https://papagal.bg/search_results/%D0%90%D0%9A%D0%92%D0%90+%D0%97%D0%9E%D0%9D%D0%90")],
 "Фирма AQUA CARE": [("Търговски регистър", "https://papagal.bg/eik/207973596/ca75")],
 "Зоомагазин ЛЮСИ / Lusizoo": [("Търговски регистър", "https://papagal.bg/eik/203412121/95a2")],
 "База на фирма „Аква Зона“": [("Търговски регистър", "https://papagal.bg/search_results/%D0%90%D0%9A%D0%92%D0%90+%D0%97%D0%9E%D0%9D%D0%90")],
 "Зоомагазини на „Аква Зона“": [("Търговски регистър", "https://papagal.bg/search_results/%D0%90%D0%9A%D0%92%D0%90+%D0%97%D0%9E%D0%9D%D0%90")],
 "Зоомагазин Fish & Pets zone": [("Търговски регистър", "https://papagal.bg/eik/205772627/b6a0")],
 "Зоомагазин Зооцентър": [("Търговски регистър", "https://papagal.bg/eik/207730210/1ef0"),
                          ("Instagram", "https://www.instagram.com/zoocenterr/"),
                          ("Facebook — Д-р Баслер (храни)", "https://www.facebook.com/drBassleerBiofishFoodBG/"),
                          ("Facebook — Aqua Terra Ceramics (керамични укрития)", "https://www.facebook.com/profile.php?id=100064088860962")],
 "Зоомагазин Ниагара": [("Търговски регистър", "https://papagal.bg/eik/104519253/180a"),
                          ("Instagram", "https://www.instagram.com/aquazooshop.niagara/")],
 "Зоомагазин Еуфория": [("Търговски регистър", "https://papagal.bg/eik/206486592/757c"),
                          ("Instagram", "https://www.instagram.com/zoomagazin_euphoria/"),
                         ("TikTok", "https://www.tiktok.com/@zoomagazin_euphoria")],
 "Aquarium Boutique": [("Уебсайт", "https://aquarium-boutique.com/bg"),
                                      ("Instagram", "https://www.instagram.com/aquarium_boutique_eshop/")],
 "Зоомагазин Aquarium Boutique and Pet Shop": [("Уебсайт", "https://aquarium-boutique.com/bg"),
                                               ("Instagram", "https://www.instagram.com/aquarium_boutique_eshop/")],
 "Фирма зоохрани": [("Търговски регистър", "https://papagal.bg/eik/207730210/1ef0"),
              ("Instagram", "https://www.instagram.com/zoohrani_com/")],
 "Зоомагазин Кукс Аква": [("Търговски регистър", "https://papagal.bg/eik/208637773/cef1"),
                          ("Уебсайт — Връзка с нас", "https://kuksaqua.com/produkt-kategoriya/vrazka-s-nas/")],
 "Храни „МАКСИМА“": [("Търговски регистър", "https://papagal.bg/eik/207421819/957e"),
                       ("Google", "https://business.google.com/v/_/AKsrIN2vIn_GmDAq1JHnssW5oEmvp8KlFzlfbySwmKtkKNC43tUHmg/80d5/_?exp=17")],
 "Станислав Великов Желев": [("YouTube", "https://www.youtube.com/@stanislavjelev3079")],
 "Тоньо Тонев": [("YouTube", "https://www.youtube.com/@tonyotonev2059")],
 "Зоомагазин Aqua Life": [("Търговски регистър", "https://papagal.bg/eik/147234477/8593"),
                            ("Имейл (онлайн магазин)", "mailto:oazis_bs@abv.bg")],
}

SECTIONS = [
 ("razdel-1", "1. Физически и онлайн магазини", "Зоомагазини и онлайн магазини за акваристика в България.", S1),
 ("razdel-2", "2. Размножаване и внос — рибки, растения, скариди", "Хора и фирми, занимаващи се професионално или любителски с размножаване и/или внос на рибки, растения, скариди и други стоки, свързани с домашни любимци.", S2),
 ("razdel-3", "3. Изработка и поддръжка на аквариуми", "Хора и фирми, занимаващи се професионално или любителски с изработка по Ваш размер и/или поддръжка на аквариуми, терариуми, шкафове и т.н.", S3),
]

def slugify(s):
    s = s.lower()
    s = re.sub(r"[^a-z0-9а-я]+", "-", s)
    return s.strip("-")[:60] or "zapis"

def esc(t):
    return html.escape(t or "")

def tel_link(phone):
    m = re.search(r"\+?\d[\d\s]*\d", phone or "")
    if not m:
        return None
    return "tel:" + re.sub(r"\s+", "", m.group(0))

# ---- Вътрешни връзки в описанията ----
# Търсене на фраза в описание по думи (нечувствително към главни/малки букви,
# тиретата и лигатурите в PDF-а), с отмествания в оригиналния текст.
_ATOM_RE = re.compile(r"[^\s\-\u2013\u2014]+")
_LIG = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "Ɵ": "ti", "ɵ": "ti"}

def _norm_word(s):
    for k, v in _LIG.items():
        s = s.replace(k, v)
    s = s.lower()
    s = re.sub(r"[^a-z0-9а-яё]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def find_phrase_span(desc, phrase, occurrence=1):
    """(start, end) на occurrence-тото срещане на phrase в desc, или None.
    Сравнението е по нормализирани думи, за да не пречат главни букви,
    тирета ('L-сомчета') и лигатури от PDF-а ('BouƟque', 'oﬃce')."""
    want = _norm_word(phrase).split()
    if not want:
        return None
    atoms = [(_norm_word(m.group(0)), m.start(), m.end())
             for m in _ATOM_RE.finditer(desc or "")]
    seq = [a[0] for a in atoms]
    found = 0
    for i in range(len(seq) - len(want) + 1):
        if seq[i:i + len(want)] == want:
            found += 1
            if found == occurrence:
                return (atoms[i][1], atoms[i + len(want) - 1][2])
    return None

def desc_links(sec_no, entry_name, sub_name=None):
    return INLINE_LINKS.get((sec_no, entry_name, sub_name), [])

def linkify_desc(desc, links):
    """Описание с вътрешни връзки: всяка фраза се свързва само при първото
    си срещане (или при n-тото, ако е зададено). Несъвпадащи фрази се пропускат."""
    if not links:
        return esc(desc)
    spans = []
    for item in links:
        phrase, url = item[0], item[1]
        occ = item[2] if len(item) > 2 else 1
        span = find_phrase_span(desc, phrase, occ)
        if span is None:
            continue
        s, e = span
        if any(s < e2 and e > s2 for s2, e2, _ in spans):
            continue
        spans.append((s, e, url))
    spans.sort()
    out, pos = [], 0
    for s, e, url in spans:
        out.append(esc(desc[pos:s]))
        out.append(f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(desc[s:e])}</a>')
        pos = e
    out.append(esc(desc[pos:]))
    return "".join(out)

def _norm_link_key(url):
    u = (url or "").lower()
    u = re.sub(r"^https?://", "", u)
    u = re.sub(r"^www\.", "", u)
    return u.rstrip("/")

def _short_link_text(label, url):
    # Къс текст за връзката, както е в PDF-а: името или прякорът, а не
    # пълният адрес (напр. „zoocenter.bazar.bg“, „drBassleerBiofishFoodBG“,
    # „Aqua Terra Ceramics“). 18.12.2026 — Йордан: линковете на Зооцентър,
    # Ниагара и Еуфория се показваха като цели адреси.
    m = re.match(r'https?://(?:www\.)?(?:facebook\.com|instagram\.com|tiktok\.com|youtube\.com)/([^/?#]+)/?$', url)
    if m:
        return m.group(1)
    if 'profile.php' in url:
        name = label.split('—', 1)[-1].strip()
        name = re.sub(r'\s*\(.*\)\s*$', '', name).strip()
        return name or label
    u = re.sub(r'^https?://', '', url)
    u = re.sub(r'^www\.', '', u).rstrip('/')
    if len(u) > 60:
        name = label.split('—', 1)[-1].strip()
        name = re.sub(r'\s*\(.*\)\s*$', '', name).strip()
        return name or label
    return u

def _link_row(label, url):
    if url.startswith("mailto:"):
        return f'<dt>{esc(label)}</dt><dd><a href="{esc(url)}">{esc(url[7:])}</a></dd>'
    return f'<dt>{esc(label)}</dt><dd><a href="{esc(url)}" target="_blank" rel="noopener">{esc(_short_link_text(label, url))}</a></dd>'

def _register_url(owner_key):
    # Връзката към Търговския регистър за записа — тя се крие в надписа
    # („Фирма …“), а не стои като отделен ред (18.12.2026, по искане на Йордан).
    for label, url in EXTRA_LINKS.get(owner_key, []):
        if label == "Търговски регистър":
            return url
    return None

def _extra_rows(owner_key, seen):
    out = []
    for label, url in EXTRA_LINKS.get(owner_key, []):
        if label == "Търговски регистър":
            continue  # скрита е в надписа на записа
        if _norm_link_key(url) in seen:
            continue
        seen.add(_norm_link_key(url))
        out.append(_link_row(label, url))
    return out

def card(e, sec_no):
    slug = slugify(e["name"])
    parts = []
    # id-то включва раздела, защото едни и същи имена се срещат в няколко
    # раздела (напр. „Зоомагазин Ниагара“, „Фирма Аквадрийм“) — иначе id-тата щяха да се дублират.
    parts.append(f'<article class="card" data-search="{esc((e["name"]+" "+(e.get("addr") or "")+" "+(e.get("desc") or "")).lower())}" id="e-{sec_no}-{slug}">')
    photo = PHOTOS.get(e["name"])
    logo = LOGOS.get(e["name"])
    # Началото на всяка карта е само логото (ако има такова) — еднакво за всички.
    # Колажът/снимката на участника стои накрая на картата, като малък тъмбнайл,
    # за да не претрупва началото и да не пречи на четенето на текста.
    if logo:
        parts.append(f'  <div class="photo logo"><img src="images/logos/{esc(logo)}" alt="Лого — {esc(e["name"])}" loading="lazy"></div>')
    reg_url = _register_url(e["name"])
    if reg_url:
        parts.append(f'  <h3><a href="{esc(reg_url)}" target="_blank" rel="noopener" title="Търговски регистър">{esc(e["name"])}</a></h3>')
    else:
        parts.append(f'  <h3>{esc(e["name"])}</h3>')
    if e.get("desc"):
        parts.append(f'  <p>{linkify_desc(e["desc"], desc_links(SEC_NUM.get(sec_no, 0), e["name"]))}</p>')
    rows = []
    if e.get("addr"):
        rows.append(f'<dt>Адрес</dt><dd>{esc(e["addr"])}</dd>')
    if e.get("hours"):
        rows.append(f'<dt>Работно време</dt><dd>{esc(e["hours"])}</dd>')
    if e.get("phone"):
        # Телефонното поле може да има два номера, разделени с ";" — всеки става отделна tel: връзка.
        parts_ph = []
        for pnum in re.split(r"\s*;\s*", e["phone"]):
            tl = tel_link(pnum)
            parts_ph.append(f'<a href="{tl}">{esc(pnum)}</a>' if tl else esc(pnum))
        rows.append(f'<dt>Телефон</dt><dd>{"; ".join(parts_ph)}</dd>')
    if e.get("email"):
        rows.append(f'<dt>Имейл</dt><dd><a href="mailto:{esc(e["email"])}">{esc(e["email"])}</a></dd>')
    seen_urls = set()
    if e.get("links"):
        seen_urls.update(_norm_link_key(u) for _l, u in e["links"])
    fb_links = FB_URLS.get(e["name"], [])
    if fb_links:
        seen_urls.update(_norm_link_key(u) for _l, u in fb_links)
        # Етикетът на първата връзка е от FB_URLS, не от полето fb:
        # fb е свободен текст от PDF-а и не винаги съвпада с връзката —
        # при Killiman Ltd първата връзка (страницата Killiman Ltd) се
        # показваше с етикета от fb („Vasko Gogov“) и името се дублираше.
        first_label = fb_links[0][0]
        first = f'<a href="{esc(fb_links[0][1])}" target="_blank" rel="noopener">{esc(first_label)}</a>'
        rest = "".join(f' · <a href="{esc(u)}" target="_blank" rel="noopener">{esc(l)}</a>'
                       for l, u in fb_links[1:])
        rows.append(f'<dt>Facebook</dt><dd>{first}{rest}</dd>')
    elif e.get("fb"):
        rows.append(f'<dt>Facebook</dt><dd>{esc(e["fb"])}</dd>')
    if e.get("links"):
        for label, url in e["links"]:
            rows.append(f'<dt>{esc(label)}</dt><dd><a href="{esc(url)}" target="_blank" rel="noopener">{esc(_short_link_text(label, url))}</a></dd>')
    rows.extend(_extra_rows(e["name"], seen_urls))
    nav = NAV.get((SEC_NUM.get(sec_no, 0), e["name"]))
    if nav:
        nav_row = f'<dt>Навигация</dt><dd>{nav_links(nav)}</dd>'
        rows.insert(1, nav_row) if rows else rows.append(nav_row)
    if rows:
        parts.append('  <dl>' + "".join(rows) + '</dl>')
    for sub in e.get("subs", []):
        parts.append('  <div class="sub">')
        parts.append(f'    <h4>{esc(sub["name"])}</h4>')
        srows = []
        if sub.get("addr"):
            srows.append(f'<dt>Адрес</dt><dd>{esc(sub["addr"])}</dd>')
        if sub.get("hours"):
            srows.append(f'<dt>Работно време</dt><dd>{esc(sub["hours"])}</dd>')
        if sub.get("phone"):
            parts_ph = []
            for pnum in re.split(r"\s*;\s*", sub["phone"]):
                tl = tel_link(pnum)
                parts_ph.append(f'<a href="{tl}">{esc(pnum)}</a>' if tl else esc(pnum))
            srows.append(f'<dt>Телефон</dt><dd>{"; ".join(parts_ph)}</dd>')
        if sub.get("desc"):
            parts.append(f'    <p>{linkify_desc(sub["desc"], desc_links(SEC_NUM.get(sec_no, 0), e["name"], sub["name"]))}</p>')
        srows.extend(_extra_rows((e["name"], sub["name"]), set()))
        if srows:
            parts.append('    <dl>' + "".join(srows) + '</dl>')
        snav = sub_nav(e["name"], sub)
        if snav:
            parts.append(f'    <p class="subnav">Навигация: {nav_links(snav)}</p>')
        parts.append('  </div>')
    if photo:
        parts.append(f'  <a class="thumb" href="images/{esc(photo)}" target="_blank" rel="noopener"><img src="images/{esc(photo)}" alt="Снимка — {esc(e["name"])}" loading="lazy"><span>Снимка от участника — натисни за голяма</span></a>')
    parts.append(f'  <div class="rating" data-entry="{sec_no}-{slug}"><span class="stars" role="group" aria-label="Оценка със звезди">'
                 + "".join(f'<button type="button" data-v="{i}" aria-label="{i} {"звезда" if i == 1 else "звезди"}">★</button>' for i in range(1, 6))
                 + '</span><span class="rating-info">Зареждане…</span></div>')
    parts.append('</article>')
    return "\n".join(parts)

# Брой distinct участници: един участник може да е на няколко места в каталога
# (напр. магазин + фирма за внос), затова позициите са повече от участниците.
# Нормализация на името на записа + изрични псевдоними за бизнеси, чиито
# записи са с различни имена (Бутка — физически/онлайн; Зооцентър/Зоохрани).
PARTICIPANT_ALIASES = {
    "aquariumboutiqueandpetshop": "aquariumboutique",
    "зоохрани": "зооцентър",
}
def participant_key(name):
    n = name.lower()
    for p in ("зоомагазини на ", "зоомагазини ", "зоомагазин ", "онлайн магазин ",
              "база на фирма ", "фирма ", "„", "“", "–", "-", " еоод"):
        n = n.replace(p, "")
    n = "".join(n.split())
    return PARTICIPANT_ALIASES.get(n, n)

def build():
    total = sum(len(s[3]) for s in SECTIONS)
    participants = len({participant_key(e["name"]) for s in SECTIONS for e in s[3]})
    # Подредба (18.12.2026, Йордан): във всеки раздел първо записите с
    # фирма, после тези без; редът от PDF-а се пази вътре във всяка група
    # (стабилна подредба). „С фирма“ значи: записът има линк към регистъра
    # или друг запис на същия участник има такъв (напр. магазинът
    # „Зоомагазин Аквадрийм“ и фирмата „Фирма Аквадрийм“). Бутикът е
    # изключение: фирмата СТОКСЕЛ (ЕИК 207462157) е известна, но papagal.bg
    # още не я намира, затова няма линк — брои се с фирма.
    _firm_pks = {participant_key(n) for n in EXTRA_LINKS if _register_url(n)}
    _firm_pks.add("aquariumboutique")
    _sections = [(sid, t, i, sorted(es, key=lambda e: 0 if participant_key(e["name"]) in _firm_pks else 1))
                 for sid, t, i, es in SECTIONS]
    secs_html = []
    for sec_id, title, intro, entries in _sections:
        cards = "\n".join(card(e, sec_id) for e in entries)
        secs_html.append(f'''<section id="{sec_id}">
  <h2>{esc(title)}</h2>
  <p class="sec-intro">{esc(intro)}</p>
  <p class="count">{len(entries)} записа</p>
  <div class="grid">
{cards}
  </div>
</section>''')
    body = "\n".join(secs_html)
    # Галерията включва ВСИЧКИ 44 записа, но плочките показват САМО лого
    # (или само име, ако записът няма лого). Снимките на участниците стоят
    # само в картите, като малка снимка в края на записа.
    # Всяка плочка е връзка към картата на записа (id="e-{раздел}-{slug}").
    gallery_parts = []
    gallery_sec_titles = {"razdel-1": "Раздел 1 — Магазини",
                          "razdel-2": "Раздел 2 — Размножаване и внос",
                          "razdel-3": "Раздел 3 — Изработка и поддръжка"}
    for sec_id, title, intro, entries in _sections:
        tiles = []
        for e in entries:
            slug = slugify(e["name"])
            logo = LOGOS.get(e["name"])
            if logo:
                inner = f'<img class="tile-logo" src="images/logos/{esc(logo)}" alt="Лого — {esc(e["name"])}" loading="lazy">'
            else:
                inner = f'<span class="tile-name">{esc(e["name"])}</span>'
            tiles.append(
                f'    <a class="tile" href="#e-{sec_id}-{slug}">{inner}<span class="tile-cap">{esc(e["name"])}</span></a>')
        gallery_parts.append(
            f'  <h3 class="tiles-sec">{gallery_sec_titles[sec_id]}</h3>\n  <div class="tiles">\n' + "\n".join(tiles) + '\n  </div>')
    gallery_tiles = "\n".join(gallery_parts)
    # JSON-LD: WebSite + ItemList с всички записи. Всеки запис е и бизнес
    # (раздел 1 — PetStore, раздели 2 и 3 — LocalBusiness) с телефон,
    # адрес, собствен сайт и Facebook страници, за да го разбира Google
    # по-добре (schema.org, обогатено на 19.12.2026). Основната разметка
    # (WebSite + ItemList само с име и котва) вече е на живо от ъпдейта
    # на 19.12.2026; тук се добавят данните за бизнеса. На живо отива
    # със следващия ъпдейт при „ъпдейтвай“.
    import json as _json
    import re as _re2
    def _ld_phone(e):
        # Само номерът — в полето понякога има и име след номера
        # („0876 552 123 – Милчо Василев“), а в schema.org отива номерът.
        m = _re2.search(r"\+?\d[\d\s]*\d", e.get("phone") or "")
        return m.group(0).strip() if m else None
    def _ld_address(e):
        addr = (e.get("addr") or "").strip()
        if not addr:
            return None
        m = _re2.match(r"^(гр\.|с\.)\s*([^,]+),\s*(.+)$", addr)
        if m:
            return {"@type": "PostalAddress",
                    "addressLocality": m.group(2).strip(),
                    "streetAddress": m.group(3).strip(),
                    "addressCountry": "BG"}
        return {"@type": "PostalAddress",
                "streetAddress": addr, "addressCountry": "BG"}
    def _ld_website(e):
        for label, url in (e.get("links") or []):
            if label == "Уебсайт":
                return url
        return None
    _items = []
    _pos = 0
    for sec_id, _t, _i, entries in _sections:
        _biz_type = "PetStore" if sec_id == "razdel-1" else "LocalBusiness"
        for e in entries:
            _pos += 1
            _anchor = SITE_URL + "#e-" + sec_id + "-" + slugify(e["name"])
            _biz = {"@type": _biz_type, "name": e["name"],
                    "url": _ld_website(e) or _anchor}
            _ph = _ld_phone(e)
            if _ph:
                _biz["telephone"] = _ph
            _ad = _ld_address(e)
            if _ad:
                _biz["address"] = _ad
            _fb = FB_URLS.get(e["name"], [])
            if _fb:
                _biz["sameAs"] = [u for _l, u in _fb]
            _items.append({
                "@type": "ListItem",
                "position": _pos,
                "item": _biz,
            })
    _ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "Каталог за акваристика",
                "description": META_DESC,
                "inLanguage": "bg",
                "url": SITE_URL,
            },
            {
                "@type": "ItemList",
                "name": "Каталог за акваристика — записи",
                "numberOfItems": len(_items),
                "itemListElement": _items,
            },
        ],
    }
    json_ld = _json.dumps(_ld, ensure_ascii=False, indent=2)
    rating_script = RATING_SCRIPT.replace("__SB_URL__", SUPABASE_URL).replace("__SB_KEY__", SUPABASE_ANON_KEY)
    visit_script = VISIT_SCRIPT.replace("__SB_URL__", SUPABASE_URL).replace("__SB_KEY__", SUPABASE_ANON_KEY)
    # Случайни продукти (пробна версия, 19.12.2026): данните са в
    # products.json; секцията е над съкратения каталог.
    import os as _os
    with open(_os.path.join(_os.path.dirname(__file__), 'products.json'), encoding='utf-8') as _pf:
        _products = _json.load(_pf)
    products_section = f'''<section class="products" id="produkti">
  <h2>Случайни продукти от онлайн магазините в каталога</h2>
  <p class="sec-intro">Продукти от онлайн магазините на участници в каталога — при всяко отваряне се показват различни. Натиснете върху продукта, за да го видите в магазина.</p>
  <div class="product-grid" id="product-grid"></div>
  <p class="products-more"><button type="button" id="products-shuffle">Покажи други продукти</button></p>
  <p class="products-note">Възможно е цената тук да се различава от тази в магазина — проверете я там.</p>
</section>'''
    products_script = PRODUCTS_SCRIPT.replace("__PRODUCTS_JSON__", _json.dumps(
        [{k: v for k, v in p.items() if k != 'price_bgn'} for p in _products['products']], ensure_ascii=False))
    doc = f'''<!DOCTYPE html>
<html lang="bg">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<meta name="description" content="{META_DESC}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{SITE_URL}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE_URL}">
<meta property="og:locale" content="bg_BG">
<meta property="og:title" content="{TITLE}">
<meta property="og:description" content="{META_DESC}">
<meta property="og:image" content="{HERO_URL}">
<meta property="og:image:width" content="2048">
<meta property="og:image:height" content="621">
<meta property="og:image:alt" content="Аквариумът на Йордан — версия 2">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{TITLE}">
<meta name="twitter:description" content="{META_DESC}">
<meta name="twitter:image" content="{HERO_URL}">
<meta name="twitter:image:alt" content="Аквариумът на Йордан — версия 2">
<script type="application/ld+json">
{json_ld}
</script>
<style>
:root{{--teal:#0e7c7b;--teal-dark:#0a5e5d;--aqua:#e6f4f3;--ink:#16302f;--muted:#4d6b69;--line:#cfe3e1;--card:#ffffff;--sand:#f7fbfb}}
*{{box-sizing:border-box}}
body{{margin:0;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:var(--ink);background:var(--sand);line-height:1.55}}
header.hero{{position:relative;overflow:hidden;background:#0a5e5d;color:#fff;text-align:center;text-shadow:0 1px 6px rgba(0,0,0,.55)}}
.hero-img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}}
.hero-text{{position:relative;z-index:1;background:linear-gradient(rgba(6,42,41,.62),rgba(6,42,41,.55));padding:3.2rem 1rem 2.4rem}}
header.hero h1{{margin:.2rem 0;font-size:1.9rem;line-height:1.25}}
header.hero p{{max-width:44rem;margin:.5rem auto;opacity:.95}}
header.hero a{{color:#fff;text-decoration:underline;text-underline-offset:2px}}
nav{{position:sticky;top:0;background:#fff;border-bottom:1px solid var(--line);padding:.6rem 1rem;display:flex;flex-wrap:wrap;gap:.5rem;justify-content:center;z-index:10}}
nav a{{color:var(--teal-dark);text-decoration:none;font-weight:600;padding:.3rem .7rem;border:1px solid var(--line);border-radius:999px;background:var(--aqua)}}
nav a:hover{{background:#d2ebe9}}
.search{{max-width:44rem;margin:1.2rem auto 0;padding:0 1rem}}
.search input{{width:100%;padding:.8rem 1rem;font-size:1.05rem;border:2px solid var(--teal);border-radius:.6rem}}
.search p{{color:var(--muted);font-size:.9rem;text-align:center}}
main{{max-width:1100px;margin:0 auto;padding:0 1rem 3rem}}
section{{margin-top:2.5rem}}
h2{{color:var(--teal-dark);border-bottom:3px solid var(--teal);padding-bottom:.3rem;text-align:center}}
.caps{{text-transform:uppercase;letter-spacing:.06em}}
.sec-intro{{color:var(--muted);text-align:center}}
.count{{color:var(--muted);font-size:.9rem;text-align:center}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:1rem}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:.8rem;padding:1rem;box-shadow:0 1px 3px rgba(10,94,93,.08)}}
.card h3{{margin:.6rem 0 .4rem;color:var(--teal-dark);font-size:1.15rem;text-align:center}}
.card h3 a{{text-underline-offset:2px}}
.card p{{margin:.4rem 0}}
.card dl{{display:grid;grid-template-columns:minmax(7rem,9.5rem) 1fr;gap:.15rem .6rem;margin:.6rem 0 0;font-size:.95rem}}
.subnav{{font-size:.92rem;color:var(--muted);margin:.4rem 0 0}}
.card dt{{font-weight:700;color:var(--muted)}}
.card dd{{margin:0;overflow-wrap:anywhere}}
.card a{{color:var(--teal-dark)}}
.sub{{border-top:1px dashed var(--line);margin-top:.8rem;padding-top:.6rem}}
.sub h4{{margin:.2rem 0;color:var(--teal-dark)}}
.photo{{background:linear-gradient(135deg,#d8efed,#eef8f7);border-radius:.6rem;min-height:110px;display:flex;align-items:center;justify-content:center;text-align:center;color:var(--muted);font-size:.9rem;padding:.8rem}}
.photo.logo{{background:#fff;min-height:90px}}
.photo.logo img{{width:auto;max-width:85%;max-height:110px;aspect-ratio:auto;object-fit:contain}}
.thumb{{display:block;margin-top:.9rem;text-decoration:none}}
.thumb img{{width:100%;max-height:150px;object-fit:cover;display:block;border-radius:.6rem}}
.thumb span{{display:block;font-size:.82rem;color:var(--muted);text-align:center;padding-top:.3rem}}
.rating{{margin-top:.9rem;padding-top:.6rem;border-top:1px solid var(--line);display:flex;align-items:center;gap:.5rem;flex-wrap:wrap}}
.rating .stars{{display:inline-flex;gap:1px}}
.rating .stars button{{background:none;border:0;padding:0 1px;font-size:1.35rem;line-height:1;color:#c9d6d4;cursor:pointer;transition:transform .1s}}
.rating .stars button.on{{color:#f0a500}}
.rating .stars button:hover{{transform:scale(1.2)}}
.rating-info{{font-size:.85rem;color:var(--muted)}}
.photo img{{width:100%;aspect-ratio:4/3;object-fit:cover;display:block;border-radius:.6rem}}
.hero-gallery{{max-width:1100px;margin:1.5rem auto 0;padding:0 1rem}}
.hero-gallery h2{{border:none;margin-bottom:.2rem}}
.hero-gallery .tiles{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:.7rem}}
.hero-gallery .tile{{display:block;background:#fff;border:1px solid var(--line);border-radius:.6rem;overflow:hidden;margin:0;text-decoration:none}}
.hero-gallery .tile img{{width:100%;height:120px;object-fit:cover;display:block}}
.hero-gallery .tile img.tile-logo{{object-fit:contain;padding:.5rem}}
.hero-gallery .tile-name{{display:flex;align-items:center;justify-content:center;min-height:120px;padding:.5rem;background:linear-gradient(135deg,#d8efed,#eef8f7);color:var(--teal-dark);font-weight:700;text-align:center}}
.hero-gallery .tile-cap{{display:block;font-size:.82rem;color:var(--muted);padding:.35rem .55rem;text-align:center}}
.tiles-sec{{border-top:1px solid var(--line);padding-top:.8rem;margin:1.2rem 0 .7rem;color:var(--teal-dark);font-size:1.05rem;text-align:center}}
.intro{{max-width:44rem;margin:1.5rem auto 0;padding:0 1rem;color:var(--muted)}}
.intro a{{color:var(--teal-dark)}}
footer{{background:#0a3f3e;color:#cfe8e6;text-align:center;padding:1.5rem 1rem;font-size:.92rem}}
footer a{{color:#fff}}
.hidden{{display:none!important}}
#noresults{{display:none;text-align:center;color:var(--muted);padding:2rem 0}}
#toTop{{position:fixed;right:1rem;bottom:1rem;z-index:50;display:none;background:var(--teal);color:#fff;border:none;border-radius:2rem;padding:.6rem 1rem;font-size:.9rem;font-weight:700;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.25)}}
#toTop.show{{display:block}}
@media (max-width:600px){{header.hero h1{{font-size:1.45rem}}.card dl{{display:block}}.card dt{{margin-top:.5rem}}.card dl dt:first-child{{margin-top:0}}.card dd{{margin:0}}}}
{PRODUCTS_CSS}
</style>
</head>
<body>
<header class="hero">
  <img class="hero-img" src="images/hero.jpg" alt="Аквариумът на Йордан — версия 2">
  <div class="hero-text">
    <h1>Каталог за акваристика</h1>
    <p>Магазини, развъдчици, вносители и услуги за акваристика в България — събрани от групата <a href="https://www.facebook.com/groups/931459560718079" target="_blank" rel="noopener">„Акваристика — Подаръци и Съвети“</a>.</p>
  </div>
</header>
<nav aria-label="Раздели">
  <a href="#razdel-1">1. Магазини</a>
  <a href="#razdel-2">2. Размножаване и внос</a>
  <a href="#razdel-3">3. Изработка и поддръжка</a>
  <a href="#galeriya">Съкратен каталог</a>
  <a href="#podroben">Подробен каталог</a>
</nav>
{products_section}
<div class="search">
  <label for="q" style="position:absolute;left:-9999px">Търсене в каталога</label>
  <input id="q" type="search" placeholder="Търси по име, град или дума — напр. Пловдив, скариди, L-сомчета…" autocomplete="off">
  <p id="resultinfo"></p>
</div>
<div class="intro">
  <p>В каталога са {participants} участници, представени в {total} позиции, според дейностите и услугите, които предлагат.</p>
  <p>Списък с физически и онлайн магазини, търговци, производители и любители, към които може да се обърнете за услуги, ако желаете. Списъкът не е пълен и в него са включени данните само на лица, които са дали своето писмено съгласие за това. Подредбата в него е съобразена единствено с оформлението на страниците.</p>
  <p>Ако смятате, че имате място в този каталог — а това не е и няма да бъде обвързано с такси и т.н., каквито предположения вече имаше — или ако имате промяна в данните си, моля, пишете лично съобщение през Месинджър на <strong><a href="https://www.facebook.com/jordan4ovt" target="_blank" rel="noopener">Jordan Jordanov</a></strong>.</p>
  <p>Оригиналният документ на каталога (PDF): <a href="{PDF_URL}" target="_blank" rel="noopener">Каталог — PDF</a>.</p>
</div>
<div class="hero-gallery" id="galeriya">
  <h2 class="caps">Съкратен каталог</h2>
  <p class="sec-intro">Позиции в каталога — {total}. Натиснете на плочката, за да отидете до описанието и връзките към Вашия избор.</p>
{gallery_tiles}
</div>
<main>
  <h2 id="podroben" class="caps">Подробен каталог</h2>
{body}
  <p id="noresults">Няма съвпадения за това търсене. Опитайте с друга дума или изчистете полето.</p>
</main>
<footer>
  <p>Каталогът е изработен от екипа на <a href="https://www.facebook.com/groups/931459560718079" target="_blank" rel="noopener">„Акваристика — Подаръци и Съвети“</a>.</p>
  <p>Общо {total} записа в 3 раздела. Последно обновяване на изходния документ: 1 декември 2026 г.</p>
  <p id="visit-line">Посетен <span id="visit-count">…</span> пъти</p>
  <p><a href="{PDF_URL}" target="_blank" rel="noopener">Оригинален PDF каталог</a></p>
</footer>
<button id="toTop" type="button" aria-label="Върни ме в началото">↑ Върни ме в началото</button>
<script>
(function(){{
  var toTop=document.getElementById('toTop');
  window.addEventListener('scroll',function(){{
    toTop.classList.toggle('show',window.scrollY>400);
  }});
  toTop.addEventListener('click',function(){{window.scrollTo({{top:0,behavior:'smooth'}});}});
  var q=document.getElementById('q'), info=document.getElementById('resultinfo'), nr=document.getElementById('noresults');
  function norm(s){{return s.toLowerCase();}}
  q.addEventListener('input',function(){{
    var term=norm(q.value.trim()), shown=0, total=0;
    document.querySelectorAll('.card').forEach(function(c){{
      total++;
      var hit=!term || norm(c.getAttribute('data-search')||'').indexOf(term)>-1 || norm(c.textContent).indexOf(term)>-1;
      c.classList.toggle('hidden',!hit);
      if(hit) shown++;
    }});
    document.querySelectorAll('main section').forEach(function(s){{
      var any=s.querySelector('.card:not(.hidden)');
      s.classList.toggle('hidden',!any);
    }});
    document.querySelectorAll('.tile').forEach(function(t){{
      var hit=!term || norm(t.textContent).indexOf(term)>-1;
      t.classList.toggle('hidden',!hit);
    }});
    document.querySelectorAll('.tiles').forEach(function(g){{
      var any=g.querySelector('.tile:not(.hidden)');
      g.classList.toggle('hidden',!any);
      var h=g.previousElementSibling;
      if(h && h.classList.contains('tiles-sec')) h.classList.toggle('hidden',!any);
    }});
    var gal=document.getElementById('galeriya');
    if(gal) gal.classList.toggle('hidden',!document.querySelector('.tile:not(.hidden)'));
    nr.style.display=(term && shown===0)?'block':'none';
    info.textContent=term?('Показани '+shown+' от '+total+' записа'):'';
  }});
}})();
</script>
{rating_script}
{visit_script}
{products_script}
</body>
</html>
'''
    return doc

if __name__ == "__main__":
    import pathlib, datetime
    root = pathlib.Path(__file__).parent
    out = root / "index.html"
    out.write_text(build(), encoding="utf-8")
    print("wrote", out, len(build()), "bytes")
    for sid, title, intro, entries in SECTIONS:
        print(sid, len(entries))
    # SEO: sitemap.xml и robots.txt се прегенерират при всяко изграждане.
    today = datetime.date.today().isoformat()
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        "  <url>\n"
        f"    <loc>{SITE_URL}</loc>\n"
        f"    <lastmod>{today}</lastmod>\n"
        "    <changefreq>monthly</changefreq>\n"
        "    <priority>1.0</priority>\n"
        "  </url>\n"
        "</urlset>\n"
    )
    (root / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (root / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {SITE_URL}sitemap.xml\n",
        encoding="utf-8",
    )
    print("wrote", root / "sitemap.xml", "and", root / "robots.txt")
