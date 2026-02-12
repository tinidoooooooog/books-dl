#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
電子書下載器基礎平台類別
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict


class BasePlatform(ABC):
    """電子書平台基礎類別"""
    
    def __init__(self):
        self.name = "Unknown"
    
    @abstractmethod
    def login(self) -> bool:
        """
        登入平台
        
        Returns:
            bool: 登入成功返回 True
        """
        pass
    
    @abstractmethod
    def download(self, book_id: str, output_path: str = None) -> bool:
        """
        下載書籍
        
        Args:
            book_id: 書籍ID
            output_path: 輸出路徑
            
        Returns:
            bool: 下載成功返回 True
        """
        pass
    
    def list_books(self, **kwargs) -> List[Dict]:
        """
        列出書籍（可選實作）
        
        Returns:
            List[Dict]: 書籍列表
        """
        raise NotImplementedError(f"{self.name} 平台不支援列出書籍功能")
    
    def get_book_info(self, book_id: str) -> Optional[Dict]:
        """
        獲取書籍資訊（可選實作）
        
        Args:
            book_id: 書籍ID
            
        Returns:
            Optional[Dict]: 書籍資訊
        """
        raise NotImplementedError(f"{self.name} 平台不支援獲取書籍資訊功能")
