#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
測試 kobo-book-downloader (Kobo 下載器) 的功能
"""

import unittest
import sys
import os
from unittest.mock import Mock, patch, MagicMock

# 添加 kobo-book-downloader 到 Python 路徑
kobo_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'kobo-book-downloader-master', 'kobo-book-downloader'))
sys.path.insert(0, kobo_path)


class TestKoboCommands(unittest.TestCase):
    """測試 Kobo 命令功能"""
    
    def test_import_commands(self):
        """測試是否能導入 Commands 模組"""
        try:
            from Commands import Commands
            self.assertTrue(hasattr(Commands, 'ShowUsage'))
        except ImportError as e:
            self.skipTest(f"無法導入 Commands: {e}")
    
    def test_sanitize_filename(self):
        """測試檔名清理功能"""
        try:
            from Commands import Commands
            
            # 測試正常檔名
            result = Commands._Commands__SanitizeFileName("Test Book.epub")
            self.assertEqual(result, "Test Book.epub")
            
            # 測試含有特殊字元的檔名
            result = Commands._Commands__SanitizeFileName("Test/Book\\Name")
            self.assertNotIn("/", result)
            self.assertNotIn("\\", result)
            
        except ImportError:
            self.skipTest("無法導入 Commands")


class TestKoboSettings(unittest.TestCase):
    """測試 Kobo 設定功能"""
    
    def test_import_settings(self):
        """測試是否能導入 Settings 模組"""
        try:
            from Settings import Settings
            settings = Settings()
            self.assertIsNotNone(settings)
        except ImportError as e:
            self.skipTest(f"無法導入 Settings: {e}")


class TestKoboApi(unittest.TestCase):
    """測試 Kobo API 功能"""
    
    def test_import_kobo(self):
        """測試是否能導入 Kobo 模組"""
        try:
            from Kobo import Kobo
            self.assertEqual(Kobo.Affiliate, "Kobo")
            self.assertEqual(Kobo.DeviceModel, "Kobo Aura ONE")
        except ImportError as e:
            self.skipTest(f"無法導入 Kobo: {e}")
    
    @patch('requests.Session')
    def test_kobo_initialization(self, mock_session):
        """測試 Kobo 物件初始化"""
        try:
            from Kobo import Kobo
            kobo = Kobo()
            self.assertIsNotNone(kobo.Session)
        except ImportError:
            self.skipTest("無法導入 Kobo")


class TestKoboDrmRemover(unittest.TestCase):
    """測試 Kobo DRM 移除功能"""
    
    def test_import_drm_remover(self):
        """測試是否能導入 DRM 移除模組"""
        try:
            from KoboDrmRemover import KoboDrmRemover
            self.assertTrue(callable(KoboDrmRemover.RemoveDrm))
        except ImportError as e:
            self.skipTest(f"無法導入 KoboDrmRemover: {e}")


def run_kobo_tests():
    """運行所有 kobo-book-downloader 測試"""
    print("=" * 60)
    print("測試 kobo-book-downloader (Kobo 下載器)")
    print("=" * 60)
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestKoboCommands))
    suite.addTests(loader.loadTestsFromTestCase(TestKoboSettings))
    suite.addTests(loader.loadTestsFromTestCase(TestKoboApi))
    suite.addTests(loader.loadTestsFromTestCase(TestKoboDrmRemover))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_kobo_tests()
    sys.exit(0 if success else 1)
