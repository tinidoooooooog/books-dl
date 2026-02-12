# 電子書下載器 - 重構設計文檔

## 目標
將 `books_dl` (博客來) 和 `kobo-book-downloader` (Kobo) 合併為統一的電子書下載工具 `ebook-dl`

## 統一命令結構

### 命令格式
```bash
python -m ebook_dl <platform> <command> [arguments]
```

### 支援平台
- `books` - 博客來 (books.com.tw)
- `kobo` - Kobo

### 共用命令
| 命令 | 說明 | 範例 |
|------|------|------|
| `login` | 登入並認證 | `ebook-dl books login` |
| `download` | 下載書籍 | `ebook-dl books download <book_id>` |
| `list` | 列出書籍 | `ebook-dl kobo list --all` |
| `convert` | 轉換格式 | `ebook-dl convert <file.epub>` |

### 完整命令對照表

#### 博客來 (books) 命令
```bash
# 登入
python -m ebook_dl books login

# 下載書籍
python -m ebook_dl books download <book_id>
python -m ebook_dl books download <url>

# 轉換 EPUB 為 PDF
python -m ebook_dl convert <epub_file>
python -m ebook_dl convert <directory>/*.epub
```

#### Kobo 命令
```bash
# 登入
python -m ebook_dl kobo login

# 列出書籍
python -m ebook_dl kobo list
python -m ebook_dl kobo list --all

# 下載書籍
python -m ebook_dl kobo download <book_id> <output_path>
python -m ebook_dl kobo download --all <output_path>

# 互動式選擇下載
python -m ebook_dl kobo pick <output_path>
python -m ebook_dl kobo pick <output_path> --all

# 列出願望清單
python -m ebook_dl kobo wishlist

# 顯示配置檔位置
python -m ebook_dl kobo info
```

## 專案結構

```
ebook_dl/
├── __init__.py           # 主入口，命令路由
├── __main__.py           # 程式進入點
├── platforms/            # 各平台實作
│   ├── __init__.py
│   ├── base.py          # 基礎類別
│   ├── books/           # 博客來平台
│   │   ├── __init__.py
│   │   ├── client.py    # API 客戶端
│   │   └── commands.py  # 命令實作
│   └── kobo/            # Kobo 平台
│       ├── __init__.py
│       ├── api.py       # Kobo API
│       ├── commands.py  # 命令實作
│       ├── drm.py       # DRM 移除
│       └── settings.py  # 設定管理
├── converters/          # 格式轉換器
│   ├── __init__.py
│   └── epub_to_pdf.py  # EPUB 轉 PDF
├── utils/               # 共用工具
│   ├── __init__.py
│   ├── epub/           # EPUB 處理
│   └── decode.py       # 解碼工具
└── cli.py               # 命令行介面

tests/
├── test_books_platform.py
├── test_kobo_platform.py
├── test_converters.py
└── test_integration.py
```

## 核心類別設計

### BasePlatform (基礎平台類別)
```python
class BasePlatform(ABC):
    @abstractmethod
    def login(self):
        """登入平台"""
        pass
    
    @abstractmethod
    def download(self, book_id, output_path):
        """下載書籍"""
        pass
    
    @abstractmethod
    def list_books(self, **kwargs):
        """列出書籍"""
        pass
```

### BooksPlatform (博客來)
```python
class BooksPlatform(BasePlatform):
    def login(self):
        # 使用現有的 Client.device_reg()
        pass
    
    def download(self, book_id, output_path):
        # 使用現有的下載邏輯
        # 自動轉換為 PDF
        pass
```

### KoboPlatform (Kobo)
```python
class KoboPlatform(BasePlatform):
    def login(self):
        # 使用現有的 Kobo.Login()
        pass
    
    def download(self, book_id, output_path):
        # 使用現有的下載邏輯
        # DRM 移除
        pass
    
    def list_books(self, show_all=False):
        # 列出書籍
        pass
    
    def pick_books(self, output_path, show_all=False):
        # 互動式選擇
        pass
```

## 遷移計劃

### 階段 1: 建立新架構
1. ✅ 創建 `ebook_dl` 目錄結構
2. ✅ 實作基礎類別 `BasePlatform`
3. ✅ 創建命令行介面 `cli.py`

### 階段 2: 遷移博客來 (books_dl)
1. ✅ 將 `books_dl/client.py` 遷移到 `ebook_dl/platforms/books/`
2. ✅ 將 `books_dl/epub_converter.py` 遷移到 `ebook_dl/converters/`
3. ✅ 將 `books_dl/utils/` 遷移到 `ebook_dl/utils/`
4. ✅ 實作 `BooksPlatform` 類別
5. ✅ 測試博客來功能

### 階段 3: 遷移 Kobo
1. ✅ 將 kobo 相關程式碼遷移到 `ebook_dl/platforms/kobo/`
2. ✅ 實作 `KoboPlatform` 類別
3. ✅ 整合 DRM 移除功能
4. ✅ 測試 Kobo 功能

### 階段 4: 整合測試
1. ✅ 更新所有測試
2. ✅ 完整功能測試
3. ✅ 更新文檔

## 向後兼容

保留原有命令作為別名：
```bash
# 舊命令仍然可用
python -m books_dl download <book_id>  # 等同於 ebook-dl books download
python -m kobo_dl list                # 等同於 ebook-dl kobo list (新建)
```

## 配置檔案

### 博客來配置 (config_books.json)
```json
{
    "ua": "...",
    "timeout": 10,
    "device": "..."
}
```

### Kobo 配置 (config_kobo.json)
```json
{
    "device_id": "...",
    "access_token": "...",
    "refresh_token": "..."
}
```

## 依賴管理

更新 `requirements.txt`:
```
requests
PyMuPDF
colorama
```

## 預期效果

1. ✅ 統一的命令行介面
2. ✅ 更清晰的程式碼結構
3. ✅ 易於擴展新平台
4. ✅ 更好的測試覆蓋
5. ✅ 完整的文檔
