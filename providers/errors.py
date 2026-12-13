"""Lỗi chung của mọi nhà cung cấp AI xem ca khó (OpenAI API, Codex)."""


class ProviderError(Exception):
    """Lỗi kỹ thuật khi gọi AI; không phải nhận xét về design."""
