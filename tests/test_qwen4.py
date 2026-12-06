"""Original synthetic fixtures; no upstream templates or model weights."""
from copy import deepcopy
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from test_llama33 import Model as BaseModel
from gguf_fixtures import write_gguf
from shared.core.gguf_chat import configure_template
from shared.core.model_family import identify_family
from shared.core.model_safety import model_parts, estimate_model_memory, check_model_safety, ModelSafetyError, GIB
from shared.core.qwen4 import CHAT_STOPS, prepare_model_path, uses_native_runtime
from shared.core.backend_router import stream_chat


TEMPLATE = (
    '{% for m in messages %}<|im_start|>{{m.role}}\n'
    '{% if m.role == "assistant" and preserve_thinking %}{{m.reasoning_content}}{% endif %}'
    '{{m.content}}<|im_end|>\n{% endfor %}'
    '{% if add_generation_prompt %}<|im_start|>assistant\n<think>'
    '{% if reasoning_effort == "off" %}</think>{% endif %}{% endif %}'
)


class Model(BaseModel):
    def __init__(self):
        super().__init__()
        self.metadata = {'general.architecture': 'qwen4exp', 'tokenizer.chat_template': TEMPLATE}
        self.vocab = {marker: 800+i for i, marker in enumerate(CHAT_STOPS)}

    def token_bos(self): return -1
    def token_eos(self): return self.vocab['<|im_end|>']


class Qwen4Tests(unittest.TestCase):
    def formatter(self, model):
        with patch('llama_cpp.llama_chat_format.chat_formatter_to_chat_completion_handler', side_effect=lambda f:f):
            return configure_template(model)

    def test_metadata_and_filename_recognition(self):
        self.assertEqual(identify_family({'general.architecture':'qwen4exp'}, name='renamed.gguf'), 'qwen4')
        for name in ('Qwen4-35B-A3B.gguf', 'Qwen-4-35B.gguf'):
            self.assertEqual(identify_family(name=name), 'qwen4')
        self.assertNotEqual(identify_family(name='/Qwen4/model.gguf'), 'qwen4')
        self.assertEqual(identify_family({'general.architecture':'qwen3'}, name='Qwen4.gguf'), 'qwen3')

    def test_prompt_history_languages_and_thinking_toggle(self):
        model=Model();state=self.formatter(model)
        for language in ('Deutsch', 'English'):
            messages=[{'role':'system','content':'MAAT RPG. '+language},
                      {'role':'system','content':'Memory: Terra'},
                      {'role':'user','content':'Hallo'},
                      {'role':'assistant','content':'Willkommen','reasoning_content':'PRIVATE_REASONING'},
                      {'role':'user','content':'Weiter'}]
            before=deepcopy(messages)
            for enabled in (False,True,False):
                with patch('shared.core.gguf_chat.thinking_enabled', return_value=enabled):
                    result=model.chat_handler(messages=messages)
                self.assertTrue(result.prompt.endswith('<think>' if enabled else '<think></think>'))
                self.assertEqual(state['thinking_prefix'],enabled)
                self.assertEqual(state['chat_format'],'qwen4')
                self.assertTrue(all(m['content'] in result.prompt for m in messages))
                self.assertNotIn('PRIVATE_REASONING',result.prompt)
                self.assertEqual(result.prompt.count('<|im_start|>system'),1)
                self.assertEqual(messages,before)

    def test_native_and_text_stops_and_both_adapters_stream_once(self):
        from shared.core import llama_backend,intel_gguf_backend
        for loader,target in ((llama_backend.load,'shared.core.llama_backend.Llama'),
                             (intel_gguf_backend.load,'shared.core.intel_binding.IntelLlama')):
            model=Model()
            with patch(target,return_value=model), patch('shared.core.intel_gguf_backend.intel_architecture',return_value=True):
                loaded=loader('Qwen4.gguf',n_ctx=20000)
            with patch('shared.core.gguf_chat.thinking_enabled',return_value=False):
                result=list(stream_chat(loaded,[{'role':'system','content':'MAAT RPG'}, {'role':'user','content':'Hi'}],{'max_tokens':64}))
            self.assertEqual(result,['Hallo',', Maatis','!'])
            self.assertEqual(len(model.completions),1)
            self.assertEqual(set(model.completions[0]['stop']),set(CHAT_STOPS))
            self.assertEqual(loaded['n_ctx'],20000)
        self.formatter(model)
        out=model.chat_handler(messages=[{'role':'user','content':'Hi'}])
        for marker in CHAT_STOPS:
            self.assertTrue(out.stopping_criteria([10,model.vocab[marker]],[]))
        self.assertFalse(out.stopping_criteria([10,11],[]))

    def test_missing_or_dropping_template_fails_in_both_languages(self):
        for lang,expected in (('de','Chatvorlage'),('en','chat template')):
            for template in (None,'{{messages[-1].content}}','{{messages[0].content}}'):
                model=Model();model.metadata['tokenizer.chat_template']=template
                with patch('shared.core.gguf_chat.get_language',return_value=lang):
                    with self.assertRaisesRegex(ValueError,expected):configure_template(model)

    def test_runtime_requirement_is_actionable(self):
        from shared.core.qwen4_native import runtime_binary
        for lang in ('de','en'):
            with patch('shared.core.qwen4_native.get_language',return_value=lang), patch('pathlib.Path.is_file',return_value=False):
                with self.assertRaisesRegex(RuntimeError,'Setup Qwen4'):runtime_binary()


class SplitGGUFTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='maat-gguf-parts-')
        self.addCleanup(self.temp.cleanup)
        self.parts=[Path(self.temp.name)/f'Qwen4-{i:05}-of-00002.gguf' for i in (1,2)]
        self.meta={'general.architecture':'qwen4exp','qwen4exp.block_count':41,
                   'qwen4exp.embedding_length':2048,'qwen4exp.attention.head_count':16,
                   'qwen4exp.attention.head_count_kv':2,'qwen4exp.attention.key_length':256,
                   'qwen4exp.attention.value_length':256,'split.no':0,'split.count':2,'split.tensors.count':3}
        self.second={'split.no':1,'split.count':2,'split.tensors.count':3}
        self.write(0,self.meta,2);self.write(1,self.second,1)

    def write(self,index,meta,tensors):
        write_gguf(self.parts[index],meta)
        with self.parts[index].open('r+b') as f:f.seek(8);f.write(struct.pack('<Q',tensors))

    def test_either_selection_uses_first_part_and_counts_all_weights(self):
        expected=sum(p.stat().st_size for p in self.parts)
        for part in self.parts:
            first,metadata,parts=model_parts(part)
            self.assertEqual(first,self.parts[0]);self.assertEqual(parts,tuple(self.parts))
            self.assertEqual(metadata['general.architecture'],'qwen4exp')
            self.assertEqual(estimate_model_memory(part,20000,{})['weights'],expected)
            self.assertEqual(prepare_model_path(str(part)),str(self.parts[0]))
            self.assertTrue(uses_native_runtime(prepare_model_path(str(part))))

    def test_missing_part_and_mismatched_metadata_fail_before_loading(self):
        self.parts[1].unlink()
        with self.assertRaises(ModelSafetyError) as error:model_parts(self.parts[0])
        self.assertEqual(error.exception.reason,'split_missing')
        for change in ({'split.no':0},{'split.count':3},{'split.tensors.count':4},{'general.architecture':'llama'}):
            self.write(1,dict(self.second,**change),1)
            with self.assertRaises(ModelSafetyError):model_parts(self.parts[0])
        self.write(1,self.second,2)
        with self.assertRaises(ModelSafetyError):model_parts(self.parts[0])

    def test_guard_does_not_ignore_large_second_shard(self):
        with self.parts[1].open('r+b') as f:f.truncate(18*GIB)
        settings={'threads':4,'threads_batch':8,'options':{'flash_attn':True,'n_batch':512,'n_ubatch':128}}
        for part in self.parts:
            with self.assertRaises(ModelSafetyError) as error:
                check_model_safety(part,20000,settings,memory={'total':16*GIB,'available':12*GIB},logical=8)
            self.assertEqual(error.exception.reason,'capacity')

    def test_single_file_models_keep_working(self):
        path=write_gguf(Path(self.temp.name)/'Llama.gguf')
        self.assertEqual(model_parts(path)[2],(path,))
        self.assertEqual(prepare_model_path(str(path)),str(path))
        self.assertFalse(uses_native_runtime(path))


if __name__=='__main__':unittest.main()
