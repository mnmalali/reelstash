"""Extract public content with yt-dlp and Scrapling; never load login credentials."""
from __future__ import annotations
import argparse
import importlib.util
import json
import re
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, ProxyHandler
from common import (AUDIO, IMAGE, VIDEO, StashError, canonical_url, error_text, local_identity,
                    media_record, new_workspace, platform, read_json, run, source_id,
                    validate_url, write_json, atomic_text)

MAX_BYTES = 200 * 1024 * 1024
MAX_SECONDS = 3600
MEDIA_EXT = VIDEO | AUDIO | IMAGE


def ytdlp_args(url, folder):
    return [sys.executable,'-m','yt_dlp','--ignore-config','--no-cookies','--no-cookies-from-browser',
            '--no-netrc','--no-plugin-dirs','--no-cache-dir','--proxy','','--no-playlist',
            '--playlist-items','1','--no-progress','--no-warnings','--socket-timeout','15',
            '--retries','1','--fragment-retries','1','--max-filesize','200M',
            '--match-filter','!is_live & duration <=? 3600','-f','bv*[height<=720]+ba/b[height<=720]/b',
            '--write-info-json','--no-write-playlist-metafiles','--restrict-filenames',
            '-o',str(folder/'media.%(ext)s'),'--',url]


def ytdlp(url, root, timeout, subtitles):
    if importlib.util.find_spec('yt_dlp') is None: raise StashError('yt-dlp not installed')
    folder=root/'yt-dlp'; folder.mkdir()
    result=run(ytdlp_args(url,folder),timeout=timeout,cwd=folder)
    if result.returncode: raise StashError(error_text(result.stderr or result.stdout or 'yt-dlp failed'))
    media=[]
    for path in sorted(folder.iterdir()):
        if path.suffix.lower() in MEDIA_EXT and path.is_file() and path.stat().st_size<=MAX_BYTES:
            try:
                rec=media_record(path,root)
                if (rec['duration'] or 0)<=MAX_SECONDS: media.append(rec)
            except StashError: continue
    if not media: raise StashError('No validated media downloaded (unavailable or size/duration limit)')
    meta={}
    info=folder/'media.info.json'
    if info.exists():
        raw=read_json(info)
        meta={k:raw[k] for k in ('id','title','description','uploader','channel','duration','webpage_url','upload_date','tags','categories') if k in raw}
        info.unlink()  # do not keep signed URLs or raw extractor internals
    captions=[]
    if subtitles and any(m['audio'] for m in media):
        cmd=ytdlp_args(url,folder)
        # Subtitle failures must not invalidate a successful video download.
        cmd=cmd[:-2]+['--skip-download','--no-write-info-json','--write-subs','--write-auto-subs',
                      '--sub-langs',subtitles,'--sub-format','vtt/best','--',url]
        try: run(cmd,timeout=min(timeout,60),cwd=folder)
        except StashError: pass
        captions=[p.relative_to(root).as_posix() for p in sorted(folder.glob('*.vtt')) if p.stat().st_size and p.stat().st_size<5*1024*1024]
    return {'media':media,'metadata':meta,'captions':captions,'text':None}


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def direct_media(url, root, index, referer, timeout):
    """Download only explicit public media references, not arbitrary page links."""
    validate_url(url)
    opener=build_opener(ProxyHandler({}),PublicRedirect())
    req=Request(url,headers={'User-Agent':'ReelStash/1.0','Referer':referer,'Accept':'video/*,audio/*,image/*'})
    folder=root/'scrapling'; folder.mkdir(exist_ok=True)
    mapping={'video/mp4':'.mp4','video/webm':'.webm','video/quicktime':'.mov','audio/mpeg':'.mp3','audio/mp4':'.m4a','audio/wav':'.wav','audio/ogg':'.ogg','image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp','image/gif':'.gif','image/avif':'.avif'}
    path=None
    try:
        with opener.open(req,timeout=min(timeout,20)) as response:
            ctype=response.headers.get_content_type()
            ext=mapping.get(ctype)
            if not ext and ctype=='application/octet-stream':
                ext=Path(urlsplit(response.url).path).suffix.lower()
            if ext not in MEDIA_EXT: raise StashError('Reference did not return a supported media type')
            if int(response.headers.get('Content-Length','0'))>MAX_BYTES: raise StashError('Media exceeds size limit')
            path=folder/f'media-{index:02d}{ext}'
            total=0; deadline=time.monotonic()+timeout
            with path.open('wb') as f:
                while True:
                    if time.monotonic()>deadline: raise StashError('Media download timed out')
                    block=response.read(256*1024)
                    if not block: break
                    total+=len(block)
                    if total>MAX_BYTES: raise StashError('Media exceeds size limit')
                    f.write(block)
        rec=media_record(path,root)
        if (rec['duration'] or 0)>MAX_SECONDS: raise StashError('Media exceeds duration limit')
        return rec
    except Exception:
        if path: path.unlink(missing_ok=True)
        raise


def public_page(url, timeout):
    from scrapling.fetchers import Fetcher
    # Manually follow a bounded number of redirects to validate each destination.
    # No browser session, auth, stealth challenge solving or cookie import.
    current=url
    for _ in range(6):
        validate_url(current)
        page=Fetcher.get(current,timeout=min(timeout,20),retries=1,follow_redirects=False,
                         stealthy_headers=False,impersonate=None,cookies={})
        status=int(page.status)
        if status in (301,302,303,307,308):
            target=page.headers.get('location') or page.headers.get('Location')
            if not target: raise StashError('Redirect has no location')
            current=urljoin(current,target); continue
        if status>=400: raise StashError(f'Public page returned HTTP {status}')
        return page,current
    raise StashError('Too many redirects')


def page_evidence(page, url):
    def all_values(selector): return [str(v).strip() for v in page.css(selector).getall() if str(v).strip()]
    def first(selector): return next(iter(all_values(selector)),'')
    title=first('meta[property="og:title"]::attr(content)') or first('title::text')
    desc=first('meta[property="og:description"]::attr(content)') or first('meta[name="description"]::attr(content)')
    video=[]; images=[]
    for selector in ('meta[property="og:video:secure_url"]::attr(content)','meta[property="og:video:url"]::attr(content)','meta[property="og:video"]::attr(content)','meta[name="twitter:player:stream"]::attr(content)','video::attr(src)','video source::attr(src)','audio::attr(src)','audio source::attr(src)'):
        video.extend(all_values(selector))
    for selector in ('meta[property="og:image"]::attr(content)','article img::attr(src)'):
        images.extend(all_values(selector))
    blocks=page.css('article') or page.css('main') or page.css('body')
    text='\n\n'.join(str(b.get_all_text(strip=True,ignore_tags=('script','style','noscript','nav','footer','header','form','svg'))) for b in blocks[:5]).strip()
    # Never treat a generic login or challenge page as the requested post.
    wall=re.search(r'\b(log in|sign in|login|sign up|just a moment|access denied|verify you are human|captcha)\b',title,re.I)
    if wall: raise StashError('Page appears to be a login or access restriction')
    def urls(values):
        return list(dict.fromkeys(urljoin(url,v) for v in values if v and not v.startswith(('data:','blob:','javascript:'))))
    return {'title':title[:500],'description':desc[:12000],'page_text':text[:60000],
            'text_truncated':len(text)>60000,'video_urls':urls(video)[:4],'image_urls':urls(images)[:6]}


def scrapling(url, root, timeout):
    page,final=public_page(url,timeout)
    data=page_evidence(page,final)
    folder=root/'scrapling';folder.mkdir(exist_ok=True)
    meta={k:data[k] for k in ('title','description','text_truncated')}
    meta['webpage_url']=final
    media=[]; warnings=[]; deadline=time.monotonic()+timeout
    # Video references first. OG images are previews, not proof of video analysis.
    for i,candidate in enumerate(data['video_urls']+data['image_urls']):
        if time.monotonic()>=deadline: break
        try: media.append(direct_media(candidate,root,i,final,max(1,int(deadline-time.monotonic()))))
        except Exception as e: warnings.append(error_text(e))
        if any(m['kind']=='video' for m in media): break
    text='\n\n'.join(x for x in (data['title'],data['description'],data['page_text']) if x)
    text_path=None
    if text.strip():
        path=folder/'page.txt';atomic_text(path,text+'\n');text_path=path.relative_to(root).as_posix()
    if not media and not text_path: raise StashError('No public page content found')
    return {'media':media,'metadata':meta,'captions':[],'text':text_path,'warnings':warnings}


def expects_video(url):
    kind=platform(url); path=urlsplit(url).path.lower()
    return kind=='youtube' or (kind=='instagram' and any(x in path for x in ('/reel/','/reels/','/tv/'))) or (kind=='tiktok' and '/photo/' not in path) or Path(path).suffix in VIDEO


def extract(source, root, is_file=False, timeout=180, subtitles='en.*,ar.*'):
    root=Path(root).resolve()
    result={'schema':1,'source':source,'canonical_source':None,'source_id':None,'platform':'local' if is_file else platform(source),'status':'unavailable','media':[],'captions':[],'text':None,'metadata':{},'attempts':[],'warnings':[]}
    if is_file:
        path=Path(source).expanduser().resolve()
        if not path.is_file() or path.stat().st_size>MAX_BYTES: raise StashError('Local file missing or exceeds 200 MiB')
        result['source']=path.name  # do not publish local absolute paths in entries
        result['canonical_source']=local_identity(path)
        target=root/('local'+path.suffix.lower());shutil.copyfile(path,target)
        rec=media_record(target,root)
        if (rec['duration'] or 0)>MAX_SECONDS: raise StashError('Local media exceeds 60 minutes')
        result['media']=[rec];result['attempts']=[{'extractor':'local','status':'success'}]
    else:
        validate_url(source)
        result['canonical_source']=canonical_url(source)
        kind=result['platform']
        order=['yt-dlp','scrapling'] if kind!='web' or Path(urlsplit(source).path).suffix.lower() in MEDIA_EXT else ['scrapling','yt-dlp']
        for tool in order:
            try:
                data=ytdlp(source,root,timeout,subtitles) if tool=='yt-dlp' else scrapling(source,root,timeout)
                result['attempts'].append({'extractor':tool,'status':'success' if data['media'] else 'text-only'})
                result['media'].extend(data['media']);result['captions'].extend(data['captions'])
                if data.get('text'):result['text']=data['text']
                result['metadata'].update({k:v for k,v in data['metadata'].items() if v and not result['metadata'].get(k)})
                result['warnings'].extend(data.get('warnings',[]))
                if any(m['kind']=='video' for m in result['media']):break
                if tool=='yt-dlp' and result['media'] and not expects_video(source):break
                if kind=='web' and result['text'] and not expects_video(source):break
            except Exception as e:
                result['attempts'].append({'extractor':tool,'status':'failed','reason':error_text(e)})
        final=result['metadata'].get('webpage_url')
        if isinstance(final,str) and platform(final)==kind and kind!='web':
            try:result['canonical_source']=canonical_url(final)
            except StashError:pass
    result['source_id']=source_id(result['canonical_source'])
    kinds={m['kind'] for m in result['media']}
    if 'video' in kinds: result['status']='video'
    elif not is_file and expects_video(source):
        result['status']='partial' if kinds or result['text'] else 'unavailable'
        result['warnings'].append('Requested video was not acquired; previews or text are not video evidence.')
    elif 'audio' in kinds:result['status']='audio'
    elif 'image' in kinds:result['status']='images'
    elif result['text']:result['status']='text'
    if not is_file and result['platform'] in ('instagram','tiktok','x','reddit') and result['status']!='video':
        result['warnings'].append('Public page may contain only previews or incomplete post/carousel/thread content; inspect evidence before saving.')
    write_json(root/'manifest.json',result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',help='Public URL or local media path with --file')
    p.add_argument('--file',action='store_true');p.add_argument('--out',help='Empty output directory; otherwise managed workspace')
    p.add_argument('--timeout',type=int,default=180,help='Per extractor timeout in seconds')
    p.add_argument('--subtitles',default='en.*,ar.*',help='yt-dlp language pattern; empty string disables caption attempt')
    a=p.parse_args()
    if not 10<=a.timeout<=900:p.error('timeout must be 10–900 seconds')
    root=None
    try:
        root=new_workspace(a.out)
        data=extract(a.source,root,a.file,a.timeout,a.subtitles)
    except (StashError,OSError,ValueError) as e:
        print(json.dumps({'status':'error','error':error_text(e),'workspace':str(root) if root else None}));return 2
    print(json.dumps({'manifest':str(root/'manifest.json'),'status':data['status'],'source_id':data['source_id'],'attempts':data['attempts']},ensure_ascii=False,indent=2))
    return 2 if data['status']=='unavailable' else 0

if __name__=='__main__':sys.exit(main())
