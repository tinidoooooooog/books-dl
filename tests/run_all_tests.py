#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
運行所有測試的主測試腳本
在重構前驗證兩個工具的核心功能
"""

import sys
import os

# 確保能找到測試模組
tests_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(tests_dir)
sys.path.insert(0, project_root)
sys.path.insert(0, tests_dir)

from test_books_dl import run_books_dl_tests
from test_kobo_downloader import run_kobo_tests


def main():
    print("\n" + "=" * 70)
    print("重構前測試 - 驗證兩個工具的現有功能")
    print("=" * 70)
    print()
    
    results = {}
    
    # 測試 books_dl
    print("\n【階段 1/2】測試 books_dl (博客來下載器)")
    print("-" * 70)
    try:
        results['books_dl'] = run_books_dl_tests()
    except Exception as e:
        print(f"❌ books_dl 測試失敗: {e}")
        results['books_dl'] = False
    
    print()
    
    # 測試 kobo-book-downloader
    print("\n【階段 2/2】測試 kobo-book-downloader (Kobo 下載器)")
    print("-" * 70)
    try:
        results['kobo'] = run_kobo_tests()
    except Exception as e:
        print(f"❌ kobo-book-downloader 測試失敗: {e}")
        results['kobo'] = False
    
    # 顯示測試總結  
    print()
    print("=" * 70)
    print("測試總結")
    print("=" * 70)
    print(f"books_dl (博客來):         {'✅ 通過' if results.get('books_dl') else '❌ 失敗'}")
    print(f"kobo-book-downloader (Kobo): {'✅ 通過' if results.get('kobo') else '❌ 失敗'}")
    print("=" * 70)
    
    all_passed = all(results.values())
    
    if all_passed:
        print()
        print("🎉 所有測試通過！可以開始重構。")
        print()
        return 0
    else:
        print()
        print("⚠️  部分測試失敗，建議先修復問題再開始重構。")
        print()
        return 1


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)
