/* Site Pulse: anonim ziyaret özeti (Telegram) + PostHog. Çerez kullanmaz; yalnızca sekme hafızası (sessionStorage).
   Kullanım: <script defer src="/pulse.js" data-endpoint="https://…/api/pulse" data-posthog="phc_…"></script> */
(function () {
  var me = document.currentScript;
  if (!me || window.__pulse) return;
  window.__pulse = true;
  var EP = me.getAttribute('data-endpoint');
  var PH = me.getAttribute('data-posthog');
  var host = location.hostname;
  if (/^(localhost|127\.|::1)/.test(host)) return;
  var optedOut = navigator.webdriver || navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl === true;

  // PostHog: kayıt kapalı, kalıcı kimlik yok (persistence: memory), IP projede anonim.
  // Yaklaşık 120 KB'lık betik sayfa yüklendikten ve tarayıcı boşa çıktıktan sonra indirilir;
  // böylece ilk açılışta ana iş parçacığıyla ve görsellerle yarışmaz.
  function startPosthog() {
    !function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e},u.people.toString=function(){return u.toString(1)+".people (stub)"},o="init capture register register_once register_for_session unregister opt_out_capturing has_opted_out_capturing opt_in_capturing reset isFeatureEnabled getFeatureFlag onFeatureFlags".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);
    window.posthog.init(PH, {
      api_host: 'https://eu.i.posthog.com', persistence: 'memory', person_profiles: 'identified_only',
      disable_session_recording: true, disable_surveys: true, autocapture: true, capture_pageview: 'history_change',
      capture_pageleave: true, enable_heatmaps: true, respect_dnt: true
    });
    window.posthog.register({ site: host.replace(/^www\./, '') });
  }
  if (PH && !optedOut) {
    var idle = function () {
      if (window.requestIdleCallback) window.requestIdleCallback(startPosthog, { timeout: 4000 });
      else setTimeout(startPosthog, 1500);
    };
    if (document.readyState === 'complete') idle();
    else window.addEventListener('load', idle, { once: true });
  }
  if (!EP || optedOut) return;

  var KEY = 'pulse:v1', TTL = 30 * 60 * 1000, MIN_GAP = 20000;
  function load() { try { var d = JSON.parse(sessionStorage.getItem(KEY) || 'null'); if (d && Date.now() - d.at < TTL) return d; } catch (e) {} return null; }
  var st = load() || { seq: 0, pages: [], acts: [], ref: '', utm: '', token: null, at: Date.now(), engaged: false };
  function save() { st.at = Date.now(); try { sessionStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {} }
  if (!st.pages.length) {
    try { var r = document.referrer ? new URL(document.referrer) : null; st.ref = r && r.hostname !== host ? r.origin + r.pathname : ''; } catch (e) {}
    try { st.utm = (new URLSearchParams(location.search).get('utm_source') || '').slice(0, 60); } catch (e) {}
  }
  var dirty = false, timer = null, busy = false, again = false, lastSent = 0;
  function page() {
    var p = location.pathname.slice(0, 150), last = st.pages[st.pages.length - 1];
    if (last && last.p === p) { last.t = document.title.slice(0, 80); save(); return; }
    st.pages.push({ p: p, t: document.title.slice(0, 80) });
    if (st.pages.length > 15) st.pages.splice(1, 1);
    dirty = true; save();
    if (st.engaged) schedule(2500);
  }
  function schedule(ms) { clearTimeout(timer); timer = setTimeout(flush, ms); }
  function flush(keepalive) {
    if (!st.engaged || !dirty) return;
    if (busy && (!keepalive || !st.token)) { again = true; return; }
    busy = true; dirty = false; st.seq += 1; save(); lastSent = Date.now();
    var body = JSON.stringify({ v: 1, seq: st.seq, ref: st.ref, utm: st.utm, pages: st.pages, acts: st.acts, token: st.token });
    fetch(EP, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: body, keepalive: keepalive === true, credentials: 'omit', mode: 'cors' })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) { dirty = true; return; }
        if (d.token) { st.token = d.token; save(); }
        if (d.pending) { dirty = true; schedule(Math.min(60000, Math.max(5000, d.wait || MIN_GAP))); }
      })
      .catch(function () { dirty = true; })
      .then(function () { busy = false; if (again) { again = false; schedule(1000); } });
  }
  function act(kind, label) {
    var last = st.acts[st.acts.length - 1];
    if (last && last.k === kind && last.l === label) return;
    st.acts.push({ k: kind, l: (label || '').slice(0, 40) });
    if (st.acts.length > 10) st.acts.splice(0, 1);
    st.engaged = true; dirty = true; save(); flush(true);
  }
  function engage() {
    if (st.engaged) return; st.engaged = true; save(); schedule(1500);
  }
  ['pointerdown', 'keydown', 'touchstart', 'scroll'].forEach(function (e) { window.addEventListener(e, engage, { passive: true, once: true, capture: true }); });
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '', h = '';
    if (/^tel:/i.test(href)) return act('phone');
    if (/^mailto:/i.test(href)) return act('email');
    try { h = new URL(a.href).hostname; } catch (x) { return; }
    if (/(^|\.)wa\.me$|whatsapp\.com$/.test(h)) return act('whatsapp');
    if (a.hasAttribute('data-pulse')) return act('cta', a.getAttribute('data-pulse') || a.textContent.trim());
  }, true);
  document.addEventListener('submit', function (e) {
    var f = e.target; act('form', (f && (f.getAttribute('data-pulse') || f.id || f.getAttribute('name'))) || '');
  }, true);
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden' && dirty) flush(true); });
  ['pushState', 'replaceState'].forEach(function (m) {
    var orig = history[m];
    history[m] = function () { var out = orig.apply(this, arguments); setTimeout(page, 400); return out; };
  });
  window.addEventListener('popstate', function () { setTimeout(page, 400); });
  page();
})();
