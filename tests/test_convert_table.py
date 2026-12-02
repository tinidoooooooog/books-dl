from contextlib import redirect_stdout
from http.cookiejar import MozillaCookieJar
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from convert_table import convert_table_to_netscape


class CookieTableTests(unittest.TestCase):
    def test_only_books_domains_are_exported_and_values_are_not_logged(self):
        rows = [
            'cms\tsynthetic-session\t.books.com.tw\t/\t工作階段',
            'api\tsynthetic-api\tappapi-ebook.books.com.tw\t/\tSession',
            'root\tsynthetic-root\tbooks.com.tw\t/\t2099-01-01T00:00:00Z',
            'other\tsynthetic-other\t.example.com\t/\tSession',
            'suffix\tsynthetic-suffix\tbooks.com.tw.example.com\t/\tSession',
            'prefix\tsynthetic-prefix\tevilbooks.com.tw\t/\tSession',
        ]
        with TemporaryDirectory() as root:
            source = Path(root) / 'table.txt'
            output = Path(root) / 'cookie.txt'
            source.write_text('\n'.join(rows), encoding='utf-8')
            captured = StringIO()
            with redirect_stdout(captured):
                convert_table_to_netscape(source, output)
            jar = MozillaCookieJar(str(output))
            jar.load(ignore_discard=True)
            self.assertEqual({cookie.name for cookie in jar}, {'cms', 'api', 'root'})
            self.assertNotIn('synthetic-', captured.getvalue())
            self.assertNotIn('synthetic-other', output.read_text(encoding='utf-8'))

    def test_session_cookie_has_no_expiry_and_expired_cookie_stays_expired(self):
        with TemporaryDirectory() as root:
            source = Path(root) / 'table.txt'
            output = Path(root) / 'cookie.txt'
            source.write_text('session\tsynthetic-session\t.books.com.tw\t/\t工作階段\n'
                              'old\tsynthetic-expired\t.books.com.tw\t/\t2000-01-01T00:00:00Z',
                              encoding='utf-8')
            with redirect_stdout(StringIO()):
                convert_table_to_netscape(source, output)
            jar = MozillaCookieJar(str(output))
            jar.load(ignore_discard=True)
            cookies = list(jar)
            self.assertEqual(len(cookies), 1)
            self.assertEqual(cookies[0].name, 'session')
            self.assertIsNone(cookies[0].expires)
            self.assertTrue(cookies[0].discard)


if __name__ == '__main__':
    unittest.main()
