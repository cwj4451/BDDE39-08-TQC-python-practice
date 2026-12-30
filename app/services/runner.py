import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading


class RunnerUnavailable(RuntimeError):
    pass


class LocalRunner:
    """僅供本機執行可信任的程式碼。"""

    def __init__(self, timeout=3, output_limit=65536):
        self.timeout = timeout
        self.output_limit = output_limit

    def run(self, code, stdin, files, check_files=()):
        with tempfile.TemporaryDirectory(prefix="tqc-") as directory:
            root = Path(directory)
            for name, data in files.items():
                if Path(name).name != name or name in (".", "..") or "\\" in name:
                    raise RunnerUnavailable("無效的測試檔案名稱")
                (root / name).write_bytes(data)
            script = root / "solution.py"
            script.write_text(code, encoding="utf-8")
            try:
                process = subprocess.Popen(
                    [sys.executable, "-I", "-X", "utf8", "-u", str(script)],
                    cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, start_new_session=(os.name != "nt"),
                )
            except OSError as exc:
                raise RunnerUnavailable("無法啟動 Python。") from exc

            output = [bytearray(), bytearray()]
            exceeded = threading.Event()

            def stop():
                try:
                    if os.name == "nt":
                        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
                    else:
                        os.killpg(process.pid, signal.SIGKILL)
                except (OSError, subprocess.TimeoutExpired):
                    pass
                if process.poll() is None:
                    process.kill()

            def read(stream, index):
                try:
                    while chunk := stream.read1(4096):
                        room = self.output_limit - len(output[index])
                        output[index].extend(chunk[:room])
                        if len(chunk) > room:
                            exceeded.set()
                            stop()
                            break
                finally:
                    stream.close()

            def write():
                try:
                    process.stdin.write(stdin.encode("utf-8"))
                    process.stdin.flush()
                except (BrokenPipeError, OSError):
                    pass
                finally:
                    try:
                        process.stdin.close()
                    except OSError:
                        pass

            threads = [
                threading.Thread(target=read, args=(process.stdout, 0), daemon=True),
                threading.Thread(target=read, args=(process.stderr, 1), daemon=True),
                threading.Thread(target=write, daemon=True),
            ]
            for thread in threads:
                thread.start()
            timed_out = False
            try:
                process.wait(timeout=self.timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                stop()
                process.wait()
            for thread in threads:
                thread.join(timeout=2)
            stdout, stderr = (bytes(value).decode("utf-8", errors="replace") for value in output)
            if exceeded.is_set():
                status = "Output Limit Exceeded"
            elif timed_out:
                status = "Time Limit Exceeded"
            elif process.returncode == 0:
                status = "OK"
            elif "SyntaxError:" in stderr or "IndentationError:" in stderr:
                status = "Syntax Error"
            else:
                status = "Runtime Error"
            checked = {}
            for name in check_files:
                if Path(name).name != name or "\\" in name or name in (".", ".."):
                    continue
                path = root / name
                if path.is_file() and not path.is_symlink():
                    with path.open("rb") as stream:
                        checked[name] = stream.read(self.output_limit + 1).decode("utf-8", errors="replace")
            return {"status": status, "stdout": stdout, "stderr": stderr, "files": checked}
