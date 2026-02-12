#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
統一電子書下載器 (ebook-dl)
"""

from ebook_dl.cli import main

__version__ = "1.0.0"
__all__ = ['main']


def start():
    """入口函數"""
    return main()
