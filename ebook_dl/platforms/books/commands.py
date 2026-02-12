#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
博客來平台命令處理
"""

from urllib.parse import urlparse, parse_qs
from .client import Client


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


def handle_command(args):
    """處理博客來平台的命令"""
    
    if not args.command:
        print("❌ 請指定命令")
        print("可用命令: login, download")
        return 1
    
    if args.command == 'login':
        return handle_login()
    elif args.command == 'download':
        return handle_download(args.book_id)
    else:
        print(f"❌ 未知的命令: {args.command}")
        return 1


def handle_login():
    """處理登入命令"""
    c = Client()
    try:
        c.device_reg()
        print("✅ 登入成功！")
        c.save_cookies()
        return 0
    except Exception as e:
        print(f"❌ 登入失敗: {e}")
        c.save_cookies()
        return 1


def handle_download(book_id_or_url):
    """處理下載命令"""
    book_id = extract_book_id(book_id_or_url)
    if not book_id:
        return 1
    
    c = Client()
    try:
        print("使用已有的 cookies 進行認證...")
        print(f"書籍 ID: {book_id}")
        b = c.book_download_url(book_id)
        b.download()
        print("✅ 下載完成！")
        c.save_cookies()
        return 0
    except Exception as e:
        print(f"❌ 下載失敗: {e}")
        c.save_cookies()
        return 1
