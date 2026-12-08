from pathlib import Path
import json
R=Path.cwd();O=R/'docs/mp3_audio_trial';p=R/'addon/globalPlugins/awqati/nvda_adapter/countdown_control.py'
q=O/'before/nvda_adapter/countdown_control.py';q.write_bytes(p.read_bytes())
paths=json.loads((O/'modified-runtime.json').read_text('utf8'));paths.append('nvda_adapter/countdown_control.py');(O/'modified-runtime.json').write_text(json.dumps(paths,indent=2),'utf8')
