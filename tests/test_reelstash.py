from __future__ import annotations
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills'/'knowledge-capture'/'scripts'))
import common
import extract
import prepare_media


class CoreTests(unittest.TestCase):
    def test_url_identity(self):
        pairs=[('https://www.instagram.com/reel/AbC_1/?igsh=xyz','https://instagram.com/p/AbC_1/'),('https://youtu.be/abcdefghijk?si=x','https://www.youtube.com/shorts/abcdefghijk'),('https://twitter.com/user/status/123?s=20','https://x.com/i/status/123')]
        for a,b in pairs:self.assertEqual(common.canonical_url(a),common.canonical_url(b))
        self.assertEqual(common.platform('https://youtube.com.evil.example/'),'web')

    def test_invalid_urls(self):
        for url in ('file:///etc/passwd','http://localhost/a','http://127.0.0.1/a','http://[::1]/','https://user:password@example.com/','http://example.com:8080/','https://foo.internal/'):
            with self.subTest(url=url),self.assertRaises(common.StashError):common.validate_url(url,resolve=False)

    def test_anonymous_flags(self):
        cmd=extract.ytdlp_args('https://example.com/video',Path('/tmp/test'))
        for flag in ('--ignore-config','--no-cookies','--no-cookies-from-browser','--no-netrc','--no-plugin-dirs','--no-playlist'):
            self.assertIn(flag,cmd)
        self.assertEqual(cmd[-2:],[ '--','https://example.com/video'])

    def test_sampling(self):
        self.assertEqual(len(prepare_media.timestamps(1000)),24)
        self.assertEqual(prepare_media.timestamps(2),[.5,1.5])
        self.assertEqual(prepare_media.timestamps(10,1,24,4,6),[4.5,5.5])
        self.assertTrue(0<prepare_media.timestamps(.1)[0]<.1)
        with self.assertRaises(common.StashError):prepare_media.timestamps(2,start=3)

    def test_workspace_empty(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'exists').touch()
            with self.assertRaises(common.StashError):common.new_workspace(root)

    def test_path_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(common.StashError):common.contained(d,'../outside')


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.video={'media':[{'kind':'video','path':'video.mp4','audio':True}], 'metadata':{},'captions':[],'text':None}
        self.text={'media':[],'metadata':{'title':'Example'},'captions':[],'text':'page.txt'}

    @patch('extract.validate_url')
    @patch('extract.scrapling')
    @patch('extract.ytdlp')
    def test_video_success_skips_fallback(self,yt,scr,validate):
        yt.return_value=self.video
        m=extract.extract('https://www.youtube.com/watch?v=abcdefghijk',self.root)
        self.assertEqual(m['status'],'video');scr.assert_not_called()

    @patch('extract.validate_url')
    @patch('extract.scrapling')
    @patch('extract.ytdlp')
    def test_fallback(self,yt,scr,validate):
        yt.side_effect=common.StashError('blocked');scr.return_value=self.video
        m=extract.extract('https://www.instagram.com/reel/ABC/',self.root)
        self.assertEqual(m['status'],'video');self.assertEqual([a['status'] for a in m['attempts']],['failed','success'])

    @patch('extract.validate_url')
    @patch('extract.scrapling')
    @patch('extract.ytdlp')
    def test_reel_text_is_partial(self,yt,scr,validate):
        yt.side_effect=common.StashError('blocked');scr.return_value=self.text
        m=extract.extract('https://www.instagram.com/reel/ABC/',self.root)
        self.assertEqual(m['status'],'partial');self.assertTrue(m['warnings'])

    @patch('extract.validate_url')
    @patch('extract.scrapling')
    @patch('extract.ytdlp')
    def test_article_prefers_scrapling(self,yt,scr,validate):
        scr.return_value=self.text
        m=extract.extract('https://example.com/article',self.root)
        self.assertEqual(m['status'],'text');yt.assert_not_called()

    @patch('extract.validate_url')
    @patch('extract.scrapling')
    @patch('extract.ytdlp')
    def test_total_failure(self,yt,scr,validate):
        yt.side_effect=common.StashError('blocked');scr.side_effect=common.StashError('login')
        m=extract.extract('https://www.tiktok.com/@user/video/123',self.root)
        self.assertEqual(m['status'],'unavailable');self.assertEqual(len(m['attempts']),2)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
class LocalMediaTests(unittest.TestCase):
    def test_local_video_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);video=root/'fixture.mp4'
            r=common.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','testsrc2=size=160x120:rate=12','-f','lavfi','-i','sine=frequency=440:sample_rate=16000','-t','2','-c:v','mpeg4','-c:a','aac',video])
            self.assertEqual(r.returncode,0,r.stderr)
            work=root/'work';work.mkdir();m=extract.extract(str(video),work,True)
            self.assertEqual(m['status'],'video');self.assertTrue(m['media'][0]['audio'])
            p=prepare_media.prepare(work/'manifest.json',max_frames=4,interval=.5)
            self.assertEqual(len(p['frames']),4,p['warnings']);self.assertTrue(p['audio'])
            for frame in p['frames']:self.assertGreater((work/frame['path']).stat().st_size,0)
            self.assertTrue(video.exists())

if __name__=='__main__':unittest.main()
