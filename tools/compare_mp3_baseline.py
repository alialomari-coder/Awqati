from pathlib import Path
import zipfile,json
R=Path.cwd();O=R/'docs/mp3_audio_trial';B=R/'docs/iqama_alert_trial/awqati-8.2.6-dev20261201.1.nvda-addon'
with zipfile.ZipFile(B) as z:
 changed=[]
 for n in z.namelist():
  p=R/'addon'/n
  if n.endswith('.py') and p.exists() and z.read(n).decode('utf8').replace('\r\n','\n')!=p.read_text('utf8'):changed.append(n)
 print(json.dumps(changed))
