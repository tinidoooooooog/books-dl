"""Preserve single-image EPUB pages; reject layouts needing an HTML renderer."""

import math
import posixpath
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

OPF = '{http://www.idpf.org/2007/opf}'
XHTML = '{http://www.w3.org/1999/xhtml}'


def resource(base, href):
    url = urlsplit(href or '')
    if url.scheme or url.netloc or url.query or url.fragment:
        raise ValueError('Fixed-layout resources must be local EPUB files.')
    name = posixpath.normpath(posixpath.join(posixpath.dirname(base), unquote(url.path)))
    if name.startswith(('/', '../')) or '\\' in name:
        raise ValueError('Invalid EPUB resource path.')
    return name


def fixed_pages(epub_path):
    """Return content spine entries in reading order, or None for reflowable."""
    with ZipFile(epub_path) as archive:
        container = ET.fromstring(archive.read('META-INF/container.xml'))
        package_name = next(e.get('full-path') for e in container.iter()
                            if e.tag.endswith('}rootfile'))
        package = ET.fromstring(archive.read(package_name))
        manifest = {e.get('id'): e for e in package.find(OPF + 'manifest')}
        layout = package.find('.//' + OPF + 'meta[@property="rendition:layout"]')
        default_layout = (layout.text or '').strip() if layout is not None else None
        pages = []
        for entry in package.find(OPF + 'spine'):
            item = manifest[entry.get('idref')]
            if 'nav' in item.get('properties', '').split():
                continue
            properties = entry.get('properties', '').split()
            name = resource(package_name, item.get('href'))
            viewport = False
            if item.get('media-type') == 'application/xhtml+xml':
                try:
                    root = ET.fromstring(archive.read(name))
                    viewport = root.find('.//' + XHTML + 'meta[@name="viewport"]') is not None
                except ET.ParseError:
                    # MuPDF also accepts non-XML HTML in ordinary text EPUBs.
                    pass
            pages.append((name, item.get('media-type'), properties, viewport))
        # Text EPUBs often have a fixed cover or several fixed illustration pages.
        fixed = default_layout == 'pre-paginated' or bool(pages) and (
            all('rendition:layout-pre-paginated' in props for _, _, props, _ in pages) or
            default_layout is None and all(viewport for _, _, _, viewport in pages))
        if not fixed:
            return None
        if not pages:
            raise ValueError('Fixed-layout EPUB has no content spine pages.')
        for _, media_type, properties, _ in pages:
            if media_type != 'application/xhtml+xml' or 'rendition:layout-reflowable' in properties:
                raise ValueError('Unsupported fixed-layout spine: requires single-image XHTML pages.')
        return [name for name, _, _, _ in pages]


def declarations(text):
    result = {}
    for declaration in text.split(';'):
        if not declaration.strip():
            continue
        key, sep, value = declaration.partition(':')
        if not sep:
            raise ValueError('Unsupported fixed-layout CSS declaration.')
        result[key.strip().lower()] = value.strip().lower()
    return result


def stylesheet(text):
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    rules = []
    for match in re.finditer(r'([^{}]+)\{([^{}]*)\}', text):
        selectors, values = match.groups()
        for selector in selectors.split(','):
            selector = selector.strip()
            if not re.fullmatch(r'(?:[a-zA-Z][\w-]*)?(?:[.#][\w-]+)*', selector) or not selector:
                raise ValueError('Unsupported fixed-layout CSS selector.')
            rules.append((selector, declarations(values)))
    if re.sub(r'[^{}]+\{[^{}]*\}', '', text).strip():
        raise ValueError('Unsupported fixed-layout stylesheet (for example @media or @import).')
    return rules


def matches(selector, element):
    tag = re.match(r'^[\w-]+', selector)
    if tag and tag.group() != element.tag[len(XHTML):]:
        return False
    for prefix, name in re.findall(r'([.#])([\w-]+)', selector):
        if prefix == '#' and element.get('id') != name:
            return False
        if prefix == '.' and name not in element.get('class', '').split():
            return False
    return True


def dimension(value, parent):
    match = re.fullmatch(r'(\d+(?:\.\d+)?)(px|%)?', value)
    if not match:
        raise ValueError('Unsupported fixed-layout dimension.')
    size = float(match.group(1))
    if match.group(2) == '%':
        size *= parent / 100
    if not math.isfinite(size) or size <= 0:
        raise ValueError('Invalid fixed-layout dimension.')
    return size


def page_image(archive, name):
    """Validate the entire page before using its one full-page image."""
    import fitz

    root = ET.fromstring(archive.read(name))
    head, body = root.find(XHTML + 'head'), root.find(XHTML + 'body')
    if head is None or body is None or ''.join(body.itertext()).strip():
        raise ValueError('Unsupported fixed-layout page: visible XHTML text or missing body.')
    viewport = head.find(XHTML + 'meta[@name="viewport"]')
    if viewport is None:
        raise ValueError('Fixed-layout page needs a numeric viewport width and height.')
    size = dict(re.findall(r'(width|height)\s*=\s*(\d+(?:\.\d+)?)', viewport.get('content', '')))
    width, height = dimension(size.get('width', ''), 0), dimension(size.get('height', ''), 0)
    rules = []
    for element in head:
        if element.tag == XHTML + 'link' and element.get('rel') == 'stylesheet':
            rules.extend(stylesheet(archive.read(resource(name, element.get('href'))).decode('utf-8-sig')))
        elif element.tag == XHTML + 'style':
            rules.extend(stylesheet(element.text or ''))
        elif element.tag not in (XHTML + 'meta', XHTML + 'title'):
            raise ValueError('Unsupported fixed-layout head content.')
    image = None
    parent_width, parent_height = width, height
    node = root
    while True:
        if node.tag not in (XHTML + 'html', XHTML + 'body', XHTML + 'div', XHTML + 'img'):
            raise ValueError('Unsupported fixed-layout content: requires one image and plain div wrappers.')
        if any(key not in ('id', 'class', 'style', 'src', 'alt', 'title', 'width', 'height',
                           'lang', '{http://www.w3.org/XML/1998/namespace}lang') for key in node.attrib):
            raise ValueError('Unsupported fixed-layout element attributes.')
        applied = [(s, values) for s, values in rules if matches(s, node)]
        applied.sort(key=lambda rule: (rule[0].count('#'), rule[0].count('.'), bool(re.match(r'^\w', rule[0]))))
        style = {}
        for _, values in applied:
            style.update(values)
        style.update(declarations(node.get('style', '')))
        if node is body and 'margin' not in style:
            raise ValueError('Unsupported fixed-layout body: explicit zero margin is required.')
        for key, value in style.items():
            if key in ('width', 'height', 'min-width'):
                continue
            if key in ('margin', 'padding', 'border-width', 'top', 'left') and re.fullmatch(r'0(?:\.0+)?(?:px)?', value):
                continue
            if key == 'position' and value in ('static', 'relative', 'absolute'):
                continue
            if key == 'text-rendering' and value == 'optimizespeed':
                continue
            if key in ('transform-origin', '-webkit-transform-origin') and value == '0% 0%':
                continue
            if key in ('transform', '-webkit-transform'):
                normalized = re.sub(r'\d+(?:\.\d+)?', lambda m: str(float(m.group())), value.replace(' ', ''))
                if normalized in ('none', 'translate(0.0px,0.0px)rotate(0.0deg)skew(0.0deg)scale(1.0,1.0)'):
                    continue
            raise ValueError('Unsupported fixed-layout CSS property: ' + key)
        if node.tag == XHTML + 'img':
            image = archive.read(resource(name, node.get('src')))
            pixmap = fitz.Pixmap(image)
            defaults = (str(pixmap.width), str(pixmap.height))
        else:
            defaults = (str(parent_width), str(parent_height))
        box_width = dimension(style.get('width', node.get('width', defaults[0])), parent_width)
        box_height = dimension(style.get('height', node.get('height', defaults[1])), parent_height)
        if 'min-width' in style:
            box_width = max(box_width, dimension(style['min-width'], parent_width))
        # Only full-page image layouts are supported; no clipping or dropped overlays.
        if abs(box_width - width) > 1 or abs(box_height - height) > 1:
            raise ValueError('Unsupported fixed-layout geometry: image must fill the viewport.')
        parent_width, parent_height = box_width, box_height
        children = [body] if node is root else list(node)
        if image is not None:
            if children:
                raise ValueError('Unsupported content inside fixed-layout image.')
            break
        if len(children) != 1:
            raise ValueError('Unsupported fixed-layout page: requires exactly one image.')
        node = children[0]
    return width, height, box_width, box_height, image


def convert_fixed(epub_path, names, output_path, create_ocr, verbose):
    import fitz

    with ZipFile(epub_path) as archive:
        # Fail before starting expensive OCR when any page cannot be preserved.
        for number, name in enumerate(names, 1):
            try:
                page_image(archive, name)
            except ValueError as error:
                raise ValueError('Fixed-layout page {}: {}'.format(number, error)) from None
        with create_ocr() as ocr, fitz.open() as document, TemporaryDirectory(prefix='books-dl-ocr-') as temporary:
            image_path = Path(temporary) / 'page.png'
            recognized_pages = []
            for number, name in enumerate(names, 1):
                width, height, image_width, image_height, image = page_image(archive, name)
                source = fitz.Pixmap(image)
                page = document.new_page(width=width, height=height)
                page.insert_image(fitz.Rect(0, 0, image_width, image_height), stream=image, keep_proportion=False)
                scale = min(source.width / width, source.height / height,
                            (ocr.max_dimension - 1) / width, (ocr.max_dimension - 1) / height)
                bitmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
                bitmap.save(str(image_path))
                words = ocr.recognize(image_path)
                shape = page.new_shape()
                for word in words:
                    text = word['text'].replace('\r', ' ').replace('\n', ' ')
                    if not text.strip():
                        continue
                    x, y = word['x'] * width / bitmap.width, word['y'] * height / bitmap.height
                    w, h = word['width'] * width / bitmap.width, word['height'] * height / bitmap.height
                    if not all(math.isfinite(v) for v in (x, y, w, h)) or w <= 0 or h <= 0:
                        raise ValueError('Invalid OCR word geometry on page {}.'.format(number))
                    # The built-in PDF CJK font advances Latin glyphs by one em too.
                    shape.insert_text((x, y + h * .85), text, fontsize=min(h * .82, w / len(text)),
                                      fontname='china-t', render_mode=3)
                shape.commit()
                recognized_pages.append(bool(words))
                if verbose and (number == 1 or number % 10 == 0 or number == len(names)):
                    print('OCR: {}/{} pages'.format(number, len(names)), flush=True)
            if not any(recognized_pages):
                raise ValueError('Windows OCR found no text; searchable PDF was not created.')
            document.save(str(output_path), garbage=4, deflate=True)
    with fitz.open(output_path) as checked:
        if len(checked) != len(names):
            raise ValueError('Fixed-layout PDF page count validation failed.')
        for index, recognized in enumerate(recognized_pages):
            if recognized and not checked[index].get_text().strip():
                raise ValueError('OCR text layer validation failed on page {}.'.format(index + 1))
