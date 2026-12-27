"""Prepare timestamped images, audio and optional local transcripts for an existing agent."""
from __future__ import annotations
import argparse
import math
import sys
from pathlib import Path
from common import StashError, atomic_text, contained, read_json, require_tool, run, write_json


def timestamps(duration, interval=1.0, max_frames=24, start=0.0, end=None):
    end=duration if end is None else min(end,duration)
    if not 0<=start<end:raise StashError('Invalid time range')
    length=end-start
    n=min(max_frames,max(1,math.ceil(length/interval)))
    # Midpoints cover the entire requested range, including very short videos.
    return [round(start+(i+0.5)*length/n,4) for i in range(n)]


def ffmpeg(args, timeout=120):
    p=run([require_tool('ffmpeg'),'-hide_banner','-loglevel','error','-nostdin','-y',*args],timeout=timeout)
    if p.returncode:raise StashError(p.stderr[-500:] or 'FFmpeg failed')


def transcribe(audio, folder, model='base', language=None, allow_download=False):
    try:from faster_whisper import WhisperModel
    except ImportError as e:raise StashError('Optional faster-whisper is not installed; see setup.py --install --transcribe') from e
    # No cloud inference. Model weights may be downloaded from the public model hub only with opt-in.
    from common import HOME
    cache=HOME/'models';cache.mkdir(parents=True,exist_ok=True)
    w=WhisperModel(model,device='cpu',compute_type='int8',download_root=str(cache),local_files_only=not allow_download)
    segments,info=w.transcribe(str(audio),language=language,beam_size=1,vad_filter=True)
    rows=[{'start':round(s.start,2),'end':round(s.end,2),'text':s.text.strip()} for s in segments]
    write_json(folder/'transcript.json',{'language':info.language,'segments':rows})
    atomic_text(folder/'transcript.txt','\n'.join(f'[{s["start"]:.2f}–{s["end"]:.2f}s] {s["text"]}' for s in rows)+'\n')
    return folder/'transcript.txt'


def prepare(manifest, output=None, interval=1, max_frames=24, start=0, end=None, speech=False, model='base', language=None, allow_download=False, no_frames=False):
    manifest=Path(manifest).resolve();root=manifest.parent;data=read_json(manifest)
    if data['status']=='unavailable':raise StashError('No content available to prepare')
    out=Path(output).expanduser().resolve() if output else root/'prepared'
    if not out.is_relative_to(root) or out==root:raise StashError('Preparation output must be a new subdirectory of the workspace')
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise StashError('Preparation directory must be empty; use --out for another pass')
    result={'schema':1,'source_id':data['source_id'],'extraction_manifest':str(manifest),'frames':[],'images':[],'audio':[],'transcripts':[],'captions':data['captions'],'text':data['text'],'ranges':[],'warnings':[]}
    for i,media in enumerate(data['media']):
        path=contained(root,media['path']);folder=out/f'media-{i+1:02d}';folder.mkdir()
        if media['kind']=='image':
            target=folder/'image.jpg'
            ffmpeg(['-protocol_whitelist','file,pipe','-i',path,'-frames:v','1','-vf',"scale='min(1280,iw)':-2",target])
            result['images'].append({'source':media['path'],'path':target.relative_to(root).as_posix()});continue
        if media['kind']=='video' and not no_frames:
            times=timestamps(media['duration'],interval,max_frames,start,end)
            result['ranges'].append({'source':media['path'],'start':start,'end':min(end,media['duration']) if end is not None else media['duration'],'requested_frames':len(times),'method':'uniform midpoint sampling; timestamps approximate'})
            for j,t in enumerate(times):
                target=folder/f'frame-{j+1:03d}-{t:09.3f}s.jpg'
                try:
                    ffmpeg(['-ss',f'{t:.4f}','-protocol_whitelist','file,pipe','-i',path,'-map','0:v:0','-frames:v','1','-vf',"scale='min(1280,iw)':-2",'-q:v','3',target],timeout=30)
                    if not target.exists() or not target.stat().st_size:raise StashError('No frame returned')
                    result['frames'].append({'source':media['path'],'time_seconds':t,'path':target.relative_to(root).as_posix()})
                except StashError as e:result['warnings'].append(f'Frame at {t}s unavailable: {e}')
        if media['audio']:
            audio=folder/'audio.wav'
            try:
                ffmpeg(['-protocol_whitelist','file,pipe','-i',path,'-map','0:a:0','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',audio],timeout=180)
                result['audio'].append({'source':media['path'],'path':audio.relative_to(root).as_posix()})
                if speech:
                    try:
                        transcript=transcribe(audio,folder,model,language,allow_download)
                        result['transcripts'].append({'source':media['path'],'path':transcript.relative_to(root).as_posix(),'method':'local faster-whisper'})
                    except Exception as e:result['warnings'].append(f'Transcription unavailable: {str(e)[-500:]}')
            except StashError as e:result['warnings'].append(f'Audio unavailable: {e}')
    if any(m['kind']=='video' for m in data['media']) and not result['frames'] and not no_frames:result['warnings'].append('No video frames were prepared; do not claim visual analysis.')
    if result['audio'] and not result['transcripts'] and not result['captions']:result['warnings'].append('No transcript; use native agent audio support or run optional local transcription.')
    write_json(out/'prepared.json',result)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest');p.add_argument('--out')
    p.add_argument('--interval',type=float,default=1);p.add_argument('--max-frames',type=int,default=24)
    p.add_argument('--start',type=float,default=0);p.add_argument('--end',type=float)
    p.add_argument('--transcribe',action='store_true');p.add_argument('--allow-model-download',action='store_true')
    p.add_argument('--model',choices=['tiny','base','small'],default='base');p.add_argument('--language');p.add_argument('--no-frames',action='store_true')
    a=p.parse_args()
    if not math.isfinite(a.interval) or a.interval<=0 or not 1<=a.max_frames<=120 or not math.isfinite(a.start) or a.start<0 or (a.end is not None and (not math.isfinite(a.end) or a.end<=a.start)):p.error('Invalid frame sampling settings')
    if a.allow_model_download and not a.transcribe:p.error('--allow-model-download requires --transcribe')
    try:
        result=prepare(a.manifest,a.out,a.interval,a.max_frames,a.start,a.end,a.transcribe,a.model,a.language,a.allow_model_download,a.no_frames)
        out=Path(a.out).resolve() if a.out else Path(a.manifest).resolve().parent/'prepared'
        print(str(out/'prepared.json'))
        for warning in result['warnings']:print(warning,file=sys.stderr)
        return 0
    except (StashError,OSError,ValueError,KeyError) as e:print(f'Preparation failed: {e}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
