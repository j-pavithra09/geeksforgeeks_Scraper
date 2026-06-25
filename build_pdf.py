"""
STEP 2 — PDF Builder
====================
Reads links.json (produced by 1_collect_links.py), scrapes every URL,
and compiles everything into a single study-ready PDF.

Usage:
    python 2_build_pdf.py                    # reads links.json, outputs <title>.pdf
    python 2_build_pdf.py my_links.json      # use a custom json file
    python 2_build_pdf.py links.json out.pdf # custom json + custom output name
"""

import requests
from bs4 import BeautifulSoup
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 PageBreak, HRFlowable, Table, TableStyle)
from reportlab.lib.enums import TA_CENTER
import json, time, re, sys
from collections import defaultdict
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────

DELAY_SECONDS = 1.0   # polite crawl delay between pages

REQ_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Referer": "https://www.google.com/",
    "DNT": "1",
}

NOISE_PHRASES = [
    "Improve", "Article Tags", "Practice Tags", "Next Article", "Similar Reads",
    "Open In App", "Share your thoughts", "Like Article", "Save Article",
    "Report Issue", "GeeksforGeeks", "Login", "Sign Up", "Cookie", "Advertise",
    "Comment More info", "Suggest changes", "Please Login to comment",
    "We use cookies", "Last Updated", "min read", "Follow", "Courses", "Practice",
]

SESSION = requests.Session()
SESSION.headers.update(REQ_HEADERS)

# ── Scraper ───────────────────────────────────────────────────────────────────

def clean_text(text):
    text = re.sub(r'\s+', ' ', text).strip()
    for phrase in NOISE_PHRASES:
        text = text.replace(phrase, "")
    return text.strip()

def scrape_page(url):
    """Returns list of (tag, text) tuples from the article body."""
    try:
        resp = SESSION.get(url, timeout=20)
        if resp.status_code != 200:
            print(f" [HTTP {resp.status_code}]", end="")
            return []

        soup = BeautifulSoup(resp.text, 'html.parser')

        # Remove clutter
        for tag in soup(['script', 'style', 'nav', 'footer', 'aside',
                         'header', 'noscript', 'iframe', 'form', 'button']):
            tag.decompose()

        # Find main content container
        content = (
            soup.find('div', class_=re.compile(r'article[-_]body', re.I)) or
            soup.find('div', class_=re.compile(r'entry[-_]content', re.I)) or
            soup.find('div', class_=re.compile(r'post[-_]content', re.I)) or
            soup.find('article') or
            soup.find('main') or
            soup.body
        )
        if not content:
            return []

        blocks, seen = [], set()
        for el in content.find_all(
                ['h1','h2','h3','h4','p','li','pre','code'], recursive=True):
            txt = clean_text(el.get_text())
            if not txt or len(txt) < 5 or txt in seen:
                continue
            if any(kw in txt for kw in NOISE_PHRASES):
                continue
            seen.add(txt)
            blocks.append((el.name, txt))

        return blocks

    except Exception as e:
        print(f" [ERROR: {e}]", end="", file=sys.stderr)
        return []

# ── Styles ────────────────────────────────────────────────────────────────────
# All prefixed "Pdf" to avoid clashing with ReportLab built-ins:
# Normal, BodyText, Italic, Heading1-6, Title, Bullet, Definition,
# Code, UnorderedList, OrderedList

def build_styles():
    base   = getSampleStyleSheet()
    styles = {}

    def make(name, **kw):
        styles[name] = ParagraphStyle(name, parent=base['Normal'], **kw)

    make('PdfCover',
         fontSize=28, fontName='Helvetica-Bold',
         textColor=colors.HexColor('#1A237E'), alignment=TA_CENTER, leading=34)
    make('PdfCoverSub',
         fontSize=14, fontName='Helvetica',
         textColor=colors.HexColor('#555555'), alignment=TA_CENTER, leading=18)
    make('PdfCoverNote',
         fontSize=11, fontName='Helvetica',
         textColor=colors.HexColor('#888888'), alignment=TA_CENTER, leading=14)
    make('PdfTocTitle',
         fontSize=18, fontName='Helvetica-Bold',
         textColor=colors.HexColor('#1A237E'), spaceAfter=12, leading=24)
    make('PdfTocSection',
         fontSize=11, fontName='Helvetica-Bold',
         textColor=colors.HexColor('#1A237E'), leftIndent=0, spaceAfter=3, leading=14)
    make('PdfTocItem',
         fontSize=9.5, fontName='Helvetica',
         textColor=colors.HexColor('#444444'), leftIndent=15, spaceAfter=2, leading=13)
    make('PdfSecHeader',
         fontSize=18, fontName='Helvetica-Bold',
         textColor=colors.HexColor('#2E7D32'), spaceAfter=8, spaceBefore=6, leading=24)
    make('PdfTopicTitle',
         fontSize=14, fontName='Helvetica-Bold',
         textColor=colors.HexColor('#1A237E'), spaceAfter=6, spaceBefore=12, leading=18)
    make('PdfH2',
         fontSize=12, fontName='Helvetica-Bold',
         textColor=colors.HexColor('#333333'), spaceAfter=4, spaceBefore=8, leading=16)
    make('PdfH3',
         fontSize=11, fontName='Helvetica-Bold',
         textColor=colors.HexColor('#555555'), spaceAfter=3, spaceBefore=6, leading=14)
    make('PdfBody',
         fontSize=10.5, fontName='Helvetica',
         textColor=colors.HexColor('#222222'), spaceAfter=5, spaceBefore=2, leading=16)
    make('PdfBullet',
         fontSize=10.5, fontName='Helvetica',
         textColor=colors.HexColor('#222222'), leftIndent=14, spaceAfter=3, leading=15)
    make('PdfCode',
         fontSize=8.5, fontName='Courier',
         textColor=colors.HexColor('#1A1A2E'), backColor=colors.HexColor('#F5F5F5'),
         leftIndent=10, rightIndent=10, spaceAfter=5, spaceBefore=3,
         leading=12, borderPadding=5)
    return styles

# ── Cover ─────────────────────────────────────────────────────────────────────

def build_cover(s, title, source_url, sections):
    out = []
    out.append(Spacer(1, 3*cm))
    out.append(Paragraph(title, s['PdfCover']))
    out.append(Spacer(1, 0.4*cm))
    out.append(HRFlowable(width="80%", thickness=2,
                           color=colors.HexColor('#2E7D32'), hAlign='CENTER'))
    out.append(Spacer(1, 0.4*cm))
    out.append(Paragraph("Complete Offline Study Guide", s['PdfCoverSub']))
    out.append(Spacer(1, 0.2*cm))
    out.append(Paragraph(f"Source: {source_url}", s['PdfCoverNote']))
    out.append(Spacer(1, 2*cm))

    total_links = sum(len(v) for v in sections.values())
    data = [['Section', 'Topics']]
    for sec, links in sections.items():
        data.append([sec[:55], str(len(links))])
    data.append(['TOTAL', str(total_links)])

    col_w = [11*cm, 3*cm]
    t = Table(data, colWidths=col_w)
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,  0), (-1,  0), colors.HexColor('#1A237E')),
        ('TEXTCOLOR',     (0,  0), (-1,  0), colors.white),
        ('FONTNAME',      (0,  0), (-1,  0), 'Helvetica-Bold'),
        ('BACKGROUND',    (0, -1), (-1, -1), colors.HexColor('#E8EAF6')),
        ('FONTNAME',      (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE',      (0,  0), (-1, -1), 10),
        ('ROWBACKGROUNDS',(0,  1), (-1, -2), [colors.HexColor('#F5F5F5'), colors.white]),
        ('GRID',          (0,  0), (-1, -1), 0.4, colors.HexColor('#DDDDDD')),
        ('ALIGN',         (1,  0), ( 1, -1), 'CENTER'),
        ('VALIGN',        (0,  0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING',    (0,  0), (-1, -1), 6),
        ('BOTTOMPADDING', (0,  0), (-1, -1), 6),
        ('LEFTPADDING',   (0,  0), (-1, -1), 10),
    ]))
    out.append(t)
    out.append(PageBreak())
    return out

# ── TOC ───────────────────────────────────────────────────────────────────────

def build_toc(s, sections):
    out = []
    out.append(Paragraph("Table of Contents", s['PdfTocTitle']))
    out.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#DDDDDD')))
    out.append(Spacer(1, 0.3*cm))
    for sec, links in sections.items():
        out.append(Paragraph(f"• {sec}", s['PdfTocSection']))
        for item in links:
            out.append(Paragraph(f"   — {item['title']}", s['PdfTocItem']))
    out.append(PageBreak())
    return out

# ── Content ───────────────────────────────────────────────────────────────────

def render_blocks(story, s, blocks, fallback_url):
    if not blocks:
        story.append(Paragraph(
            f"Content unavailable offline. Visit: {fallback_url}", s['PdfBody']))
        return
    for tag, text in blocks:
        if tag == 'h1':
            continue
        elif tag == 'h2':
            story.append(Paragraph(text, s['PdfH2']))
        elif tag in ('h3', 'h4'):
            story.append(Paragraph(text, s['PdfH3']))
        elif tag in ('pre', 'code'):
            safe = (text.replace('&', '&amp;')
                        .replace('<', '&lt;')
                        .replace('>', '&gt;'))
            story.append(Paragraph(safe, s['PdfCode']))
        elif tag == 'li':
            story.append(Paragraph(f"• {text}", s['PdfBullet']))
        else:
            story.append(Paragraph(text, s['PdfBody']))

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    # Parse args
    args       = sys.argv[1:]
    links_file = args[0] if len(args) >= 1 else "links.json"
    out_file   = args[1] if len(args) >= 2 else None

    if not Path(links_file).exists():
        print(f"ERROR: {links_file} not found.")
        print("Run step 1 first:  python 1_collect_links.py <url>")
        sys.exit(1)

    with open(links_file, encoding="utf-8") as f:
        data = json.load(f)

    title      = data.get("title", "Tutorial")
    source_url = data.get("source_url", "")
    links      = data.get("links", [])

    if not links:
        print("ERROR: links.json contains no links. Re-run step 1.")
        sys.exit(1)

    # Group by section (preserving order)
    sections = defaultdict(list)
    for item in links:
        sections[item["section"]].append(item)

    if not out_file:
        safe = re.sub(r'[^\w\s-]', '', title).strip().replace(' ', '_')[:50]
        out_file = f"{safe}.pdf"

    print(f"Title   : {title}")
    print(f"Sections: {len(sections)}")
    print(f"Links   : {len(links)}")
    print(f"Output  : {out_file}")
    print()

    s     = build_styles()
    story = []

    story.extend(build_cover(s, title, source_url, sections))
    story.extend(build_toc(s, sections))

    total = len(links)
    done  = 0

    for sec_name, items in sections.items():
        story.append(Paragraph(sec_name, s['PdfSecHeader']))
        story.append(HRFlowable(width="100%", thickness=1.5,
                                 color=colors.HexColor('#2E7D32')))
        story.append(Spacer(1, 0.4*cm))

        for item in items:
            done += 1
            print(f"[{done:03d}/{total}] {item['title'][:65]}...", end=" ", flush=True)

            story.append(Paragraph(item['title'], s['PdfTopicTitle']))
            story.append(HRFlowable(width="100%", thickness=0.5,
                                     color=colors.HexColor('#CCCCCC')))
            story.append(Spacer(1, 0.15*cm))

            blocks = scrape_page(item['url'])
            render_blocks(story, s, blocks, item['url'])
            print("done")

            story.append(Spacer(1, 0.5*cm))
            time.sleep(DELAY_SECONDS)

        story.append(PageBreak())

    print(f"\nBuilding PDF...")
    doc = SimpleDocTemplate(
        out_file, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2.5*cm, bottomMargin=2*cm,
        title=title,
    )
    doc.build(story)

    print(f"\n✓ Saved: {out_file}")
    print(f"  OneNote tip: Insert > File Printout > select {out_file}")

if __name__ == "__main__":
    main()