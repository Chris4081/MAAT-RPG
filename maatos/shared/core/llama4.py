"""Llama 4 text chat uses different role and end markers from Llama 3.

Keep the GGUF's embedded template. Marker reference:
https://github.com/meta-llama/llama-models/blob/main/models/llama4/prompt_format.md
This adapter does not provide image input or tool execution.
"""

# End the reply before the model invents another speaker. Token IDs are
# resolved from the loaded GGUF vocabulary, never hardcoded.
CHAT_STOPS = ('<|end_of_text|>', '<|eot|>', '<|header_start|>')
