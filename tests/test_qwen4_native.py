"""Native Qwen transport/installation contracts without weights or internet."""
import io
import json
from pathlib import Path
import sys
import tempfile
import subprocess
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from test_desktop import ROOT
from shared.core import qwen4_native as native
from shared.core.qwen4 import NATIVE_REVISION
from gguf_fixtures import write_gguf

sys.path.insert(0,str(ROOT/'tools'))
import setup_qwen4


class Connection:
    sock=None
    def __init__(self,lines,status=200):
        self.response=io.BytesIO(lines);self.response.status=status;self.closed=False
    def request(self,method,route,body=None,headers=None):
        self.sent=json.loads(body);self.headers=headers;self.route=route
    def getresponse(self):return self.response
    def close(self):self.closed=True


def event(content,finish=None):
    return b'data: '+json.dumps({'choices':[{'delta':{'content':content},'finish_reason':finish}]}).encode()+b'\n\n'


class NativeTests(unittest.TestCase):
    def test_sse_streams_once_and_preserves_messages(self):
        for enabled in (False,True):
            conn=Connection(event('Hallo')+event(' Terra!')+event('', 'stop')+b'data: [DONE]\n')
            model=SimpleNamespace(connection=lambda:conn,key='test-only')
            llm=dict(instance=model,temperature=.7)
            messages=[{'role':'system','content':'MAAT Deutsch'},{'role':'system','content':'Memory'}, {'role':'user','content':'Hi'}]
            with patch('shared.core.thinking_mode.thinking_enabled',return_value=enabled):
                self.assertEqual(list(native.stream_chat(llm,messages,{'max_tokens':100})),['Hallo',' Terra!'])
            self.assertTrue(conn.closed)
            self.assertEqual(conn.sent['messages'][0]['content'],'MAAT Deutsch\n\nMemory')
            self.assertEqual(conn.sent['chat_template_kwargs'],dict(enable_thinking=enabled,reasoning_effort='high' if enabled else 'off',preserve_thinking=False))
            self.assertEqual(conn.sent['max_tokens'],100)
            self.assertEqual(conn.route,'/v1/chat/completions')
            self.assertEqual(messages[0]['content'],'MAAT Deutsch')

    def test_errors_and_incomplete_stream_are_not_successful_answers(self):
        for lines,status in ((b'model failed',500),(b'data: {"error":"decode failed"}\n',200),(event('partial'),200)):
            conn=Connection(lines,status)
            llm=dict(instance=SimpleNamespace(connection=lambda:conn,key='test-only'))
            with self.assertRaises(RuntimeError):list(native.stream_chat(llm,[{'role':'user','content':'Hi'}]))
            self.assertTrue(conn.closed)

    def test_cancellation_before_first_token_closes_connection(self):
        release=threading.Event()
        conn=Connection(b'')
        conn.getresponse=lambda:(release.wait(2) or conn.response)
        conn.sock=SimpleNamespace(shutdown=lambda _:release.set())
        start=time.monotonic()
        def check():
            if time.monotonic()-start>.1:raise InterruptedError('cancelled')
        llm=dict(instance=SimpleNamespace(connection=lambda:conn,key='test-only'))
        with self.assertRaises(InterruptedError):
            list(native.stream_chat(llm,[{'role':'user','content':'Hi'}],{'_chat_turn':SimpleNamespace(check=check)}))
        self.assertTrue(conn.closed);self.assertLess(time.monotonic()-start,1)

    def test_commands_honor_hardware_and_manual_settings(self):
        args=native.command('/native/server','model.gguf',12345,20000,8,-1,dict(use_mmap=True,flash_attn=True))
        self.assertIn('127.0.0.1',args);self.assertIn('--no-webui',args)
        self.assertEqual(args[args.index('--gpu-layers')+1],'all')
        self.assertEqual(args[args.index('--ctx-size')+1],'20000')
        intel=native.command('/native/server','model.gguf',12345,100000,4,0,dict(use_mmap=False,use_mlock=False,offload_kqv=False,op_offload=False))
        self.assertIn('--no-kv-offload',intel);self.assertIn('--no-op-offload',intel)
        self.assertEqual(intel[intel.index('--load-mode')+1],'none')
        self.assertEqual(intel[intel.index('--gpu-layers')+1],'0')

    def test_real_metadata_selects_native_without_loading_python_binding(self):
        from shared.core import llama_backend,intel_gguf_backend
        with tempfile.TemporaryDirectory() as folder:
            path=write_gguf(Path(folder)/'renamed.gguf',{'general.architecture':'qwen4exp'})
            for loader,target in ((llama_backend.load,'shared.core.llama_backend.Llama'),(intel_gguf_backend.load,'shared.core.intel_binding.IntelLlama')):
                with patch(target) as old, patch.object(native,'load',return_value={'native_qwen4':True}) as load,patch('shared.core.intel_gguf_backend.intel_architecture',return_value=True):
                    self.assertTrue(loader(str(path),n_gpu_layers=-1)['native_qwen4'])
                    old.assert_not_called();load.assert_called_once()
                    if loader is intel_gguf_backend.load:self.assertEqual(load.call_args.args[4],0)

    def test_installer_revision_and_platform_flags(self):
        self.assertEqual(setup_qwen4.REVISION,NATIVE_REVISION)
        self.assertIn('-DGGML_METAL=ON',setup_qwen4.build_flags('Darwin','arm64'))
        self.assertIn('-DGGML_METAL=OFF',setup_qwen4.build_flags('Darwin','x86_64'))
        with patch('shutil.which',return_value=None):
            flags=setup_qwen4.build_flags('Linux','x86_64')
        self.assertIn('-DGGML_NATIVE=ON',flags)
        self.assertIn('-DGGML_METAL=OFF',flags)

    def test_auto_route_never_retries_qwen4_as_mlx(self):
        from shared.core.backend_router import load_backend
        with tempfile.TemporaryDirectory() as folder:
            path=write_gguf(Path(folder)/'renamed.gguf',{'general.architecture':'qwen4exp'})
            with patch.object(native,'load',side_effect=RuntimeError('native failure')) as load,patch('shared.core.backend_router.mlx_supported',return_value=True):
                with self.assertRaisesRegex(RuntimeError,'native failure'):load_backend(str(path),backend='auto')
            self.assertEqual(load.call_count,1)

    def test_native_supervisor_releases_child_after_owner_pipe_closes(self):
        import shared.core.qwen4_process as supervisor
        process=subprocess.Popen([sys.executable,supervisor.__file__,sys.executable,'-c','import time; time.sleep(60)'],stdin=subprocess.PIPE)
        try:
            time.sleep(.15)
            process.stdin.close()
            self.assertIsNotNone(process.wait(timeout=3))
        finally:
            if process.poll() is None:process.kill();process.wait()


if __name__=='__main__':unittest.main()
