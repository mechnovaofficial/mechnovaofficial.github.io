"""Keep crawlable HTML and interactive defaults in sync with data/promo-codes.json.
Run from any directory after editing the code reference; never invent test dates.
"""
from pathlib import Path
from html import escape
import json
import re

ROOT = Path(__file__).resolve().parents[1]
LABELS = {'allplayers': 'All players', 'newplayers': 'New players', 'returningplayers': 'Returning players', 'expired': 'Expired'}

def build():
    codes = json.loads((ROOT / 'data/promo-codes.json').read_text())
    assert len({c['code'] for c in codes}) == len(codes), 'Duplicate codes'
    for code in codes:
        assert code['type'] in LABELS and code['reward']
    p = ROOT / 'index.html'
    source = p.read_text()
    source, n = re.subn(r'const codes = \[[\s\S]*?\n\];', 'const codes = ' + json.dumps(codes, ensure_ascii=False, indent=1) + ';', source, count=1)
    assert n == 1
    for category, grid, counter in [('allplayers', 'allPlayersGrid', 'allPlayersActiveCount'), ('newplayers', 'newPlayersGrid', 'newPlayersActiveCount'), ('returningplayers', 'returningPlayersGrid', 'returningPlayersActiveCount')]:
        entries = [c for c in codes if c['type'] == category]
        cards = []
        for c in entries:
            name, reward = escape(c['code']), escape(c['reward'])
            expiry = ' · Listed expiry: ' + escape(c.get('expiryLabel') or c['expiresAt']) if c.get('expiryLabel') or c.get('expiresAt') else ''
            url=c.get('sourceUrl','/editorial-policy.html')
            if not url.startswith(('https://','/blog.html#','/editorial-policy.html')):url='/editorial-policy.html'
            proof='<a class="code-evidence" href="'+escape(url)+'">Source · '+escape(c.get('sourceLabel','MechNova record'))+'</a>'
            record=' · '.join(filter(None,[c.get('listingNote'), 'Record reviewed '+c['reviewed'] if c.get('reviewed') else '', 'In-game test '+c['lastCheckedAt'] if c.get('lastCheckedAt') else 'In-game test date unavailable', '' if expiry else 'Expiry not announced']))
            evidence = ''
            if c.get('videoId'):
                evidence = '<a class="code-evidence" href="https://www.youtube.com/watch?v=' + escape(c['videoId']) + '">Watch ' + name + ' coverage · Published ' + escape(c['videoPublished']) + '</a>'
            cards.append('<article class="code-card"><div class="code-top"><span class="code-name">' + name + '</span><span class="pill promo-code-status ' + category + '">' + LABELS[category].upper() + '</span></div><div class="reward">' + reward + expiry + '</div><small class="code-last-checked">' + escape(record) + '</small>' + proof + evidence + '</article>')
        pattern = r'(<div class="code-grid" id="' + grid + r'">)[\s\S]*?(</div>\s*\n  </div>)'
        source, n = re.subn(pattern, lambda m: m[1] + '\n' + '\n'.join(cards) + '\n' + m[2], source, count=1)
        assert n == 1, grid
        source = re.sub(r'(id="' + counter + r'">)[^<]*', lambda m: m[1] + str(len(entries)) + ' LISTED', source)
    source = re.sub(r'(id="activeCount">)[^<]*', lambda m: m[1] + str(sum(c['type'] != 'expired' for c in codes)), source)
    source = re.sub(r'(id="expiredCount">)[^<]*', lambda m: m[1] + str(sum(c['type'] == 'expired' for c in codes)), source)
    ticker = ' ✦ '.join(escape(c['code']) for c in codes if c['type'] != 'expired') + ' ✦ '
    source = re.sub(r'(<span class="ticker-track">)<span>.*?</span><span aria-hidden="true">.*?</span>', lambda m: m[1] + '<span>' + ticker + '</span><span aria-hidden="true">' + ticker + '</span>', source, count=1)
    p.write_text(source)
    p = ROOT / 'promo-codes-2026.html'
    source = p.read_text()
    a = source.index('<table class="code-snapshot">'); start = source.index('<tbody>', a); end = source.index('</tbody>', start) + len('</tbody>')
    rows = []
    for c in codes:
        if c['type'] == 'expired': continue
        expiry = ' Listed expiry: ' + (c.get('expiryLabel') or c['expiresAt']) + '.' if c.get('expiryLabel') or c.get('expiresAt') else ''
        rows.append('<tr><td><code>' + escape(c['code']) + '</code></td><td>' + LABELS[c['type']] + '</td><td>' + escape(c['reward'] + (expiry or ' · Expiry not announced') + (' ' + c['listingNote'] if c.get('listingNote') else '')) + ' <a href="/#codes">Check evidence and status</a></td></tr>')
    p.write_text(source[:start] + '<tbody>\n' + '\n'.join(rows) + '\n</tbody>' + source[end:])

if __name__ == '__main__':
    build()

def security_metadata():
    import hashlib, base64
    for p in [*ROOT.glob('*.html'), ROOT/'admin/index.html']:
        s=p.read_text()
        s=re.sub(r'<!-- security:start -->.*?<!-- security:end -->','',s,flags=re.S)
        hashes=[]
        for attrs,body in re.findall(r'<script\b([^>]*)>(.*?)</script>',s,re.S|re.I):
            if body.strip() and 'src=' not in attrs and 'json' not in attrs:
                hashes.append("'sha256-"+base64.b64encode(hashlib.sha256(body.encode()).digest()).decode()+"'")
        policy="frame-src 'self' https://*.firebaseapp.com https://www.youtube.com https://www.youtube-nocookie.com https://translate.google.com https://translate.googleapis.com https://www.google.com https://recaptcha.google.com; worker-src 'self' blob:; base-uri 'none'; object-src 'none'; form-action 'self'; upgrade-insecure-requests; script-src 'self' https://www.gstatic.com https://www.googletagmanager.com https://translate.google.com https://translate.googleapis.com https://translate-pa.googleapis.com https://apis.google.com "+' '.join(hashes)
        meta='<!-- security:start --><meta name="referrer" content="strict-origin-when-cross-origin"><meta http-equiv="Content-Security-Policy" content="'+policy+'"><!-- security:end -->'
        s,n=re.subn(r'<meta charset=[^>]+>',lambda m:m[0]+meta,s,count=1,flags=re.I)
        assert n,p
        p.write_text(s)

if __name__ == '__main__':
    security_metadata()
