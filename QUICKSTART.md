# 快速使用指南

## 🎯 最快 5 步開始使用

### 1. 安裝
```bash
pip install -r requirements.txt
pip install setuptools cython
```

### 2. 獲取 Cookies
1. 按 `F12` → `Ctrl+Shift+M` (移動端模式)
2. 登入 books.com.tw
3. 打開書架或任一本書
4. `F12` → `Application` → `Cookies`
5. 全選複製所有 cookies → 貼到 `cookies_table.txt`

### 3. 轉換 Cookies
```bash
python convert_table.py cookies_table.txt
```

### 4. 配置
```bash
# 生成 UUID
python -c "import uuid; print(uuid.uuid4())"

# 編輯 config.json，替換 YOUR_UUID_HERE
```

### 5. 下載
```bash
python -m books_dl download E050197985_reflowable_normal
```

固定版面影像書也使用同一個 `download <book_id>` 命令，自動輸出可搜尋 PDF，無須額外旗標。Windows 繁中 OCR 前置條件及支援布局請見 [固定版面 OCR](FIXED_LAYOUT_OCR.md)。

## 📝 完整配置範例

**config.json**:
```json
{
    "ua": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "timeout": 10,
    "device": "device_id=a1b2c3d4-e5f6-7890-abcd-ef1234567890&language=zh-TW&os_type=WEB&os_version=Windows%2010&screen_resolution=1920x1080&screen_dpi=96&device_vendor=Google+Inc.&device_model=web"
}
```

## ⚡ 重要提示

✅ **必須使用移動端模式**獲取 Cookies
✅ Cookies 應該有 **15-20 個**
✅ 包含重要的：`bid`, `gud`, `lpk`, `pd`, `CmsToken`, `DownloadToken`

❌ 不要只用 `document.cookie` (只能取得 4-5 個)
❌ 不要在桌面模式下獲取 Cookies

## 🔍 如何找書籍 ID

打開書籍閱讀頁面，URL 類似：
```
https://viewer-ebook.books.com.tw/viewer/epub_v3/?book_uni_id=E050197985_reflowable_normal
```

書籍 ID 就是 `book_uni_id=` 後面的部分：
```
E050197985_reflowable_normal
```

## 🐛 故障排除

| 問題 | 解決方案 |
|------|---------|
| "請重新登入" | 重新獲取 Cookies（移動端模式） |
| "找不到書" | 確認書籍 ID 格式正確（包含後綴） |
| "內部錯誤" | 檢查 Cookies 數量是否足夠 (15+) |
| 無法下載 | 確認已在博客來購買該書 |

## 📞 需要幫助？

查看完整 README：[README.md](README.md)
