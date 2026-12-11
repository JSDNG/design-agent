"""Gọi `codex exec` để GPT xem một ảnh và trả JSON theo schema.

Codex được khoá lại: không shell tool, sandbox chỉ đọc, thư mục làm việc trống, không nạp cấu hình người dùng,
không lưu phiên. Ảnh và prompt được gửi tới OpenAI.
"""

import json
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


def ask(image, prompt, schema, model=None, timeout=TIMEOUT, runner=subprocess.run):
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
