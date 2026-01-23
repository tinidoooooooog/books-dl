#!/usr/bin/env python3
"""
批次下載博客來電子書

使用方法：
1. 在 book_ids 列表中添加你要下載的書籍 ID
2. 運行：python batch_download.py
"""

import subprocess
import sys
from pathlib import Path

# 在這裡添加你要下載的書籍 ID
book_ids = [
    # "E050197985_reflowable_normal",
    # "E050197986_reflowable_normal",
    # 在這裡添加更多書籍 ID...
]

def download_book(book_id):
    """下載單本書籍"""
    print(f"\n{'='*60}")
    print(f"正在下載：{book_id}")
    print(f"{'='*60}\n")
    
    try:
        result = subprocess.run(
            [sys.executable, "-m", "books_dl", book_id],
            check=True,
            capture_output=False
        )
        print(f"✅ 成功下載：{book_id}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ 下載失敗：{book_id}")
        print(f"   錯誤代碼：{e.returncode}")
        return False
    except Exception as e:
        print(f"❌ 發生錯誤：{book_id}")
        print(f"   錯誤信息：{e}")
        return False

def main():
    if not book_ids:
        print("❌ 錯誤：book_ids 列表為空！")
        print("請編輯此文件，在 book_ids 列表中添加書籍 ID。")
        print("\n範例：")
        print('book_ids = [')
        print('    "E050197985_reflowable_normal",')
        print('    "E050197986_reflowable_normal",')
        print(']')
        return
    
    # 確保 downloads 目錄存在
    downloads_dir = Path("downloads")
    downloads_dir.mkdir(exist_ok=True)
    
    print(f"準備下載 {len(book_ids)} 本書籍...\n")
    
    success_count = 0
    failed_books = []
    
    for i, book_id in enumerate(book_ids, 1):
        print(f"\n進度：{i}/{len(book_ids)}")
        
        if download_book(book_id):
            success_count += 1
        else:
            failed_books.append(book_id)
    
    # 顯示總結
    print(f"\n{'='*60}")
    print("下載完成！")
    print(f"{'='*60}")
    print(f"✅ 成功：{success_count} 本")
    print(f"❌ 失敗：{len(failed_books)} 本")
    
    if failed_books:
        print("\n失敗的書籍：")
        for book_id in failed_books:
            print(f"  - {book_id}")

if __name__ == "__main__":
    main()
