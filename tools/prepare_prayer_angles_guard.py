"""Prepare scoped trial metadata, translations and isolated build tooling."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'.build-deps')]
from babel.messages.pofile import read_po, write_po

path = ROOT/'buildVars.py'
source = path.read_text('utf-8').replace('"addon_version": "8.2.4"', '"addon_version": "8.2.5"')
source = source.replace('Version 8.2.4\\n\\n-', 'Version 8.2.5\\n\\n- Protects optional prayer angle customization with a warning and reversible draft settings.\\n-')
path.write_text(source, 'utf-8')
import buildVars
path = ROOT/'addon/locale/ar/LC_MESSAGES/nvda.po'
with path.open('rb') as stream: catalog = read_po(stream, locale='ar')
messages = {
    'Customize Fajr and Isha angles': 'تخصيص زاويتي الفجر والعشاء',
    'Warning: prayer angle customization': 'تحذير: تخصيص زوايا الصلاة',
    'Changing the Fajr or Isha angle affects when the prayer time begins and may affect alerts, Iqama, midnight and the start of the last third of the night. Continue only if you understand the consequences.': 'تغيير زاوية الفجر أو العشاء يؤثر في دخول وقت الصلاة، وقد يؤثر في التنبيهات والإقامة ومنتصف الليل وبداية الثلث الأخير. لا تتابع إلا إذا كنت تدرك آثار هذا التغيير.',
}
previous = next(m for m in catalog if isinstance(m.id,str) and m.id.startswith('Version 8.2.4\n'))
messages[buildVars.addon_info['addon_changelog']] = previous.string.replace('8.2.4', '8.2.5', 1).replace('\n\n-', '\n\n- حماية تخصيص زوايا الصلاة بتحذير وإعدادات قابلة للتراجع قبل الحفظ.\n-', 1)
for key,value in messages.items(): catalog.add(key,value)
with path.open('wb') as stream: write_po(stream,catalog,sort_output=True)
path = ROOT/'changelog.md'
path.write_text('# 8.2.5 (trial)\n\n- Adds guarded, optional Fajr and Isha angle customization with Cancel as the warning default.\n- Preserves independent saved angles and reversible settings drafts; calculation engine unchanged.\n\n'+path.read_text('utf-8'),'utf-8')
for original,new in [('package_prayer_angles.py','package_prayer_angles_guard.py'),('run_prayer_angles_tests.py','run_prayer_angles_guard_tests.py'),('run_prayer_angles_nvda.py','run_prayer_angles_guard_nvda.py')]:
    source=(ROOT/'tools'/original).read_text('utf-8').replace('docs/prayer_angles\'', 'docs/prayer_angles_guard\'').replace('8.2.4','8.2.5')
    if 'nvda.py' in new: source=source.replace('prayer_angles_nvda_probe.py','prayer_angles_guard_nvda_probe.py')
    (ROOT/'tools'/new).write_text(source,'utf-8')

if __name__ == '__main__': print('8.2.5 metadata and build tools prepared')
