from pathlib import Path
p=Path('tools/run_mp3_nvda_checks.py');s=p.read_text('utf8').replace('import json,sys,tempfile,zipfile,shutil','import json,sys,tempfile,zipfile,shutil,hashlib')
s=s.replace('before,pids=personal_hashes(),nvda_pids()',"before,pids=personal_hashes(),nvda_pids()\npackage=OUT/'awqati-8.2.7-dev20261201.1.nvda-addon'\npin=hashlib.sha256(package.read_bytes()).hexdigest()")
s=s.replace("with zipfile.ZipFile(OUT/'awqati-8.2.7-dev20261201.1.nvda-addon') as z:z.extractall(profile/'addons/awqati')","assert hashlib.sha256(package.read_bytes()).hexdigest()==pin\n   with zipfile.ZipFile(package) as z:z.extractall(profile/'addons/awqati')")
s=s.replace("r.update(exitCode=code,syntheticProfile=str(profile))","r.update(exitCode=code,syntheticProfile=str(profile),packageSHA256=pin)")
p.write_text(s,'utf8')
