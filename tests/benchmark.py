"""Opt-in anonymous live benchmark. Uses only user-provided public URLs."""
from __future__ import annotations
import argparse
import json
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills'/'knowledge-capture'/'scripts'))
import extract
from common import error_text, platform, write_json


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('urls',help='UTF-8 text file, one public URL per line; # comments allowed')
    p.add_argument('--report',default='benchmark-results.json')
    p.add_argument('--timeout',type=int,default=90)
    p.add_argument('--delay',type=float,default=2,help='Seconds between links; minimum 1')
    a=p.parse_args()
    if not 10<=a.timeout<=900 or not 1<=a.delay<=60:p.error('Invalid timeout or delay')
    urls=[s.strip() for s in Path(a.urls).read_text(encoding='utf-8').splitlines() if s.strip() and not s.lstrip().startswith('#')]
    if not urls:p.error('No URLs supplied')
    rows=[]
    for i,url in enumerate(urls,1):
        start=time.monotonic();row={'url':url,'platform':platform(url)}
        try:
            with tempfile.TemporaryDirectory(prefix='reelstash-bench-') as folder:
                result=extract.extract(url,Path(folder),timeout=a.timeout,subtitles='')
                row.update(status=result['status'],attempts=result['attempts'],media=[{k:m[k] for k in ('kind','bytes','duration')} for m in result['media']],warnings=result['warnings'])
        except Exception as e:row.update(status='error',error=error_text(e))
        row['seconds']=round(time.monotonic()-start,2);rows.append(row)
        print(f'{i}/{len(urls)} {row["platform"]}: {row["status"]} ({row["seconds"]}s)',flush=True)
        write_json(Path(a.report),{'results':rows,'counts':dict(Counter(r['status'] for r in rows))})
        if i<len(urls):time.sleep(a.delay)
    return 0

if __name__=='__main__':sys.exit(main())
