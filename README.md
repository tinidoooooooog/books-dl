# 博客來電子書下載器 (Books.com.tw eBook Downloader)

這是一個用於下載博客來(books.com.tw)電子書的工具，支援將已購買的電子書轉換為 EPUB 格式。

> **注意**：此工具僅供下載**你已購買**的電子書，請遵守版權法律和服務條款。

## ✨ 特色

- 📚 下載已購買的博客來電子書
- 📖 自動轉換為標準 EPUB 格式
- 🔒 支援網頁版認證（無需 APP）
- 🚀 批次下載支援

## 📋 系統需求

- Python 3.6+
- Windows / macOS / Linux
- 有效的博客來帳號及已購買的電子書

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

### 4. 下載電子書

```bash
python -m books_dl <書籍ID>
```

**如何獲取書籍 ID**：
1. 在博客來閱讀器打開書籍
2. 查看 URL，找到 `book_uni_id=` 參數
3. 例如：`https://viewer-ebook.books.com.tw/viewer/epub_v3/?book_uni_id=E050197985_reflowable_normal`
4. 書籍 ID 就是：`E050197985_reflowable_normal`

**範例**：
```bash
python -m books_dl E050197985_reflowable_normal
```

下載的 EPUB 檔案會保存在 `downloads/` 資料夾。

## 📁 專案結構

```
books-dl/
├── books_dl/              # 主程式碼
│   ├── __init__.py       # 入口點（已修改）
│   ├── __main__.py       # 命令行入口
│   ├── client.py         # API 客戶端（已修改）
│   ├── epub/             # EPUB 處理
│   └── utils/            # 工具函數（已修改）
├── convert_table.py      # Cookies 表格轉換工具（新增）
├── export_cookies.py     # JSON Cookies 轉換工具（新增）
├── cookie.txt            # Cookies 文件（需自行創建）
├── config.json           # 配置文件（需自行創建）
├── downloads/            # 下載的電子書存放處
├── requirements.txt      # Python 依賴
└── README.md            # 本文件
```

## 🛠️ 程式碼修改說明

此專案基於原作者的程式碼進行了以下關鍵修改，以支援網頁版認證：

### 修改內容

1. **books_dl/__init__.py**
   - 移除強制的 `device_reg()` 調用
   - 添加使用說明提示
   - 優化錯誤處理

2. **books_dl/client.py**
   - 改進 Cookie 加載邏輯
   - 添加詳細的 API 錯誤信息
   - 支援網頁版 Cookies 認證

3. **books_dl/utils/decode.py**
   - 添加純 Python 版本的 `xorDecoder` fallback
   - 解決 Cython 編譯依賴問題

4. **新增工具**
   - `convert_table.py`: 從 DevTools 表格格式轉換 Cookies
   - `export_cookies.py`: 從 JSON 格式轉換 Cookies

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

### Q: 下載後的 EPUB 無法打開
**A:** 可能是 DRM 保護或下載不完整
- 檢查文件大小是否正常
- 嘗試用不同的 EPUB 閱讀器打開
- 重新下載

### Q: 如何批次下載多本書？
**A:** 創建一個腳本：
```bash
#!/bin/bash
python -m books_dl E050197985_reflowable_normal
python -m books_dl E050197986_reflowable_normal
python -m books_dl E050197987_reflowable_normal
```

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
