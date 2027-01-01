"""Interactive unbuffered Python subprocess runner."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Callable


def _find_python_executable() -> str:
    """Return python.exe even when the GUI itself was launched with pythonw.exe."""
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        candidate = exe.with_name("python.exe")
        if candidate.exists():
            return str(candidate)
    return str(exe)


class InteractiveRunner:
    """Runs Python code in a child process with live stdout/stderr and stdin."""

    def __init__(
        self,
        on_output: Callable[[str], None],
        on_exit: Callable[[int | None], None],
    ) -> None:
        self._on_output = on_output
        self._on_exit = on_exit
        self._proc: subprocess.Popen[bytes] | None = None
        self._temp_file: Path | None = None
        self._lock = threading.Lock()
        self._stopped_by_user = False

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._proc is not None and self._proc.poll() is None

    def start(self, code: str) -> None:
        """Start running the provided Python source code."""
        self.stop()

        fd, path_str = tempfile.mkstemp(prefix="taskcoder_", suffix=".py")
        os.close(fd)
        temp_path = Path(path_str)
        temp_path.write_text(code, encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUNBUFFERED"] = "1"

        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        python_exe = _find_python_executable()
        with self._lock:
            self._temp_file = temp_path
            self._stopped_by_user = False
            self._proc = subprocess.Popen(
                [python_exe, "-u", str(temp_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                creationflags=creationflags,
                bufsize=0,
            )

        threading.Thread(target=self._reader_loop, daemon=True).start()

    def _reader_loop(self) -> None:
        proc = self._proc
        if proc is None or proc.stdout is None:
            return

        decoder_buf = bytearray()
        try:
            while True:
                chunk = proc.stdout.read1(1024) if hasattr(proc.stdout, "read1") else proc.stdout.read(1)
                if not chunk:
                    break
                decoder_buf.extend(chunk)
                try:
                    text = decoder_buf.decode("utf-8")
                    decoder_buf.clear()
                except UnicodeDecodeError:
                    # Wait for remaining bytes of a multibyte UTF-8 sequence if possible
                    text = decoder_buf.decode("utf-8", errors="replace")
                    decoder_buf.clear()
                if text:
                    self._on_output(text.replace("\r\n", "\n").replace("\r", ""))
        finally:
            exit_code = proc.wait()
            stopped = self._stopped_by_user
            self._cleanup()
            self._on_exit(None if stopped else exit_code)

    def send_input(self, line: str) -> bool:
        """Send one line of input (plus newline) to the running script."""
        with self._lock:
            proc = self._proc
        if proc is None or proc.poll() is not None or proc.stdin is None:
            return False
        try:
            proc.stdin.write((line + "\n").encode("utf-8"))
            proc.stdin.flush()
            return True
        except OSError:
            return False

    def stop(self) -> None:
        """Terminate any currently running script."""
        with self._lock:
            proc = self._proc
            self._stopped_by_user = True
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=1.5)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    proc.kill()
                except OSError:
                    pass
        self._cleanup()

    def _cleanup(self) -> None:
        with self._lock:
            temp_path = self._temp_file
            self._temp_file = None
            self._proc = None
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
