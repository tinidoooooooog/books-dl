from books_dl.client import Client
import sys
from urllib.parse import urlparse, parse_qs


def extract_book_id(input_str):
    """從 URL 或直接的 book_id 提取書籍 ID"""
    # 如果看起來像 URL
    if input_str.startswith('http://') or input_str.startswith('https://'):
        try:
            parsed = urlparse(input_str)
            query_params = parse_qs(parsed.query)
            if 'book_uni_id' in query_params:
                return query_params['book_uni_id'][0]
            else:
                print("❌ 錯誤：URL 中找不到 book_uni_id 參數")
                return None
        except Exception as e:
            print(f"❌ 解析 URL 失敗: {e}")
            return None
    else:
        # 直接返回，假設是 book_id
        return input_str


def start():
    if len(sys.argv) > 1 and sys.argv[1] == 'login':
        # Login command - just register device
        c = Client()
        try:
            c.device_reg()
            print("登入成功！")
        finally:
            c.save_cookies()
    elif len(sys.argv) > 1:
        # Download book
        book_id = extract_book_id(sys.argv[1])
        if not book_id:
            return
        
        c = Client()
        try:
            # 跳过 device_reg()，直接使用已有的 cookies
            print("使用已有的 cookies 進行認證...")
            print(f"書籍 ID: {book_id}")
            b = c.book_download_url(book_id)
            b.download()
        finally:
            c.save_cookies()
    else:
        print("用法：")
        print("  登入: python -m books_dl login")
        print("  下載書籍 (URL): python -m books_dl <完整URL>")
        print("  下載書籍 (ID): python -m books_dl <book_id>")
        print()
        print("範例：")
        print("  python -m books_dl https://viewer-ebook.books.com.tw/viewer/epub_v3/?book_uni_id=E050197985_reflowable_normal")
        print("  python -m books_dl E050197985_reflowable_normal")
