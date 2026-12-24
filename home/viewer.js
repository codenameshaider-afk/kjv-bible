/* Full-screen pop-up for videos and web pages, with a Close button at the top.
   Plain old JavaScript for Safari 12 (iOS 12.5.8): no arrow functions, no ?. or ??, no Pointer Events.

     Viewer.video(id, title, opts)   a YouTube video in YouTube's own embedded player
     Viewer.site(url, title, opts)   a web page, in a frame that cannot open new windows or take over the screen
     Viewer.close()
     Viewer.setPopups(true)          let framed pages open new windows (off by default)
     opts.onClose                    called after the pop-up is closed

   A web site decides for itself whether it may be shown inside another page, so Viewer.site only works
   for sites that allow it. The page shows a small "Open in the browser" link for the ones that do not. */
(function (w) {
  'use strict';
  var d = w.document, V = {}, box = null, bar = null, titleEl, closeBtn, body, foot, current = null;
  var player = null, ytState = 0, ytWaiting = [], allowPopups = false, lastFocus = null, fitTimer = null;

  var CSS =
    '.vw{position:fixed;left:0;top:0;right:0;bottom:0;z-index:100;display:flex;flex-direction:column;background:var(--paper,#f3f6f5);color:var(--ink,#17262e);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:20px;line-height:1.35}' +
    '.vw[hidden]{display:none}' +
    '.vwbar{flex:none;display:flex;align-items:center;justify-content:space-between;padding:10px 18px;background:var(--paper,#f3f6f5);border-bottom:2px solid var(--line,#c6d3d3)}' +
    '.vwtitle{flex:1;min-width:0;margin:0 12px 0 0;font-family:"Iowan Old Style","Palatino Linotype",Palatino,Charter,Georgia,serif;font-weight:700;font-size:1.3rem;line-height:1.2;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}' +
    '.vwclose{flex:none;min-height:58px;min-width:116px;padding:0 22px;border:3px solid var(--ink,#17262e);border-radius:12px;background:var(--card,#fff);color:var(--ink,#17262e);font:inherit;font-weight:700;font-size:1.15rem;cursor:pointer;-webkit-appearance:none}' +
    '.vwclose:active{-webkit-filter:brightness(.92);filter:brightness(.92)}' +
    '.vwbody{position:relative;flex:1 1 auto;min-height:0;overflow:hidden;background:#fff}' +
    '.vwbody.vid{background:#000}' +
    '.vwscroll{position:absolute;left:0;top:0;right:0;bottom:0;overflow:auto;-webkit-overflow-scrolling:touch}' +
    '.vwscroll iframe{display:block;width:1px;min-width:100%;height:100%;border:0;background:#fff}' +
    '.vwstage{position:absolute;left:50%;top:50%}' +
    '.vwstage iframe{display:block;width:100%;height:100%;border:0}' +
    '.vwmsg{position:absolute;left:0;top:0;right:0;bottom:0;padding:28px 24px;overflow:auto;background:var(--paper,#f3f6f5);text-align:center}' +
    '.vwmsg p{max-width:560px;margin:0 auto 18px;font-size:1.2rem}' +
    '.vwmsg a,.vwfoot a{display:inline-block;min-height:58px;padding:0 22px;border:3px solid var(--link,#0e5753);border-radius:12px;color:var(--link,#0e5753);font-weight:700;line-height:52px;text-decoration:none}' +
    '.vwfoot{flex:none;padding:8px 18px;border-top:2px solid var(--line,#c6d3d3);background:var(--paper,#f3f6f5);text-align:center;font-size:.9rem;color:var(--mute,#4a5d66)}' +
    '.vwfoot[hidden]{display:none}' +
    '.vwfoot a{min-height:44px;margin-left:10px;padding:0 16px;font-size:.95rem;line-height:38px}';

  function el(tag, cls, text) {
    var e = d.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function httpsOnly(u) {
    try { var x = new URL(u, w.location.href); return x.protocol === 'https:' ? x.href : null; } catch (e) { return null; }
  }

  function build() {
    if (box) return;
    var st = el('style'); st.appendChild(d.createTextNode(CSS)); d.head.appendChild(st);
    box = el('div', 'vw'); box.hidden = true;
    box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Pop-up');
    bar = el('div', 'vwbar');
    titleEl = el('h2', 'vwtitle');
    closeBtn = el('button', 'vwclose', 'Close'); closeBtn.type = 'button';
    closeBtn.addEventListener('click', function () { V.close(); });
    bar.appendChild(titleEl); bar.appendChild(closeBtn);
    body = el('div', 'vwbody');
    foot = el('div', 'vwfoot'); foot.hidden = true;
    box.appendChild(bar); box.appendChild(body); box.appendChild(foot);
    d.body.appendChild(box);
    d.addEventListener('keydown', function (e) { if (current && (e.key === 'Escape' || e.key === 'Esc')) V.close(); });
    w.addEventListener('resize', fitSoon);
    w.addEventListener('orientationchange', function () { setTimeout(fit, 350); });
  }

  function reset() {
    if (player && player.destroy) { try { player.destroy(); } catch (e) { /* already gone */ } }
    player = null;
    while (body.firstChild) body.removeChild(body.firstChild);
    body.className = 'vwbody';
    foot.hidden = true;
    while (foot.firstChild) foot.removeChild(foot.firstChild);
  }

  function show(title, opts) {
    build();
    if (current) V.close(true);
    current = { onClose: opts && opts.onClose };
    lastFocus = d.activeElement;
    reset();
    titleEl.textContent = title || '';
    box.hidden = false;
    d.body.style.overflow = 'hidden';
    try { closeBtn.focus(); } catch (e) { /* no focus */ }
  }

  V.close = function (quiet) {
    if (!box || !current) return;
    var cb = current.onClose;
    current = null; ytWaiting = [];
    reset();
    box.hidden = true;
    d.body.style.overflow = '';
    try { if (lastFocus && lastFocus.focus) lastFocus.focus(); } catch (e) { /* ignore */ }
    if (cb && !quiet) { try { cb(); } catch (e) { /* the caller's problem */ } }
  };
  V.isOpen = function () { return !!current; };
  V.setPopups = function (on) { allowPopups = !!on; };

  /* ---- a message instead of the page or video ---- */
  function message(text, href, label) {
    var m = el('div', 'vwmsg');
    m.appendChild(el('p', '', text));
    if (href) {
      var a = el('a', '', label || 'Open it in the browser');
      a.href = href; a.target = '_blank'; a.rel = 'noopener';
      m.appendChild(a);
    }
    body.appendChild(m);
  }

  /* ---- a web page ---- */
  V.site = function (url, title, opts) {
    var href = httpsOnly(url);
    show(title, opts);
    if (!href) { message('This link cannot be opened here.'); return; }
    var wrap = el('div', 'vwscroll'), f = el('iframe');
    f.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-forms' + (allowPopups ? ' allow-popups allow-popups-to-escape-sandbox' : ''));
    f.setAttribute('title', title || 'Web page');
    f.src = href;
    wrap.appendChild(f); body.appendChild(wrap);
    var a = el('a', '', 'Open in the browser'); a.href = href; a.target = '_blank'; a.rel = 'noopener';
    foot.appendChild(d.createTextNode('Page blank or stuck? This site may not allow being shown here.'));
    foot.appendChild(a); foot.hidden = false;
  };

  /* ---- a YouTube video ---- */
  function watchUrl(id) { return 'https://www.youtube.com/watch?v=' + id; }

  function withYT(ok, fail) {
    if (w.YT && w.YT.Player) { ok(); return; }
    ytWaiting.push({ ok: ok, fail: fail });
    if (ytState === 1) return;
    ytState = 1;
    var prev = w.onYouTubeIframeAPIReady;
    w.onYouTubeIframeAPIReady = function () {
      ytState = 2;
      if (typeof prev === 'function') { try { prev(); } catch (e) { /* ignore */ } }
      var q = ytWaiting; ytWaiting = [];
      for (var i = 0; i < q.length; i++) q[i].ok();
    };
    function giveUp() {
      if (w.YT && w.YT.Player) return;
      ytState = 0;
      var q = ytWaiting; ytWaiting = [];
      for (var i = 0; i < q.length; i++) q[i].fail();
    }
    var s = d.createElement('script');
    s.src = 'https://www.youtube.com/iframe_api';
    s.onerror = giveUp;
    d.head.appendChild(s);
    setTimeout(giveUp, 9000);
  }

  function fit() {
    if (!current || !current.stage) return;
    var bw = body.clientWidth, bh = body.clientHeight, W = bw, H = Math.round(bw * 9 / 16);
    if (H > bh) { H = bh; W = Math.round(bh * 16 / 9); }
    var s = current.stage.style;
    s.width = W + 'px'; s.height = H + 'px'; s.marginLeft = (-W / 2) + 'px'; s.marginTop = (-H / 2) + 'px';
  }
  function fitSoon() { clearTimeout(fitTimer); fitTimer = setTimeout(fit, 120); }

  V.video = function (id, title, opts) {
    if (!/^[\w-]{11}$/.test(id || '')) { show(title, opts); message('This video cannot be opened here.'); return; }
    show(title, opts);
    var me = current;
    body.className = 'vwbody vid';
    var stage = el('div', 'vwstage'), holder = el('div');
    holder.id = 'vwyt';
    stage.appendChild(holder); body.appendChild(stage);
    me.stage = stage; fit();

    function plain() {          /* the plain embedded player, if YouTube's script cannot be loaded */
      if (current !== me) return;
      var f = el('iframe');
      f.src = 'https://www.youtube.com/embed/' + id + '?autoplay=1&playsinline=1&rel=0';
      f.setAttribute('allow', 'autoplay; encrypted-media; picture-in-picture; fullscreen');
      f.setAttribute('allowfullscreen', '');
      f.setAttribute('title', title || 'Video');
      stage.removeChild(holder); stage.appendChild(f);
    }
    function failed(code) {
      if (current !== me) return;
      var text;
      if (code === 101 || code === 150) text = 'The owner of this video does not allow it to play here.';
      else if (code === 100) text = 'This video is not available any more.';
      else text = 'This video could not be played here.';
      if (player && player.destroy) { try { player.destroy(); } catch (e) { /* ignore */ } }
      player = null; me.stage = null;
      while (body.firstChild) body.removeChild(body.firstChild);
      body.className = 'vwbody';
      message(text, watchUrl(id), 'Watch on YouTube');
    }
    withYT(function () {
      if (current !== me) return;
      try {
        player = new w.YT.Player('vwyt', {
          width: '100%', height: '100%', videoId: id,
          playerVars: { playsinline: 1, rel: 0, autoplay: 1, fs: 1, modestbranding: 1 },
          events: { onError: function (e) { failed(e && e.data); } }
        });
      } catch (e) { plain(); }
    }, plain);
  };

  w.Viewer = V;
})(window);
