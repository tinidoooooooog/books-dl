"""Lazy, private JSON-lines bridge to built-in Windows Traditional Chinese OCR."""

import json
import os
from pathlib import Path
from queue import Queue, Empty
import subprocess
from threading import Thread


class WindowsOcr:
    def __enter__(self):
        if os.name != 'nt':
            raise RuntimeError('Fixed-layout OCR requires Windows 10/11 with Traditional Chinese OCR (zh-TW).')
        helper = Path(__file__).with_suffix('.ps1')
        powershell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
        try:
            self.process = subprocess.Popen(
                [str(powershell), '-NoProfile', '-NonInteractive', '-File', str(helper)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                universal_newlines=True, encoding='utf-8', bufsize=1,
                creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError:
            raise RuntimeError('Cannot start Windows PowerShell 5.1 OCR; verify Windows and the bundled windows_ocr.ps1.') from None
        self.responses = Queue()
        self.reader = Thread(target=self._read, daemon=True)
        self.reader.start()
        try:
            ready = self._response()
            if not ready.get('ok'):
                raise RuntimeError('Windows OCR unavailable: enable Traditional Chinese OCR (Language.OCR~~~zh-TW~0.0.1.0) in Windows Optional Features; check PowerShell script policy.')
            self.max_dimension = ready['max_dimension']
        except Exception:
            self.__exit__(None, None, None)
            raise
        return self

    def _read(self):
        try:
            for line in self.process.stdout:
                self.responses.put(line)
        finally:
            self.responses.put(None)

    def _response(self):
        try:
            line = self.responses.get(timeout=120)
            if line is None:
                raise ValueError()
            return json.loads(line)
        except (Empty, ValueError):
            raise RuntimeError('Windows OCR stopped or timed out; verify Windows Traditional Chinese OCR and PowerShell script policy.') from None

    def recognize(self, image_path):
        try:
            self.process.stdin.write(json.dumps({'path': str(Path(image_path).resolve())}) + '\n')
            self.process.stdin.flush()
        except OSError:
            raise RuntimeError('Windows OCR process stopped while reading a page.') from None
        response = self._response()
        if not response.get('ok'):
            raise RuntimeError('Windows OCR failed while recognizing a page; previous PDF has been preserved.')
        return response['words']

    def __exit__(self, *args):
        try:
            self.process.stdin.close()
        except OSError:
            pass
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.reader.join(timeout=5)
        self.process.stdout.close()
