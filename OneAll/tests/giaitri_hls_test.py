import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "GiaiTri"))
import ytplay, relay
M='''#EXTM3U
#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="234",NAME="vi",DEFAULT=YES,URI="https://m.googlevideo.com/api/manifest/a.m3u8"
#EXT-X-STREAM-INF:BANDWIDTH=900000,CODECS="avc1.4d401e,mp4a.40.2",RESOLUTION=854x480,AUDIO="234"
https://m.googlevideo.com/api/manifest/v480.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=5000000,CODECS="avc1.640028,mp4a.40.2",RESOLUTION=1920x1080,AUDIO="234"
https://m.googlevideo.com/api/manifest/v1080.m3u8
'''
resp={"streamingData":{"hlsManifestUrl":"https://m.googlevideo.com/api/manifest/master.m3u8"},"playabilityStatus":{"status":"OK"}}
slept=[]; n={}
def probe(u,ua):
    n[u]=n.get(u,0)+1
    if n[u]==1 and 'master' in u: return 403,''
    return 200,M
r=ytplay.resolve('cAR5-3g0sVI',post=lambda *a:resp,probe=probe,sleep=slept.append)
assert r['url'].endswith('v480.m3u8') and r['audio'].endswith('a.m3u8') and slept==[5], r
# moi link 403 -> bao loi, khong tra link hong
try: ytplay.resolve('cAR5-3g0sVI',post=lambda *a:resp,probe=lambda *a:(403,''),sleep=lambda s:None,ytdlp_paths=['/nonexistent']); raise SystemExit('bad')
except ytplay.PlayError as e: print(e.detail)
assert '&ua=X' in relay.rewrite_m3u8('#EXTM3U\nseg.ts\n','https://h/p.m3u8',8809,'X')
s=[]
try: ytplay.resolve('cAR5-3g0sVI',post=lambda *a:resp,probe=lambda *a:(403,''),sleep=s.append,ytdlp_paths=['/nonexistent'])
except ytplay.PlayError: pass
assert s==[5], s
assert relay.MAX_PLAYLIST >= 16*1024*1024
print('NEW OK')
