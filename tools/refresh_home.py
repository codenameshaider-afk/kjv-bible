#!/usr/bin/env python3
"""Refreshes the data files that the home page reads (home/data/*.json).

Run by .github/workflows/refresh-home.yml (hourly). Python 3 standard library only.
The sites to read come from home/links.js, the same list the page itself uses.

  news.json         newest headlines from the news sites in links.js ("news")
  featured.json     today's featured video, picked once per day (Manila time) from the
                    channels marked "pool" in links.js
  channel-ids.json  remembered YouTube channel IDs, so each channel page is looked up only once
  frames.json       which news sites allow their pages to be shown inside the home page's pop-up
                    (read from each site's X-Frame-Options and Content-Security-Policy headers)
  audit.json        written only on manual / push runs (--audit): a check of every feed, so the
                    person maintaining the page can see what works and what does not

Only a title, a link and a time are kept for each headline. Every link is checked: it must be
https and must belong to the news site it came from.
"""
import json
import os
import random
import re
import sys
import time
import html
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = ROOT / 'home'
DATA = HOME / 'data'
MANILA = timezone(timedelta(hours=8))
UTC = timezone.utc
UA = ('Mozilla/5.0 (compatible; home-page-refresh/1.0; '
      '+https://github.com/codenameshaider-afk/kjv-bible)')
MAX_BYTES = 3_000_000
PER_SOURCE = 6          # headlines kept per news site
KEEP_TOTAL = 80         # headlines kept overall
MAX_AGE_DAYS = 10       # older headlines are dropped
HISTORY = 60            # featured videos remembered, so they do not repeat soon
TRY_CHANNELS = 14       # most channels tried when picking the day's video
PAGE_HOST = 'codenameshaider-afk.github.io'   # where the home page is served from (GitHub Pages)
CHANNEL_ID = re.compile(r'^UC[\w-]{22}$')
VIDEO_ID = re.compile(r'^[\w-]{11}$')

# Test hook: HOME_FIXTURES=<json file mapping url -> local file, or "ERROR:message">
FIXTURES = {}
if os.environ.get('HOME_FIXTURES'):
    FIXTURES = json.loads(Path(os.environ['HOME_FIXTURES']).read_text('utf-8'))


# ---------------------------------------------------------------- fetching

def http_get(url, timeout=25, partial=0):
    """partial > 0: return only the first `partial` bytes (enough for the top of a web page)."""
    if FIXTURES:
        v = FIXTURES.get(url)
        if v is None:
            raise RuntimeError('no fixture for ' + url)
        if v.startswith('ERROR:'):
            raise RuntimeError(v[6:])
        data = Path(v).read_bytes()
        return data[:partial] if partial else data
    last = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': UA, 'Accept': '*/*', 'Accept-Language': 'en'})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read(partial or MAX_BYTES + 1)
            if not partial and len(data) > MAX_BYTES:
                raise RuntimeError('response too large')
            return data
        except Exception as e:  # noqa: BLE001 - reported, not hidden
            last = e
            if attempt == 0:
                time.sleep(1.5)
    raise RuntimeError('%s: %s' % (type(last).__name__, last))


def load_links():
    t = (HOME / 'links.js').read_text('utf-8')
    return json.loads(t[t.index('{'):t.rindex('}') + 1])


def read_json(path, default):
    try:
        return json.loads(path.read_text('utf-8'))
    except Exception:  # noqa: BLE001
        return default


def write_json(path, obj, ignore=('updated', 'generated')):
    """Write only when something other than the timestamp changed. Returns True if written."""
    if path.exists():
        old = read_json(path, None)
        if isinstance(old, dict):
            a = {k: v for k, v in old.items() if k not in ignore}
            b = {k: v for k, v in obj.items() if k not in ignore}
            if a == b:
                return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + '\n', 'utf-8')
    return True


# ---------------------------------------------------------------- parsing

def local(tag):
    return tag.rsplit('}', 1)[-1] if isinstance(tag, str) else ''


def parse_xml(data):
    data = data.lstrip()
    if b'<!entity' in data[:20000].lower():
        raise ValueError('refusing XML that defines entities')
    return ET.fromstring(data)


def child_text(el, name):
    for c in el:
        if local(c.tag) == name:
            return (c.text or '').strip()
    return ''


def parse_date(s):
    if s is None:
        return None
    if isinstance(s, (int, float)) or (isinstance(s, str) and s.strip().isdigit()):
        n = float(s)
        if n > 1e11:
            n /= 1000.0
        try:
            return datetime.fromtimestamp(n, UTC)
        except Exception:  # noqa: BLE001
            return None
    s = (s or '').strip()
    if not s:
        return None
    d = None
    try:
        d = parsedate_to_datetime(s)
    except Exception:  # noqa: BLE001
        d = None
    if d is None:
        try:
            d = datetime.fromisoformat(s.replace('Z', '+00:00'))
        except Exception:  # noqa: BLE001
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=UTC)
    return d.astimezone(UTC)


TAG = re.compile(r'<[^>]+>')


def clean(s, n=200):
    s = html.unescape(TAG.sub('', s or ''))
    s = re.sub(r'\s+', ' ', s).strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + '\u2026'


def parse_xml_items(data):
    root = parse_xml(data)
    out = []
    for el in root.iter():
        if local(el.tag) not in ('item', 'entry'):
            continue
        link = child_text(el, 'link')
        if not link:
            for c in el:
                if local(c.tag) == 'link' and c.get('href') and c.get('rel', 'alternate') == 'alternate':
                    link = c.get('href')
                    break
        if not link:
            g = child_text(el, 'guid')
            link = g if g.startswith('http') else ''
        date = child_text(el, 'pubDate') or child_text(el, 'published') or \
            child_text(el, 'updated') or child_text(el, 'date')
        out.append({'title': child_text(el, 'title'), 'link': link, 'published': parse_date(date)})
    return out


def parse_json_items(data):
    """Tolerant reader for JSON news lists (used for NHK World-Japan)."""
    obj = json.loads(data)
    lists = []

    def walk(o, depth=0):
        if depth > 6:
            return
        if isinstance(o, list):
            if o and all(isinstance(x, dict) for x in o[:3]):
                lists.append(o)
            for x in o[:60]:
                walk(x, depth + 1)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v, depth + 1)

    walk(obj)
    out = []
    for lst in lists:
        for d in lst:
            title = next((d[k] for k in ('title', 'headline', 'name') if isinstance(d.get(k), str)), '')
            link = next((d[k] for k in ('page_url', 'url', 'link', 'href') if isinstance(d.get(k), str)), '')
            date = next((d[k] for k in ('updated_at', 'published_at', 'pubDate', 'date', 'published')
                         if d.get(k) not in (None, '')), None)
            if title and link:
                out.append({'title': title, 'link': link, 'published': parse_date(date)})
    return out


def safe_link(link, base, hosts):
    """https only, and only on the news site's own domain."""
    link = urllib.parse.urljoin(base, (link or '').strip())
    p = urllib.parse.urlsplit(link)
    if p.scheme not in ('http', 'https'):
        return None
    host = (p.hostname or '').lower()
    if not host or '@' in p.netloc or p.port not in (None, 80, 443):
        return None
    if not any(host == h or host.endswith('.' + h) for h in hosts):
        return None
    return urllib.parse.urlunsplit(('https', host, p.path, p.query, ''))


def iso(d):
    return d.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ') if d else None


# ---------------------------------------------------------------- news

def fetch_source(src, now):
    errors = []
    for url in src.get('feeds', []):
        try:
            data = http_get(url).lstrip()
            items = parse_json_items(data) if data[:1] in (b'{', b'[') else parse_xml_items(data)
            good, seen = [], set()
            for it in items:
                link = safe_link(it['link'], url, src['hosts'])
                title = clean(it['title'])
                pub = it['published']
                if not link or not title or link in seen:
                    continue
                if pub and pub < now - timedelta(days=MAX_AGE_DAYS):
                    continue
                if pub and pub > now + timedelta(hours=12):
                    pub = now
                seen.add(link)
                good.append({'title': title, 'link': link, 'source': src['name'], 'published': pub})
            if good:
                floor = datetime(1970, 1, 1, tzinfo=UTC)
                good.sort(key=lambda x: x['published'] or floor, reverse=True)  # stable
                good = good[:PER_SOURCE]
                for g in good:
                    g['published'] = iso(g['published'])
                return good, {'ok': True, 'count': len(good), 'feed': url}
            errors.append('%s: no usable items (%d in feed; starts with %r)' % (
                url, len(items), data[:120].decode('utf-8', 'replace')))
        except Exception as e:  # noqa: BLE001
            errors.append('%s: %s' % (url, e))
    return [], {'ok': False, 'error': ' | '.join(errors)[:600]}


def run_news(links, now):
    sources = [s for s in links.get('news', []) if s.get('feeds')]
    with ThreadPoolExecutor(max_workers=5) as ex:
        results = list(ex.map(lambda s: fetch_source(s, now), sources))
    old = read_json(DATA / 'news.json', {})
    old_items = old.get('items', []) if isinstance(old, dict) else []
    items, status = [], {}
    for src, (got, st) in zip(sources, results):
        if not got:  # keep what we had for a site that failed this time
            got = [i for i in old_items if i.get('source') == src['name']][:PER_SOURCE]
            st['kept_old'] = len(got)
        items.extend(got)
        status[src['name']] = st
    if not any(st.get('ok') for st in status.values()):
        print('News: every source failed; leaving news.json as it is.')
        for k, v in status.items():
            print('  ', k, v)
        return status, False
    items.sort(key=lambda i: i.get('published') or '', reverse=True)
    out = {'updated': iso(now), 'items': items[:KEEP_TOTAL], 'sources': status}
    changed = write_json(DATA / 'news.json', out)
    print('News: %d headlines from %d of %d sources%s' % (
        len(out['items']), sum(1 for s in status.values() if s.get('ok')), len(status),
        '' if changed else ' (no change)'))
    return status, changed


# ---------------------------------------------------------------- can a page be shown in the pop-up?

def ancestor_allows(sources):
    """Does a CSP frame-ancestors source list let PAGE_HOST (https) show the page in a frame?"""
    for src in sources:
        t = src.strip().lower()
        if t in ('*', 'https:', 'https://*'):
            return True
        if t.startswith("'") or t.endswith(':') or t.startswith('http://'):
            continue  # 'none', 'self', other schemes: no
        if t.startswith('https://'):
            t = t[8:]
        t = t.split('/')[0]
        if t.endswith(':443') or t.endswith(':*'):
            t = t.rsplit(':', 1)[0]
        if t == PAGE_HOST or (t.startswith('*.') and PAGE_HOST.endswith(t[1:])):
            return True
    return False


def frame_verdict(xfo, csp):
    """xfo, csp: lists of header values. Returns (ok, why). ok is False when a frame would be refused."""
    for v in xfo:
        for part in v.split(','):
            p = part.strip().lower()
            if p in ('deny', 'sameorigin') or p.startswith('allow-from'):
                return False, 'x-frame-options: ' + p.split()[0]
    for v in csp:
        for policy in v.split(','):
            for directive in policy.split(';'):
                bits = directive.split()
                if bits and bits[0].lower() == 'frame-ancestors' and not ancestor_allows(bits[1:]):
                    return False, 'csp frame-ancestors: ' + ' '.join(bits[1:])[:60]
    return True, ''


def read_frame_headers(url, timeout=20):
    """Returns (status, x-frame-options values, csp values). The page itself is not downloaded."""
    if FIXTURES:
        v = FIXTURES.get('HEADERS ' + url)
        if v is None:
            raise RuntimeError('no fixture')
        j = json.loads(Path(v).read_text('utf-8'))
        h = {k.lower(): (x if isinstance(x, list) else [x]) for k, x in j['headers'].items()}
        return j['status'], h.get('x-frame-options', []), h.get('content-security-policy', [])
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,*/*', 'Accept-Language': 'en'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.headers.get_all('x-frame-options') or [], r.headers.get_all('content-security-policy') or []
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get_all('x-frame-options') or [], e.headers.get_all('content-security-policy') or []


def check_frame(url):
    try:
        status, xfo, csp = read_frame_headers(url)
    except Exception as e:  # noqa: BLE001
        return {'ok': None, 'why': 'could not check: ' + str(e)[:80]}
    if status >= 400:   # a "go away, robot" page says nothing about the real page
        return {'ok': None, 'why': 'http %d' % status}
    ok, why = frame_verdict(xfo, csp)
    return {'ok': ok, 'why': why}


def run_frames(links, now):
    news = read_json(DATA / 'news.json', {})
    items = news.get('items', []) if isinstance(news, dict) else []
    jobs = []
    for src in links.get('news', []):
        jobs.append((src['name'], 'site', src['url']))
        art = next((i for i in items if i.get('source') == src['name'] and str(i.get('link', '')).startswith('http')), None)   # news.json links are already checked to be https
        if art:
            jobs.append((src['name'], 'story', art['link']))
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(lambda j: check_frame(j[2]), jobs))
    old = read_json(DATA / 'frames.json', {})
    old_sites = old.get('sites', {}) if isinstance(old, dict) else {}
    sites = {}
    for (name, kind, url), res in zip(jobs, results):
        rec = sites.setdefault(name, {})
        rec[kind] = dict(res, url=url)
    for name, rec in sites.items():
        got = [rec[k] for k in ('site', 'story') if k in rec]
        blocked = [g for g in got if g['ok'] is False]
        if blocked:
            rec['ok'], rec['why'] = False, blocked[0]['why']
        elif any(g['ok'] is True for g in got):
            rec['ok'], rec['why'] = True, ''
        else:
            prev = old_sites.get(name, {})
            if prev.get('ok') in (True, False):      # could not check this time: keep the last answer
                rec['ok'], rec['why'], rec['kept_old'] = prev['ok'], prev.get('why', ''), True
            else:
                rec['ok'], rec['why'] = None, got[0]['why'] if got else 'not checked'
    out = {'updated': iso(now), 'page_host': PAGE_HOST, 'sites': sites}
    changed = write_json(DATA / 'frames.json', out)
    print('Frames: %s%s' % (', '.join('%s=%s' % (k, {True: 'yes', False: 'no', None: '?'}[v['ok']]) for k, v in sites.items()),
                            '' if changed else ' (no change)'))
    return changed


# ---------------------------------------------------------------- YouTube

def norm_key(ref):
    return re.sub(r'/(videos|featured|streams|shorts|playlists|about)/?$', '', ref.strip().rstrip('/')).lower()


def resolve_channel(ref, cache):
    """Channel ID for an ID, a /channel/ URL, or a handle / custom URL (looked up once, then remembered)."""
    ref = ref.strip()
    if CHANNEL_ID.match(ref):
        return ref
    m = re.search(r'youtube\.com/channel/(UC[\w-]{22})', ref)
    if m:
        return m.group(1)
    key = norm_key(ref)
    hit = cache.get(key)
    if hit and CHANNEL_ID.match(hit.get('id', '')):
        return hit['id']
    url = key if key.startswith('http') else 'https://www.youtube.com/' + key.lstrip('/')
    page = http_get(url, partial=900_000).decode('utf-8', 'replace')  # the channel link is near the top
    patterns = (
        r'<link rel="alternate" type="application/rss\+xml"[^>]*channel_id=(UC[\w-]{22})',
        r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"',
        r'"externalId":"(UC[\w-]{22})"',
        r'"channelId":"(UC[\w-]{22})"',
    )
    for pat in patterns:
        m = re.search(pat, page)
        if m:
            cache[key] = {'id': m.group(1)}
            return m.group(1)
    raise RuntimeError('could not find a channel ID on ' + url)


def read_video_feed(url):
    root = parse_xml(http_get(url))
    title = child_text(root, 'title')
    vids = []
    for e in root:
        if local(e.tag) != 'entry':
            continue
        vid = child_text(e, 'videoId')
        if not VIDEO_ID.match(vid):
            continue
        vids.append({'id': vid, 'title': clean(child_text(e, 'title'), 160),
                     'published': iso(parse_date(child_text(e, 'published')))})
    return title, vids


def uploads_feed(chid):
    """UULF = the channel's regular uploads only (no Shorts, no livestreams)."""
    return 'https://www.youtube.com/feeds/videos.xml?playlist_id=UULF' + chid[2:]


def main_feed(chid):
    return 'https://www.youtube.com/feeds/videos.xml?channel_id=' + chid


def pool_channels(links):
    out, seen = [], set()
    for topic in links.get('videos', []):
        for it in topic.get('items', []):
            p = it.get('pool')
            if not p:
                continue
            ref = it['url'] if p is True else p
            k = norm_key(ref)
            if k in seen:
                continue
            seen.add(k)
            out.append({'name': it['name'], 'ref': ref})
    return out


def run_featured(links, now, prev, cache):
    today = now.astimezone(MANILA).strftime('%Y-%m-%d')
    if prev.get('date') == today and prev.get('video'):
        print('Featured: already picked for %s (%s)' % (today, prev['video'].get('title', '')[:60]))
        return False
    pool = pool_channels(links)
    rng = random.Random(today)
    order = pool[:]
    rng.shuffle(order)
    history = list(prev.get('history', []))
    tried, pick, fallback = [], None, None
    for ch in order[:TRY_CHANNELS]:
        try:
            chid = resolve_channel(ch['ref'], cache)
            _, vids = read_video_feed(uploads_feed(chid))
        except Exception as e:  # noqa: BLE001
            tried.append('%s: %s' % (ch['name'], str(e)[:120]))
            continue
        if not vids:
            tried.append('%s: no videos in feed' % ch['name'])
            continue
        fresh = [v for v in vids if v['id'] not in history]
        if fresh:
            v = rng.choice(fresh)
            pick = dict(v, channel=ch['name'])
            break
        if fallback is None:
            fallback = (ch, vids)
    if not pick and fallback:
        pick = dict(rng.choice(fallback[1]), channel=fallback[0]['name'])
    if not pick:
        print('Featured: no video could be picked; keeping the old one.')
        for t in tried:
            print('  ', t)
        return False
    history = ([h for h in history if h != pick['id']] + [pick['id']])[-HISTORY:]
    out = {'date': today, 'video': pick, 'history': history}
    if tried:
        out['skipped'] = tried
    write_json(DATA / 'featured.json', out)
    print('Featured: %s (%s)' % (pick['title'][:70], pick['channel']))
    return True


# ---------------------------------------------------------------- audit

def words(s):
    return set(re.findall(r'[a-z0-9]{3,}', s.lower()))


def audit_channel(ch, cache):
    row = {'name': ch['name'], 'ref': ch['ref']}
    try:
        chid = resolve_channel(ch['ref'], cache)
        row['id'] = chid
    except Exception as e:  # noqa: BLE001
        row['error'] = 'resolve: ' + str(e)[:160]
        return row
    try:
        title, vids = read_video_feed(main_feed(chid))
        row['channel_title'] = title
        row['main_feed_videos'] = len(vids)
        row['name_looks_right'] = bool(words(ch['name']) & words(title))
        key = norm_key(ch['ref'])
        if key in cache:
            cache[key]['title'] = title
    except Exception as e:  # noqa: BLE001
        row['main_feed_error'] = str(e)[:160]
    try:
        _, vids = read_video_feed(uploads_feed(chid))
        row['uploads_feed_videos'] = len(vids)
        row['newest'] = vids[0]['title'] if vids else None
    except Exception as e:  # noqa: BLE001
        row['uploads_feed_error'] = str(e)[:160]
    return row


def run_audit(links, now, news_status, cache):
    pool = pool_channels(links)
    with ThreadPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(lambda c: audit_channel(c, cache), pool))
    bad = [r['name'] for r in rows if 'error' in r or 'uploads_feed_error' in r
           or r.get('uploads_feed_videos', 0) == 0]
    out = {'generated': iso(now), 'summary': {
        'pool_channels': len(rows), 'problems': bad,
        'news_ok': [k for k, v in news_status.items() if v.get('ok')],
        'news_failed': {k: v.get('error') for k, v in news_status.items() if not v.get('ok')}},
        'channels': rows}
    write_json(DATA / 'audit.json', out)
    print('Audit: %d channels, %d with problems: %s' % (len(rows), len(bad), ', '.join(bad) or 'none'))


# ---------------------------------------------------------------- main

def main():
    audit = '--audit' in sys.argv
    now = datetime.now(UTC)
    if os.environ.get('HOME_NOW'):
        now = parse_date(os.environ['HOME_NOW'])
    links = load_links()
    DATA.mkdir(parents=True, exist_ok=True)
    cache = read_json(DATA / 'channel-ids.json', {})
    news_status, _ = run_news(links, now)
    try:
        run_frames(links, now)
    except Exception as e:  # noqa: BLE001 - a failed check must never stop the headlines or the video
        print('Frames: check failed, keeping the old file: %s' % e)
    prev = read_json(DATA / 'featured.json', {})
    run_featured(links, now, prev if isinstance(prev, dict) else {}, cache)
    if audit:
        run_audit(links, now, news_status, cache)
    if cache:
        write_json(DATA / 'channel-ids.json', cache)


if __name__ == '__main__':
    main()
