"""Chọn nhà cung cấp AI xem ca khó bằng AGENT_AI_PROVIDER (openai / codex), và gọi Codex. Không gọi mạng, không chạy codex thật."""

import dataclasses
import json
import subprocess
import sys
import time
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import classifier  # noqa: E402
from app.core.config import Settings  # noqa: E402
from providers import ai, codex, openai_api  # noqa: E402
from providers.errors import ProviderError  # noqa: E402

ANSWER = {"label": "khong_hop", "score": 3, "reason_codes": ["chim_net_chinh"], "reasons": ["Chữ đen chìm trên áo Navy"]}


def fake_runner(output=None, code=0, error=None, calls=None):
    def run(command, **kwargs):
        if calls is not None:
            calls.append((command, kwargs))
        if error:
            raise error
        Path(command[command.index("-o") + 1]).write_text(json.dumps(ANSWER) if output is None else output, encoding="utf-8")
        return subprocess.CompletedProcess(command, code, "", "")
    return run


class ChoiceTest(unittest.TestCase):
    def test_openai_is_the_default(self):
        self.assertEqual(ai.provider_name({}), "openai")
        self.assertEqual(ai.provider_name({"AGENT_AI_PROVIDER": " "}), "openai")
        self.assertIs(ai.get("openai"), openai_api)

    def test_codex_is_chosen_by_environment(self):
        self.assertEqual(ai.provider_name({"AGENT_AI_PROVIDER": " Codex "}), "codex")
        self.assertIs(ai.get("codex"), codex)

    def test_unknown_provider_is_refused(self):
        with self.assertRaises(ValueError) as caught:
            ai.provider_name({"AGENT_AI_PROVIDER": "gemini"})
        self.assertIn("openai", str(caught.exception))

    def test_both_providers_raise_the_same_error_type(self):
        self.assertIs(openai_api.ProviderError, ProviderError)
        self.assertIs(codex.ProviderError, ProviderError)


class SettingsTest(unittest.TestCase):
    def test_settings_carry_the_provider(self):
        self.assertEqual(Settings.from_env({}).ai_provider, "openai")
        self.assertEqual(Settings.from_env({"AGENT_AI_PROVIDER": "codex"}).ai_provider, "codex")
        with self.assertRaises(ValueError):
            Settings.from_env({"AGENT_AI_PROVIDER": "khac"})

    def test_real_service_uses_codex_when_chosen(self):
        service = classifier.default_service(Settings(api_key=None, ai_model="gpt-khac", ai_provider="codex"))
        self.assertIs(service.ask.func, codex.ask)
        self.assertEqual(service.ask.keywords, {"model": "gpt-khac"})
        self.assertIs(service.ai_available, codex.available)
        self.assertIn("codex", service.ai_unavailable)

    def test_real_service_uses_openai_by_default(self):
        service = classifier.default_service(Settings(api_key=None))
        self.assertIs(service.ask.func, openai_api.ask)
        self.assertIn("OPENAI_API_KEY", service.ai_unavailable)

    def test_unavailable_message_names_what_is_missing(self):
        service = classifier.default_service(Settings(api_key=None, ai_provider="codex"))
        service = dataclasses.replace(service, ai_available=lambda: False)
        with self.assertRaises(classifier.AiUnavailable) as caught:
            service.validate_ai_review(True)
        self.assertIn("codex", str(caught.exception))
        service.validate_ai_review(False)  # không xin AI xem thì không cần


class CodexAvailableTest(unittest.TestCase):
    def test_available_only_when_the_command_exists(self):
        self.assertTrue(codex.available({}, which=lambda name, path=None: "/usr/bin/codex"))
        self.assertFalse(codex.available({}, which=lambda name, path=None: None))


class RunIsolatedTest(unittest.TestCase):
    def test_timeout_also_stops_child_processes_that_hold_the_output(self):
        """codex chạy một tiến trình con giữ stdout; hết giờ phải dừng cả nhóm, không treo chờ tiến trình con."""
        start = time.monotonic()
        with self.assertRaises(subprocess.TimeoutExpired):
            codex.run_isolated(["sh", "-c", "sleep 30 & sleep 30"], input="", timeout=1)
        self.assertLess(time.monotonic() - start, 10)

    def test_normal_run_returns_output_and_exit_code(self):
        done = codex.run_isolated(["sh", "-c", "cat; echo lỗi >&2; exit 3"], input="xin chào", timeout=10)
        self.assertEqual((done.returncode, done.stdout, done.stderr.strip()), (3, "xin chào", "lỗi"))


class CodexAskTest(unittest.TestCase):
    def test_runs_locked_down_with_prompt_on_stdin_and_the_chosen_model(self):
        calls = []
        self.assertEqual(codex.ask("a.png", "xin chấm", {}, model="gpt-khac", runner=fake_runner(calls=calls)), ANSWER)
        command, kwargs = calls[0]
        for flag in ("--ephemeral", "--ignore-user-config", "--skip-git-repo-check", "features.shell_tool=false", "read-only"):
            self.assertIn(flag, command)
        self.assertEqual(command[command.index("-m") + 1], "gpt-khac")
        self.assertEqual((command[-1], kwargs["input"]), ("-", "xin chấm"))

    def test_default_model_is_the_one_the_prompt_was_checked_with(self):
        calls = []
        codex.ask("a.png", "x", {}, runner=fake_runner(calls=calls))
        command = calls[0][0]
        self.assertEqual(command[command.index("-m") + 1], openai_api.MODEL)

    def test_failures_become_provider_errors(self):
        for runner in (fake_runner(code=1), fake_runner(output="không phải JSON"),
                       fake_runner(error=subprocess.TimeoutExpired("codex", 1)), fake_runner(error=FileNotFoundError())):
            with self.assertRaises(ProviderError):
                codex.ask("a.png", "x", {}, runner=runner)


if __name__ == "__main__":
    unittest.main()
