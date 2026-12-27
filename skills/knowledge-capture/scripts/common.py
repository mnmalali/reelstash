"""Small standard-library helpers shared by ReelStash commands."""
from __future__ import annotations
import hashlib
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, parse_qsl, urlencode, urlsplit, urlunsplit

HOME = Path(os.environ.get('REELSTASH_HOME', '~/.reelstash')).expanduser().resolve()
LIBRARY = Path(os.environ.get('REELSTASH_LIBRARY', '~/ReelStash')).expanduser().resolve()
VIDEO = {'.mp4', '.m4v', '.webm', '.mov', '.mkv', '.avi', '.mpeg', '.mpg', '.ts', '.ogv', '.flv', '.3gp'}
AUDIO = {'.mp3', '.m4a', '.wav', '.flac', '.ogg', '.opus', '.aac', '.wma'}
IMAGE = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.avif', '.bmp'}

class StashError(Exception):
    pass

def atomic_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)

def write_json(path, data):
    atomic_text(Path(path), json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def run(args, timeout=120, cwd=None):
    # Never invoke a shell. Do not pass user input as command-line options.
    try:
        return subprocess.run([str(a) for a in args], capture_output=True, text=True,
                              encoding='utf-8', errors='replace', timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired as e:
        raise StashError(f'{Path(str(args[0])).name} timed out after {timeout}s') from e
    except OSError as e:
        raise StashError(str(e)) from e

def require_tool(name):
    path = shutil.which(name)
    if not path:
        raise StashError(f'{name} is missing; see README.md')
    return path

def platform(url):
    host = (urlsplit(url).hostname or '').lower().rstrip('.')
    for name, domains in [('instagram', ('instagram.com',)), ('youtube', ('youtube.com','youtu.be','youtube-nocookie.com')), ('tiktok', ('tiktok.com',)), ('x', ('x.com','twitter.com')), ('reddit', ('reddit.com','redd.it'))]:
        if any(host == d or host.endswith('.'+d) for d in domains):
            return name
    return 'web'

def validate_url(url, resolve=True):
    if not isinstance(url, str) or len(url)>8192 or any(c.isspace() or ord(c)<32 for c in url):
        raise StashError('Invalid URL')
    try:
        p = urlsplit(url)
        host = p.hostname
        port = p.port
    except ValueError as e:
        raise StashError('Invalid URL') from e
    if p.scheme not in ('http','https') or not host or p.username is not None or p.password is not None or port not in (None,80,443):
        raise StashError('Use a public HTTP(S) URL without credentials or custom ports')
    if host.lower().rstrip('.') in ('localhost','localhost.localdomain') or host.lower().rstrip('.').endswith(('.local','.internal','.localhost')):
        raise StashError('Local network URLs are not supported')
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None and not literal.is_global:
        raise StashError('Non-public IP address')
    if resolve:
        try:
            ips = {ipaddress.ip_address(a[4][0].split('%')[0]) for a in socket.getaddrinfo(host, port or (443 if p.scheme=='https' else 80), type=socket.SOCK_STREAM)}
        except OSError as e:
            raise StashError(f'DNS lookup failed for {host}') from e
        if not ips or any(not a.is_global for a in ips):
            raise StashError('Non-public IP address')
    return url

def canonical_url(url):
    validate_url(url, resolve=False)
    p = urlsplit(url)
    kind = platform(url)
    path = p.path.rstrip('/') or '/'
    if kind == 'instagram':
        m = re.search(r'/(?:reel|reels|p|tv)/([\w-]+)', path)
        if m:
            return f'https://www.instagram.com/p/{m[1]}/'
    if kind == 'youtube':
        v = parse_qs(p.query).get('v',[''])[0]
        if not v:
            m = re.match(r'/(?:shorts|embed|live)/([\w-]+)', path)
            v = m[1] if m else (path.strip('/') if p.hostname == 'youtu.be' else '')
        if re.fullmatch(r'[\w-]{11}', v):
            return f'https://www.youtube.com/watch?v={v}'
    if kind == 'x':
        m = re.search(r'/status(?:es)?/(\d+)', path)
        if m:
            return f'https://x.com/i/status/{m[1]}'
    if kind == 'tiktok':
        m = re.search(r'/(?:video|photo)/(\d+)', path)
        if m:
            return f'https://www.tiktok.com/{path.strip("/").split("/")[-3]}/{path.strip("/").split("/")[-2]}/{m[1]}' if len(path.strip('/').split('/')) >= 3 else urlunsplit((p.scheme,p.netloc,path,'',''))
    q = [(k,v) for k,v in parse_qsl(p.query, keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in {'fbclid','igsh','igshid','si','gclid','tt_from'}]
    return urlunsplit((p.scheme.lower(),p.netloc.lower(),path,urlencode(q),''))

def source_id(canonical):
    return hashlib.sha256(canonical.encode()).hexdigest()[:20]

def local_identity(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''):
            h.update(block)
    return 'sha256:'+h.hexdigest()

def probe(path):
    p = run([require_tool('ffprobe'), '-v','error','-protocol_whitelist','file,pipe','-show_streams','-show_format','-of','json',str(Path(path).resolve())], timeout=30)
    if p.returncode:
        raise StashError('Media failed ffprobe validation')
    data = json.loads(p.stdout)
    streams = data.get('streams',[])
    fmt = data.get('format',{})
    def duration():
        for value in [fmt.get('duration')] + [s.get('duration') for s in streams]:
            try:
                n = float(value)
                if 0 < n < float('inf'): return n
            except (ValueError,TypeError): pass
        return None
    return {'video':any(s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic') for s in streams), 'audio':any(s.get('codec_type')=='audio' for s in streams), 'duration':duration(), 'format':fmt.get('format_name','')}

def media_record(path, root):
    path = Path(path).resolve()
    if not path.is_file() or not path.stat().st_size:
        raise StashError('Empty media file')
    info = probe(path)
    ext = path.suffix.lower()
    if ext in IMAGE and info['video']:
        kind = 'image'
    elif info['video'] and info['duration']:
        kind = 'video'
    elif info['audio'] and info['duration']:
        kind = 'audio'
    else:
        raise StashError('Unsupported or invalid media')
    return {'path':path.relative_to(Path(root).resolve()).as_posix(), 'kind':kind, 'bytes':path.stat().st_size, **info}

def contained(root, relative):
    root = Path(root).resolve()
    p = (root / relative).resolve()
    if not p.is_relative_to(root):
        raise StashError('Evidence path escapes workspace')
    return p

def new_workspace(out=None):
    if out:
        p = Path(out).expanduser().resolve()
        p.mkdir(parents=True, exist_ok=True)
        if any(p.iterdir()): raise StashError('Output directory must be empty')
        return p
    work = HOME / 'work'
    work.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix='capture-',dir=work))

def error_text(e):
    # Avoid saving signed CDN URLs or huge diagnostic output in manifests.
    return re.sub(r'https?://\S+', '[URL]', str(e))[-600:]
