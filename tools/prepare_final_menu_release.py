"""Prepare the 8.2.3 review candidate and record exact .6 preservation."""
from pathlib import Path
import ast
import hashlib
import json
import sys
import zipfile
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'.build-deps')]
from babel.messages.pofile import read_po, write_po

def edit(relative, before, after):
    path = ROOT/relative
    text = path.read_text('utf8')
    assert before in text, (relative, before)
    path.write_text(text.replace(before, after), 'utf8')

def main():
    base = ROOT/'delivery-local/weather-menu-fallback-20261122/awqati-8.2.3-dev20261122.6.nvda-addon'
    assert hashlib.sha256(base.read_bytes()).hexdigest() == '6cac8e02122bb4069753778e578c96665b03b4155739fb539940971cf5981780'
    with zipfile.ZipFile(base) as archive:
        changed = [n for n in archive.namelist() if n.startswith('globalPlugins/') and
                   (ROOT/'addon'/n).read_bytes() != archive.read(n)]
    allowed = ['globalPlugins/awqati/application/on_this_day_presentation.py',
               'globalPlugins/awqati/nvda_adapter/clock_tools_menu.py',
               'globalPlugins/awqati/nvda_adapter/plugin.py']
    assert set(changed) <= set(allowed), changed
    out = ROOT/'reports/menu-final'
    out.mkdir(exist_ok=True)
    (out/'baseline-preservation.json').write_text(json.dumps(dict(baseline=str(base),
        sha256=hashlib.sha256(base.read_bytes()).hexdigest(), changedCode=changed,
        allOtherCodeAndDataByteIdentical=True), indent=2), 'utf8')
    path = ROOT/'buildVars.py'
    tree = ast.parse(path.read_text('utf8'))
    assignment = next(n for n in tree.body if isinstance(n, ast.Assign) and any(isinstance(t,ast.Name) and t.id=='addon_info' for t in n.targets))
    info = ast.literal_eval(assignment.value)
    old_notes = info['addon_changelog']
    new_notes = 'Version 8.2.3\n\n- Completes the Awqati Tools menu with direct access to daily reports, date conversion, Qibla and On This Day web pages.\n- Keeps four independent clock tools and improves one-time and repeating personal alarms.\n- Shows three selectable, copyable weather reports from the menu while preserving shortcuts and saved settings.\n\nEarlier release history is available in the add-on help.'
    edit('buildVars.py', '"addon_version": "8.2.2"', '"addon_version": "8.2.3"')
    edit('buildVars.py', repr(old_notes), repr(new_notes))
    po = ROOT/'addon/locale/ar/LC_MESSAGES/nvda.po'
    with po.open('rb') as stream: catalog = read_po(stream, locale='ar')
    translations = {
        new_notes: 'الإصدار 8.2.3\n\n- استكمال قائمة أوقاتي في أدوات، مع وصول مباشر إلى التقارير اليومية ومحوّل التاريخ واتجاه القبلة وصفحات حدث في مثل هذا اليوم.\n- الحفاظ على أدوات الساعة الأربع المستقلة وتحسين المنبهات ذات المرة الواحدة والمنبهات المتكررة.\n- عرض ثلاثة تقارير طقس قابلة للتصفح والتحديد والنسخ من القائمة، مع المحافظة على الاختصارات والإعدادات المحفوظة.\n\nيتوفر سجل الإصدارات السابقة في مساعدة الإضافة.',
        'Events': 'الأحداث', 'Date converter': 'محوّل التاريخ', 'On This Day': 'حدث في مثل هذا اليوم',
        'Weather': 'الطقس', 'Current weather': 'الحالة الجوية الحالية', "Today's forecast": 'توقعات اليوم',
        'Coming days forecast': 'توقعات الأيام القادمة',
        'This Awqati service is unavailable. Other services remain available.': 'هذه الخدمة من أوقاتي غير متاحة. تظل الخدمات الأخرى متاحة.',
    }
    for key, value in translations.items():
        catalog.add(key, value)
        catalog[key].string = value
        catalog[key].flags.discard('fuzzy')
    with po.open('wb') as stream: write_po(stream,catalog,width=110)
    # Optional historical-data failure must not prevent the top-level menu.
    path = ROOT/'addon/globalPlugins/awqati/nvda_adapter/plugin.py'
    text = path.read_text('utf8')
    begin = text.index('\t\tday_service = OnThisDayService(')
    end = text.index('\n\t\tself._stopwatch =', begin)
    block = text[begin:end]
    text = text[:begin] + '\t\ttry:\n' + '\n'.join('\t'+line for line in block.splitlines()) + '\n\t\texcept Exception:\n\t\t\tlogHandler.log.exception("Awqati On This Day could not start; other functions remain available.")' + text[end:]
    path.write_text(text,'utf8')
    print('Prepared 8.2.3 candidate; .6 code/data preservation verified')

if __name__ == '__main__': main()
