"""Llama 3.3 format/loader tests using synthetic metadata, never 70B weights."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from test_desktop import APP
from gguf_fixtures import write_gguf
from shared.core.gguf_chat import configure_template
from shared.core.llama3 import CHAT_STOPS, stop_token_ids, uses_llama3_format
from shared.core.hardware_profile import automatic_settings
from shared.core.model_safety import check_model_safety, ModelSafetyError, GIB
from shared.core.rpg_generation_context import is_llama_model
from shared.core.backend_router import stream_chat


# Small original fixture exercising the documented Llama 3 message framing;
# not a bundled upstream tokenizer/chat-template file.
TEMPLATE = (
    '{{ bos_token }}'
    '{% for m in messages %}<|start_header_id|>{{ m.role }}<|end_header_id|>\n\n'
    '{{ m.content }}<|eot_id|>{% endfor %}'
    '{% if add_generation_prompt %}<|start_header_id|>assistant<|end_header_id|>\n\n{% endif %}'
)


class Model:
    def __init__(self):
        self.metadata = {'general.architecture': 'llama', 'general.name': 'Llama-3.3-70B-Instruct',
                         'tokenizer.chat_template': TEMPLATE}
        self.model_path = 'renamed-Q4_K_M.gguf'
        self.vocab = {marker: 900 + i for i, marker in enumerate(CHAT_STOPS)}
        self.vocab['<|begin_of_text|>'] = 899
        self.intel_repacking = False
        self.close = Mock()
        self.completions = []

    def token_bos(self): return self.vocab['<|begin_of_text|>']
    def token_eos(self): return self.vocab['<|end_of_text|>']
    def detokenize(self, tokens, special=False):
        return ''.join(next((text for text, token in self.vocab.items() if token == t), '?')
                       for t in tokens).encode()

    def tokenize(self, prompt, **options):
        text = prompt.decode()
        if text in self.vocab:
            return [self.vocab[text]]
        self.prompt = text
        self.token_options = options
        return [10, 11]

    def create_chat_completion(self, **kwargs):
        return self.chat_handler(llama=self, **kwargs)

    def create_completion(self, **kwargs):
        self.completions.append(kwargs)
        for part in ('Hallo', ', Maatis', '!'):
            yield {'id': 'cmpl-test', 'object': 'text_completion', 'created': 1, 'model': self.model_path,
                   'choices': [{'text': part, 'index': 0, 'logprobs': None, 'finish_reason': None}]}


class Llama33Tests(unittest.TestCase):
    def formatter(self, model):
        with patch('llama_cpp.llama_chat_format.chat_formatter_to_chat_completion_handler', side_effect=lambda f: f):
            return configure_template(model)

    def test_recognition_from_metadata_template_and_filename(self):
        for name in ('Meta-Llama-3.3-70B-Instruct-Q4_K_M.gguf', 'Llama_3.3_70B.gguf', 'Llama3.3-70B'):
            self.assertTrue(uses_llama3_format({}, name=name))
        self.assertTrue(uses_llama3_format({'general.name': 'Llama-3.3-70B'}, name='renamed.gguf'))
        self.assertTrue(uses_llama3_format({'tokenizer.ggml.pre': 'llama-bpe'}))
        self.assertTrue(uses_llama3_format({}, TEMPLATE))
        for name in ('Llama-2-70B.gguf', 'TinyLlama-1.1B.gguf', 'Llama-30B.gguf', '/Llama-3.3/model.gguf'):
            self.assertFalse(uses_llama3_format({}, name=name))

    def test_prompt_preserves_system_memory_language_history_and_user(self):
        for language in ('Deutsch', 'English'):
            model = Model()
            state = self.formatter(model)
            messages = [{'role': 'system', 'content': 'MAAT RPG. Sprache: ' + language},
                        {'role': 'system', 'content': 'Memory: Terra.'},
                        {'role': 'user', 'content': 'Hallo'},
                        {'role': 'assistant', 'content': 'Willkommen'},
                        {'role': 'user', 'content': 'Erzähl weiter!'}]
            before = deepcopy(messages)
            result = model.chat_handler(messages=messages)
            self.assertEqual(result.prompt.count('<|begin_of_text|>'), 1)
            self.assertIn('MAAT RPG. Sprache: ' + language + '\n\nMemory: Terra.', result.prompt)
            self.assertEqual(result.prompt.count('<|start_header_id|>system'), 1)
            self.assertTrue(result.prompt.endswith('<|start_header_id|>assistant<|end_header_id|>\n\n'))
            self.assertTrue(all(m['content'] in result.prompt for m in messages))
            self.assertEqual(messages, before)
            self.assertEqual(state['family'], 'llama')
            self.assertTrue(is_llama_model({'chat_state': state}))
            self.assertFalse(state['thinking_prefix'])

    def test_all_turn_ends_stop_in_sampler_and_text_without_hardcoded_token_ids(self):
        for eos in ('<|end_of_text|>', '<|eot_id|>'):
            model = Model()
            model.token_eos = lambda: model.vocab[eos]
            self.formatter(model)
            result = model.chat_handler(messages=[{'role': 'user', 'content': 'Hi'}])
            self.assertEqual(set(result.stop), set(CHAT_STOPS))
            for marker in CHAT_STOPS:
                self.assertTrue(result.stopping_criteria([10, model.vocab[marker]], []))
            self.assertFalse(result.stopping_criteria([10, 11], []))

    def test_unknown_or_multitoken_markers_never_stop_on_ordinary_token_ids(self):
        model = Model()
        with patch.object(model, 'tokenize', return_value=[10]):
            self.assertEqual(stop_token_ids(model), [])
        with patch.object(model, 'tokenize', return_value=[10, 11]):
            self.assertEqual(stop_token_ids(model), [])
        # String stops still reach the decoder for a multi-token export.
        with patch.object(model, 'tokenize', return_value=[10, 11]):
            self.formatter(model)
        result = model.chat_handler(messages=[{'role': 'user', 'content': 'Hi'}])
        self.assertIn('<|eot_id|>', result.stop)
        self.assertFalse(result.stopping_criteria([10], []))

    def test_missing_or_system_dropping_templates_fail_in_both_languages(self):
        for language, expected in (('de', 'Chatvorlage'), ('en', 'chat template')):
            for template in (None, '<|start_header_id|>user<|end_header_id|>{{messages[-1].content}}<|eot_id|>'):
                model = Model()
                model.metadata['tokenizer.chat_template'] = template
                with patch('shared.core.gguf_chat.get_language', return_value=language):
                    with self.assertRaisesRegex(ValueError, expected):
                        configure_template(model)

    def test_older_llama_and_other_families_keep_their_templates(self):
        for name, arch in (('Llama-2-70B', 'llama'), ('Mistral-7B', 'llama'), ('Qwen3-8B', 'qwen3')):
            model = Model()
            model.metadata.update({'general.name': name, 'general.architecture': arch,
                                   'tokenizer.chat_template': '{% for m in messages %}{{m.content}}{% endfor %}'})
            state = self.formatter(model)
            self.assertNotIn('chat_format', state)
            result = model.chat_handler(messages=[{'role': 'user', 'content': 'Hi'}])
            self.assertEqual(result.stop, ['<|end_of_text|>'])

    def test_both_loaders_use_real_formatter_and_stream_exactly_once(self):
        from shared.core import llama_backend, intel_gguf_backend
        for loader, target, backend in ((llama_backend.load, 'shared.core.llama_backend.Llama', 'llama'),
                (intel_gguf_backend.load, 'shared.core.intel_binding.IntelLlama', 'llama_intel')):
            model = Model()
            with patch(target, return_value=model), patch('shared.core.intel_gguf_backend.intel_architecture', return_value=True):
                loaded = loader('Llama-3.3-70B-Instruct-Q4_K_M.gguf', n_ctx=20000)
            self.assertEqual((loaded['backend'], loaded['n_ctx']), (backend, 20000))
            self.assertEqual(loaded['chat_state']['chat_format'], 'llama3')
            messages = [{'role': 'system', 'content': 'MAAT RPG'}, {'role': 'user', 'content': 'Hallo'}]
            self.assertEqual(list(stream_chat(loaded, messages, {'max_tokens': 64})), ['Hallo', ', Maatis', '!'])
            self.assertEqual(len(model.completions), 1)
            call = model.completions[0]
            self.assertEqual(call['max_tokens'], 64)
            self.assertTrue(call['stream'])
            self.assertEqual(set(call['stop']), set(CHAT_STOPS))
            self.assertEqual(model.token_options, {'add_bos': False, 'special': True})
            self.assertIn('MAAT RPG', model.prompt)
            model.close.assert_not_called()

    def test_70b_q4_20k_on_64gb_metal_without_loading_weights(self):
        settings = automatic_settings(dict(system='Darwin', machine='arm64', logical=10, physical=10,
                                          gpu=True, backend_info='MTL : EMBED_LIBRARY = 1'), 'Llama-3.3-70B.gguf')
        self.assertEqual(settings['gpu_layers'], -1)
        self.assertEqual(settings['threads'], 8)
        for key in ('use_mmap', 'flash_attn', 'offload_kqv', 'op_offload'):
            self.assertTrue(settings['options'][key])
        self.assertFalse(settings['options']['use_mlock'])
        meta = {'general.architecture': 'llama', 'llama.block_count': 80,
                'llama.embedding_length': 8192, 'llama.attention.head_count': 64,
                'llama.attention.head_count_kv': 8}
        with tempfile.TemporaryDirectory() as folder:
            model = write_gguf(Path(folder) / 'test.gguf', meta)
            # Sparse file: representative 42.52 GB size, no weight allocation.
            with model.open('r+b') as handle: handle.truncate(42_520_000_000)
            report = check_model_safety(model, 20000, settings, logical=10,
                                       memory={'total': 64 * GIB, 'available': 58 * GIB})
            self.assertEqual(report['context'], 20000)
            self.assertEqual(report['kv_cache'], 6_553_600_000)
            self.assertLess(report['estimated'], 58 * GIB)
            self.assertEqual(report['warnings'], [])
            for context, total in ((20000, 24 * GIB), (100000, 64 * GIB)):
                with self.assertRaises(ModelSafetyError) as caught:
                    check_model_safety(model, context, settings, logical=10,
                                       memory={'total': total, 'available': total})
                self.assertEqual(caught.exception.reason, 'capacity')


if __name__ == '__main__':
    unittest.main()
