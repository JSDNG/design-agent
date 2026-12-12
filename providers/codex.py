"""Gọi `codex exec` để GPT xem một ảnh và trả JSON theo schema.

Codex được khoá lại: không shell tool, sandbox chỉ đọc, thư mục làm việc trống, không nạp cấu hình người dùng,
không lưu phiên. Ảnh và prompt được gửi tới OpenAI.
"""

import json
import os
import signal
import subprocess
import tempfile
from pathlib import Path

TIMEOUT = 180


class ProviderError(Exception):
    """Lỗi kỹ thuật khi gọi GPT; không phải nhận xét về design."""


def build_command(image, schema_path, out_path, workdir, model=None, binary="codex"):
    command = [binary, "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check",
               "--sandbox", "read-only", "-c", "features.shell_tool=false", "--cd", str(workdir),
               "-i", str(image), "--output-schema", str(schema_path), "-o", str(out_path)]
    if model:
        command += ["-m", model]
    return [*command, "-"]  # prompt đọc từ stdin


def run_isolated(command, input, timeout, **_):
    """Như subprocess.run(capture_output=True, text=True), nhưng chạy trong nhóm tiến trình riêng.

    `codex` mở một tiến trình con giữ stdout: hết giờ mà chỉ dừng tiến trình ngoài thì vẫn treo chờ tiến trình con.
    Ở đây hết giờ thì dừng cả nhóm rồi mới báo TimeoutExpired.
    """
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, start_new_session=True)
    try:
        stdout, stderr = process.communicate(input, timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def ask(image, prompt, schema, model=None, timeout=TIMEOUT, runner=run_isolated):
    with tempfile.TemporaryDirectory() as folder:
        workdir = Path(folder) / "empty"
        workdir.mkdir()
        schema_path, out_path = Path(folder) / "schema.json", Path(folder) / "answer.json"
        schema_path.write_text(json.dumps(schema), encoding="utf-8")
        command = build_command(Path(image).resolve(), schema_path, out_path, workdir, model)
        try:
            done = runner(command, input=prompt, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ProviderError(type(error).__name__) from error
        if done.returncode:
            raise ProviderError(f"codex thoát mã {done.returncode}: {done.stderr.strip()[-300:]}")
        try:
            return json.loads(out_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ProviderError("Không đọc được JSON trả về") from error
