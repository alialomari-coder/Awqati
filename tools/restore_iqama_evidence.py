from pathlib import Path
import zipfile
p=Path('docs/iqama_alert_trial')
with zipfile.ZipFile(p/'iqama-trial-test-results.zip') as z:
 print(z.namelist()[:22])
 for name in ('source-tests.json','source-tests.log'):
  names=[n for n in z.namelist() if n.endswith(name)]
  if len(names)==1:(p/name).write_bytes(z.read(names[0]));print('restored',name)
