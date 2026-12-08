"""Fetch connector-provided byte references and verify all four deliverables."""
from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/sound_final_task4'
originals=json.loads((OUT/'local-delivery-verification.json').read_text('utf8'))['files']
links=json.loads((OUT/'.download-links.tmp.json').read_text('utf8'))
readback=OUT/'cloud-readback';readback.mkdir(exist_ok=True)
verified=[]
for entry in links:
 target=readback/entry['name'];assert target.resolve().parent==readback.resolve()
 with urllib.request.urlopen(entry['url'],timeout=40) as response:data=response.read()
 target.write_bytes(data)
 expected=next(x for x in originals if Path(x['path']).name==entry['name'])
 digest=hashlib.sha256(data).hexdigest()
 assert digest==expected['sha256'] and len(data)==expected['bytes'],entry['name']
 verified.append(dict(name=entry['name'],downloadedPath=str(target.resolve()),bytes=len(data),sha256=digest,matched=True))
assert len(verified)==4
(OUT/'download-comparison.json').write_text(json.dumps(verified,ensure_ascii=False,indent=2),'utf8')
(OUT/'.download-links.tmp.json').unlink()
print(json.dumps(verified,ensure_ascii=True))
