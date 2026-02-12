#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
統一電子書下載器 - 主命令行接口
"""

import sys
import argparse


def main():
    parser = argparse.ArgumentParser(
        prog='ebook-dl',
        description='統一電子書下載器 - 支援多個電子書平台',
        add_help=False
    )
    
    parser.add_argument('--help', '-h', action='store_true', help='顯示幫助訊息')
    parser.add_argument('--version', '-v', action='store_true', help='顯示版本號')
    
    # 添加子命令
    subparsers = parser.add_subparsers(dest='platform', title='支援平台', metavar='<platform>')
    
    # 博客來平台
    books_parser = subparsers.add_parser('books', help='博客來 (books.com.tw)')
    books_subp = books_parser.add_subparsers(dest='command', title='命令')
    books_subp.add_parser('login', help='登入並註冊裝置')
    download_parser = books_subp.add_parser('download', help='下載書籍')
    download_parser.add_argument('book_id', help='書籍ID或URL')
    
    # Kobo 平台
    kobo_parser = subparsers.add_parser('kobo', help='Kobo 電子書平台')
    kobo_subp = kobo_parser.add_subparsers(dest='command', title='命令')
    kobo_subp.add_parser('login', help='登入並認證裝置')
    kobo_list = kobo_subp.add_parser('list', help='列出書籍')
    kobo_list.add_argument('--all', action='store_true', help='列出所有書籍（包含已讀）')
    kobo_download = kobo_subp.add_parser('download', help='下載書籍')
    kobo_download.add_argument('book_id', nargs='?', help='書籍ID（使用 --all 時不需要）')
    kobo_download.add_argument('-o', '--output', dest='output_path', default='downloads', help='輸出路徑（默認: downloads）')
    kobo_download.add_argument('--all', action='store_true', help='下載所有書籍')
    kobo_pick = kobo_subp.add_parser('pick', help='互動式選擇下載')
    kobo_pick.add_argument('-o', '--output', dest='output_path', default='downloads', help='輸出目錄（默認: downloads）')
    kobo_pick.add_argument('--all', action='store_true', help='顯示所有書籍')
    kobo_subp.add_parser('wishlist', help='列出願望清單')
    kobo_subp.add_parser('info', help='顯示配置檔位置')
    
    # 轉換命令（跨平台）
    convert_parser = subparsers.add_parser('convert', help='轉換 EPUB 為 PDF')
    convert_parser.add_argument('files', nargs='+', help='EPUB 檔案路徑或萬用字元')
    
    # 解析參數
    args = parser.parse_args()
    
    # 處理幫助和版本
    if args.help or not args.platform:
        show_help()
        return 0
    
    if args.version:
        print("ebook-dl 1.0.0")
        return 0
    
    # 路由到對應平台
    if args.platform == 'books':
        from ebook_dl.platforms.books import commands as books_commands
        return books_commands.handle_command(args)
    elif args.platform == 'kobo':
        from ebook_dl.platforms.kobo import handle_command
        return handle_command(args)
    elif args.platform == 'convert':
        from ebook_dl.converters import epub_to_pdf
        return epub_to_pdf.handle_command(args)
    else:
        show_help()
        return 1


def show_help():
    help_text = """
統一電子書下載器 (ebook-dl)
==========================

用法:
  ebook-dl <platform> <command> [arguments]

支援平台:
  books    博客來 (books.com.tw)
  kobo     Kobo 電子書平台
  convert  EPUB 轉 PDF

博客來命令:
  ebook-dl books login                       登入並註冊裝置
  ebook-dl books download <book_id|url>      下載書籍

Kobo 命令:
  ebook-dl kobo login                        登入並認證裝置
  ebook-dl kobo list [--all]                 列出書籍
  ebook-dl kobo download <book_id> [-o DIR]  下載書籍
  ebook-dl kobo download --all [-o DIR]      下載所有書籍
  ebook-dl kobo pick [-o DIR] [--all]        互動式選擇下載
  ebook-dl kobo wishlist                     列出願望清單
  ebook-dl kobo info                         顯示配置檔位置

轉換命令:
  ebook-dl convert <file.epub>               轉換單個檔案
  ebook-dl convert <dir>/*.epub              批次轉換

範例:
  ebook-dl books login
  ebook-dl books download E050197985_reflowable_normal
  ebook-dl kobo list --all
  ebook-dl kobo download 59575aad-7c17-4317-92f2-9d105d6d0665
  ebook-dl kobo download 59575aad-7c17-4317-92f2-9d105d6d0665 -o /custom/path/
  ebook-dl kobo download --all -o downloads
  ebook-dl convert downloads/*.epub

選項:
  -h, --help     顯示幫助訊息
  -v, --version  顯示版本號

向後兼容:
  舊命令仍然可用:
    python -m books_dl download <id>  →  ebook-dl books download <id>
    python -m books_dl convert <file> →  ebook-dl convert <file>
"""
    print(help_text)


if __name__ == '__main__':
    sys.exit(main())
