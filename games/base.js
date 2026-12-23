/* Small helpers shared by the games. Plain old JavaScript: no arrow functions, no ?. or ??,
   no Pointer Events (the games use touch and click). Runs on Safari 12 (iOS 12.5.8). */
(function (w) {
  'use strict';
  var G = {};

  /* Saved progress. Private browsing can refuse to save, so every call is guarded. */
  G.store = {
    get: function (k) {
      try { var v = w.localStorage.getItem('game.' + k); return v === null ? null : JSON.parse(v); } catch (e) { return null; }
    },
    set: function (k, v) { try { w.localStorage.setItem('game.' + k, JSON.stringify(v)); } catch (e) { /* not saved */ } },
    del: function (k) { try { w.localStorage.removeItem('game.' + k); } catch (e) { /* nothing */ } }
  };

  G.$ = function (id) { return document.getElementById(id); };

  G.el = function (tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  };

  G.rand = function (n) { return Math.floor(Math.random() * n); };

  G.shuffle = function (a) {
    for (var i = a.length - 1; i > 0; i--) {
      var j = G.rand(i + 1), t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  };

  G.width = function (e) { return e.clientWidth || Math.round(e.getBoundingClientRect().width); };

  G.onResize = function (fn) {
    var t = null;
    function run() { clearTimeout(t); t = setTimeout(fn, 150); }
    w.addEventListener('resize', run);
    w.addEventListener('orientationchange', run);
  };

  G.hideBanner = function () {
    var b = G.$('winbox');
    if (b && b.parentNode) b.parentNode.removeChild(b);
  };

  /* A message box with big buttons. actions = [{label: 'New game', fn: function () {}}] */
  G.banner = function (title, text, actions) {
    G.hideBanner();
    var o = G.el('div', 'win'), box = G.el('div', 'box');
    o.id = 'winbox';
    box.appendChild(G.el('h2', '', title));
    box.appendChild(G.el('p', '', text));
    (actions || []).forEach(function (a, i) {
      var b = G.el('button', 'btn' + (i === 0 ? ' primary' : ''), a.label);
      b.type = 'button';
      b.style.width = '100%';
      b.addEventListener('click', function () { G.hideBanner(); a.fn(); });
      box.appendChild(b);
    });
    var home = G.el('a', 'btn', 'Back to games');
    home.href = '../home/#games';
    box.appendChild(home);
    o.appendChild(box);
    document.body.appendChild(o);
  };

  w.G = G;
})(window);
