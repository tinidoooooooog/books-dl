"""
向後兼容模組 - books_dl 已遷移到 ebook_dl
此模組保留舊命令接口並路由到新架構
"""
import sys
import warnings

# 顯示棄用警告
warnings.warn(
    "books_dl 已遷移到 ebook_dl。請使用新命令：\n"
    "  python -m ebook_dl books login\n"
    "  python -m ebook_dl books download <book_id>\n"
    "  python -m ebook_dl convert <epub_file>\n"
    "舊命令將繼續工作，但建議遷移到新接口。",
    DeprecationWarning,
    stacklevel=2
)

# 向後兼容 - 導入舊的功能
from ebook_dl.platforms.books import extract_book_id

def start():
    """向後兼容的入口點 - 路由到新的 ebook_dl 接口"""
    print("\n⚠️  注意：books_dl 已遷移到 ebook_dl")
    print("建議使用新命令：")
    print("  python -m ebook_dl books login")
    print("  python -m ebook_dl books download <book_id>")
    print("  python -m ebook_dl convert <epub_file>")
    print()
    
    if len(sys.argv) < 2:
        print("用法：")
        print("  登入:        python -m books_dl login")
        print("  下載書籍:    python -m books_dl download <book_id或URL>")
        print("  轉換 EPUB:   python -m books_dl convert <epub檔案>")
        print()
        print("範例：")
        print("  python -m books_dl login")
        print("  python -m books_dl download E050197985_reflowable_normal")
        print("  python -m books_dl convert downloads/影響力.epub")
        return
    
    command = sys.argv[1]
    
    # 路由到新的 ebook_dl 接口
    from ebook_dl.cli import main as ebook_main
    
    if command == 'login':
        sys.argv = ['ebook_dl', 'books', 'login']
        return ebook_main()
    elif command == 'download':
        if len(sys.argv) < 3:
            print("❌ 請提供書籍 ID 或 URL")
            return 1
        sys.argv = ['ebook_dl', 'books', 'download', sys.argv[2]]
        return ebook_main()
    elif command == 'convert':
        if len(sys.argv) < 3:
            print("❌ 請提供要轉換的 EPUB 檔案路徑")
            return 1
        sys.argv = ['ebook_dl', 'convert'] + sys.argv[2:]
        return ebook_main()
    else:
        print(f"❌ 未知的命令: {command}")
        print()
        print("可用的命令:")
        print("  login    - 登入並註冊裝置")
        print("  download - 下載書籍")
        print("  convert  - 轉換 EPUB 為 PDF")
        return 1
