"""Create/check an isolated runtime; no installs unless --install is requested."""
from __future__ import annotations
import argparse
import json
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path
from common import HOME, LIBRARY, StashError

ROOT = Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--install', action='store_true', help='Create runtime and install extractors from PyPI')
    p.add_argument('--upgrade', action='store_true', help='Upgrade dependencies; requires --install')
    p.add_argument('--transcribe', action='store_true', help='Include optional local faster-whisper; requires --install')
    p.add_argument('--check', action='store_true', help='Check only (default)')
    a=p.parse_args()
    if (a.upgrade or a.transcribe) and not a.install: p.error('--upgrade/--transcribe require --install')
    if sys.version_info < (3,10): p.error('Python 3.10+ required; 3.11 or 3.12 recommended')
    env=HOME/'venv'
    python=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if a.install:
        if not python.exists(): venv.EnvBuilder(with_pip=True).create(env)
        cmd=[str(python),'-m','pip','install']+(['--upgrade'] if a.upgrade else [])+['-r',str(ROOT/'requirements.txt')]
        if a.transcribe: cmd+=['faster-whisper>=1.1,<2']
        subprocess.run(cmd,check=True)
    runtime=python if python.exists() else Path(sys.executable)
    check="import importlib.util,json; print(json.dumps({m:importlib.util.find_spec(m) is not None for m in ['yt_dlp','scrapling','faster_whisper']}))"
    deps=json.loads(subprocess.check_output([str(runtime),'-c',check],text=True))
    tools={k:shutil.which(k) for k in ('ffmpeg','ffprobe','deno','node')}
    result={'python':str(runtime),'library':str(LIBRARY),'runtime_home':str(HOME),'dependencies':deps,'tools':tools,'ready':bool(deps['yt_dlp'] and deps['scrapling'] and tools['ffmpeg'] and tools['ffprobe'])}
    print(json.dumps(result,indent=2))
    return 0 if result['ready'] else 1

if __name__=='__main__':
    try: sys.exit(main())
    except (OSError,subprocess.CalledProcessError,StashError) as e:
        print(f'Setup failed: {e}',file=sys.stderr);sys.exit(1)
