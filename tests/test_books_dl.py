#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
測試 books_dl (博客來下載器) 的功能
"""

import unittest
import sys
import os
from unittest.mock import Mock, patch
from io import StringIO

# 添加專案根目錄到 Python 路徑
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from books_dl import extract_book_id
from books_dl.epub_converter import convert_epub_to_pdf


class TestBookIdExtraction(unittest.TestCase):
    """測試書籍 ID 提取功能"""
    
    def test_extract_from_url(self):
        """測試從 URL 提取 book_id"""
        url = "https://viewer-ebook.books.com.tw/viewer/epub_v3/?book_uni_id=E050197985_reflowable_normal"
        book_id = extract_book_id(url)
        self.assertEqual(book_id, "E050197985_reflowable_normal")
    
    def test_extract_from_direct_id(self):
        """測試直接使用 book_id"""
        book_id_input = "E050197985_reflowable_normal"
        book_id = extract_book_id(book_id_input)
        self.assertEqual(book_id, "E050197985_reflowable_normal")
    
    def test_extract_from_malformed_url(self):
        """測試錯誤格式的 URL"""
        url = "https://www.books.com.tw/some/path"
        book_id = extract_book_id(url)
        self.assertIsNone(book_id)


class TestEpubConverter(unittest.TestCase):
    """測試 EPUB 轉 PDF 功能"""
    
    def test_convert_function_exists(self):
        """測試轉換函數是否存在"""
        self.assertTrue(callable(convert_epub_to_pdf))
    
    def test_convert_nonexistent_file(self):
        """測試轉換不存在的檔案"""
        result = convert_epub_to_pdf("nonexistent.epub", "output.pdf", verbose=False)
        self.assertFalse(result)
    
class TestBooksDlCommands(unittest.TestCase):
    """測試 books_dl 命令行接口"""
    
    @patch('sys.argv', ['books_dl'])
    @patch('sys.stdout', new_callable=StringIO)
    def test_no_arguments_shows_help(self, mock_stdout):
        """測試無參數時顯示幫助"""
        from books_dl import start
        start()
        output = mock_stdout.getvalue()
        self.assertIn("用法", output)
        self.assertIn("login", output)
        self.assertIn("download", output)
        self.assertIn("convert", output)
    
    @patch('sys.argv', ['books_dl', 'unknown'])
    @patch('sys.stdout', new_callable=StringIO)
    def test_unknown_command(self, mock_stdout):
        """測試未知命令"""
        from books_dl import start
        start()
        output = mock_stdout.getvalue()
        self.assertIn("未知的命令", output)


def run_books_dl_tests():
    """運行所有 books_dl 測試"""
    print("=" * 60)
    print("測試 books_dl (博客來下載器)")
    print("=" * 60)
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestBookIdExtraction))
    suite.addTests(loader.loadTestsFromTestCase(TestEpubConverter))
    suite.addTests(loader.loadTestsFromTestCase(TestBooksDlCommands))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_books_dl_tests()
    sys.exit(0 if success else 1)
