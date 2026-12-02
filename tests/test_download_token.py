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
from urllib.parse import parse_qs, urlsplit

import requests


MODULES = ('ebook_dl.platforms.books.client', 'books_dl.client')
TOKEN = 'synthetic-token+/=雪|%'
BASE = 'https://download.example/one/two/book/'


class DownloadTokenTests(unittest.TestCase):
    def test_official_reader_vectors(self):
        # YA + bundled CryptoJS from the public v2.7.001 reader (2026-10-02).
        # epub.min.js SHA256: 07ba7e4d78d48d8d14ef9246a908396a64c45763ac394ba393f04ef8e85a1b1e
        from ebook_dl.utils.decode import sign_download_token
        vectors = {
            'OEBPS/20230711FB-6.xhtml': 'd68d94ca6aea922e1881ff8d47fa72b97899052166497fd24de25a7d82f75cf6',
            'OEBPS/20230711FB-7.xhtml': 'aec5fedbeba7cf62ee34ca1a33caa2f0f69df5c21edcd9a5dd7555fb53b43e14',
            'OEBPS/章節+ #?&%/😀.xhtml': 'e625ab3fae0718e26d23585b3e8b63982eda794a70034df11c7137ea8cdf1900',
            'OEBPS/%E7%AB%A0%E7%AF%80%2B%20%23%3F%26%25.xhtml': '7374d4f5ebb9149bfbce3dc3bcc5e42852dd372e68de5a6797545eb519ef21c6',
        }
        for path, digest in vectors.items():
            with self.subTest(path=path):
                self.assertEqual(sign_download_token(TOKEN, path), digest + TOKEN)

    def test_resource_requests(self):
        from ebook_dl.utils.decode import sign_download_token
        for module_name in MODULES:
            module = importlib.import_module(module_name)
            for path in ('OEBPS/章節+1.xhtml', 'OEBPS/%E7%AB%A0%2B%20%23%3F%26.xhtml',
                         'OEBPS/nav.ncx', 'OEBPS/image.png', 'OEBPS/style.css', 'OEBPS/font.woff'):
                with self.subTest(module=module_name, path=path):
                    session = requests.Session()
                    response = requests.Response()
                    response.status_code = 200
                    response._content = b'fixture-content'
                    session.send = Mock(return_value=response)
                    client = SimpleNamespace(_ses=session, timeout=10)
                    book = module.BookClient(dict(download_link=BASE, download_token=TOKEN,
                                                  encrypt_type='enc01'), client)
                    book.checksum = 'synthetic-checksum'
                    with patch.object(module, 'xorDecoder', return_value=b'decoded') as decode:
                        result = book.fetch(path)
                    request = session.send.call_args.args[0]
                    resource = urlsplit(request.url).path[len('/one/two/book/'):]
                    params = parse_qs(urlsplit(request.url).query)
                    self.assertEqual(params['DownloadToken'], [sign_download_token(TOKEN, resource)])
                    self.assertNotIn('%25E7', request.url)
                    if path.endswith(('.xhtml', '.ncx')):
                        self.assertEqual(result, b'decoded')
                        decode.assert_called_once()
                        self.assertNotIn('checksum', params)
                    else:
                        self.assertEqual(params['checksum'], ['synthetic-checksum'])
                        self.assertEqual(result, b'fixture-content')
                        decode.assert_not_called()

    def test_metadata_and_legacy_token_are_unchanged(self):
        for module_name in MODULES:
            module = importlib.import_module(module_name)
            for encryption, path in (('enc01', 'META-INF/container.xml'), ('enc01', 'OEBPS/content.opf'),
                                     (None, 'OEBPS/chapter.xhtml'), (None, 'OEBPS/style.css')):
                with self.subTest(module=module_name, encryption=encryption, path=path):
                    session = Mock()
                    session.get.return_value = SimpleNamespace(status_code=200, content=b'fixture')
                    book = module.BookClient(dict(download_link=BASE, download_token=TOKEN,
                                                  encrypt_type=encryption), SimpleNamespace(_ses=session, timeout=10))
                    with patch.object(module, 'xorDecoder', return_value=b'decoded'):
                        book.fetch(path)
                    self.assertEqual(session.get.call_args.kwargs['params']['DownloadToken'], TOKEN)

    def test_http_error_is_not_decoded_or_disclosed(self):
        for module_name in MODULES:
            module = importlib.import_module(module_name)
            session = Mock()
            session.get.return_value = SimpleNamespace(status_code=400, content=b'error')
            book = module.BookClient(dict(download_link=BASE, download_token=TOKEN,
                                          encrypt_type='enc01'), SimpleNamespace(_ses=session, timeout=10))
            with patch.object(module, 'xorDecoder') as decode:
                with self.assertRaisesRegex(RuntimeError, 'HTTP 400') as error:
                    book.fetch('OEBPS/chapter.xhtml')
                decode.assert_not_called()
            self.assertNotIn(TOKEN, str(error.exception))

    def test_new_endpoint_does_not_print_api_secrets(self):
        for module_name in MODULES:
            module = importlib.import_module(module_name)
            client = object.__new__(module.Client)
            client._ses = Mock()
            client.timeout = 10
            client._ses.get.return_value.json.return_value = dict(download_link=BASE, download_token=TOKEN)
            output = io.StringIO()
            with redirect_stdout(output):
                client.book_download_url('synthetic-book')
            self.assertIn('/BookDownLoadURLII', client._ses.get.call_args.args[0])
            self.assertNotIn(TOKEN, output.getvalue())

    def test_decode_preserves_literal_plus_in_resource_path(self):
        for name in ('books_dl.utils.decode', 'ebook_dl.utils.decode'):
            decode = importlib.import_module(name).getDecode
            self.assertEqual(decode(BASE + 'OEBPS/a+b.xhtml', TOKEN),
                             decode(BASE + 'OEBPS/a%2Bb.xhtml', TOKEN))

    def test_legacy_cli_routes_download_to_active_client(self):
        from books_dl import start
        with patch('sys.argv', ['books_dl', 'download', 'synthetic_reflowable_normal']), \
                patch('ebook_dl.cli.main') as main, redirect_stdout(io.StringIO()):
            start()
            main.assert_called_once()
            self.assertEqual(__import__('sys').argv,
                             ['ebook_dl', 'books', 'download', 'synthetic_reflowable_normal'])

    def test_active_client_imports_in_fresh_process(self):
        result = subprocess.run([sys.executable, '-X', 'utf8', '-c',
                                 'from ebook_dl.platforms.books.client import Client'],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_session_auth_cookie_survives_normal_save_and_reload(self):
        for name in MODULES:
            module = importlib.import_module(name)
            with self.subTest(module=name), TemporaryDirectory() as root:
                previous = os.getcwd()
                try:
                    os.chdir(root)
                    Path('config.json').write_text('{"device": "synthetic-device"}', encoding='utf-8')
                    client = module.Client()
                    client._ses.cookies.set_cookie(requests.cookies.create_cookie(
                        'CmsToken', 'synthetic-session', domain='.example'))
                    client.save_cookies()
                    reloaded = module.Client()
                    self.assertEqual(requests.utils.dict_from_cookiejar(reloaded._ses.cookies).get('CmsToken'),
                                     'synthetic-session')
                finally:
                    os.chdir(previous)

    def test_network_exception_does_not_disclose_signed_url(self):
        module = importlib.import_module(MODULES[0])
        session = Mock()
        session.get.side_effect = requests.RequestException('DownloadToken=' + TOKEN)
        book = module.BookClient(dict(download_link=BASE, download_token=TOKEN,
                                      encrypt_type='enc01'), SimpleNamespace(_ses=session, timeout=10))
        with self.assertRaises(RuntimeError) as error:
            book.fetch('OEBPS/chapter.xhtml')
        self.assertNotIn(TOKEN, str(error.exception))

    def test_failed_download_preserves_good_epub_and_pdf(self):
        container = b'<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf"/></rootfiles></container>'
        package = b'<package xmlns="http://www.idpf.org/2007/opf"><metadata><title xmlns="http://purl.org/dc/elements/1.1/">Fixture</title></metadata><manifest><item href="chapter.xhtml"/></manifest></package>'
        for name in MODULES:
            module = importlib.import_module(name)
            for failure in ('resource', 'conversion'):
                with self.subTest(module=name, failure=failure), TemporaryDirectory() as root:
                    previous = os.getcwd()
                    try:
                        os.chdir(root)
                        Path('downloads').mkdir()
                        Path('downloads/Fixture.epub').write_bytes(b'good-epub')
                        Path('downloads/Fixture.pdf').write_bytes(b'good-pdf')
                        book = module.BookClient(dict(download_link=BASE, download_token=TOKEN), Mock())
                        def fetch(path):
                            if path == 'META-INF/container.xml':
                                return container
                            if path.endswith('.opf'):
                                return package
                            if failure == 'resource':
                                raise RuntimeError('HTTP 400')
                            return b'<html/>'
                        book.fetch = fetch
                        book.checkepub = Mock()
                        with patch.object(module, 'convert_epub_to_pdf', return_value=False), \
                                redirect_stdout(io.StringIO()):
                            with self.assertRaises(RuntimeError):
                                book.download()
                        self.assertEqual(Path('downloads/Fixture.pdf').read_bytes(), b'good-pdf')
                        if failure == 'resource':
                            self.assertEqual(Path('downloads/Fixture.epub').read_bytes(), b'good-epub')
                    finally:
                        os.chdir(previous)


if __name__ == '__main__':
    unittest.main()
