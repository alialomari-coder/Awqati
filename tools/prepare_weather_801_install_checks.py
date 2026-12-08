"""Prepare real 8.0.0-to-8.0.1 installer gates on synthetic NVDA profiles."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
s = (ROOT/'tools/release8_install_probe.py').read_text('utf-8').replace('8.0.0', '8.0.1').replace('7.1.0', '8.0.0')
s = s.replace('task3-live-task5-release8-', 'task3-live-task5-release801-')
(ROOT/'tools/release801_install_probe.py').write_text(s, 'utf-8')
s = (ROOT/'tools/release8_acceptance_probe.py').read_text('utf-8').replace('8.0.0', '8.0.1').replace('7.1.0', '8.0.0')
s = s.replace('from weather_nvda_probe import', 'from weather_801_nvda_probe import')
s = s.replace("            current.pop('schema_version'); current.pop('weather')\n            previous.pop('schema_version')", "            previous['weather']['current'].setdefault('apparent_temperature', True)")
s = s.replace("persisted.pop('schemaVersion'); persisted.pop('weather'); original.pop('schemaVersion')", "persisted.pop('weather'); original.pop('weather')")
start = s.index('        backups = list(')
s = s[:start] + '''        self.require(not (self.profile / 'awqati/settings.json.schema1.bak').exists(),
                     'schema two upgrade does not create a schema one backup')
'''
(ROOT/'tools/release801_acceptance_probe.py').write_text(s, 'utf-8')
s = (ROOT/'tools/run_release8_nvda_checks.py').read_text('utf-8')
s = s.replace('docs/weather_task3', 'docs/weather_801/install').replace('release8', 'release801')
s = s.replace('awqati-8.0.0.nvda-addon', 'awqati-8.0.1.nvda-addon').replace('awqati-7.1.0.nvda-addon', 'awqati-8.0.0.nvda-addon').replace("oldVersion='7.1.0'", "oldVersion='8.0.0'")
s = s.replace("raw.pop('weather', None)\n\t\t\traw['schemaVersion'] = 1", "raw['weather']['current'].pop('apparent_temperature', None)")
s = s.replace(" + ((('synopsis', 'daily_synopsis_nvda_probe.py'), ('ui', 'converter_integration_nvda_probe.py')) if mode == 'upgrade' else ())", '')
(ROOT/'tools/run_release801_nvda_checks.py').write_text(s, 'utf-8')
s = (ROOT/'tools/weather_release_live_check.py').read_text('utf-8').replace('docs/weather_task3','docs/weather_801').replace('awqati-7.1.0.nvda-addon','awqati-8.0.0.nvda-addon')
(ROOT/'tools/weather_801_live_check.py').write_text(s, 'utf-8')
