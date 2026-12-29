#!/usr/bin/env python3
"""Build the static site for thearchitectureofcertainty.com from the canvas pages.

Usage: python3 build.py <canvas project folder> <output folder>
Each <Name>.dc.html becomes a plain page: its markup is parsed into a tree (DC_TREE),
its Component class is kept as is, and dc.js renders it in the browser.
Public defaults: Record and Stories open at Public clearance, Proposed entries are hidden,
and the 2012 spoiler gate on the evolution page starts closed.
"""
import html, json, os, re, shutil, sys
from html.parser import HTMLParser

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
DOMAIN = 'thearchitectureofcertainty.com'

PAGES = {  # canvas file -> (output file, description)
    'Home.dc.html': ('index.html', 'A five-book political science fiction series by Amelia E. Porter. Read, play, and explore the Historical Record.'),
    'Record.dc.html': ('record.html', 'The Historical Record: primary sources from Geneva, the Covenant and beyond, unlocked book by book.'),
    'Stories.dc.html': ('stories.html', 'The Argosy Stories: five companion stories from the DSV-714 Argosy. The first is free to read; the rest are a gift for newsletter readers.'),
    'Main.dc.html': ('evolution.html', 'How this story was made: from a 2012 draft to The Architecture of Certainty.'),
    'Process.dc.html': ('process.html', 'From prompt to page: the first chapter, from outline to engine draft to the book.'),
    'Versions.dc.html': ('versions.html', 'The three versions of the first chapter, side by side.'),
    'Broadcast.dc.html': ('broadcast.html', 'The broadcast.'),
    'Contact.dc.html': ('contact.html', 'Contact Amelia E. Porter.'),
}
PUBLIC_PROPS = {
    'Record.dc.html': {'previewClearance': 0, 'showDrafts': False},
    'Stories.dc.html': {'previewGift': False},
    'Main.dc.html': {'startOpen': False},
}
HOME_BUTTON = (
    '<a href="index.html" class="aoc-home" aria-label="Back to the home page">&#8592; Home</a>\n'
    '<style>.aoc-home{position:fixed;right:20px;bottom:20px;z-index:50;display:inline-block;'
    'padding:12px 18px;background:#161412;color:#F3DEC1;text-decoration:none;'
    "font-family:Archivo,'Helvetica Neue',Arial,sans-serif;font-weight:800;font-size:13px;"
    'letter-spacing:.14em;text-transform:uppercase;box-shadow:3px 3px 0 #D9431E}'
    '.aoc-home:hover{background:#8F2C0E;color:#F3DEC1}'
    '.aoc-home:focus-visible{outline:3px solid #2F6B6E;outline-offset:3px}'
    '@media (max-width:600px){.aoc-home{right:12px;bottom:12px;padding:10px 14px;font-size:12px}}'
    '@media print{.aoc-home{display:none}}</style>'
)
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
assets = json.load(open(os.path.join(HERE, 'assets.json')))


def asset_path(m):
    i = m.group(1)
    ext = '.jpg' if assets[i][0] == 'image/jpeg' else '.png'
    return 'assets/' + i + ext


def rewrite(text):
    text = re.sub(r'/_blob/([0-9a-f]{32})', asset_path, text)
    for src, (dst, _) in PAGES.items():
        text = text.replace(src, dst)
    return text


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = []
        self.stack = [('#root', self.root)]

    def _node(self, tag, attrs):
        return [tag, {k: (v if v is not None else '') for k, v in attrs}, []]

    def handle_starttag(self, tag, attrs):
        node = self._node(tag, attrs)
        self.stack[-1][1].append(node)
        if tag not in VOID:
            self.stack.append((tag, node[2]))

    def handle_startendtag(self, tag, attrs):
        self.stack[-1][1].append(self._node(tag, attrs))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        for depth in range(len(self.stack) - 1, 0, -1):
            if self.stack[depth][0] == tag:
                if depth != len(self.stack) - 1:
                    print('  note: </%s> closed %d open element(s)' % (tag, len(self.stack) - 1 - depth))
                del self.stack[depth:]
                return
        print('  note: stray </%s> ignored' % tag)

    def handle_data(self, data):
        self.stack[-1][1].append(data)


def strip_drafts(code):
    """Replace entries() with only the adopted entries, minus internal fields (draft, source)."""
    import subprocess
    i = code.index('  entries() {')
    j = code.index('  renderVals() {')
    js = ("global.DCLogic=class{constructor(p){this.props=p||{};this.state={}}};" + code +
          ";const e=new Component({}).entries().filter(x=>!x.draft).map(x=>{const y={...x};delete y.source;delete y.draft;return y;});"
          "process.stdout.write(JSON.stringify(e));")
    out = subprocess.run(['node', '-'], input=js, capture_output=True, text=True, check=True).stdout
    kept = json.loads(out)
    print('  record: kept %d adopted entries' % len(kept))
    return code[:i] + '  entries() {\n    return ' + json.dumps(kept, ensure_ascii=False) + ';\n  }\n' + code[j:]


def build_page(name):
    out_name, desc = PAGES[name]
    s = open(os.path.join(SRC, name), encoding='utf-8').read()
    title = html.unescape(re.search(r'<title>(.*?)</title>', s, re.S).group(1)).strip()
    helmet = re.search(r'<helmet>(.*?)</helmet>', s, re.S).group(1).strip()
    xdc = re.search(r'<x-dc>(.*?)</x-dc>', s, re.S).group(1)
    body = xdc.replace(re.search(r'<helmet>.*?</helmet>', xdc, re.S).group(0), '')
    body = re.sub(r'<!--.*?-->', '', body, flags=re.S)
    m = re.search(r"<script type=\"text/x-dc\"[^>]*?data-props='([^']*)'[^>]*>(.*?)</script>", s, re.S)
    if not m:
        m2 = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', s, re.S)
        props_decl, code = {}, m2.group(1)
    else:
        props_decl, code = json.loads(html.unescape(m.group(1))), m.group(2)
    props = {k: v.get('default') for k, v in props_decl.items() if not k.startswith('$') and isinstance(v, dict)}
    props.update(PUBLIC_PROPS.get(name, {}))

    t = Tree()
    t.feed(rewrite(body))
    t.close()
    if len(t.stack) != 1:
        raise SystemExit(name + ': unclosed elements')
    tree = json.dumps(t.root, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    if name == 'Record.dc.html':
        code = strip_drafts(code)
    code = rewrite(code).replace('</script', '<\\/script')
    url = 'https://' + DOMAIN + '/' + ('' if out_name == 'index.html' else out_name)
    home_button = '' if out_name == 'index.html' else HOME_BUTTON
    page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<link rel="canonical" href="{url}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
{rewrite(helmet)}
</head>
<body>
<div id="dc-root"></div>
{home_button}
<noscript><p style="font-family: Georgia, serif; padding: 32px;">This site needs JavaScript to show the books, the Record and the stories.</p></noscript>
<script src="dc.js"></script>
<script>window.DC_TREE = {tree};</script>
<script>
{code.strip()}
DC.mount(Component, {json.dumps(props)});
</script>
</body>
</html>
'''
    open(os.path.join(OUT, out_name), 'w', encoding='utf-8').write(page)
    return out_name, len(page)


def main():
    shutil.rmtree(os.path.join(OUT, 'assets'), ignore_errors=True)
    os.makedirs(os.path.join(OUT, 'assets'))
    shutil.copy(os.path.join(HERE, 'dc.js'), os.path.join(OUT, 'dc.js'))
    used = set()
    for name in PAGES:
        if not os.path.exists(os.path.join(SRC, name)):
            raise SystemExit('missing ' + name)
        used |= set(re.findall(r'/_blob/([0-9a-f]{32})', open(os.path.join(SRC, name), encoding='utf-8').read()))
        print('%-18s -> %-16s %7d bytes' % ((name,) + build_page(name)))
    for i in sorted(used):
        ext = '.jpg' if assets[i][0] == 'image/jpeg' else '.png'
        shutil.copy(os.path.join(HERE, 'assets', i + ext), os.path.join(OUT, 'assets', i + ext))
    for f in ('favicon.svg', 'CNAME', '404.html', 'README.md', '.nojekyll'):
        if os.path.exists(os.path.join(HERE, 'static', f)):
            shutil.copy(os.path.join(HERE, 'static', f), os.path.join(OUT, f))
    print(len(used), 'images')


main()
