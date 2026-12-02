# 電子書下載工具集 (eBook Downloader Collection)

這個專案包含多個電子書平台的下載工具，支援將已購買的電子書下載並轉換為標準格式。

> **注意**：此工具僅供下載**你已購買**的電子書，請遵守版權法律和服務條款。

下載固定版面影像書時，現在會自動保留原頁序、尺寸並加上可搜尋的繁體中文 OCR 文字層。需 Windows 10/11 及已安裝的繁中 OCR；一般文字書維持原有轉檔方式。支援布局、錯誤處理與驗證方法見 [固定版面 OCR](FIXED_LAYOUT_OCR.md)。

## 📚 工具清單

### 1. **books_dl** - 博客來電子書下載器
用於下載 [博客來 (books.com.tw)](https://www.books.com.tw/) 的電子書

- ✅ 下載已購買的博客來電子書
- ✅ 自動轉換為標準 EPUB 格式
- ✅ 自動轉換 EPUB 為 PDF（使用 PyMuPDF）
- ✅ 支援網頁版認證（無需 APP）
- ✅ 批次下載與轉換支援

**使用方式：**
```bash
# 登入
python -m books_dl login

# 下載書籍
python -m books_dl download E050197985_reflowable_normal

# 轉換 EPUB 為 PDF
python -m books_dl convert downloads/書名.epub

# 批次轉換
python -m books_dl convert downloads/*.epub
```

### 2. **kobo-book-downloader** - Kobo 電子書下載器
用於下載 [Kobo](https://www.kobo.com/) 的電子書

- 位於 `kobo-book-downloader-master/` 目錄
- 詳細使用說明請參考該目錄下的 README.md

---

## 📋 系統需求

- Python 3.6+
- Windows / macOS / Linux
- 有效的電子書平台帳號及已購買的電子書

---

# 博客來電子書下載器 (Books.com.tw) - 詳細說明

## ✨ 特色

- 📚 下載已購買的博客來電子書
- 📖 自動轉換為標準 EPUB 格式
- 📄 自動轉換 EPUB 為 PDF（無超時限制）
- 🔒 支援網頁版認證（無需 APP）
- 🚀 批次下載與轉換支援

## 🚀 快速開始

### 1. 安裝依賴

```bash
# 克隆專案
git clone https://github.com/lifegpc/books-dl.git
cd books-dl

# 創建虛擬環境（推薦）
python -m venv .venv

# 啟動虛擬環境
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 安裝依賴
pip install -r requirements.txt
pip install setuptools cython
```

### 2. 獲取 Cookies（重要！）

這是最關鍵的步驟，需要從瀏覽器獲取完整的認證 cookies。

#### 方法 1：使用轉換工具（推薦）

1. **在瀏覽器中模擬移動端**
   - 按 `F12` 打開開發者工具
   - 按 `Ctrl+Shift+M` 切換到移動端模式
   - 選擇設備：**Pixel 5** 或 **iPhone 12 Pro**

2. **登入博客來**
   - 訪問：https://www.books.com.tw/
   - 登入你的帳號

3. **打開書架或任一電子書**
   - 訪問書架：https://www.books.com.tw/web/sys_bbotm/books/mybook
   - 或直接打開任一本書閱讀

4. **導出 Cookies**
   - 保持 F12 開啟
   - 轉到 **Application** → **Cookies** → `https://www.books.com.tw`
   - **選擇所有 cookies** (Ctrl+A)
   - **複製** (Ctrl+C)
   - 貼到新文件 `cookies_table.txt`

5. **轉換格式**
   ```bash
   python convert_table.py cookies_table.txt
   ```

成功後會生成 `cookie.txt`，包含約 15-20 個 cookies。

#### 方法 2：使用瀏覽器擴展（備用）

1. 安裝 [EditThisCookie](https://chrome.google.com/webstore/detail/editthiscookie/) 擴展
2. 登入博客來並打開書架
3. 點擊擴展圖標 → Export
4. 選擇 **Netscape HTTP Cookie File** 格式
5. 保存為 `cookie.txt`

### 3. 配置文件

創建 `config.json`：

```json
{
    "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "timeout": 10,
    "device": "device_id=YOUR_UUID_HERE&language=zh-TW&os_type=WEB&os_version=Windows%2010&screen_resolution=1920x1080&screen_dpi=96&device_vendor=Google+Inc.&device_model=web"
}
```

**生成 UUID**：
```powershell
# Windows PowerShell
[guid]::NewGuid()

# 或使用 Python
python -c "import uuid; print(uuid.uuid4())"
```

將生成的 UUID 替換 `YOUR_UUID_HERE`。

### 4. 使用電子書下載器

#### 登入並註冊裝置
```bash
python -m books_dl login
```

#### 下載電子書

```bash
# 使用書籍 ID
python -m books_dl download E050197985_reflowable_normal

# 或使用完整 URL
python -m books_dl download "https://viewer-ebook.books.com.tw/viewer/epub_v3/?book_uni_id=E050197985_reflowable_normal"
```

**如何獲取書籍 ID**：
1. 在博客來閱讀器打開書籍
2. 查看 URL，找到 `book_uni_id=` 參數
3. 例如：`https://viewer-ebook.books.com.tw/viewer/epub_v3/?book_uni_id=E050197985_reflowable_normal`
4. 書籍 ID 就是：`E050197985_reflowable_normal`

下載的檔案會保存在 `downloads/` 資料夾，同時自動產生：
- ✅ `書名.epub` - EPUB 格式電子書
- ✅ `書名.pdf` - PDF 格式電子書（自動轉換）

#### EPUB 轉 PDF（獨立使用）

如果只想轉換現有的 EPUB 檔案為 PDF：

```bash
# 轉換單個檔案
python -m books_dl convert downloads/書名.epub

# 批次轉換所有 EPUB
python -m books_dl convert downloads/*.epub

# 轉換整個目錄
python -m books_dl convert downloads
```

**特點：**
- ✅ 使用 PyMuPDF 進行轉換
- ✅ 無 60 秒超時限制（不像 ebook-convert）
- ✅ 支援中文字體
- ✅ 自動處理複雜的 EPUB 結構

---

## 📖 完整命令參考

```bash
# 查看所有可用命令
python -m books_dl

# 登入
python -m books_dl login

# 下載書籍（自動轉換 EPUB 和 PDF）
python -m books_dl download <book_id或URL>

# 轉換 EPUB 為 PDF
python -m books_dl convert <epub檔案>
python -m books_dl convert downloads/*.epub  # 批次轉換
```

## 📁 專案結構

```
books-dl/
├── books_dl/                    # 博客來下載器主程式碼
│   ├── __init__.py             # 命令行入口（已優化）
│   ├── __main__.py             # 程式進入點
│   ├── client.py               # API 客戶端（已修改）
│   ├── epub_converter.py      # EPUB 轉 PDF 模組（新增）
│   ├── epub/                   # EPUB 處理
│   └── utils/                  # 工具函數（已修改）
├── kobo-book-downloader-master/ # Kobo 下載器
│   └── kobo-book-downloader/   # Kobo 主程式
├── convert_table.py            # Cookies 表格轉換工具（新增）
├── export_cookies.py           # JSON Cookies 轉換工具（新增）
├── cookie.txt                  # Cookies 文件（需自行創建）
├── config.json                 # 配置文件（需自行創建）
├── downloads/                  # 下載的電子書存放處
├── requirements.txt            # Python 依賴
└── README.md                   # 本文件
```

## 🛠️ 程式碼修改說明

此專案基於原作者的程式碼進行了以下關鍵修改，以支援網頁版認證和 PDF 轉換：

### 修改內容

1. **books_dl/__init__.py**
   - 重構為子命令結構：`login`, `download`, `convert`
   - 移除強制的 `device_reg()` 調用
   - 添加詳細的使用說明提示
   - 添加 EPUB 轉 PDF 命令支援
   - 優化錯誤處理

2. **books_dl/client.py**
   - 改進 Cookie 加載邏輯
   - 添加詳細的 API 錯誤信息
   - 支援網頁版 Cookies 認證
   - 整合 epub_converter 自動轉換 PDF

3. **books_dl/epub_converter.py**（新增）
   - 使用 PyMuPDF (fitz) 進行 EPUB 到 PDF 轉換
   - 無超時限制（解決 ebook-convert 的 60 秒問題）
   - 支援單個和批次轉換
   - 提供 `convert_epub_to_pdf()` 和 `batch_convert()` 函數

4. **books_dl/utils/decode.py**
   - 添加純 Python 版本的 `xorDecoder` fallback
   - 解決 Cython 編譯依賴問題

5. **新增工具**
   - `convert_table.py`: 從 DevTools 表格格式轉換 Cookies
   - `export_cookies.py`: 從 JSON 格式轉換 Cookies
   - `test_epub_to_pdf.py`: EPUB 轉 PDF 測試腳本

### 依賴更新

更新 `requirements.txt` 移除 `pypandoc`，改用 `PyMuPDF`：
- ✅ PyMuPDF: 更快速、無超時限制的 PDF 轉換
- ✅ 支援 Windows/macOS/Linux
- ✅ 不需要外部依賴（如 Calibre）

## ❓ 常見問題

### Q: 出現 "請重新登入" 錯誤
**A:** Cookies 可能過期或不完整
- 確保使用**移動端模式**獲取 Cookies
- 確保打開了書架或電子書頁面後才導出
- Cookies 應該有 15-20 個，包括 `bid`, `gud`, `lpk`, `pd`, `CmsToken`, `DownloadToken`

### Q: 如何確認 Cookies 是否正確？
**A:** 檢查 `cookie.txt` 文件：
```bash
# 查看 cookie 數量
wc -l cookie.txt  # Linux/Mac
(Get-Content cookie.txt).Count  # Windows PowerShell

# 應該有 15+ 行（除去註釋）
```

### Q: 書籍 ID 格式錯誤
**A:** 確保使用完整的 ID，包括後綴
- ✅ 正確：`E050197985_reflowable_normal`
- ❌ 錯誤：`E050197985`

### Q: PDF 轉換超時或失敗
**A:** 本工具使用 PyMuPDF 無超時限制
- ✅ 不會有 ebook-convert 的 60 秒限制
- ✅ 可處理大型複雜的 EPUB
- ⚠️ 如果轉換失敗，檢查是否安裝了 PyMuPDF：`pip install PyMuPDF`

### Q: 下載後的 EPUB 無法打開
**A:** 可能是 DRM 保護或下載不完整
- 檢查文件大小是否正常
- 嘗試用不同的 EPUB 閱讀器打開
- 重新下載

### Q: 如何批次下載多本書？
**A:** 創建一個腳本：
```bash
# Windows PowerShell
@"
python -m books_dl download E050197985_reflowable_normal
python -m books_dl download E050197986_reflowable_normal
python -m books_dl download E050197987_reflowable_normal
"@ | Out-File -Encoding utf8 download_books.ps1

.\download_books.ps1
```

### Q: 如何只下載 EPUB 不轉換 PDF？
**A:** 目前下載會自動轉換，如果不需要 PDF 可以手動刪除或修改 `client.py`

### Q: 我要下載 Kobo 的書怎麼辦？
**A:** 使用 `kobo-book-downloader-master` 目錄下的工具
- 請參考該目錄的 README.md
- 這是獨立的下載器，用於 Kobo 平台

## 🔐 安全性與隱私

- ⚠️ **不要分享你的 `cookie.txt` 和 `config.json` 文件**
- 🔒 Cookies 包含你的登入憑證
- 🗑️ 定期更新 Cookies（當無法下載時）
- 📝 已添加到 `.gitignore`：`cookie.txt`, `config.json`

## 📜 授權

本專案遵循原作者的授權條款（GPL-3.0）。

## 🙏 致謝

- 原作者：[lifegpc](https://github.com/lifegpc)
- 原專案：[books-dl](https://github.com/lifegpc/books-dl)

## ⚖️ 免責聲明

此工具僅供**個人學習和合法使用**。請遵守：
- 📖 僅下載你**已購買**的電子書
- 🚫 不得用於盜版或非法分發
- ⚖️ 遵守博客來服務條款和當地版權法律

使用本工具所產生的任何法律責任由使用者自行承擔。

---

如有問題或建議，歡迎提交 Issue！
