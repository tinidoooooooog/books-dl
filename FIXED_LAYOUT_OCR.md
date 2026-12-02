# 固定版面自動 OCR

照常下載即可，兩個入口使用同一份轉檔器：

```powershell
.venv\Scripts\python.exe -X utf8 -m books_dl download <book_id>
.venv\Scripts\python.exe -X utf8 -m ebook_dl books download <book_id>
```

輸出仍為 `downloads/<書名>.epub` 與 `downloads/<書名>.pdf`。已有 EPUB 也可執行 `python -m books_dl convert <檔案.epub>`。`-X utf8` 可避免 Windows 舊主控台編碼無法輸出命令列訊息；不控制 OCR 語言。

## 前置條件

- 沿用 `requirements.txt` 的 PyMuPDF 與 requests，不需 Pillow、Tesseract、額外 Python WinRT 套件或外部腳本。OCR helper 隨 checkout／Python 套件提供。
- 固定版面 OCR 需要 Windows 10/11、內建 Windows PowerShell 5.1，以及繁體中文 OCR 功能 `Language.OCR~~~zh-TW~0.0.1.0`。Windows 的「選用功能／語言選項」須已啟用對應 OCR，PowerShell 執行原則須允許本專案的 `windows_ocr.ps1`。程式不會修改原則或下載模型。
- 本次實測使用原專案 `.venv` 的 Python 3.13.14、PyMuPDF 1.27.1。執行程式僅使用現有依賴與標準函式庫，未新增 Python 語法版本要求。
- 文字書不啟動 Windows OCR，其他平台仍走原有 PyMuPDF 文字書轉檔路徑。

[Windows OCR 官方說明](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine)列出語言檢查、影像尺寸上限與辨識介面。

## 支援範圍與保留方式

轉檔器從 EPUB 的 `rendition:layout`、spine item 屬性及 XHTML viewport 判斷固定版面，不依賴書名或書籍 ID。依 spine 順序每個內容項目產生一頁，不將 manifest 檔名排序當成頁序，也不額外加入標記為 `nav` 的導覽頁。

目前支援每頁一張填滿 viewport 的點陣影像，可包在單純的 div 中。支援簡單 tag／id／class CSS、零邊距、原點絕對定位、像素／百分比尺寸及恆等變形；頁框以 viewport 尺寸建立，影像依原有 CSS 尺寸放置。OCR 前把透明影像合成於白底，必要時只縮小供辨識的影像，PDF 保留原影像。繁中與英文辨識文字以不可見文字層寫入，不改動頁面圖像。

整本固定版面書若包含多張影像、SVG、可見 XHTML 文字、混合布局、非原點變形、不支援的 CSS 或不完整頁面，會明確失敗，避免忽略內容後產生表面成功的 PDF。一般文字書若僅封面或少數插圖指定固定版面，仍維持原有文字書轉檔方式。這個保守的支援範圍不是通用瀏覽器排版引擎。

## 失敗與進度

OCR 以背景程序執行，顯示 `OCR: 已完成頁數/總頁數 pages`，不輸出辨識內文。缺少平台、語言或 helper、程序中止、辨識失敗、整本無文字或輸出驗證失敗時，轉檔回傳失敗，下載命令不宣告成功；兩個 `python -m` 入口也以非零 exit code 回報失敗。

EPUB 與 PDF 都先寫入同目錄的唯一暫存檔。PDF 通過頁數與文字層檢查才原子替換最終檔案；失敗時清理暫存檔，既有 PDF 保留。下載資源失敗也保留既有 EPUB；若 EPUB 已下載完成而 OCR 失敗，該 EPUB 可供稍後重試。

空白／純圖頁可能沒有可辨識文字，這些頁仍保留。OCR 可能誤字、漏字、改變閱讀順序；搜尋與引用結果應核對原圖。程式不把購買內容或 OCR 結果送到雲端服務。

## 驗證

```powershell
.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.venv\Scripts\python.exe -X utf8 -m compileall -q books_dl ebook_dl tests convert_table.py setup.py
git diff --check
```

合成測試涵蓋兩個轉檔入口、CLI 到 client 的實際 routing、spine 順序／頁數／尺寸、中文字擷取與搜尋、影像像素保留、文字書與既有 PyMuPDF 輸出一致、OCR 缺失／中途失敗及既有檔案保護。測試 fixture 不含購買書籍內容。

本次另以真實 Windows OCR 辨識合成中文字，並透過 CLI／client 的正常下載後轉檔路徑，以本機已下載 EPUB 提供資源，驗證 399 頁固定版面書；沒有重複向書商下載，也沒有使用先前的獨立 OCR 腳本。另檢查文字書的頁數、文字及代表頁像素。實際檔案大小與擷取文字量按此次工作的 200 MB／500,000 words 上限核對，不將這些數值視為已查證的現行 NotebookLM 官方限制。
