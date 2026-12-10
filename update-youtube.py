import json, re, pathlib, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime
import yt_dlp
HANDLES = ['BIGARCH-pz4mp','pxx11613','926knot','user-crfmini100']
PATH = pathlib.Path('youtube-latest.json')
old = json.loads(PATH.read_text(encoding='utf-8')) if PATH.exists() else []
ns = {'a':'http://www.w3.org/2005/Atom','yt':'http://www.youtube.com/xml/schemas/2015'}
rows = []
success = 0
for handle in HANDLES:
    try:
        with yt_dlp.YoutubeDL({'quiet':True,'extract_flat':True,'playlistend':1,'socket_timeout':25}) as ydl:
            info = ydl.extract_info(f'https://www.youtube.com/@{handle}/videos',download=False)
        cid = info.get('channel_id') or info.get('uploader_id') or info.get('id')
        if not isinstance(cid,str) or not re.fullmatch(r'UC[\w-]{22}',cid):
            raise ValueError('Channel ID unavailable')
        req = urllib.request.Request('https://www.youtube.com/feeds/videos.xml?channel_id='+cid,headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req,timeout=30) as response:
            root = ET.fromstring(response.read())
        batch = []
        for entry in root.findall('a:entry',ns):
            vid = entry.findtext('yt:videoId',namespaces=ns)
            date = entry.findtext('a:published',namespaces=ns)
            if not vid or not re.fullmatch(r'[\w-]{11}',vid) or not date: continue
            datetime.fromisoformat(date.replace('Z','+00:00'))
            batch.append(dict(id=vid,handle=handle,title=entry.findtext('a:title',default='',namespaces=ns),author=entry.findtext('a:author/a:name',default=handle,namespaces=ns),date=date))
        if not batch: raise ValueError('Empty feed')
        rows.extend(batch[:12]); success += 1
        print(handle, len(batch))
    except Exception as exc:
        print(f'WARNING {handle}: {exc}')
        rows.extend(v for v in old if v.get('handle')==handle)
if not success: raise SystemExit('All feeds failed; preserving existing data')
unique = {v['id']:v for v in rows}
rows = sorted(unique.values(),key=lambda v:datetime.fromisoformat(v['date'].replace('Z','+00:00')),reverse=True)[:40]
PATH.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
