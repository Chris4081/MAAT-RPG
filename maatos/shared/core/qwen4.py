"""Qwen 4 text chat; use the GGUF template and vocabulary, not fixed token IDs.

Reference: https://huggingface.co/Qwen/Qwen4-35B-A3B
The RPG keeps thinking off by default and does not execute generated tool calls.
"""
from pathlib import Path

CHAT_STOPS = ('<|im_end|>', '<|endoftext|>', '<|im_start|>')
NATIVE_REVISION = 'd8c5a344f5c090eb2bbccdf43659911ca369a850'


class Qwen4SetupError(RuntimeError):
    """An actionable setup instruction, safe to show directly in the GUI."""


def prepare_model_path(path):
    """Shared preflight for both native adapters, including terminal loading."""
    if not Path(path).is_file():
        return path  # Preserve the native missing-file error and mocked loaders.
    from .model_safety import model_parts
    first, metadata, _ = model_parts(path)
    return str(first)


def uses_native_runtime(path):
    if not Path(path).is_file():
        return False
    from .model_safety import gguf_metadata
    return str(gguf_metadata(path).get('general.architecture', '')).startswith('qwen4')
