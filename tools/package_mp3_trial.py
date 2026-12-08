"""Scoped development overlay on the owner-approved 8.2.6 trial."""
from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/mp3_audio_trial'
BASE=ROOT/'docs/iqama_alert_trial/awqati-8.2.6-dev20261201.1.nvda-addon'
VERSION='8.2.7-dev20261201.1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 assert sha(BASE)=='5d8b1f544e3cfa22c4be91b6921349fcec9438704b690ca76d5ed2c942c380b2'
 paths=['globalPlugins/awqati/'+n for n in json.loads((OUT/'modified-runtime.json').read_text('utf8'))]
 paths += [f'doc/{l}/readme.{e}' for l in ('ar','en') for e in ('md','html')]
 paths += ['locale/ar/LC_MESSAGES/nvda.po','locale/ar/LC_MESSAGES/nvda.mo']
 replacements={n:(ROOT/'addon'/n).read_bytes() for n in paths}
 target=OUT/f'awqati-{VERSION}.nvda-addon'
 with zipfile.ZipFile(BASE) as base:
  for name,text in [('manifest.ini','Trial: WAV and MP3 streaming; Stop current audio gesture without a default binding; preserves Iqama alerts.'),('locale/ar/manifest.ini','تجريبي: دعم WAV وMP3 وأمر إيقاف الصوت الجاري دون اختصار افتراضي، مع المحافظة على تنبيهات الإقامة.')]:
   s=base.read(name).decode('utf8');s=re.sub(r'^version = .*$', 'version = '+VERSION,s,flags=re.M)
   s=re.sub(r'^updateChannel = .*$','updateChannel = dev',s,flags=re.M)
   s=re.sub(r'changelog = """.*?"""','changelog = """'+text+'"""',s,flags=re.S)
   replacements[name]=s.encode('utf8')
  with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
   for info in base.infolist():z.writestr(info,replacements.get(info.filename,base.read(info.filename)))
   for n,data in replacements.items():
    if n not in base.namelist():z.writestr(n,data)
 with zipfile.ZipFile(BASE) as base,zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  changed=[n for n in z.namelist() if n not in base.namelist() or z.read(n)!=base.read(n)]
  assert set(changed)<=set(replacements)
  for n in z.namelist():
   if n.endswith('.py'):compile(z.read(n),n,'exec')
  z.extractall(OUT/'package')
  result=dict(version=VERSION,package=str(target),sha256=sha(target),bytes=target.stat().st_size,baseline=str(BASE),baselineSHA256=sha(BASE),changedEntries=changed,unchangedEntries=len(z.namelist())-len(changed),installed=False,published=False)
 protected=json.loads((OUT/'protected.json').read_text('utf8'));assert all(sha(ROOT/n)==h for n,h in protected.items())
 result['previousPackagesUnchanged']=True
 (OUT/'package-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
 (ROOT/'dist'/target.name).write_bytes(target.read_bytes());print(json.dumps(result,ensure_ascii=True))
if __name__=='__main__':main()
