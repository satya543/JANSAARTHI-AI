"""Run private OCR and the public API in the same Render container."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen


def _ocr_ready() -> bool:
    try:
        with urlopen("http://127.0.0.1:8002/health", timeout=2) as response:
            payload = json.load(response)
        return payload.get("status") == "ok" and not payload.get("missing_required_languages")
    except (URLError, TimeoutError, ValueError):
        return False


def _stop(processes: list[subprocess.Popen[bytes]]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    deadline = time.monotonic() + 8
    for process in processes:
        try:
            process.wait(timeout=max(0, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main() -> int:
    stopping = False

    def request_stop(_signum: int, _frame: object) -> None:
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    ocr = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "ocr_service:app", "--app-dir", "/app/docker",
         "--host", "127.0.0.1", "--port", "8002"],
    )
    processes = [ocr]
    try:
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            if ocr.poll() is not None:
                raise RuntimeError(f"OCR process exited during startup ({ocr.returncode})")
            if _ocr_ready():
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("OCR did not report all required languages during startup")

        api = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", "/app/backend",
             "--host", "0.0.0.0", "--port", os.getenv("PORT", "8000")],
        )
        processes.append(api)
        while not stopping:
            for process in processes:
                code = process.poll()
                if code is not None:
                    return code
            time.sleep(0.5)
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        _stop(processes)


if __name__ == "__main__":
    sys.exit(main())
