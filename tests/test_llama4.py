"""Original synthetic text fixtures; no upstream template or model weights."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from test_llama33 import Model as Llama3Model
from shared.core.gguf_chat import configure_template
from shared.core.llama3 import stop_token_ids
from shared.core.llama4 import CHAT_STOPS
from shared.core.model_family import identify_family
from shared.core.rpg_generation_context import is_llama_model, build_rpg_context_message
from shared.core.backend_router import stream_chat


TEMPLATE = (
    '{{ bos_token }}'
    '{% for m in messages %}<|header_start|>{{ m.role }}<|header_end|>\n\n'
    '{{ m.content }}<|eot|>{% endfor %}'
    '{% if add_generation_prompt %}<|header_start|>assistant<|header_end|>\n\n{% endif %}'
)


class Model(Llama3Model):
    def __init__(self):
        super().__init__()
        self.metadata = {'general.architecture': 'llama4', 'general.name': 'Llama 4 Scout',
                         'tokenizer.chat_template': TEMPLATE}
        self.vocab = {marker: 700 + i for i, marker in enumerate(CHAT_STOPS)}
        self.vocab['<|begin_of_text|>'] = 699


class Llama4Tests(unittest.TestCase):
    def formatter(self, model):
        with patch('llama_cpp.llama_chat_format.chat_formatter_to_chat_completion_handler', side_effect=lambda f: f):
            return configure_template(model)

    def test_model_caption_translates_and_roundtrips(self):
        import ast
        from pathlib import Path
        from gui.ui_i18n import tr
        from gui import live_window
        tree = ast.parse(Path(live_window.__file__).read_text())
        caption = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
                       and isinstance(n.value, str) and '3.3 70B und 4 Scout' in n.value)
        translated = tr(caption, 'en')
        self.assertIn('3.3 70B and 4 Scout', translated)
        self.assertNotIn('Chatvorlage', translated)
        self.assertEqual(tr(translated, 'de'), caption)

    def test_family_from_real_architecture_or_filename_not_parent_directory(self):
        self.assertEqual(identify_family({'general.architecture': 'llama4'}, name='renamed.gguf'), 'llama4')
        for name in ('Llama-4-Scout-17B-16E-Instruct.gguf', 'Llama_4_Maverick.gguf'):
            self.assertEqual(identify_family(name=name), 'llama4')
        self.assertEqual(identify_family(name='/Llama-4-Scout/model.gguf'), '')
        self.assertEqual(identify_family({'general.architecture': 'qwen3'}, name='Llama4.gguf'), 'qwen3')
        self.assertEqual(identify_family(name='Llama-3.3-70B.gguf'), 'llama')

    def test_system_memory_language_and_history_preserved_with_llama4_framing(self):
        for language in ('Deutsch', 'English'):
            model = Model()
            state = self.formatter(model)
            messages = [{'role': 'system', 'content': 'MAAT RPG. Sprache: ' + language},
                        {'role': 'system', 'content': 'Memory: Sternenpfad.'},
                        {'role': 'user', 'content': 'Hallo'},
                        {'role': 'assistant', 'content': 'Willkommen'},
                        {'role': 'user', 'content': 'Mein Testwort?'}]
            before = deepcopy(messages)
            result = model.chat_handler(messages=messages)
            self.assertEqual(state['chat_format'], 'llama4')
            self.assertEqual(result.prompt.count('<|begin_of_text|>'), 1)
            self.assertEqual(result.prompt.count('<|header_start|>system'), 1)
            self.assertTrue(result.prompt.endswith('<|header_start|>assistant<|header_end|>\n\n'))
            self.assertTrue(all(m['content'] in result.prompt for m in messages))
            self.assertNotIn('<|eot_id|>', result.prompt)
            self.assertEqual(messages, before)
            # Llama policy blocks game state, never the system prompt or memories.
            self.assertTrue(is_llama_model({'chat_state': state}))
            with patch('shared.core.rpg_generation_context.rpg_context_enabled', return_value=True):
                self.assertIsNone(build_rpg_context_message(llm={'chat_state': state}))

    def test_terminators_and_next_speaker_stop_at_native_and_text_levels(self):
        for eos in ('<|end_of_text|>', '<|eot|>'):
            model = Model()
            model.token_eos = lambda: model.vocab[eos]
            self.formatter(model)
            result = model.chat_handler(messages=[{'role': 'user', 'content': 'Hi'}])
            self.assertEqual(set(result.stop), set(CHAT_STOPS))
            for marker in CHAT_STOPS:
                self.assertTrue(result.stopping_criteria([10, model.vocab[marker]], []))
            self.assertFalse(result.stopping_criteria([10, 11], []))

    def test_missing_special_token_does_not_stop_on_unknown_token(self):
        model = Model()
        with patch.object(model, 'tokenize', return_value=[10]):
            self.assertEqual(stop_token_ids(model, CHAT_STOPS), [])
        with patch.object(model, 'tokenize', return_value=[10, 11]):
            self.formatter(model)
        result = model.chat_handler(messages=[{'role': 'user', 'content': 'Hi'}])
        self.assertIn('<|eot|>', result.stop)
        self.assertFalse(result.stopping_criteria([10], []))

    def test_missing_or_content_dropping_templates_fail_in_de_and_en(self):
        for language, expected in (('de', 'Chatvorlage'), ('en', 'chat template')):
            for template in (None, '{{messages[-1].content}}', '{{messages[0].content}}'):
                model = Model()
                model.metadata['tokenizer.chat_template'] = template
                with patch('shared.core.gguf_chat.get_language', return_value=language):
                    with self.assertRaisesRegex(ValueError, expected):
                        configure_template(model)

    def test_real_formatter_streams_once_through_both_rpg_adapters(self):
        from shared.core import llama_backend, intel_gguf_backend
        for loader, target, backend in ((llama_backend.load, 'shared.core.llama_backend.Llama', 'llama'),
                (intel_gguf_backend.load, 'shared.core.intel_binding.IntelLlama', 'llama_intel')):
            model = Model()
            with patch(target, return_value=model), patch('shared.core.intel_gguf_backend.intel_architecture', return_value=True):
                loaded = loader('Llama-4-Scout.gguf', n_ctx=20000)
            self.assertEqual((loaded['backend'], loaded['n_ctx']), (backend, 20000))
            self.assertEqual(loaded['chat_state']['chat_format'], 'llama4')
            messages = [{'role': 'system', 'content': 'MAAT RPG'}, {'role': 'user', 'content': 'Hallo'}]
            self.assertEqual(list(stream_chat(loaded, messages, {'max_tokens': 64})), ['Hallo', ', Maatis', '!'])
            self.assertEqual(len(model.completions), 1)
            call = model.completions[0]
            self.assertTrue(call['stream'])
            self.assertEqual(set(call['stop']), set(CHAT_STOPS))
            self.assertEqual(model.token_options, {'add_bos': False, 'special': True})
            self.assertIn('MAAT RPG', model.prompt)


if __name__ == '__main__':
    unittest.main()
