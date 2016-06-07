"""Recreate international/british-irish-agreement-1998/ (reference text named by Article 29.7 of the Constitution).

    python -X utf8 tools/constitution/append.py british-irish-agreement [--html FILE] [--out DIR]
    python -X utf8 tools/constitution/append.py article-28a [--en FILE --ga FILE]
    python -X utf8 tools/constitution/append.py eu-treaties [--src DIR]

article-28a: reads the Constitution as the eISB publishes it (English and Irish pages, fetched or given) and writes
bunreacht/article-28a.md and bunreacht/ga/airteagal-28a.md (Article 28A, inserted by the Twentieth Amendment of
the Constitution Act, 1999, signed 23 June 1999), in the format of the other Article files.

eu-treaties: writes international/<instrument>/ (English) and its ga/ (Irish) for the EU texts named in Article
29.4 -- the consolidated Treaty on European Union, Treaty on the Functioning of the European Union, Protocols No 19
and No 21, and the Euratom Treaty (OJ C 202 and C 203 of 7 June 2016) -- from the Publications Office's Cellar
XHTML items (fetched, or --src DIR holding <CELEX with / as _>_<en|ga>.xhtml), one file per article.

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


MARK = re.compile(r'(\(?[0-9a-zivx]{1,5}[).]|[—–•-])')


class Paras(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items, self.cls, self.buf, self.depth, self.skip = [], None, [], 0, 0
    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == 'p' and self.cls is None:
            self.cls, self.buf = a.get('class', ''), []
        elif tag == 'br' and self.cls is not None:
            self.buf.append(' ')
    def handle_endtag(self, tag):
        if tag == 'p' and self.cls is not None:
            t = re.sub(r'\s+', ' ', ''.join(self.buf).replace('\xa0', ' ')).strip()
            self.items.append((self.cls, t)); self.cls = None
    def handle_data(self, d):
        if self.cls is not None:
            self.buf.append(d)

def eu_items(s):
    p = Paras(); p.feed(s[s.find('<body'):]); return p.items

def eu_split(s, lang, protocol=False):
    it = eu_items(s)
    ti = [i for i, (c, t) in enumerate(it) if c == 'doc-ti']
    end = len(it) if protocol else ti[1]
    title = ' '.join(t for c, t in it[:ti[0] + (2 if protocol else 1)] if c == 'doc-ti')
    word = 'Article' if lang == 'en' else 'Airteagal'
    out, cur, pend = {}, None, ''
    pre, started, notes = [], False, []
    for c, t in it[(ti[1] + 1 if protocol else ti[0] + 1):end]:
        if not t or c in ('hd-date', 'hd-lg', 'hd-oj', 'hd-ti', 'doc-end', 'no-doc-c'):
            continue
        if c == 'note':
            notes.append(t); continue
        if not started and c in ('ti-tbl', 'tbl-num') and not pre:
            continue
        if not started and c == 'ti-tbl':
            pre.append(t); continue
        if c == 'ti-art':
            m = re.fullmatch(word[:-2] + r'\w* (\d+[a-z]?)(?: (?:and|to|agus|go|go dtí|-) (?:Airteagal )?(\d+[a-z]?))?(?: \(\*?\d+\))?', t)
            assert m, t
            cur = '-'.join(x for x in m.groups() if x); assert cur not in out, t
            out[cur] = [t, []]; pend = ''; started = True; continue
        if c in ('ti-section-1', 'ti-section-2', 'ti-grseq-1', 'doc-ti'):
            if not started: pre.append(t)
            cur = None; continue
        if c == 'tbl-num' or (started and MARK.fullmatch(t)):
            pend = (pend + ' ' + t).strip(); continue
        line = (pend + ' ' + t).strip() if pend else t; pend = ''
        if not started: pre.append(line)
        elif cur is None: raise ValueError('text outside an article: ' + line[:60])
        else: out[cur][1].append(line)
    assert not pend
    return title, pre, out, notes


# ---- EU treaties named in Article 29.4 (consolidated versions, Publications Office Cellar) ----
CELLAR = 'http://publications.europa.eu/resource/cellar/'
EU = [  # folder, celex, title (en), cellar items en/ga, protocol?, provision
    ('treaty-on-european-union', '12016M/TXT', 'Treaty on European Union (consolidated version)',
     '2021d50a-3468-11e6-969e-01aa75ed71a1.0005.01/DOC_1', '2021d50a-3468-11e6-969e-01aa75ed71a1.0007.02/DOC_1', False,
     'Article 29.4.5° to 29.4.9° (and 29.4.6° to 29.4.8° on the Treaty of Lisbon amending it)'),
    ('treaty-on-the-functioning-of-the-european-union', '12016E/TXT', 'Treaty on the Functioning of the European Union (consolidated version)',
     'f1bcba61-0d85-4e7f-b41e-a72c42eb5c49.0005.01/DOC_1', 'f1bcba61-0d85-4e7f-b41e-a72c42eb5c49.0007.02/DOC_1', False,
     'Article 29.4.6° and 29.4.7° (Articles 82, 83 and 86, Title V of Part Three)'),
    ('protocol-19-schengen-acquis', '12016E/PRO/19', 'Protocol (No 19) on the Schengen acquis integrated into the framework of the European Union',
     '57ec5841-f687-496c-9776-ec4acaf1f58a.0005.01/DOC_1', '57ec5841-f687-496c-9776-ec4acaf1f58a.0007.01/DOC_1', True,
     'Article 29.4.7° ii'),
    ('protocol-21-area-of-freedom-security-and-justice', '12016E/PRO/21', 'Protocol (No 21) on the position of the United Kingdom and Ireland in respect of the area of freedom, security and justice',
     '87eb41c5-a190-4a93-a323-76cc2f584d07.0005.01/DOC_1', '87eb41c5-a190-4a93-a323-76cc2f584d07.0007.01/DOC_1', True,
     'Article 29.4.7° iii'),
    ('euratom-treaty', '12016A/TXT', 'Treaty establishing the European Atomic Energy Community (consolidated version)',
     'ea956f64-2c70-11e6-b497-01aa75ed71a1.0006.03/DOC_1', 'ea956f64-2c70-11e6-b497-01aa75ed71a1.0010.03/DOC_1', False,
     'Article 29.4.3° and 29.4.6°'),
]


def eu_files(s, lang, protocol):
    """{relative path: text} for one language of one instrument."""
    title, pre, out, notes = eu_split(s, lang, protocol)
    sub = '' if lang == 'en' else 'ga/'
    word = 'article-' if lang == 'en' else 'airteagal-'
    files = {}
    head = 'Preamble' if lang == 'en' else 'Brollach'
    if pre and pre[0].upper() in ('PREAMBLE', 'BROLLACH'):
        pre = pre[1:]
    if pre:
        files[sub + 'preamble.md'] = '# ' + head + '\n\n' + '\n\n'.join(pre) + '\n'
    for k, (h, body) in out.items():
        h = re.sub(r' \(\*?\d+\)$', '', h)
        files[sub + word + k + '.md'] = '# ' + h + '\n\n' + '\n\n'.join(body) + '\n'
    if notes:
        files[sub + 'notes.md'] = '# ' + ('Notes' if lang == 'en' else 'Nótaí') + '\n\n' + '\n\n'.join(notes) + '\n'
    return title, files


def eu_treaties(a):
    """Write international/<folder>/ for each instrument of EU (English, ga/ Irish) from Cellar or --src DIR."""
    import hashlib
    srcdir = a[a.index('--src') + 1] if '--src' in a else None
    for folder, celex, name, ien, iga, prot, prov in EU:
        d = os.path.join('international', folder)
        rows, shas, titles = [], [], {}
        for lang, item in (('en', ien), ('ga', iga)):
            if srcdir:
                b = open(os.path.join(srcdir, celex.replace('/', '_') + '_' + lang + '.xhtml'), 'rb').read()
            else:
                b = urllib.request.urlopen(urllib.request.Request(CELLAR + item, headers={'User-Agent': 'Mozilla/5.0'}), timeout=180).read()
            shas.append((CELLAR + item, hashlib.sha256(b).hexdigest()))
            titles[lang], files = eu_files(b.decode('utf-8'), lang, prot)
            for f, t in files.items():
                os.makedirs(os.path.dirname(os.path.join(d, f)) or d, exist_ok=True)
                with open(os.path.join(d, f), 'w', encoding='utf-8', newline='\n') as fh:
                    fh.write(t)
            rows.append(files)
        en, ga = rows
        n = sum(1 for f in en if f.startswith('article-'))
        table = ['| English | Irish |', '| --- | --- |']
        for f in en:
            g = 'ga/' + f.replace('article-', 'airteagal-')
            table.append('| [%s](%s) | %s |' % (f, f, '[%s](%s)' % (g, g) if g in ga else ''))
        readme = ['# ' + name, '',
                  titles['en'] + ' / ' + titles['ga'], '',
                  'Adopted by the Member States of the European Union. The text is the consolidated version published by the '
                  'Publications Office of the European Union in the Official Journal of 7 June 2016 (OJ C %s), CELEX %s, '
                  'in English and in Irish (ga/), one file per article.' % ('203' if celex.startswith('12016A') else '202', celex), '',
                  'This is a reference text named by the Constitution (%s). It is not itself an Act of the Oireachtas.' % prov, '',
                  'Article headings carry the source\'s own wording; footnote references such as "(2)" are kept in the text and the '
                  'footnotes of this part of the consolidated version are in notes.md. Title and chapter headings are not repeated '
                  'in the article files.', '',
                  'Source (Publications Office, Cellar):', '']
        readme += ['- <%s> sha256 %s' % s for s in shas]
        readme += ['', '%d articles (or groups of repealed articles) in each language.' % n, ''] + table
        with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(readme) + '\n')


def main():
    a = sys.argv[1:]
    if a and a[0] == 'eu-treaties':
        return eu_treaties(a)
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
