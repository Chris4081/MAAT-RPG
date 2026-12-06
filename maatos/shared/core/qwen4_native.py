"""Local-only Qwen 4 server adapter, isolated from the stable Python GGUF ABI."""
import atexit
import http.client
import json
import os
import platform
from pathlib import Path
import queue
import secrets
import socket
import subprocess
import sys
import threading
import time

from .qwen4 import NATIVE_REVISION, Qwen4SetupError
from .rpg_i18n import get_language


def runtime_binary():
    for root in Path(__file__).resolve().parents:
        if (root/'packaging/setup/install.py').is_file():
            folder = root/'.runtime/qwen4'
            binary = folder/'bin/llama-server'
            try: marker = json.loads((folder/'build.json').read_text())
            except (OSError,ValueError): marker = {}
            if (binary.is_file() and marker.get('revision') == NATIVE_REVISION
                    and marker.get('machine') == platform.machine() and marker.get('system') == platform.system()):
                return binary
            break
    raise Qwen4SetupError(
        'Qwen 4 needs its native runtime. Close the game and run Setup Qwen4.command (macOS) or bash "Setup Qwen4.sh" (Linux). See docs/QWEN4.md.'
        if get_language(('de','en')) == 'en' else
        'Qwen 4 benötigt seine native Laufzeit. Schließe das Spiel und starte Setup Qwen4.command (macOS) oder bash "Setup Qwen4.sh" (Linux). Anleitung: docs/QWEN4.md.')


def command(binary, path, port, context, threads, gpu_layers, options):
    # One slot owns the requested context; no native auto-fit or context growth.
    args = [str(binary), '--model', str(path), '--host', '127.0.0.1', '--port', str(port),
            '--ctx-size', str(context), '--parallel', '1', '--fit', 'off',
            '--threads', str(threads), '--threads-batch', str(options.get('n_threads_batch',threads)),
            '--gpu-layers', 'all' if gpu_layers < 0 else str(gpu_layers),
            '--batch-size', str(options.get('n_batch',512)), '--ubatch-size', str(options.get('n_ubatch',128)),
            '--flash-attn', 'on' if options.get('flash_attn',False) else 'off',
            '--ctx-checkpoints', '1', '--no-webui', '--no-slots', '--jinja', '--reasoning-format', 'deepseek']
    mode = ('mmap+mlock' if options.get('use_mlock') else 'mmap') if options.get('use_mmap',True) else ('mlock' if options.get('use_mlock') else 'none')
    args += ['--load-mode', mode]
    if not options.get('offload_kqv',True): args += ['--no-kv-offload']
    if not options.get('op_offload',True): args += ['--no-op-offload']
    args += ['--repack' if options.get('repack_weights',False) else '--no-repack']
    return args


class NativeModel:
    def __init__(self, path, context, threads, gpu_layers, options):
        from .model_safety import gguf_metadata
        from .maat_paths import get_logs_dir
        self.model_path = str(path)
        self.metadata = gguf_metadata(path)
        self.process = None
        self.key = secrets.token_hex(24)
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0)); self.port = sock.getsockname()[1]
        binary = runtime_binary()
        logpath = get_logs_dir()/f'qwen4-native-{os.getpid()}-{time.time_ns()}.log'
        env = {k:v for k,v in os.environ.items() if not k.startswith(('LLAMA_ARG_','LLAMA_API_KEY'))}
        env['LLAMA_API_KEY'] = self.key
        args = command(binary,path,self.port,context,threads,gpu_layers,options)
        supervisor = Path(__file__).with_name('qwen4_process.py')
        with logpath.open('wb') as log:
            self.process = subprocess.Popen([sys.executable,str(supervisor),*args], stdin=subprocess.PIPE,
                stdout=log,stderr=log,env=env)
        atexit.register(self.close)
        try:
            deadline=time.monotonic()+600
            while time.monotonic()<deadline:
                if self.process.poll() is not None:
                    raise RuntimeError(f'Qwen 4: native model loading failed. Log: {logpath}')
                try:
                    if self.request('/health',None).get('status')=='ok':break
                except (OSError,ValueError,http.client.HTTPException):pass
                time.sleep(.15)
            else:raise TimeoutError(f'Qwen 4: model loading timed out. Log: {logpath}')
        except BaseException:
            self.close();raise

    def connection(self, timeout=600):
        return http.client.HTTPConnection('127.0.0.1',self.port,timeout=timeout)

    def request(self, route, payload):
        conn=self.connection(timeout=2 if route=='/health' else 30)
        try:
            conn.request('GET' if payload is None else 'POST',route,
                body=None if payload is None else json.dumps(payload),
                headers={'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
            response=conn.getresponse();data=response.read()
            if response.status!=200:raise ValueError(f'Qwen 4: HTTP {response.status}')
            return json.loads(data)
        finally:conn.close()

    def tokenize(self, text, add_bos=True, special=True):
        return self.request('/tokenize',{'content':text.decode() if isinstance(text,bytes) else text,
                                        'add_special':add_bos,'parse_special':special})['tokens']

    def close(self):
        atexit.unregister(self.close)
        if self.process is not None:
            if self.process.stdin:self.process.stdin.close()
            try:self.process.wait(timeout=12)
            except subprocess.TimeoutExpired:self.process.kill();self.process.wait(timeout=5)
            self.process=None


def load(path, n_ctx=20000, temperature=.7, n_threads=4, n_gpu_layers=0, load_options=None, *, backend='llama'):
    options=dict(load_options or {})
    inst=NativeModel(path,n_ctx,n_threads,n_gpu_layers,options)
    return dict(backend=backend,instance=inst,native_qwen4=True,n_ctx=n_ctx,temperature=temperature,
                hardware_fallback=None,load_settings=dict(options,n_ctx=n_ctx,n_threads=n_threads,n_gpu_layers=n_gpu_layers),
                chat_state=dict(family='qwen4',architecture=inst.metadata['general.architecture'],chat_format='qwen4',thinking_prefix=False))


def stream_chat(llm, messages, perf=None):
    from .thinking_mode import thinking_enabled
    from .gguf_chat import prepare_messages
    perf=perf or {};turn=perf.get('_chat_turn');inst=llm['instance']
    thinking=thinking_enabled()
    body=dict(messages=prepare_messages(messages,'qwen4exp'), stream=True,
              temperature=float(perf.get('temperature',llm.get('temperature',.7))),
              top_p=float(perf.get('top_p',.95 if thinking else .8)), top_k=20, min_p=0,
              presence_penalty=0 if thinking else 1.5, repeat_penalty=1.0,
              max_tokens=perf.get('max_tokens',512), reasoning_format='deepseek',
              chat_template_kwargs=dict(enable_thinking=thinking,reasoning_effort='high' if thinking else 'off',preserve_thinking=False))
    if body['max_tokens'] is None:body.pop('max_tokens')
    if not thinking:body['reasoning_budget']=0
    events=queue.Queue();conn=inst.connection();done=object();cancel=threading.Event()
    def read():
        try:
            if cancel.is_set():return
            conn.request('POST','/v1/chat/completions',body=json.dumps(body),headers={
                'Authorization':'Bearer '+inst.key,'Content-Type':'application/json'})
            response=conn.getresponse()
            if response.status!=200:raise RuntimeError('Qwen 4: '+response.read(4096).decode('utf-8','replace'))
            finished=False;in_thought=False
            while not cancel.is_set():
                line=response.readline()
                if not line:break
                if not line.startswith(b'data:'):continue
                data=line[5:].strip()
                if data==b'[DONE]':finished=True;break
                chunk=json.loads(data)
                if 'error' in chunk:raise RuntimeError('Qwen 4: '+str(chunk['error']))
                for choice in chunk.get('choices',[]):
                    if choice.get('finish_reason') is not None:finished=True
                    delta=choice.get('delta',{})
                    thought=delta.get('reasoning_content')
                    if thought:
                        if not in_thought:events.put('<think>');in_thought=True
                        events.put(thought)
                    text=delta.get('content')
                    if text:
                        if in_thought:events.put('</think>');in_thought=False
                        events.put(text)
            if in_thought:events.put('</think>')
            if not finished and not cancel.is_set():
                raise RuntimeError('Qwen 4: response stream ended unexpectedly.')
        except Exception as exc:
            if not cancel.is_set():events.put(exc)
        finally:events.put(done);conn.close()
    if turn:turn.check()
    reader=threading.Thread(target=read,daemon=True);reader.start()
    try:
        while True:
            if turn:turn.check()
            try:item=events.get(timeout=.05)
            except queue.Empty:continue
            if item is done:break
            if isinstance(item,Exception):raise item
            yield item
        if turn:turn.check()
    finally:
        cancel.set()
        sock=conn.sock
        if sock:
            try:sock.shutdown(socket.SHUT_RDWR)
            except OSError:pass
        conn.close();reader.join(timeout=2)
