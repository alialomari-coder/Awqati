"""Refresh 8.0.1 metadata, user documentation and changed acceptance expectations."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / '.build-deps')]

def replace(path, old, new):
    p = ROOT / path
    s = p.read_text('utf-8')
    assert old in s, (path, old[:60])
    p.write_text(s.replace(old, new), 'utf-8')

replace('buildVars.py', '"addon_version": "8.0.0"', '"addon_version": "8.0.1"')
replace('buildVars.py', '"addon_changelog": "', '"addon_changelog": "Version 8.0.1 improves bilingual weather reports, daily-information detail, local city names, day/night descriptions, hourly coverage, copy report and direct weather settings. ')
replace('tests/test_release_package.py', r'^8\.0\.0$', r'^8\.0\.1$')
replace('tests/test_final_help.py', '8.0.0', '8.0.1')
replace('tests/test_final_help.py', '[1, 1, 3, 2, 3, 4, 3, 7, 6, 1]', '[1, 2, 3, 2, 3, 4, 3, 7, 6, 1]')
replace('tests/test_command_cleanup.py', 'self.assertEqual(47, len(names))', 'self.assertEqual(48, len(names))')
replace('tests/test_command_cleanup.py', 'self.assertEqual(48, len(collector.scriptInfo))', 'self.assertEqual(49, len(collector.scriptInfo))')
replace('tests/test_command_cleanup.py', 'self.assertEqual(32, sum', 'self.assertEqual(33, sum')
replace('tests/test_task33_settings.py', 'SettingsSection.DATE, SettingsSection.ADHKAR,\n\t\t\tSettingsSection.WEATHER,', 'SettingsSection.DATE, SettingsSection.WEATHER,\n\t\t\tSettingsSection.ADHKAR,')
replace('tests/test_weather.py', 'self.assertIn("295.2 kelvin", self.fmt())', 'self.assertIn("295 kelvin", self.fmt())\n        self.settings.detail = "detailed"\n        self.assertIn("295.2 kelvin", self.fmt())')
replace('tests/test_weather.py', 'self.assertLessEqual(self.fmt(report="today").count("At "), 3)', 'self.assertEqual(self.fmt(report="today").count("At "), 4)')
replace('tests/test_weather.py', 'self.assertEqual(hourly.count("At "), 2)', 'self.assertEqual(hourly.count("At "), 4)')
replace('tests/test_weather.py', 'format(parsed, "current", "Fixture"))', 'format(parsed, "current", "Fixture", copyable=True))')

ar = 'docs/دليل_أوقاتي_العربي_المعتمد.md'
en = 'addon/doc/en/readme.md'
replace(ar, '## اختصار الطقس\n', '## اختصار الطقس\n\n- NVDA+Alt+W: فتح إعدادات أوقاتي مع تحديد قسم الطقس، حتى عند تعطيل الخدمة.\n')
replace(en, '## Weather shortcut\n', '## Weather shortcut\n\n- NVDA+Alt+W: Open Awqati settings with Weather selected, even when the service is disabled.\n')
replace(ar, 'تضمين ملخص الطقس في النبذة اليومية', 'تضمين أحوال الطقس في معلومات اليوم')
replace(en, 'Include weather summary in daily synopsis', 'Include weather conditions in daily information')
replace(ar, 'يجمع المتشابه ويعرض حتى ثلاث عينات ساعية مفيدة', 'يوزع عينات زمنية على كامل الأفق: كل ساعة لثلاث ساعات، وكل ساعتين لست، وكل ثلاث ساعات لاثنتي عشرة، مع آخر عينة متاحة')
replace(en, 'Similar hours are condensed into up to three useful hourly samples.', 'Hourly samples span the chosen horizon: hourly for 3 hours, every 2 hours for 6, every 3 hours for 12, including the last available sample.')
replace(ar, 'الحالي يقرأ الموقع والحالة والحرارة والمحسوسة والرياح، ويضيف في المفصل الحقول المختارة المتاحة.', 'الحالي المختصر يقرأ اسم المدينة بلغة التقرير والحالة والحرارة الحالية والعظمى والصغرى لليوم فقط، بحرارة مقربة إلى عدد صحيح بما فيها الكلفن. المفصل يعرض الحرارة بمنزلة عشرية عند الحاجة، ويضيف المحسوسة وفق خيار مفعّل افتراضيًا والرياح والحقول المختارة المتاحة. الوصف مشمس نهارًا وصافٍ ليلًا بحسب بيانات الموقع، بينما تبقى الأوصاف اليومية محايدة.')
replace(en, 'Current: location, condition, temperature, feels-like and wind; detailed mode adds selected available fields.', 'Brief current reports contain the localized city, condition, current temperature and today’s high and low only, rounded to whole degrees including kelvin. Detailed reports retain one decimal when needed and add wind, optional feels-like (enabled by default), and selected available fields. Clear skies are sunny only with confirmed daylight at the location; daily aggregate descriptions remain neutral.')
replace(ar, 'تستخدم النبذة اليومية، إذا فعّلت ملخص الطقس، مخبأ صالحًا فقط بعد الفلك والتراث.', 'تتبع أحوال الطقس في معلومات اليوم مستوى التفاصيل واختيارات الحالة الحالية، وتستخدم مخبأ صالحًا فقط بعد الفلك والتراث، دون إضافة توقعات الأيام أو الساعات كاملة.')
replace(en, 'The optional daily synopsis summary uses valid cache only, following astronomy and heritage.', 'Optional weather in daily information follows the selected detail level and current-report choices, using valid cache only after astronomy and heritage, without full daily or hourly forecasts.')
for name, language in ((ar, 'ar'), (en, 'en')):
    p = ROOT / name
    s = p.read_text('utf-8')
    marker = '# سجل التغييرات' if language == 'ar' else '# Change log'
    change = ('\n\n## الإصدار 8.0.1\n\nتحسين تقارير الطقس وأسماء المدن والعظمى والصغرى والفترات الساعية، وإضافة نسخ التقرير واختصار إعدادات الطقس.\n' if language == 'ar' else '\n\n## Version 8.0.1\n\nImproves weather reports, localized cities, daily extremes and hourly coverage; adds Copy report and direct weather settings.\n')
    s = s.replace(marker, marker + change, 1)
    s += ('\n\n## تحسينات تقارير الطقس 8.0.1\n\nترتيب الأقسام: مواقيت الصلاة، الساعة، التقويم، الطقس، تنبيهات الأذكار. الإعدادات العامة تفتح على مواقيت الصلاة. ترتيب نافذة الطقس: النص، نسخ التقرير، إغلاق، المصدر والترخيص. زر النسخ ينسخ النص كاملًا والإسناد؛ يبقى Control+A وControl+C وControl+Home وControl+End والأسهم وEscape متاحًا، وتعود البؤرة عند الإغلاق. لا يتجدد النص المفتوح تلقائيًا. مصادر الطقس وجودة الهواء وروابط الترخيص موجودة في نهاية التقرير النصي وفي هذا الدليل، ولا تُضاف إلى النطق المباشر أو معلومات اليوم.\n\nالمتري: مئوية، كيلومتر في الساعة، هكتوباسكال، كيلومتر، ملليمتر. الإمبراطوري: فهرنهايت، ميل في الساعة، بوصة زئبق، ميل، بوصة. المخصص يحدد كل وحدة بصورة مستقلة، ومنها الكلفن. ترقية إعدادات 8.0.0 تضيف خيار المحسوسة المفعّل دون تغيير بقية الخيارات؛ لا يُعاد حفظ ملف الإعدادات بمجرد قراءته.\n' if language == 'ar' else '\n\n## Weather report improvements in 8.0.1\n\nSection order: Prayer times, Clock, Calendar, Weather, Dhikr alerts. General settings open on Prayer times. Weather window order: report text, Copy report, Close, Data source and licence. Copy report copies the complete text including attribution. Control+A, Control+C, Control+Home, Control+End, arrows and Escape remain available, with focus restored on close. Open text never updates automatically. Weather and air-quality credits and licence links are available at the end of text reports and in this guide; direct speech and daily information omit credits.\n\nMetric: Celsius, km/h, hPa, km, mm. Imperial: Fahrenheit, mph, inHg, miles, inches. Custom selects every unit independently, including kelvin. Upgrading 8.0.0 settings adds the enabled feels-like choice without changing other choices or rewriting settings on read.\n')
    p.write_text(s, 'utf-8')
replace('tools/build_release_docs.py', '8.0.0', '8.0.1')
replace('docs/WEATHER_SHORTCUTS.md', '8.0.0', '8.0.1')
with (ROOT / 'docs/WEATHER_SHORTCUTS.md').open('a', encoding='utf-8') as f:
    f.write('\n- NVDA+Alt+W: فتح إعدادات الطقس مباشرة؛ Open weather settings directly.\n')
for path, text in (('changelog.md', '## 8.0.1\n\nتحسين تقارير الطقس والتعريب ومستويات التفاصيل والتوقعات ونسخ التقرير؛ NVDA+Alt+W لإعدادات الطقس.\n\n'),
                   ('STATUS.md', '# تسليم تصحيحي 8.0.1 — 20 نوفمبر 2026\n\nتحسين خدمة الطقس فقط. تفاصيل التنفيذ والاختبارات والقيود في AWQATI_8_0_1_RELEASE_REPORT.md. الحزمة 8.0.0 محفوظة.\n\n')):
    p = ROOT / path
    p.write_text(text + p.read_text('utf-8'), 'utf-8')
po = ROOT / 'addon/locale/ar/LC_MESSAGES/nvda.po'
with po.open('a', encoding='utf-8') as f:
    f.write('\nmsgid "Open Awqati weather settings."\nmsgstr "فتح إعدادات الطقس في أوقاتي."\n')
from tools.build_release_docs import main
main()
