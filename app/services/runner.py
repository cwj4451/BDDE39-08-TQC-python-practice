import base64
import json
import shutil
import subprocess
import threading
import uuid


class RunnerUnavailable(RuntimeError):
    pass


# Executed inside the container. No host directory is mounted.
BOOTSTRAP = """
import base64, json, pathlib, subprocess, sys
payload = json.load(sys.stdin)
root = pathlib.Path('/work')
for name, data in payload['files'].items():
    (root / name).write_bytes(base64.b64decode(data))
(root / 'solution.py').write_text(payload['code'], encoding='utf-8')
result = subprocess.run([sys.executable, '-I', '-u', '/work/solution.py'],
                        input=payload['stdin'].encode('utf-8'))
if payload['check_files']:
    values = {}
    for name in payload['check_files']:
        path = root / name
        if path.is_file() and not path.is_symlink():
            with path.open('rb') as f:
                values[name] = f.read(65537).decode('utf-8', errors='replace')
    sys.stdout.buffer.write(payload['marker'].encode() + base64.b64encode(json.dumps(values).encode()))
    sys.stdout.buffer.flush()
sys.exit(result.returncode)
"""


class DockerRunner:
    def __init__(self, image="python:3.12-slim", timeout=8):
        self.image = image
        self.timeout = timeout

    def run(self, code, stdin, files, check_files=()):
        if not shutil.which("docker"):
            raise RunnerUnavailable("找不到 Docker。請安裝並啟動 Docker，並準備 python:3.12-slim 映像檔。")
        name = "tqc-" + uuid.uuid4().hex
        command = [
            "docker", "run", "--rm", "-i", "--pull=never", "--name", name,
            "--network", "none", "--read-only", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--memory", "128m",
            "--cpus", "1", "--pids-limit", "64", "--user", "65534:65534",
            "--tmpfs", "/work:rw,nosuid,nodev,size=32m,mode=1777",
            "--workdir", "/work", self.image, "python", "-I", "-c", BOOTSTRAP,
        ]
        marker = "TQC_RESULT_" + uuid.uuid4().hex + ":"
        payload = json.dumps({"code": code, "stdin": stdin, "marker": marker,
                              "check_files": [n for n in check_files if n == n.rsplit("/", 1)[-1] and "\\" not in n],
                              "files": {
            key: base64.b64encode(value).decode("ascii") for key, value in files.items()
            if key == key.rsplit("/", 1)[-1] and "\\" not in key
        }}).encode("utf-8")
        try:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE)
        except OSError as exc:
            raise RunnerUnavailable("無法啟動 Docker。") from exc
        outputs = [bytearray(), bytearray()]
        exceeded = threading.Event()

        def read(stream, index):
            try:
                while chunk := stream.read(4096):
                    if len(outputs[index]) + len(chunk) > 65536:
                        exceeded.set()
                        process.kill()
                        break
                    outputs[index].extend(chunk)
            finally:
                stream.close()

        def write():
            try:
                process.stdin.write(payload)
                process.stdin.flush()
            except (BrokenPipeError, OSError):
                pass
            finally:
                process.stdin.close()

        threads = [threading.Thread(target=read, args=(process.stdout, 0), daemon=True),
                   threading.Thread(target=read, args=(process.stderr, 1), daemon=True),
                   threading.Thread(target=write, daemon=True)]
        for thread in threads:
            thread.start()
        timed_out = False
        try:
            process.wait(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            process.kill()
            process.wait()
        finally:
            # Killing the CLI alone can leave a running container behind.
            try:
                subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=10, check=False)
            except (OSError, subprocess.TimeoutExpired):
                pass
            for thread in threads:
                thread.join(timeout=2)
        stdout, stderr = (bytes(b).decode("utf-8", errors="replace") for b in outputs)
        if process.returncode == 125 and not timed_out:
            raise RunnerUnavailable("Docker 無法執行容器。請確認服務已啟動且已下載 python:3.12-slim。")
        if timed_out:
            status = "Time Limit Exceeded"
        elif exceeded.is_set():
            status = "Output Limit Exceeded"
        elif process.returncode == 0:
            status = "OK"
        elif "SyntaxError:" in stderr or "IndentationError:" in stderr:
            status = "Syntax Error"
        else:
            status = "Runtime Error"
        checked_files = {}
        if check_files and marker in stdout:
            stdout, encoded = stdout.rsplit(marker, 1)
            try:
                checked_files = json.loads(base64.b64decode(encoded))
            except (ValueError, TypeError):
                status = "Runtime Error"
        return {"status": status, "stdout": stdout, "stderr": stderr, "files": checked_files}
