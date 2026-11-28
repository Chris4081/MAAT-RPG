"""Llama 3 text-chat compatibility, including Llama 3.3 70B Instruct.

Keep the export's own chat template. Resolve terminators through its vocabulary
instead of assuming token numbers; the model family remains 'llama'.
"""
import re


TURN_STOPS = ('<|end_of_text|>', '<|eot_id|>', '<|eom_id|>')
# The RPG expects one assistant reply, never a generated next speaker.
CHAT_STOPS = TURN_STOPS + ('<|start_header_id|>',)


def uses_llama3_format(metadata, template=None, name=''):
    if isinstance(template, str) and all(marker in template for marker in
                                       ('<|start_header_id|>', '<|end_header_id|>', '<|eot_id|>')):
        return True
    if metadata.get('tokenizer.ggml.pre') == 'llama-bpe':
        return True
    names = ' '.join(str(metadata.get(key, '')) for key in ('general.name', 'general.basename'))
    # Only inspect the file name: a parent directory called Llama-3 is not proof.
    from pathlib import Path
    names += ' ' + Path(str(name)).name
    return bool(re.search(r'\bllama[-_. ]?3(?:[._ -]|$)', names, re.I))


def stop_token_ids(inst, markers=CHAT_STOPS):
    """Only accept whole, round-tripping special tokens from this tokenizer."""
    result = []
    for marker in markers:
        raw = marker.encode('utf-8')
        tokens = inst.tokenize(raw, add_bos=False, special=True)
        if len(tokens) == 1 and tokens[0] >= 0 and inst.detokenize(tokens, special=True) == raw:
            result.append(tokens[0])
    return result
