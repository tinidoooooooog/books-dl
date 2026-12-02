import importlib
import io
import os
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile, ZIP_STORED

import fitz


CONVERTERS = ('ebook_dl.converters.epub_to_pdf', 'books_dl.epub_converter')
CLIENTS = ('ebook_dl.platforms.books.client', 'books_dl.client')
CONTAINER = ('<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
             '<rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>')


def make_epub(path, fixed=False, extra_body='', css='', metadata=True):
    """Public-domain synthetic pages: reverse filenames and a non-spine nav."""
    images = []
    for color, label in (((1, 0, 0), 'FIRST'), ((0, 0, 1), 'SECOND')):
        with fitz.open() as doc:
            page = doc.new_page(width=240, height=320)
            page.draw_rect(fitz.Rect(0, 0, 30, 30), color=color, fill=color)
            page.insert_text((40, 80), label, fontsize=20)
            images.append(page.get_pixmap(matrix=fitz.Matrix(3, 3)).tobytes('png'))
    layout = '<meta property="rendition:layout">pre-paginated</meta>' if fixed and metadata else ''
    package = ('<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">'
               '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
               '<dc:identifier id="id">fixture</dc:identifier><dc:title>Fixture</dc:title>'
               '<dc:language>zh-TW</dc:language>' + layout + '</metadata><manifest>'
               '<item id="second" href="a.xhtml" media-type="application/xhtml+xml"/>'
               '<item id="first" href="z.xhtml" media-type="application/xhtml+xml"/>'
               '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
               '<item id="red" href="images/red.png" media-type="image/png"/>'
               '<item id="blue" href="images/blue.png" media-type="image/png"/>'
               '<item id="css" href="style.css" media-type="text/css"/>'
               '</manifest><spine><itemref idref="first"/><itemref idref="second"/></spine></package>')
    resources = {'META-INF/container.xml': CONTAINER.encode(), 'OPS/book.opf': package.encode()}
    for filename, color, text in (('z', 'red', 'FIRST fixture searchable text'),
                                  ('a', 'blue', 'SECOND fixture searchable text')):
        head = ('<meta name="viewport" content="width=240,height=960"/>' if fixed else '')
        body = '<img src="images/{}.png"/>{}'.format(color, extra_body) if fixed else '<p>' + text + '</p>'
        resources['OPS/' + filename + '.xhtml'] = (
            '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Fixture</title>' + head +
            '<link rel="stylesheet" href="style.css"/></head><body' +
            (' style="width:240px;height:960px"' if fixed else '') + '>' + body + '</body></html>').encode()
    resources['OPS/nav.xhtml'] = b'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Nav</title></head><body><nav>Navigation only</nav></body></html>'
    resources['OPS/style.css'] = ('body { margin:0; padding:0; } img { width:100%; height:100%; }' + css if fixed else css).encode()
    resources['OPS/images/red.png'], resources['OPS/images/blue.png'] = images
    with ZipFile(path, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', ZIP_STORED)
        for name, data in resources.items():
            z.writestr(name, data)
    return resources


class FakeOcr:
    max_dimension = 10000

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def recognize(self, image_path):
        return [dict(text='合成測試 searchable', x=40, y=60, width=170, height=22)]


class ConversionTests(unittest.TestCase):
    def test_reflowable_matches_existing_pymupdf_conversion(self):
        for name in CONVERTERS:
            with self.subTest(name=name), TemporaryDirectory() as root:
                epub, pdf = Path(root) / 'text.epub', Path(root) / 'text.pdf'
                make_epub(epub)
                with fitz.open(epub) as source:
                    expected = source.convert_to_pdf()
                with patch('ebook_dl.converters.epub_to_pdf.create_ocr', create=True) as ocr:
                    self.assertTrue(importlib.import_module(name).convert_epub_to_pdf(epub, pdf, False))
                ocr.assert_not_called()
                with fitz.open(pdf) as actual, fitz.open('pdf', expected) as baseline:
                    self.assertEqual(len(actual), len(baseline))
                    self.assertIn('FIRST', actual[0].get_text())
                    self.assertIn('searchable text', actual[0].get_text())
                    for page, old in zip(actual, baseline):
                        self.assertEqual(page.get_text(), old.get_text())
                        self.assertEqual(page.rect, old.rect)
                        self.assertEqual(page.get_pixmap().samples, old.get_pixmap().samples)

    def test_fixed_layout_keeps_spine_count_order_dimensions_and_searchable_text(self):
        for name in CONVERTERS:
            with self.subTest(name=name), TemporaryDirectory() as root:
                epub, pdf = Path(root) / 'scan.epub', Path(root) / 'scan.pdf'
                make_epub(epub, fixed=True)
                with patch('ebook_dl.converters.epub_to_pdf.create_ocr', return_value=FakeOcr(), create=True):
                    self.assertTrue(importlib.import_module(name).convert_epub_to_pdf(epub, pdf, False))
                with fitz.open(pdf) as doc:
                    self.assertEqual(len(doc), 2)
                    for page, color in zip(doc, ((255, 0, 0), (0, 0, 255))):
                        self.assertEqual(page.rect, fitz.Rect(0, 0, 240, 960))
                        self.assertEqual(page.get_pixmap().pixel(10, 10), color)
                        self.assertIn('合成測試', page.get_text())
                        self.assertTrue(page.search_for('searchable'))

    def test_layout_detection_uses_viewport_when_package_metadata_is_missing(self):
        with TemporaryDirectory() as root:
            epub = Path(root) / 'no-layout-metadata.epub'
            make_epub(epub, fixed=True, metadata=False)
            from ebook_dl.converters.fixed_layout import fixed_pages
            self.assertEqual(fixed_pages(epub), ['OPS/z.xhtml', 'OPS/a.xhtml'])

    def test_reflowable_book_with_fixed_cover_keeps_existing_conversion(self):
        with TemporaryDirectory() as root:
            epub, pdf = Path(root) / 'mixed-text.epub', Path(root) / 'text.pdf'
            resources = make_epub(epub)
            fixed = make_epub(Path(root) / 'fixed.epub', fixed=True)
            resources['OPS/z.xhtml'] = fixed['OPS/z.xhtml']
            resources['OPS/style.css'] = fixed['OPS/style.css']
            resources['OPS/book.opf'] = resources['OPS/book.opf'].replace(
                b'<itemref idref="first"/>', b'<itemref idref="first" properties="rendition:layout-pre-paginated"/>')
            with ZipFile(epub, 'w') as archive:
                archive.writestr('mimetype', 'application/epub+zip', ZIP_STORED)
                for name, data in resources.items():
                    archive.writestr(name, data)
            with fitz.open(epub) as doc:
                baseline = doc.convert_to_pdf()
            with patch('ebook_dl.converters.epub_to_pdf.create_ocr') as ocr:
                self.assertTrue(importlib.import_module(CONVERTERS[0]).convert_epub_to_pdf(epub, pdf, False))
            ocr.assert_not_called()
            with fitz.open(pdf) as actual, fitz.open('pdf', baseline) as expected:
                self.assertEqual(len(actual), len(expected))
                for page, old in zip(actual, expected):
                    self.assertEqual(page.get_text(), old.get_text())
                    self.assertEqual(page.get_pixmap().samples, old.get_pixmap().samples)

    def test_failed_fixed_conversion_preserves_good_pdf_and_cleans_temporaries(self):
        for name in CONVERTERS:
            for failure in ('backend', 'ocr', 'no-text', 'late-ocr'):
                with self.subTest(name=name, failure=failure), TemporaryDirectory() as root:
                    epub, pdf = Path(root) / 'scan.epub', Path(root) / 'good.pdf'
                    make_epub(epub, fixed=True)
                    pdf.write_bytes(b'existing-good-pdf')
                    backend = FakeOcr()
                    backend.recognize = Mock(side_effect=RuntimeError('Synthetic OCR failure'))
                    if failure == 'no-text':
                        backend.recognize = Mock(return_value=[])
                    elif failure == 'late-ocr':
                        backend.recognize = Mock(side_effect=[FakeOcr().recognize(None), RuntimeError('Synthetic OCR failure')])
                    with patch('ebook_dl.converters.epub_to_pdf.create_ocr', return_value=backend,
                               side_effect=RuntimeError('Missing Windows OCR') if failure == 'backend' else None):
                        self.assertFalse(importlib.import_module(name).convert_epub_to_pdf(epub, pdf, False))
                    self.assertEqual(pdf.read_bytes(), b'existing-good-pdf')
                    self.assertEqual(sorted(p.name for p in Path(root).iterdir()), ['good.pdf', 'scan.epub'])

    def test_complex_pages_are_rejected_before_ocr(self):
        cases = [('<p>Visible text must not disappear</p>', ''),
                 ('<img src="images/blue.png"/>', ''), ('', 'img { transform:rotate(90deg); }'),
                 ('', 'img { opacity:0; }'), ('', '@import "more.css";'),
                 ('', 'img { width:50%; }'), ('<svg xmlns="http://www.w3.org/2000/svg"/>', '')]
        for body, css in cases:
            with self.subTest(body=body, css=css), TemporaryDirectory() as root:
                epub, pdf = Path(root) / 'complex.epub', Path(root) / 'good.pdf'
                make_epub(epub, fixed=True, extra_body=body, css=css)
                pdf.write_bytes(b'good')
                with patch('ebook_dl.converters.epub_to_pdf.create_ocr') as ocr:
                    self.assertFalse(importlib.import_module(CONVERTERS[0]).convert_epub_to_pdf(epub, pdf, False))
                ocr.assert_not_called()
                self.assertEqual(pdf.read_bytes(), b'good')

    def test_text_conversion_error_preserves_existing_output(self):
        with TemporaryDirectory() as root:
            epub, pdf = Path(root) / 'text.epub', Path(root) / 'good.pdf'
            make_epub(epub)
            pdf.write_bytes(b'good')
            with patch('fitz.Document.convert_to_pdf', side_effect=RuntimeError('Synthetic conversion failure')):
                self.assertFalse(importlib.import_module(CONVERTERS[0]).convert_epub_to_pdf(epub, pdf, False))
            self.assertEqual(pdf.read_bytes(), b'good')
            self.assertEqual(len(list(Path(root).iterdir())), 2)

    def test_atomic_replace_failure_preserves_good_pdf(self):
        with TemporaryDirectory() as root:
            epub, pdf = Path(root) / 'text.epub', Path(root) / 'good.pdf'
            make_epub(epub)
            pdf.write_bytes(b'good')
            with patch('ebook_dl.converters.epub_to_pdf.os.replace', side_effect=PermissionError('Synthetic locked output')):
                self.assertFalse(importlib.import_module(CONVERTERS[0]).convert_epub_to_pdf(epub, pdf, False))
            self.assertEqual(pdf.read_bytes(), b'good')
            self.assertEqual(len(list(Path(root).iterdir())), 2)

    def test_image_and_text_layer_have_identical_visual_pixels(self):
        with TemporaryDirectory() as root:
            epub, pdf = Path(root) / 'scan.epub', Path(root) / 'scan.pdf'
            resources = make_epub(epub, fixed=True)
            with patch('ebook_dl.converters.epub_to_pdf.create_ocr', return_value=FakeOcr()):
                self.assertTrue(importlib.import_module(CONVERTERS[0]).convert_epub_to_pdf(epub, pdf, False))
            with fitz.open(pdf) as actual, fitz.open() as baseline:
                for index, name in enumerate(('red', 'blue')):
                    page = baseline.new_page(width=240, height=960)
                    page.insert_image(page.rect, stream=resources['OPS/images/' + name + '.png'], keep_proportion=False)
                    self.assertEqual(actual[index].get_pixmap().samples, page.get_pixmap().samples)

    def test_reflowable_import_needs_no_platform_ocr_module(self):
        code = ('import sys; from ebook_dl.converters import convert_epub_to_pdf; '
                'assert "ebook_dl.converters.windows_ocr" not in sys.modules')
        result = subprocess.run([sys.executable, '-X', 'utf8', '-c', code],
                                capture_output=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_module_cli_reports_conversion_failure_with_nonzero_exit(self):
        for module in ('books_dl', 'ebook_dl'):
            with self.subTest(module=module), TemporaryDirectory() as root:
                epub, pdf = Path(root) / 'unsupported.epub', Path(root) / 'unsupported.pdf'
                make_epub(epub, fixed=True, extra_body='<p>Visible overlay</p>')
                pdf.write_bytes(b'good')
                result = subprocess.run([sys.executable, '-X', 'utf8', '-m', module, 'convert', str(epub)],
                                        capture_output=True, encoding='utf-8')
                self.assertNotEqual(result.returncode, 0, result.stdout)
                self.assertIn('Unsupported fixed-layout', result.stdout)
                self.assertEqual(pdf.read_bytes(), b'good')

    def test_real_client_download_routes_cached_resources_to_searchable_pdf(self):
        for name in CLIENTS:
            for fixed in (False, True):
                with self.subTest(name=name, fixed=fixed), TemporaryDirectory() as root:
                    resources = make_epub(Path(root) / 'cache.epub', fixed=fixed)
                    module = importlib.import_module(name)
                    book = module.BookClient(dict(download_link='https://example.invalid/', download_token='synthetic'), Mock())
                    book.fetch = lambda path: resources[path]
                    book.checkepub = Mock()
                    previous = os.getcwd()
                    try:
                        os.chdir(root)
                        with patch('ebook_dl.converters.epub_to_pdf.create_ocr', return_value=FakeOcr()) as ocr, \
                                redirect_stdout(io.StringIO()):
                            book.download()
                        self.assertEqual(ocr.call_count, int(fixed))
                        with fitz.open('downloads/Fixture.pdf') as doc:
                            self.assertEqual(len(doc), 2)
                            self.assertTrue(doc[0].search_for('合成測試' if fixed else 'searchable'))
                        self.assertEqual(sorted(p.suffix for p in Path('downloads').iterdir()), ['.epub', '.pdf'])
                    finally:
                        os.chdir(previous)

    def test_legacy_cli_download_runs_active_client_and_converter(self):
        from books_dl import start
        from ebook_dl.platforms.books.client import BookClient
        with TemporaryDirectory() as root:
            resources = make_epub(Path(root) / 'cache.epub', fixed=True)
            book = BookClient(dict(download_link='https://example.invalid/', download_token='synthetic'), Mock())
            book.fetch = lambda path: resources[path]
            book.checkepub = Mock()
            client = SimpleNamespace(book_download_url=Mock(return_value=book), save_cookies=Mock())
            previous = os.getcwd()
            try:
                os.chdir(root)
                with patch('sys.argv', ['books_dl', 'download', 'synthetic_fixedlayout_normal']), \
                        patch('ebook_dl.platforms.books.commands.Client', return_value=client), \
                        patch('ebook_dl.converters.epub_to_pdf.create_ocr', return_value=FakeOcr()), \
                        redirect_stdout(io.StringIO()):
                    start()
                client.book_download_url.assert_called_once_with('synthetic_fixedlayout_normal')
                with fitz.open('downloads/Fixture.pdf') as doc:
                    self.assertEqual(len(doc), 2)
                    self.assertTrue(doc[0].search_for('合成測試'))
            finally:
                os.chdir(previous)


class WindowsOcrTests(unittest.TestCase):
    def test_missing_platform_has_actionable_error(self):
        from ebook_dl.converters.windows_ocr import WindowsOcr
        with patch('ebook_dl.converters.windows_ocr.os.name', 'posix'), \
                self.assertRaisesRegex(RuntimeError, 'Windows 10/11.*Traditional Chinese'):
            with WindowsOcr():
                self.fail('Non-Windows backend unexpectedly started')

    @unittest.skipUnless(os.name == 'nt', 'Windows process flags')
    def test_hidden_backend_protocol_and_failed_ocr_do_not_disclose_text(self):
        from ebook_dl.converters.windows_ocr import WindowsOcr
        process = Mock(stdin=io.StringIO(), stdout=io.StringIO(
            '{"ok":true,"max_dimension":10000}\n{"ok":false,"error":"synthetic-private-text"}\n'))
        with patch('ebook_dl.converters.windows_ocr.subprocess.Popen', return_value=process) as popen:
            with WindowsOcr() as ocr:
                with self.assertRaisesRegex(RuntimeError, 'Windows OCR failed') as error:
                    ocr.recognize(Path('synthetic.png'))
        self.assertNotIn('synthetic-private-text', str(error.exception))
        self.assertEqual(popen.call_args.kwargs['creationflags'], subprocess.CREATE_NO_WINDOW)
        self.assertIn('-NonInteractive', popen.call_args.args[0])
        self.assertTrue(Path(popen.call_args.args[0][-1]).is_file())
        process.wait.assert_called_once()

    @unittest.skipUnless(os.name == 'nt', 'Windows backend startup')
    def test_missing_language_closes_process_and_explains_prerequisite(self):
        from ebook_dl.converters.windows_ocr import WindowsOcr
        process = Mock(stdin=io.StringIO(), stdout=io.StringIO('{"ok":false}\n'))
        with patch('ebook_dl.converters.windows_ocr.subprocess.Popen', return_value=process), \
                self.assertRaisesRegex(RuntimeError, 'Language.OCR.*zh-TW'):
            with WindowsOcr():
                self.fail('Missing backend unexpectedly started')
        process.wait.assert_called_once()
        self.assertTrue(process.stdin.closed)


if __name__ == '__main__':
    unittest.main()
