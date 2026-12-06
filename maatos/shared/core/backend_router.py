# shared/core/backend_router.py

import platform


def mlx_supported() -> bool:
    return platform.system() == "Darwin" and platform.machine().lower() == "arm64"


def normalize_backend_name(backend: str | None) -> str:
    name = (backend or "auto").lower()
    if name == "mlx" and not mlx_supported():
        return "llama"
    return name

def load_backend(
    model_path,
    backend="auto",
    max_ctx=20000,
    temperature=0.7,
    n_threads=4,
    n_gpu_layers=0,
    load_options=None,
    allow_cpu_fallback=True,
):
    """
    Router für alle Backends:
    - backend="mlx"   → nur MLX (nur Apple Silicon / macOS)
    - backend="llama" → nur llama.cpp
    - backend="auto"  → erst llama.cpp, bei Fehler fallback auf MLX wenn unterstützt
    """

    backend = normalize_backend_name(backend)
    if backend == 'auto':
        from .qwen4 import prepare_model_path, uses_native_runtime
        candidate = prepare_model_path(model_path)
        if uses_native_runtime(candidate):
            from .gguf_adapters import intel_architecture
            model_path = candidate
            backend = 'llama_intel' if intel_architecture() else 'llama'

    mlx_kwargs = dict(
        max_ctx=max_ctx,
        temperature=temperature,
    )

    llama_kwargs = dict(
        n_ctx=max_ctx,
        temperature=temperature,
        n_threads=n_threads,
        n_gpu_layers=n_gpu_layers,
    )

    if load_options is not None:
        llama_kwargs['load_options'] = load_options
    if not allow_cpu_fallback:
        llama_kwargs['allow_cpu_fallback'] = False

    # -------------------------------
    # Forced MLX
    # -------------------------------
    if backend == "mlx":
        from .mlx_backend import load as mlx_load
        return mlx_load(model_path, **mlx_kwargs)

    # -------------------------------
    # Forced llama.cpp
    # -------------------------------
    if backend == "llama":
        from .llama_backend import load as llama_load
        return llama_load(model_path, **llama_kwargs)

    if backend == "llama_intel":
        from .intel_gguf_backend import load as intel_load
        return intel_load(model_path, **llama_kwargs)

    # -------------------------------
    # AUTO → try MLX → fallback CPU
    # -------------------------------

    try:
        from .llama_backend import load as llama_load
        return llama_load(model_path, **llama_kwargs)
    except Exception as e:
        if not mlx_supported():
            raise
        print(f"[AUTO] llama failed -> MLX fallback\n{e}")
        from .mlx_backend import load as mlx_load
        return mlx_load(model_path, **mlx_kwargs)


# ---- Helper: Messages → Prompt für MLX ----
def _build_prompt_from_messages(messages):
    parts = []
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")

        if role == "system":
            prefix = "[System]"
        elif role == "assistant":
            prefix = "Assistant:"
        else:
            prefix = "User:"

        parts.append(f"{prefix} {content}")

    parts.append("Assistant:")
    return "\n".join(parts)


def stream_chat(llm, messages, perf=None):
    perf = perf or {}

    backend = None
    if isinstance(llm, dict):
        backend = normalize_backend_name(llm.get("backend", "llama"))
    else:
        backend = "llama"

    if backend == "mlx":
        from .mlx_backend import stream_chat as mlx_stream
        prompt = _build_prompt_from_messages(messages)
        max_tokens = perf.get("max_tokens", 512)
        return mlx_stream(llm, prompt, max_tokens=max_tokens)

    if backend == "llama_intel":
        from .intel_gguf_backend import stream_chat as intel_stream
        return intel_stream(llm, messages, perf)

    from .llama_backend import stream_chat as llama_stream
    return llama_stream(llm, messages, perf)
