#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
博客來 (books.com.tw) API 客戶端
"""

from requests import Request, RequestException, Session
from http.cookiejar import MozillaCookieJar
from ebook_dl.utils.decode import getDecode, xorDecoder, imgKeyCode, sign_download_token
from ebook_dl.utils.epub import Container, Package
from ebook_dl.converters import convert_epub_to_pdf
from json import load as loadjson
from posixpath import dirname
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
from os.path import exists
from os import makedirs, replace, remove
from tempfile import NamedTemporaryFile
from subprocess import Popen, DEVNULL
from typing import Optional


def check_java(p: str):
    a = Popen([p, "-h"], stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)
    a.communicate()
    return a.wait() == 0


class Client:
    def __init__(self) -> None:
        self._ses = Session()
        self._cookies = MozillaCookieJar('./cookie.txt')
        try:
            self._cookies.load(ignore_discard=True)
        except FileNotFoundError:
            # Create empty cookie file if it doesn't exist
            self._cookies.save(ignore_discard=True)
        self._ses.cookies = self._cookies
        try:
            with open('./config.json', encoding="UTF-8") as f:
                self._cfg = loadjson(f)
        except FileNotFoundError:
            raise FileNotFoundError(
                "找不到 config.json 文件。請參考文檔創建配置文件，\n"
                "至少需要包含 'device' 參數，例如：\n"
                '{"device": "your_device_string_here"}'
            )
        if 'ua' in self._cfg:
            self._ses.headers['User-Agent'] = self._cfg['ua']
        self.timeout = self._cfg['timeout'] if 'timeout' in self._cfg and self._cfg['timeout'] else 10
        self._java = -1
        self._epubcheck = -1

    def __check_java(self) -> Optional[str]:
        if 'java' in self._cfg:
            if check_java(self._cfg['java']):
                return self._cfg['java']
        if check_java("java"):
            return "java"

    def check_java(self) -> Optional[str]:
        if self._java == -1:
            self._java = self.__check_java()
        return self._java

    def __epubcheck_enabled(self):
        if 'epubcheck' in self._cfg:
            ec = self._cfg['epubcheck']
            if exists(ec):
                return True
        return False

    def epubcheck_enabled(self) -> bool:
        if self._epubcheck == -1:
            self._epubcheck = self.__epubcheck_enabled()
        return self._epubcheck

    def save_cookies(self) -> None:
        self._cookies.save(ignore_discard=True)

    def book_download_url(self, bookId: str):
        # 使用 APP API 获取下载链接
        re = self._ses.get(
            f"https://appapi-ebook.books.com.tw/V1.7/CMSAPIApp/BookDownLoadURLII?book_uni_id={bookId}", timeout=self.timeout)
        data = re.json()
        if "download_link" not in data:
            if "error_message" in data:
                raise Exception(f"API 錯誤: {data['error_message']}")
            elif "message" in data:
                raise Exception(f"API 錯誤: {data['message']}")
            else:
                raise Exception("無法獲取下載連結，請確認登入狀態及書籍 ID。")
        return BookClient(data, self)

    def device_reg(self) -> None:
        re = self._ses.get(
            f"https://appapi-ebook.books.com.tw/V1.7/CMSAPIApp/DeviceReg?{self._cfg['device']}", timeout=self.timeout)
        self.device = re.json()
        if "name" in self.device:
            print("Name:", self.device["name"])
        else:
            print("Device registered. Response:", self.device)


class BookClient:
    def __init__(self, data, client: Client) -> None:
        self.data = data
        self.client = client
        if "download_link" not in data or "download_token" not in data:
            raise KeyError("API 響應缺少下載連結或 token。")
        self.download_link = data["download_link"]
        self.download_token = data["download_token"]
        self.checksum = imgKeyCode()

    def checkepub(self, path: str):
        if self.client.epubcheck_enabled():
            java = self.client.check_java()
            if java is not None:
                p = Popen([java, "-jar", self.client._cfg["epubcheck"], path])
                p.communicate()
                return p.wait() == 0

    def download(self):
        cbin = self.fetch_container()
        c = Container(cbin)
        root_file_path = c.rootfile()
        if root_file_path is None:
            raise ValueError("Can not find package file.")
        root_file_bin = self.fetch(root_file_path)
        root_file = Package(root_file_bin)
        base_dir = dirname(root_file_path)
        title = root_file.title().text
        print("Title:", title)
        
        # 確保 downloads 資料夾存在
        makedirs("downloads", exist_ok=True)
        
        epub_path = f"downloads/{title}.epub"
        with NamedTemporaryFile(dir="downloads", suffix=".part.epub", delete=False) as temporary:
            partial_epub = temporary.name
        try:
            with ZipFile(partial_epub, "w", ZIP_DEFLATED) as z:
                z.writestr("mimetype", "application/epub+zip", ZIP_STORED)
                z.writestr("META-INF/container.xml", cbin)
                z.writestr(root_file_path, root_file_bin)
                for p in root_file.items():
                    fp = f"{base_dir}/{p}"
                    print(fp)
                    z.writestr(fp, self.fetch(fp))
            replace(partial_epub, epub_path)
        finally:
            if exists(partial_epub):
                remove(partial_epub)
        self.checkepub(epub_path)
        
        # 使用封裝的轉換功能
        pdf_path = f"downloads/{title}.pdf"
        if not convert_epub_to_pdf(epub_path, pdf_path, verbose=True):
            raise RuntimeError("PDF conversion failed.")

    def fetch(self, path):
        url = Request('GET', f"{self.download_link}{path}").prepare().url
        p = {"DownloadToken": self.download_token}
        skip_decode = False
        if self.data.get('encrypt_type') == 'enc01':
            extension = url.split('?')[0].rsplit('.', 1)[-1].lower()
            if extension not in ('xml', 'opf'):
                p['DownloadToken'] = sign_download_token(self.download_token, url[len(self.download_link):])
                if extension not in ('xhtml', 'html', 'htm', 'ncx'):
                    skip_decode = True
                    p['checksum'] = self.checksum
        elif url.endswith(".css"):
            skip_decode = True
            p["checksum"] = self.checksum
        try:
            re = self.client._ses.get(url, params=p, timeout=self.client.timeout)
        except RequestException:
            raise RuntimeError(f"無法下載資源: {path}") from None
        if re.status_code != 200:
            raise RuntimeError(f"HTTP {re.status_code}: {path}")
        if skip_decode:
            return re.content
        return xorDecoder(re.content, getDecode(url, self.download_token))

    def fetch_container(self):
        return self.fetch("META-INF/container.xml")
