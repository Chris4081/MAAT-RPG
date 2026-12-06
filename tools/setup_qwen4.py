#!/usr/bin/env python3
"""Build the optional local Qwen 4 runtime. No models or user data are downloaded."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
REVISION='d8c5a344f5c090eb2bbccdf43659911ca369a850'
SHA256='5d4594a78bbbd491e46de9c32bfcebfe1ccc8a92408ac00e387aed080ae7f6b4'
URL=f'https://codeload.github.com/ggml-org/llama.cpp/tar.gz/{REVISION}'


def build_flags(system=None,machine=None):
    system=system or platform.system();machine=machine or platform.machine()
    flags=['-DCMAKE_BUILD_TYPE=Release','-DGGML_NATIVE=ON','-DLLAMA_BUILD_TESTS=OFF',
           '-DLLAMA_BUILD_EXAMPLES=OFF','-DLLAMA_BUILD_SERVER=ON','-DLLAMA_OPENSSL=OFF',
           '-DGGML_CUDA=OFF','-DGGML_VULKAN=OFF', '-DLLAMA_CURL=OFF']
    if system=='Darwin':
        flags += ['-DGGML_METAL='+('ON' if machine.lower() in ('arm64','aarch64') else 'OFF'),
                  '-DGGML_METAL_EMBED_LIBRARY=ON','-DGGML_ACCELERATE=ON','-DGGML_OPENMP=OFF']
    else:
        flags += ['-DGGML_METAL=OFF']
        if shutil.which('pkg-config') and subprocess.run(['pkg-config','--exists','openblas']).returncode==0:
            flags += ['-DGGML_BLAS=ON','-DGGML_BLAS_VENDOR=OpenBLAS']
    return flags


def cpu_identity():
    if platform.system()=='Darwin':
        return subprocess.check_output(['sysctl','-n','machdep.cpu.brand_string'],text=True).strip()
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.lower().startswith(('model name','hardware')):return line.split(':',1)[-1].strip()
    except OSError:pass
    return platform.processor() or platform.machine()


def unpack(archive,destination):
    with tarfile.open(archive) as source:
        # Refuse links/devices and traversal even after the archive hash check.
        for member in source.getmembers():
            target=(destination/member.name).resolve()
            if not target.is_relative_to(destination.resolve()) or not (member.isfile() or member.isdir()):
                raise ValueError('Unsafe source archive entry: '+member.name)
        source.extractall(destination)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,help='Use an already downloaded, hash-verified source archive')
    args=parser.parse_args(argv)
    if platform.system() not in ('Darwin','Linux'):
        raise RuntimeError('Qwen 4 setup currently supports macOS and Linux.')
    flags=build_flags()
    signature=dict(revision=REVISION,machine=platform.machine(),system=platform.system(),cpu=cpu_identity(),flags=flags)
    destination=ROOT/'.runtime/qwen4'
    marker=destination/'build.json'
    try:previous=json.loads(marker.read_text())
    except (OSError,ValueError):previous={}
    if previous==signature and (destination/'bin/llama-server').is_file():
        print('Qwen 4 bereits eingerichtet / already installed.');return 0
    cmake=shutil.which('cmake')
    if not cmake:raise RuntimeError('CMake fehlt / missing. Run the normal game setup first.')
    work=ROOT/'build/qwen4-native';work.mkdir(parents=True,exist_ok=True)
    archive=args.archive or work/'source.tar.gz'
    if not archive.is_file():
        print('Qwen-4-Laufzeit herunterladen / Downloading Qwen 4 runtime source …',flush=True)
        request=urllib.request.Request(URL,headers={'User-Agent':'MAAT-RPG-Setup'})
        temporary=archive.with_suffix('.download')
        try:
            with urllib.request.urlopen(request,timeout=60) as response, temporary.open('wb') as output:
                shutil.copyfileobj(response,output)
            temporary.replace(archive)
        finally:temporary.unlink(missing_ok=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=SHA256:
        raise RuntimeError('Qwen 4: source archive SHA-256 mismatch. Remove source.tar.gz and retry.')
    source=work/f'llama.cpp-{REVISION}'
    if not source.exists():unpack(archive,work)
    build=work/'build'
    if previous and previous.get('cpu') and previous!=signature and build.exists():
        # GGML_NATIVE objects must never be reused after moving to another CPU.
        shutil.rmtree(build)
    print('Qwen 4 für diesen Rechner bauen / Building Qwen 4 for this computer …',flush=True)
    subprocess.run([cmake,'-S',str(source),'-B',str(build),*flags],check=True)
    subprocess.run([cmake,'--build',str(build),'--target','llama-server','--parallel',str(min(6,os.cpu_count() or 2))],check=True)
    subprocess.run([str(build/'bin/llama-server'),'--version'],check=True,timeout=30)
    destination.mkdir(parents=True,exist_ok=True)
    # Keep libraries beside the executable; no dependence on another MAAT project.
    shutil.copytree(build/'bin',destination/'bin',dirs_exist_ok=True,symlinks=True)
    for license_name in ('LICENSE',):shutil.copy2(source/license_name,destination/license_name)
    marker.write_text(json.dumps(signature,indent=2)+'\n')
    print('Qwen 4 bereit / ready. Start the game and select your GGUF.');return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError) as exc:
        print('Qwen 4 setup: '+str(exc),file=sys.stderr);raise SystemExit(1)
