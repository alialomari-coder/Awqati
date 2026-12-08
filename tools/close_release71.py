"""Prepare documentation and evidence for the owner-authorized 7.1.0 closure."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/release_7_1_0/closure'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / 'approved_package_inventory.json').exists():
        raise SystemExit('Closure preparation already recorded; refusing to overwrite the approved baseline.')
    package = ROOT / 'dist/awqati-7.1.0.nvda-addon'
    with zipfile.ZipFile(package) as archive:
        before = {n: hashlib.sha256(archive.read(n)).hexdigest() for n in archive.namelist()}
    (OUT / 'approved_package_inventory.json').write_text(json.dumps(before, indent=2), encoding='utf-8')
    (OUT / 'approved_package.json').write_text(json.dumps(dict(sha256=hashlib.sha256(package.read_bytes()).hexdigest(), bytes=package.stat().st_size), indent=2), encoding='utf-8')
    ar = '''
### النبذة الفلكية في الإصدار 7.1.0

تعرض النبذة العلمية خمس فقرات مترابطة بحسب الموقع والتاريخ والوقت المعتمدين:

- طول النهار والليل، وتغير طول النهار منذ الانقلاب السابق، وأطول نهار وأطول ليل في موعد كل منهما الفعلي.
- موعد العبور الزوالي للشمس وارتفاعها عند العبور، والمسافة الحالية بين مركزي الأرض والشمس.
- طور القمر ونسبة إضاءته وعمره التقريبي، والمسافة الحالية بين مركزي الأرض والقمر.
- شروق القمر وغروبه بترتيبهما الزمني، وعبوره الزوالي وارتفاعه عنده، ثم موعد أقصى ارتفاع فعلي له؛ وقد يختلف موعد القمة عن موعد العبور.
- المواعيد القادمة للمحاق والتربيع الأول والبدر والتربيع الأخير، مرتبة زمنيًا.

تُذكر الحالات التي لا يقع فيها شروق أو غروب خلال اليوم أو يتعذر فيها حساب معلومة، بدل افتراض موعد. تظهر ملاحظة فرق الزمن ΔT عند لزومها؛ المواعيد حسابية وتخضع لحدود النماذج، ولا تمثل إثباتًا لرؤية الهلال. يبقى التقويم العربي التراثي قسمًا مستقلًا يضاف عند تفعيل خياره، ولا توجد مستويات تفصيل جديدة.

للوصول بلوحة المفاتيح، افتح إعدادات أوقاتي بالاختصار NVDA+Alt+A، واختر «التقويم»، ثم انتقل بـ Tab إلى زر «فتح نافذة معلومات اليوم» واضغط Enter. ويمكن نطق المعلومات الفلكية بضغطة واحدة على NVDA+Ctrl+H، ونطق معلومات التقويم العربي بضغطتين، وفتح نافذة معلومات اليوم بثلاث ضغطات متتابعة ضمن مهلة الضغط المتعدد في NVDA. كما تنطق ثلاث ضغطات على NVDA+F12 معلومات اليوم وفق خيار تضمين التراث. يمكن تعديل الاختصارات من فئة «أوقاتي» في إيماءات الإدخال.

عند فتح النافذة ينتقل التركيز إلى مربع نص للقراءة فقط يحمل اسم النافذة. استخدم الأسهم للقراءة، وControl+Home للبداية، وControl+A ثم Control+C لنسخ النص كله. اضغط Escape للإغلاق، أو انتقل بـ Tab إلى «إغلاق» واضغط Enter؛ يعود التركيز إلى عنصر الفتح إذا بقي متاحًا.
'''
    en = '''
### Astronomical synopsis in version 7.1.0

The scientific synopsis presents five connected paragraphs for the assigned location, date and time:

- Day and night length, daylight change since the previous solstice, and the longest day and longest night on their actual respective dates.
- Solar meridian transit time and altitude at transit, and the current distance between the centres of Earth and the Sun.
- Lunar phase, illuminated percentage and approximate age, and the current distance between the centres of Earth and the Moon.
- Moonrise and moonset in chronological order, lunar meridian transit and altitude at transit, followed by the time of the actual maximum altitude; the maximum may occur at a different time from transit.
- The next new moon, first quarter, full moon and last quarter, in chronological order.

The text states when no rise or set occurs during the day or a value cannot be calculated, rather than assuming an event time. A ΔT time-scale note appears where needed. Event times are calculated within the models' limits and do not establish crescent visibility. Traditional Arabian-calendar information remains a separate optional section; no new detail levels are introduced.

For keyboard access, open Awqati settings with NVDA+Alt+A, choose Calendar, Tab to the button that opens Daily information, and press Enter. Press NVDA+Ctrl+H once to speak astronomical information, twice for Arabian-calendar information, or three times within NVDA's multi-press timeout to open the Daily information window. Three presses of NVDA+F12 also speak Daily information according to the heritage inclusion option. Shortcuts can be reassigned under Awqati in Input Gestures.

The window focuses a read-only text field named after the window. Read with the arrow keys, use Control+Home to reach the start, or Control+A then Control+C to copy all text. Press Escape to close, or Tab to Close and press Enter. Focus returns to the opening control when it remains available.
'''
    for path, section, anchor in (
        ('docs/دليل_أوقاتي_العربي_المعتمد.md', ar, '### اختر التقويم المراد ضبطه'),
        ('addon/doc/en/readme.md', en, '### Choose the calendar to configure'),
    ):
        target = ROOT / path
        content = target.read_text('utf-8')
        if anchor not in content and path.endswith('en/readme.md'):
            anchor = '### ' + content.split('### Opening the Daily information window')[1].split('### ')[1].splitlines()[0]
        assert anchor in content, anchor
        target.write_text(content.replace(anchor, section.strip() + '\n\n' + anchor, 1), encoding='utf-8')


if __name__ == '__main__':
    main()
