#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
EPUB to PDF 轉換器模組
"""

import fitz  # PyMuPDF
import os


def convert_epub_to_pdf(epub_path, pdf_path=None, verbose=True):
    """
    將 EPUB 檔案轉換為 PDF
    
    Args:
        epub_path: EPUB 檔案路徑
        pdf_path: PDF 輸出路徑 (可選，預設為同名 .pdf)
        verbose: 是否顯示詳細訊息
        
    Returns:
        bool: 轉換成功返回 True，失敗返回 False
    """
    # 檢查檔案是否存在
    if not os.path.exists(epub_path):
        if verbose:
            print(f"❌ 檔案不存在: {epub_path}")
        return False
    
    # 如果沒有指定輸出路徑，使用同名 .pdf
    if pdf_path is None:
        pdf_path = epub_path.rsplit('.', 1)[0] + '.pdf'
    
    if verbose:
        print(f"正在讀取 EPUB: {epub_path}")
    
    try:
        # 使用 PyMuPDF 打開 EPUB 並轉換為 PDF
        doc = fitz.open(epub_path)
        
        if verbose:
            print(f"書籍資訊:")
            if doc.metadata.get('title'):
                print(f"  書名: {doc.metadata['title']}")
            if doc.metadata.get('author'):
                print(f"  作者: {doc.metadata['author']}")
            print(f"  頁數: {len(doc)}")
            print(f"正在轉換為 PDF: {pdf_path}")
        
        # 轉換為 PDF
        pdf_bytes = doc.convert_to_pdf()
        doc.close()
        
        # 儲存 PDF
        with open(pdf_path, 'wb') as f:
            f.write(pdf_bytes)
        
        if verbose:
            file_size = os.path.getsize(pdf_path) / 1024 / 1024
            print(f"✅ PDF 轉換完成: {pdf_path}")
            print(f"   檔案大小: {file_size:.2f} MB")
        
        return True
        
    except ImportError:
        if verbose:
            print(f"⚠️ 缺少必要套件，請執行: pip install PyMuPDF")
        return False
    except Exception as e:
        if verbose:
            print(f"⚠️ PDF 轉換失敗: {e}")
        return False


def batch_convert(epub_files, output_dir=None, verbose=True):
    """
    批次轉換多個 EPUB 檔案
    
    Args:
        epub_files: EPUB 檔案路徑列表
        output_dir: 輸出目錄 (可選)
        verbose: 是否顯示詳細訊息
        
    Returns:
        tuple: (成功數量, 失敗數量)
    """
    success_count = 0
    fail_count = 0
    
    for epub_file in epub_files:
        if output_dir:
            filename = os.path.basename(epub_file).rsplit('.', 1)[0] + '.pdf'
            pdf_file = os.path.join(output_dir, filename)
        else:
            pdf_file = None
        
        if verbose:
            print("=" * 60)
        
        if convert_epub_to_pdf(epub_file, pdf_file, verbose):
            success_count += 1
        else:
            fail_count += 1
        
        if verbose:
            print()
    
    return success_count, fail_count
