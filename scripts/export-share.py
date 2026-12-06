"""Generate the link-preview cards and their landing pages.

Chat apps, social networks and messengers build their preview from the Open Graph tags of
the URL that is shared, and none of them run JavaScript. The site renders articles on the
client, so a viewer URL alone has no per-article tags to read. For every article this script
writes `s/<slug>/index.html`: a page carrying that article's tags, an image, and a redirect
to the viewer. `assets/share/<slug>.png` is the card itself, drawn from the site's own
colours and the two triangles in figs/piece.png.

Run it after export-articles.py and export-experiments.py; publish.py does that.
"""

import html
import json
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


SITE = 'https://www.assassinlike.top'
WIDTH, HEIGHT = 1200, 630
PAD = 72
FONT_DIR = Path('C:/Windows/Fonts')
SANS = FONT_DIR / 'msyh.ttc'
SANS_BOLD = FONT_DIR / 'msyhbd.ttc'

BG_TOP = (7, 9, 18)
BG_BOTTOM = (11, 15, 29)
ACCENT = (183, 156, 255)
ACCENT_2 = (111, 214, 201)
TEXT = (236, 236, 247)
MUTED = (168, 173, 197)
FAINT = (118, 124, 152)

CATEGORY_LABELS = {
    'invisible': '学习积累',
    'minors': 'AI/ML/CS 之外',
    'tech': '技术杂记',
    'experience': '项目经历',
}
# The card is a wide banner, so no line may run past this many characters of Chinese text.
MAX_TITLE_CHARS = 46


def font(size, bold=False):
    return ImageFont.truetype(str(SANS_BOLD if bold else SANS), size)


def vertical_gradient(size):
    mask = Image.linear_gradient('L').resize(size)
    return ImageOps.colorize(mask, black=BG_TOP, white=BG_BOTTOM).convert('RGBA')


def glow(canvas, center, radius, colour, strength):
    x, y = center
    rx, ry = radius
    mask = ImageOps.invert(Image.radial_gradient('L')).resize((rx * 2, ry * 2), Image.LANCZOS)
    mask = mask.filter(ImageFilter.GaussianBlur(24))
    layer = Image.new('RGBA', (rx * 2, ry * 2), colour + (0,))
    layer.putalpha(mask.point(lambda value: int(value * strength)))
    canvas.alpha_composite(layer, (x - rx, y - ry))


def grid(canvas, step=36, alpha=10):
    draw = ImageDraw.Draw(canvas)
    for x in range(0, WIDTH, step):
        draw.line([(x, 0), (x, HEIGHT)], fill=(255, 255, 255, alpha))
    for y in range(0, HEIGHT, step):
        draw.line([(0, y), (WIDTH, y)], fill=(255, 255, 255, alpha))


def triangles(canvas, mark, height, position, opacity=1.0):
    """The two-piece mark from figs/piece.png, scaled and placed with its alpha respected."""
    mark = mark.copy()
    scale = height / mark.height
    mark = mark.resize((int(mark.width * scale), height), Image.LANCZOS)
    if opacity < 1:
        alpha = mark.getchannel('A').point(lambda value: int(value * opacity))
        mark.putalpha(alpha)
    canvas.alpha_composite(mark, position)


def wrap(text, face, width):
    """Greedy wrap that keeps Latin words whole and may break Chinese anywhere."""
    units = re.findall(r'[A-Za-z0-9][A-Za-z0-9\-_./+]*|[ \t]+|.', text)
    lines, line = [], ''
    for unit in units:
        candidate = line + unit
        if face.getlength(candidate) <= width or not line.strip():
            line = candidate
            continue
        lines.append(line.rstrip())
        line = unit.lstrip()
    if line.strip():
        lines.append(line.rstrip())
    return lines


def fitted_title(text, width, start=68, floor=38, max_lines=3):
    text = ' '.join(str(text).split())
    for size in range(start, floor - 2, -2):
        face = font(size, bold=True)
        lines = wrap(text, face, width)
        if len(lines) <= max_lines and all(face.getlength(line) <= width for line in lines):
            return face, lines
    face = font(floor, bold=True)
    lines = wrap(text, face, width)[:max_lines]
    if len(lines) == max_lines:
        last = lines[-1]
        while last and face.getlength(last + '…') > width:
            last = last[:-1]
        lines[-1] = last.rstrip() + '…'
    return face, lines


def compose(mark, eyebrow, title, subtitle, meta, hero=False):
    """One card. The home card puts the two triangles on the right; article cards use them
    as a small mark so the title keeps the full width."""
    canvas = vertical_gradient((WIDTH, HEIGHT))
    glow(canvas, (150, -40), (620, 420), ACCENT, 0.20)
    glow(canvas, (1150, HEIGHT + 60), (560, 380), ACCENT_2, 0.10)
    grid(canvas)

    if hero:
        triangles(canvas, mark, 430, (WIDTH - PAD - 420, HEIGHT - PAD - 380), 0.95)
        text_width = 660
        title_start = 92
    else:
        triangles(canvas, mark, 128, (WIDTH - PAD - 128, PAD - 4), 1.0)
        text_width = WIDTH - PAD * 2
        title_start = 66

    draw = ImageDraw.Draw(canvas)
    if eyebrow:
        face = font(27, bold=True)
        draw.text((PAD, PAD), eyebrow, font=face, fill=ACCENT)
        rule_y = PAD + face.size + 26
        draw.line([(PAD, rule_y), (PAD + 54, rule_y)], fill=ACCENT + (200,), width=3)

    face, lines = fitted_title(title, text_width, start=title_start)
    line_height = int(face.size * 1.34)
    y = PAD + (96 if eyebrow else 8)
    for line in lines:
        draw.text((PAD, y), line, font=face, fill=TEXT)
        y += line_height

    if subtitle:
        sub = font(27)
        y += 14
        lines = wrap(subtitle, sub, text_width)
        if len(lines) > 2:
            lines = lines[:2]
            while lines[1] and sub.getlength(lines[1] + '…') > text_width:
                lines[1] = lines[1][:-1]
            lines[1] = lines[1].rstrip() + '…'
        for line in lines:
            draw.text((PAD, y), line, font=sub, fill=MUTED)
            y += int(sub.size * 1.5)

    foot = font(24)
    baseline = HEIGHT - PAD - foot.size
    draw.text((PAD, baseline), 'assassinlike', font=foot, fill=ACCENT)
    if meta:
        offset = PAD + foot.getlength('assassinlike') + 18
        draw.text((offset, baseline), f'· {meta}', font=foot, fill=FAINT)
    url = 'www.assassinlike.top'
    draw.text((WIDTH - PAD - foot.getlength(url), baseline), url, font=foot, fill=FAINT)
    return canvas.convert('RGB')


def first_prose(markdown, limit=110):
    body = re.sub(r'^#\s+.+$', '', markdown, count=1, flags=re.M)
    for block in re.split(r'\n\s*\n', body):
        text = block.strip()
        if not text or text.startswith(('```', '<', '|', '>', '-', '*', '!', '#', '$')):
            continue
        text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
        text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
        text = re.sub(r'[`*_~]', '', text).replace('\n', ' ')
        text = ' '.join(text.split())
        if len(text) >= 20:
            return text[:limit] + ('…' if len(text) > limit else '')
    return ''


LANDING = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} | assassinlike</title>
  <meta name="description" content="{description}">
  <meta property="og:type" content="{kind}">
  <meta property="og:site_name" content="assassinlike">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{share_url}">
  <meta property="og:image" content="{image_url}">
  <meta property="og:image:width" content="{width}">
  <meta property="og:image:height" content="{height}">
  <meta property="og:image:alt" content="{title}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{title}">
  <meta name="twitter:description" content="{description}">
  <meta name="twitter:image" content="{image_url}">
  <link rel="canonical" href="{target}">
  <script>location.replace({target_json} + location.hash);</script>
</head>
<body style="margin:0;background:#0d1020;color:#ececf7;font-family:system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif">
  <a href="{target}" style="display:block;max-width:1200px;margin:0 auto;text-decoration:none;color:inherit">
    <img src="{image_url}" alt="{title}" style="display:block;width:100%;height:auto">
    <p style="padding:24px;font-size:18px">{title} →</p>
  </a>
</body>
</html>
"""


def write_if_changed(path, data):
    payload = data if isinstance(data, bytes) else data.encode('utf-8')
    if path.exists() and path.read_bytes() == payload:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return True


def landing(target, title, description, share_url, image_url, kind='article'):
    return LANDING.format(
        title=html.escape(title, quote=True),
        description=html.escape(description, quote=True),
        kind=kind,
        share_url=share_url,
        image_url=image_url,
        target=html.escape(target, quote=True),
        target_json=json.dumps(target),
        width=WIDTH,
        height=HEIGHT,
    ).encode('utf-8')


def article_cards(site):
    catalog_path = site / 'assets/articles/catalog.js'
    if not catalog_path.exists():
        return []
    text = catalog_path.read_text(encoding='utf-8')
    return json.loads(text[text.index('=') + 1:].rstrip().rstrip(';'))


def experiment_docs(site):
    path = site / 'assets/experiments/index.json'
    if not path.exists():
        return []
    projects = json.loads(path.read_text(encoding='utf-8')).get('projects', [])
    docs = []
    for project in projects:
        for doc in project.get('docs', []):
            docs.append({
                'slug': 'exp-' + project['id'] + '-' + doc['id'],
                'title': f"{project['title']} · {doc['title']}",
                'eyebrow': '实验记录',
                'meta': '实验复盘',
                'target': f"/viewer.html?experiment={project['id']}&doc={doc['id']}",
                'description': project.get('summary', ''),
            })
    return docs


def export(site):
    site = site.resolve()
    cards = site / 'assets/share'
    pages = site / 'share'
    written = 0

    mark = Image.open(site / 'figs/piece.png').convert('RGBA')
    home_image = compose(mark, 'assassinlike.top', 'Yihe Zang',
                         'Research intern at T-STAR Lab, Tsinghua University',
                         'Post-training · RL · unlearning', hero=True)
    written += write_if_changed(cards / 'home.png', _png_bytes(home_image))

    entries = []
    for doc in article_cards(site):
        published = site / 'assets/articles' / Path(doc['path']).relative_to('everlasting')
        summary = first_prose(published.read_text(encoding='utf-8-sig')) if published.exists() else ''
        label = CATEGORY_LABELS.get(doc['category'], '')
        date = doc.get('publishedAt', '')
        entries.append({
            'slug': doc['share'],
            'title': doc['title'],
            'eyebrow': label,
            'meta': ' · '.join(part for part in (label, date) if part),
            'target': '/viewer.html?doc=' + _quote(doc.get('publicId') or doc['path']),
            'description': summary or doc['title'],
        })
    entries.extend(experiment_docs(site))

    keep = set()
    for entry in entries:
        slug = entry['slug']
        keep.add(slug)
        image = cards / f'{slug}.png'
        written += write_if_changed(image, _png_bytes(compose(
            mark, entry['eyebrow'], entry['title'], entry['description'], entry['meta'])))
        image_url = f'{SITE}/assets/share/{slug}.png'
        share_url = f'{SITE}/share/{slug}/'
        page = landing(entry['target'], entry['title'], entry['description'], share_url, image_url)
        written += write_if_changed(pages / slug / 'index.html', page)

    # Cards and pages for articles that were taken down leave with them.
    prune(cards, keep, extra={'home'})
    prune(pages, keep)
    return len(entries) + 1, written


def prune(folder, keep, extra=()):
    if not folder.exists():
        return
    for item in list(folder.iterdir()):
        if item.name in keep or item.name in extra:
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            name = item.stem if item.suffix == '.png' else item.name
            if name not in keep:
                item.unlink()


def _quote(value):
    from urllib.parse import quote
    return quote(str(value), safe='')


def _png_bytes(image):
    from io import BytesIO
    buffer = BytesIO()
    image.save(buffer, format='PNG', optimize=True)
    return buffer.getvalue()


if __name__ == '__main__':
    count, changed = export(Path(__file__).resolve().parents[1])
    print(f'{count} share cards ({changed} files written)')
