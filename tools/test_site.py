"""Click through the static site in Chromium: every page, codes, stories, record, versions."""
import json, sys
from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:8765/'
OUT = '/home/claude/site-build/shots/'
results = []


def check(name, ok, detail=''):
    results.append((name, bool(ok), detail))


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 1280, 'height': 900})
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(page.url + ' :: ' + str(e)))
    page.on('console', lambda m: m.type == 'error' and errors.append(page.url + ' :: console :: ' + m.text))
    failed = []
    page.on('requestfailed', lambda r: failed.append(r.url))
    page.on('response', lambda r: r.status >= 400 and failed.append('%s %s' % (r.status, r.url)))

    for f in ['index.html', 'record.html', 'stories.html', 'evolution.html', 'process.html', 'versions.html', 'broadcast.html', 'contact.html']:
        page.goto(BASE + f)
        page.wait_for_timeout(600)
        n = page.evaluate("document.getElementById('dc-root').querySelectorAll('*').length")
        check(f + ' renders', n > 20, '%d elements' % n)
        page.screenshot(path=OUT + f.replace('.html', '.png'))
        page.screenshot(path=OUT + f.replace('.html', '-full.png'), full_page=True)

    # Home: enter a code
    page.goto(BASE + 'index.html'); page.wait_for_timeout(400)
    page.fill('#code', 'autonomy'); page.wait_for_timeout(100)
    val = page.input_value('#code')
    check('home: typing keeps value', val == 'autonomy', val)
    page.locator('#code').press('Enter'); page.wait_for_timeout(300)
    txt = page.inner_text('#dc-root')
    check('home: AUTONOMY clears Calculus', 'The Calculus of Choice' in txt and 'Read →' in txt.replace('READ →', 'Read →'), '')
    page.screenshot(path=OUT + 'index-code.png', full_page=True)

    # Record: public first, then a code
    page.goto(BASE + 'record.html'); page.wait_for_timeout(500)
    pub = page.inner_text('#dc-root')
    check('record: starts at Public', 'Public' in pub, '')
    check('record: no Proposed text visible', 'Proposed' not in pub, '')
    cards0 = page.locator('article, li').count()
    page.fill('#tlcode', 'contradiction'); page.locator('#tlcode').press('Enter'); page.wait_for_timeout(400)
    t = page.inner_text('#dc-root')
    check('record: code opens Limits', 'THE LIMITS OF CONSEQUENCE' in t.upper(), '')
    check('record: no story flag (stories are public)', 'story unlocked' not in t.lower() and 'stories unlocked' not in t.lower(), '')
    check('record: Mischri column at Limits', 'MISCHRI' in t.upper(), '')
    cards1 = page.locator('article, li').count()
    check('record: more entries after code', cards1 > cards0, '%d -> %d' % (cards0, cards1))
    page.screenshot(path=OUT + 'record-code.png')
    page.fill('#tlcode', 'synchronization'); page.locator('#tlcode').press('Enter'); page.wait_for_timeout(300)
    check('record: retired code refused', 'NO RECORD MATCHES' in page.inner_text('#dc-root').upper(), '')

    # Stories: all five public, no code
    page.goto(BASE + 'stories.html'); page.evaluate('localStorage.clear()'); page.reload(); page.wait_for_timeout(400)
    reads = page.locator('button:has-text("Read ·")').count()
    check('stories: only No. 1 open before signup', reads == 1 and page.locator('#nlemail').count() == 1 and page.locator('a:has-text("Newsletter gift")').count() == 4, '%d read buttons' % reads)
    page.fill('#stcode', 'wrong'); page.locator('#stcode').press('Enter'); page.wait_for_timeout(200)
    check('stories: wrong gift code refused', page.locator('text=doesn’t match').count() == 1 and page.locator('button:has-text("Read ·")').count() == 1, '')
    page.fill('#stcode', 'argosy'); page.locator('#stcode').press('Enter'); page.wait_for_timeout(300)
    check('stories: ARGOSY opens all five', page.locator('button:has-text("Read ·")').count() == 5, str(page.locator('button:has-text("Read ·")').count()))
    page.evaluate('localStorage.clear()'); page.goto(BASE + 'stories.html#argosy'); page.reload(); page.wait_for_timeout(500)
    check('stories: #argosy link opens all five', page.locator('button:has-text("Read ·")').count() == 5 and page.locator('text=Welcome aboard').count() >= 1, '')
    page.evaluate('localStorage.clear()'); page.goto(BASE + 'stories.html'); page.reload(); page.wait_for_timeout(300)
    page.locator('button:has-text("Read")').first.click(); page.wait_for_timeout(400)
    t = page.inner_text('#dc-root')
    check('stories: reader opens Ship in a Bottle', 'SHIP IN A BOTTLE' in t.upper() and len(t) > 5000, '%d chars' % len(t))
    em = page.locator('span[style*="italic"]').count()
    check('stories: italics present', em > 0, str(em))
    page.screenshot(path=OUT + 'stories-reader.png')

    # Versions: step to version 3 and side by side
    page.goto(BASE + 'versions.html'); page.wait_for_timeout(400)
    btns = page.locator('button')
    check('versions: has buttons', btns.count() > 3, str(btns.count()))
    page.locator('button:has-text("Side by side")').first.click(); page.wait_for_timeout(400)
    check('versions: side by side shows pointer', 'full readout' in page.inner_text('#dc-root').lower(), '')
    page.screenshot(path=OUT + 'versions-side.png')

    # Evolution: gate starts closed, then opens
    page.goto(BASE + 'evolution.html'); page.wait_for_timeout(400)
    before = page.inner_text('#dc-root')
    gate = page.locator('button').filter(has_text=__import__('re').compile('enter|open|show', __import__('re').I))
    check('evolution: gate button present', gate.count() > 0, str(gate.count()))
    if gate.count():
        gate.first.click(); page.wait_for_timeout(400)
        after = page.inner_text('#dc-root')
        check('evolution: gate opens more content', len(after) > len(before) + 500, '%d -> %d' % (len(before), len(after)))

    # Broadcast: run it for a few seconds
    page.goto(BASE + 'broadcast.html'); page.wait_for_timeout(400)
    if page.locator('button').count():
        page.locator('button').first.click()
        imgs = 0
        for _ in range(30):
            page.wait_for_timeout(500)
            imgs = max(imgs, page.locator('#dc-root img').count())
        broken = page.evaluate("[...document.images].filter(i => i.complete && i.naturalWidth===0).length")
        check('broadcast: no broken images', broken == 0, str(broken))
        check('broadcast: portraits render', imgs > 10, str(imgs))
        page.screenshot(path=OUT + 'broadcast-run.png')

    # Mobile widths
    m = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2).new_page()
    for f in ['index.html', 'record.html', 'stories.html', 'contact.html']:
        m.goto(BASE + f); m.wait_for_timeout(500)
        sw = m.evaluate('document.documentElement.scrollWidth')
        check('mobile ' + f + ' no sideways scroll', sw <= 392, 'scrollWidth %d' % sw)
        m.screenshot(path=OUT + 'm-' + f.replace('.html', '.png'))

    b.close()

for name, ok, d in results:
    print(('PASS ' if ok else 'FAIL ') + name + ('  [' + d + ']' if d else ''))
print('page errors:', len(errors)); [print('  ', e[:300]) for e in errors[:15]]
print('failed requests:', len(failed)); [print('  ', f[:200]) for f in sorted(set(failed))[:15]]
