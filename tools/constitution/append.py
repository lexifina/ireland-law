"""Recreate international/british-irish-agreement-1998/ (reference text named by Article 29.7 of the Constitution).

    python -X utf8 tools/constitution/append.py british-irish-agreement [--html FILE] [--out DIR]
    python -X utf8 tools/constitution/append.py article-28a [--en FILE --ga FILE]

article-28a: reads the Constitution as the eISB publishes it (English and Irish pages, fetched or given) and writes
bunreacht/article-28a.md and bunreacht/ga/airteagal-28a.md (Article 28A, inserted by the Twentieth Amendment of
the Constitution Act, 1999, signed 23 June 1999), in the format of the other Article files.

Reads the text of the Agreement between the Government of the United Kingdom of Great Britain and Northern
Ireland and the Government of Ireland (Belfast, 10 April 1998), with its Annex 1 (the agreement reached in the
multi-party negotiations) and Annex 2, from the CAIN web edition (fetched, or --html), and writes one Markdown
file per article / per section of Annex 1 plus README.md. The signature block follows the official print
(Stationery Office, 1998), which carries no signatories' names. Stdlib only.

The text was checked word by word against an OCR reading of the official print published by the Northern
Ireland Office on gov.uk (see README.md for the URL and sha256); paragraph numbers and bullets were excluded from
that comparison, and the lines the OCR missed or misread were read again at full resolution.
"""
import html, html.parser, os, re, sys, urllib.request

CAIN = 'https://cain.ulster.ac.uk/events/peace/docs/agreement.htm'
BLOCK = {'p', 'li', 'td', 'tr', 'h1', 'h2', 'h3', 'h4', 'br', 'center', 'div', 'ul', 'table', 'hr'}


class Blocks(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.cur, self.li, self.skip = [], [], False, 0

    def flush(self):
        t = re.sub(r'\s+', ' ', ''.join(self.cur)).strip()
        if t:
            self.out.append(('- ' if self.li else '') + t)
        self.cur, self.li = [], False

    def handle_starttag(self, tag, a):
        if tag in ('script', 'style'):
            self.skip += 1
        if tag in BLOCK:
            self.flush()
        if tag == 'li':
            self.li = True

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip -= 1
        if tag in BLOCK:
            self.flush()

    def handle_data(self, d):
        if not self.skip:
            self.cur.append(d)


def blocks(src):
    p = Blocks()
    p.feed(src)
    p.flush()
    return [b.replace('’', '’') for b in p.out]


SECTIONS = [  # (file, heading in source, title)
    ('annex-1-01-declaration-of-support.md', 'DECLARATION OF SUPPORT', 'Declaration of Support'),
    ('annex-1-02-constitutional-issues.md', 'CONSTITUTIONAL ISSUES', 'Constitutional Issues'),
    ('annex-1-03-strand-one.md', 'STRAND ONE', 'Strand One: Democratic Institutions in Northern Ireland'),
    ('annex-1-04-strand-two.md', 'STRAND TWO', 'Strand Two: North/South Ministerial Council'),
    ('annex-1-05-strand-three.md', 'STRAND THREE', 'Strand Three: British-Irish Council and British-Irish Intergovernmental Conference'),
    ('annex-1-06-rights-safeguards-and-equality-of-opportunity.md', 'RIGHTS, SAFEGUARDS AND EQUALITY OF OPPORTUNITY', 'Rights, Safeguards and Equality of Opportunity'),
    ('annex-1-07-decommissioning.md', 'DECOMMISSIONING', 'Decommissioning'),
    ('annex-1-08-security.md', 'SECURITY', 'Security'),
    ('annex-1-09-policing-and-justice.md', 'POLICING AND JUSTICE', 'Policing and Justice'),
    ('annex-1-10-prisoners.md', 'PRISONERS', 'Prisoners'),
    ('annex-1-11-validation-implementation-and-review.md', 'VALIDATION, IMPLEMENTATION AND REVIEW', 'Validation, Implementation and Review'),
    ('preamble.md', 'AGREEMENT BETWEEN THE GOVERNMENT OF', 'Preamble'),
    ('article-1.md', 'ARTICLE 1', 'Article 1'),
    ('article-2.md', 'ARTICLE 2', 'Article 2'),
    ('article-3.md', 'ARTICLE 3', 'Article 3'),
    ('article-4.md', 'ARTICLE 4', 'Article 4'),
    ('annex-1.md', 'ANNEX 1', 'Annex 1'),
    ('annex-2.md', 'ANNEX 2', 'Annex 2'),
]
SIGNATURE = ['For the Government of the United Kingdom of Great Britain and Northern Ireland',
             'For the Government of Ireland']


def split(bl):
    start = [i for i, b in enumerate(bl) if b == 'DECLARATION OF SUPPORT'][-1]
    bl = bl[start:]
    end = next(i for i, b in enumerate(bl) if b.startswith('CAIN') and i > 10)
    bl = bl[:end]
    idx, pos = [], 0
    for f, h, t in SECTIONS:
        pos = next(i for i in range(pos, len(bl)) if bl[i] == h)
        idx.append(pos)
    idx.append(len(bl))
    out = {}
    for (f, h, t), a, b in zip(SECTIONS, idx, idx[1:]):
        body = bl[a + 1:b] if f != 'preamble.md' else bl[a:b]
        if f == 'article-4.md':  # official print: no names in the signature block
            k = next(i for i, x in enumerate(body) if x.startswith('Done in two originals'))
            body = body[:k + 1] + SIGNATURE
        join = {'preamble.md': 4, 'annex-1.md': 2, 'annex-2.md': 3}.get(f)
        if join:  # title lines split by the page layout
            body = [' '.join(body[:join])] + body[join:]
        out[f] = (t, body)
    return out


def write(out, d):
    os.makedirs(d, exist_ok=True)
    for f, (t, body) in out.items():
        with open(os.path.join(d, f), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('# ' + t + '\n\n' + '\n\n'.join(body) + '\n')


EISB = {'en': 'https://www.irishstatutebook.ie/eli/cons/en/html', 'ga': 'https://www.irishstatutebook.ie/eli/cons/ga/html'}


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=90).read().decode('utf-8', 'replace')


def cons_articles(s, lang):
    """{path: text} for every Article of an eISB Constitution page (part headings dropped)."""
    s = s[s.find('<body'):]
    if 'name="index"' in s:
        s = s[:s.find('name="index"')]
    parts = re.split(r'<a name="(article\d+[a-zA-Z]?|part\d+|preamble)"[^>]*></a>', s)
    out = {}
    for i in range(1, len(parts), 2):
        key, chunk = parts[i], parts[i + 1]
        if not key.startswith('article'):
            continue
        ps = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', m.group(1)))).strip()
              for m in re.finditer(r'<p[^>]*>(.*?)</p>', chunk, re.S)]
        ps = [p for p in ps if p]
        num = key[7:].upper()
        if ps and re.fullmatch(r'(ARTICLE|AIRTEAGAL) ' + num, ps[0], re.I):
            ps = ps[1:]
        head = ('Article ' if lang == 'en' else 'Airteagal ') + num
        fn = 'bunreacht/' + ('article-' if lang == 'en' else 'ga/airteagal-') + num.lower() + '.md'
        out[fn] = head + '\n\n' + '\n\n'.join(ps) + '\n'
    return out


def article_28a(a):
    for lang in ('en', 'ga'):
        flag = '--' + lang
        src = open(a[a.index(flag) + 1], encoding='utf-8').read() if flag in a else fetch(EISB[lang])
        for fn, t in cons_articles(src, lang).items():
            if fn.endswith('-28a.md'):
                with open(fn, 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(t)


def main():
    a = sys.argv[1:]
    if a and a[0] == 'article-28a':
        return article_28a(a)
    if not a or a[0] != 'british-irish-agreement':
        sys.exit(__doc__)
    src = open(a[a.index('--html') + 1], encoding='utf-8', errors='replace').read() if '--html' in a else \
        urllib.request.urlopen(urllib.request.Request(CAIN, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read().decode('utf-8', 'replace')
    d = a[a.index('--out') + 1] if '--out' in a else 'international/british-irish-agreement-1998'
    write(split(blocks(src)), d)


if __name__ == '__main__':
    main()
