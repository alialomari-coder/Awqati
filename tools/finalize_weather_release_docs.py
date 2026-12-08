"""Align existing approved weather guides with the installable release."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def edit(name, replacements):
    p = ROOT / name
    text = p.read_text('utf-8')
    for before, after in replacements:
        assert before in text, (name, before)
        text = text.replace(before, after)
    p.write_text(text, 'utf-8')

edit('addon/doc/en/readme.md', [
    ('Weather is implemented in source after 7.1.0; no new installable package has been built. The stable 7.1.0 package is unchanged.',
     'Weather service 1 is included in the complete Awqati 8.0.0 package, together with all previous functions. Requires NVDA 2026.1 or later; tested with 2026.1 and 2026.3.1. Weather is disabled by default. The stable 7.1.0 archive is preserved.'),
    ('close the development NVDA instance', 'exit NVDA'),
    ('# Change log\n', '# Change log\n\n## Version 8.0.0\n\nAdds optional Open-Meteo weather, current conditions, today and coming days forecasts, hourly periods, custom units, accessible copyable reports and an optional daily synopsis summary. Requires Internet access when enabled; coordinates, time zone and IP address reach the provider. Weather is disabled by default. Migrates settings from 7.1.0 while preserving existing options. The name and internal identifier remain Awqati / awqati.\n'),
])
edit('tools/build_release_docs.py', [('أوقاتي 7.1.0', 'أوقاتي 8.0.0'), ('Awqati 7.1.0 user guide', 'Awqati 8.0.0 user guide')])
edit('tests/test_release_package.py', [('r"^7\\.1\\.0$"', 'r"^8\\.0\\.0$"')])
edit('tests/test_final_help.py', [("'7.1.0'", "'8.0.0'"), ('أوقاتي 7.1.0', 'أوقاتي 8.0.0'), ('Awqati 7.1.0 user guide', 'Awqati 8.0.0 user guide'),
    ('[1, 3, 2, 3, 4, 3, 7, 6, 1]', '[2, 3, 2, 3, 4, 3, 7, 6, 1]')])

ar = ROOT / 'docs/دليل_أوقاتي_العربي_المعتمد.md'
text = ar.read_text('utf-8')
lines = text.splitlines()
for i, line in enumerate(lines):
    if 'لم تُبنَ' in line and '7.1.0' in line:
        lines[i] = 'تتضمن حزمة أوقاتي 8.0.0 الكاملة خدمة الطقس، الإصدار 1، وجميع الوظائف السابقة. تتطلب NVDA 2026.1 فأحدث، واختُبرت على 2026.1 و2026.3.1. الطقس معطل افتراضيًا، وتبقى حزمة 7.1.0 المستقرة محفوظة.'
text = '\n'.join(lines) + '\n'
text = text.replace('أغلق مثيل NVDA الذي يشغّل مصدر التطوير', 'أغلق NVDA')
text = text.replace('يرحّل المصدر مخطط', 'يرحّل الإصدار 8.0.0 مخطط').replace('إذا لم يُحفظ المصدر بالمخطط الجديد', 'إذا لم تُحفظ الإعدادات بالمخطط الجديد')
text = text.replace('# سجل التغييرات\n', '# سجل التغييرات\n\n## الإصدار 8.0.0\n\nإضافة خدمة الطقس الاختيارية من Open-Meteo للحالي واليوم والأيام القادمة والفترات الساعية، مع وحدات مخصصة وتقارير قابلة للنسخ وملخص اختياري للنبذة اليومية. تتطلب الإنترنت عند تمكينها، وتصل إحداثيات الموقع والمنطقة الزمنية وعنوان IP إلى المزود. الطقس معطل افتراضيًا، وتُرحّل إعدادات 7.1.0 مع حفظ الخيارات السابقة. بقي الاسم أوقاتي والمعرّف الداخلي awqati.\n')
ar.write_text(text, 'utf-8')
edit('docs/WEATHER_SHORTCUTS.md', [('# دليل اختصار الطقس السريع', '# دليل اختصار الطقس السريع — أوقاتي 8.0.0')])

import sys
sys.path.insert(0, str(ROOT / 'tools'))
from build_release_docs import main
main()
