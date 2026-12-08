"""Verify the built artifact, preserve stable data, and prepare the Arabic handoff."""
from pathlib import Path
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'addon/globalPlugins'), str(ROOT/'tests')]
from awqati.domain.weather import WeatherSettings, WeatherPeriod
from awqati.application.weather_formatters import WeatherFormatter
from awqati.infrastructure.weather_provider import parse_weather
from awqati.infrastructure.timezone_provider import BundledTimezoneProvider
from support.weather_fixtures import fixture

OUT = ROOT/'docs/weather_801'
cloud_path = OUT/'cloud_delivery.json'
cloud_complete = cloud_path.exists() and json.loads(cloud_path.read_text('utf-8')).get('successful', False)
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
before = json.loads((OUT/'before.json').read_text('utf-8'))
changed = [name for name, sha in before.items() if digest(ROOT/name) != sha]
assert not any(name.startswith(('dist/', 'backups/')) for name in changed)
assert not any('/data/' in name or '/sounds/' in name for name in changed)
code = [name for name in changed if name.endswith('.py')]
allowed = {'application/weather_formatters.py', 'domain/weather.py', 'infrastructure/weather_provider.py',
    'infrastructure/settings_repository.py', 'nvda_adapter/weather_control.py', 'nvda_adapter/weather_settings.py',
    'nvda_adapter/settings_sections.py', 'nvda_adapter/plugin.py', 'nvda_adapter/compat.py', 'nvda_adapter/text_dialog.py'}
assert {name.split('awqati/', 1)[1] for name in code} <= allowed
package = ROOT/'dist/awqati-8.0.1.nvda-addon'
with zipfile.ZipFile(package) as archive:
    assert archive.testzip() is None
    compiled = 0
    for name in archive.namelist():
        if name.endswith('.py'):
            compile(archive.read(name), name, 'exec'); compiled += 1
        source = ROOT/'addon'/name
        if source.is_file(): assert source.read_bytes() == archive.read(name), name
    assert 'version = 8.0.1' in archive.read('manifest.ini').decode()
    entries = len(archive.namelist())
for label in ('2026.1', '2026.3.1'):
    for lang in ('ar', 'en'):
        result = json.loads((OUT/label/f'{lang}.json').read_text('utf-8'))
        assert result['passed'] and not result['errorsInLog']
        assert result['packageSha256'] == digest(package)
    assert all(json.loads((OUT/label/'user_state.json').read_text('utf-8')).values())
assert json.loads((OUT/'clipboard.json').read_text('utf-8'))['passed']
assert 'Ran 213 tests' in (OUT/'tests.log').read_text('utf-8')
assert (OUT/'tests.log').read_text('utf-8').strip().endswith('OK')
installation = json.loads((OUT/'install/2026.3.1/user_state.json').read_text('utf-8'))
assert installation['personalConfigurationUnchanged'] and installation['personalNVDAProcessPreserved']
assert installation['packageSha256'] == digest(package)
live = json.loads((OUT/'live_connection.json').read_text('utf-8'))
assert live['weather'] and live['air'] and live['secondLocation']['success']

result = dict(version='8.0.1', path=str(package), bytes=package.stat().st_size, sha256=digest(package),
    zipEntries=entries, pythonModulesCompiled=compiled, sourceResourcesMatched=True,
    stable800AndPreviousPackagesAndBackupsUnchanged=True, weatherProviderAndCacheArchitecturePreserved=True,
    astronomyPrayerHeritageDataAndOtherCodeUnchanged=True, changedAddonFiles=changed,
    automatedTests=213, bilingualNvdaRuns=4, checksPerNvdaRun=72, clipboardCases=6,
    realUpgradeLanguages=['ar','en'], realUpgradeChecksPerAcceptance=134,
    cloudSyncCompleted=cloud_complete, cloudSyncBlockedByAutomaticApproval=not cloud_complete)
(OUT/'artifact.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf-8')
zone = BundledTimezoneProvider().get_timezone('Asia/Riyadh')
now = datetime(2026,11,20,9,tzinfo=timezone.utc)
raw = fixture(now,zone)
raw['current'].update(weather_code=0, is_day=1, temperature_2m=28.5)
raw['current_units']['is_day'] = ''
raw['daily']['temperature_2m_max'] = [29.3] * len(raw['daily']['time'])
raw['daily']['temperature_2m_min'] = [19.1] * len(raw['daily']['time'])
snapshot = parse_weather(raw,zone)
examples=[]
for language, city in (('ar','الدمام'), ('en','Dammam')):
    for detail in ('brief','detailed'):
        settings = WeatherSettings(detail=detail, upcoming_hours=12)
        settings.current = dict.fromkeys(settings.current, True)
        formatter = WeatherFormatter(settings,language,zone,now)
        for report in ('current','today','future'):
            examples.append(f'## {language} / {detail} / {report}\n\n'+formatter.format(snapshot,report,city,WeatherPeriod(now,{'us_aqi':124})))
        examples.append(f'## {language} / {detail} / current text\n\n'+formatter.format(snapshot,'current',city,WeatherPeriod(now,{'us_aqi':124}),copyable=True))
(OUT/'report_examples.md').write_text('# نماذج من بيانات اختبار ثابتة، وليست نشرة حية\n\n'+'\n\n'.join(examples)+'\n', 'utf-8')

licence = '''# مراجعة الإسناد — 20 نوفمبر 2026

تتطلب [شروط Open-Meteo](https://open-meteo.com/en/terms) الالتزام برخصة CC BY 4.0، وتشترط [وثائق جودة الهواء](https://open-meteo.com/en/docs/air-quality-api) إسنادًا واضحًا إلى مزود CAMS ENSEMBLE وإشارة إلى Open-Meteo.

يسمح القسم 3(a)(2) من [النص الرسمي للرخصة](https://creativecommons.org/licenses/by/4.0/legalcode.en#s3a2) باختيار طريقة إسناد معقولة بحسب الوسيط والسياق، ومنها الإحالة إلى مورد يتضمن المعلومات اللازمة. لم أجد في النصوص المفحوصة إلزامًا بتكرار أسماء المصادر صوتيًا مع كل استعلام.

القرار التنفيذي المستنتج من هذه النصوص: فصل الإسناد عن النطق المباشر، مع إبقاء أسماء Open-Meteo وCAMS وروابط المصدر والرخصة وإيضاح الترجمة والتلخيص وتحويل الوحدات في نهاية التقرير النصي القابل للتحديد والنسخ، وفي الدليلين. زر المصدر والترخيص موجود وقابل للوصول بلوحة المفاتيح. لا تُخفى معلومات الإسناد عن قارئ الشاشة.

هذه قراءة تطبيقية للمراجع المذكورة، وليست إفادة خاصة من المزود بالموافقة على الإضافة. معلومات النهار والليل مأخوذة من is_day الخاص بالخطوة الزمنية للموقع وفق [توثيق الحقول](https://open-meteo.com/en/docs)، وليس من ساعة Windows. تبقى الأوصاف اليومية محايدة.
'''
(OUT/'licensing.md').write_text(licence, 'utf-8')

files = changed + ['buildVars.py','STATUS.md','changelog.md','docs/دليل_أوقاتي_العربي_المعتمد.md','docs/WEATHER_SHORTCUTS.md',
    'tests/test_weather.py','tests/test_weather_801.py','tests/test_task33_settings.py','tests/test_command_cleanup.py',
    'tests/test_final_help.py','tests/test_release_package.py','tools/build_release_docs.py']
files.append('README.md')
files += [p.relative_to(ROOT).as_posix() for p in (ROOT/'tools').glob('*801*')]
files = sorted(set(files))
(OUT/'changed_files.json').write_text(json.dumps(files,ensure_ascii=False,indent=2), 'utf-8')
report = f'''# أوقاتي 8.0.1 — تقرير تحسين خدمة الطقس

20 نوفمبر 2026. إصدار تصحيحي مكتمل وجاهز للتثبيت والاستخدام، برقم 8.0.1 وقناة التحديث المستقرة. أُنجز التنفيذ والاختبار المحلي؛ المزامنة السحابية معلّقة على موافقة صريحة بسبب رفض فحص الموافقة الآلي. لا نشر في متجر الإضافات ولا تثبيت في ملف NVDA الشخصي.

## ما تم إنجازه

- استخدام أسماء المدن العربية والإنجليزية من آلية أوقاتي القائمة، مع صون هوية الموقع وإحداثياته ومنطقته الزمنية. تبقى الأسماء المخصصة كما كتبها المستخدم، دون اختراع ترجمة.
- المختصر الحالي: المدينة والحالة والحرارة الحالية والعظمى والصغرى لليوم فقط. أعداد صحيحة، بما فيها الكلفن؛ لا محسوسة ولا رياح ولا مصادر.
- المفصل الحالي: الحالة، الحالية، العظمى والصغرى، المحسوسة، الرياح والهبات، الرطوبة، الضغط، الرؤية، السحب، الهطول، UV، الهواء بحسب الحقول المتاحة والاختيارات. المحسوسة خيار مستقل مفعّل افتراضيًا. درجات الحرارة بمنزلة عشرية عند الحاجة؛ التحويلات الأصلية محفوظة.
- مشمس فقط عند تأكيد النهار للموقع، وصافٍ ليلًا أو عند غياب المعلومة. الأوصاف اليومية محايدة ولا تختزل حالات المطر والضباب والثلج.
- حذف أسماء المصادر من النطق المباشر للتقارير الثلاثة ومعلومات اليوم، مع بقائها في النص المكتوب والدليلين. تفاصيل المراجعة وروابط النصوص الرسمية في docs/weather_801/licensing.md.
- الهطول الحالي يذكر مدة البيانات الفعلية: آخر 15 أو 30 أو 60 دقيقة مثلًا، ولا يعرض كمية بلا فترة معلومة. الكمية اليومية منفصلة عن الاحتمال.
- خيار «تضمين أحوال الطقس في معلومات اليوم» يتبع مستوى التفاصيل واختيارات الحالي، من مخبأ صالح دون انتظار الشبكة وبعد أقسام الفلك والتراث.
- توزيع العينات الساعية على الأفق الكامل: ساعة، ساعتان، ثلاث ساعات للأفق 3 و6 و12، وإضافة آخر عينة متاحة؛ بيان الغد عند عبور منتصف الليل. لا ادعاء أن عينة الساعة متوسط فترة كاملة.
- اسم المدينة مرة واحدة في مدخل توقعات الأيام القادمة، ثم غدًا وبعد غد والتاريخ لبقية الأيام.
- نافذة نصية بأسطر مستقلة للحالة الحالية، ومجموعات واضحة للأيام والساعات. زر «نسخ التقرير» قبل «إغلاق»، ينسخ النص والإسناد كاملين دون حاجة إلى تحديده. النسخ اليدوي والتنقل وEscape واستعادة التركيز باقية، ولا تحديث تلقائي للنص المفتوح.
- ترتيب الإعدادات: مواقيت الصلاة، الساعة، التقويم، الطقس، تنبيهات الأذكار. NVDA+Alt+W يفتح الطقس حتى عند تعطيله؛ NVDA+Alt+A يفتح الإعدادات العامة على مواقيت الصلاة. تبقى المسودة عند التنقل والإلغاء لا يطبّقها.
- ترقية إعدادات 8.0.0 تضيف خيار المحسوسة فقط افتراضيًا في الذاكرة، وتحتفظ بالخيارات الأخرى ولا تعيد كتابة الملف عند قراءته. الحقول غير المعروفة ما زالت مرفوضة.

## نتائج الاختبارات

1. 213 اختبارًا آليًا ناجحًا، بلا إخفاق أو خطأ: docs/weather_801/tests.log. تشمل التنسيق واللغتين والحقول والوحدات والنهار والليل والترقية والمخبأ والاتصال والضغطات والإعدادات والنبذة القائمة.
2. الحزمة المبنية داخل NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية: أربع جولات، 72 تحققًا لكل جولة، دون أخطاء في سجل NVDA. تشمل InputManager الحقيقي للضغطات الثلاث، wx وMSAA وأسماء العناصر، Tab وShift+Tab وEscape وعودة التركيز، واختصار الطقس حتى عند التعطيل وحفظ المسودة والإلغاء. الأدلة في مجلدي الإصدارين.
3. تثبيت ترقية 8.0.0 إلى 8.0.1 بمثبّت NVDA 2026.3.1 الحقيقي داخل ملفين تجريبيين عربي وإنجليزي، ثم إعادة تشغيلهما. 134 تحققًا في كل جولة قبول، إضافة إلى تحققي المثبّت؛ تطابقت جميع ملفات التثبيت مع الحزمة. الأدلة: docs/weather_801/install/2026.3.1.
4. ست حالات للحافظة الحقيقية المعزولة: التقارير الثلاثة باللغتين. اختُبر النسخ اليدوي وزر النسخ مع تحديد فارغ؛ النص المنسوخ كامل ومطابق. لم تُفتح حافظة المستخدم. الدليل: docs/weather_801/clipboard.json.
5. اتصال HTTPS حي بإحداثيات عامة للرياض ولندن؛ نجح الطقس وجودة الهواء واستلام is_day. الأدلة: live_connection.json وlive_reports_ar.txt وlive_reports_en.txt. الموقعان تجريبيان، ولم تُرسل إعدادات المالك.
6. سلامة ZIP وتجميع {compiled} وحدة Python ومطابقة موارد المصدر داخل الحزمة. الحزمة 8.0.0 وجميع الحزم السابقة والنسخ الاحتياطية وبيانات الصلاة والفلك والتراث والأصوات محفوظة ببصماتها. لم تُكرر مجموعات المقارنات الفلكية الكبرى. لم تتغير بنية الاتصال أو المخبأ.
7. تحققت أدوات الفحص من ثبات إعدادات NVDA الشخصية وعملياته وعدم تبديل سطح المكتب. هذه اختبارات آلية داخل بيئات معزولة، وليست تجربة سمعية بشرية أو اختبارًا بجهاز برايل فعلي.

ظهرت أثناء الإعداد توقعات اختبار قديمة، وتشغيل مبكر لفحص ZIP قبل اكتمال البناء، وخطأ مسافات في أداة الحافظة وقيد قديم لاسم ملف اختبار الترقية. صُححت أدوات الاختبار وأعيدت الجولات. تداخل جولتي NVDA أولًا جعل فحص قائمة العمليات يحتسب عملية اختبار انتهت؛ أُعيدت الجولة بالتتابع ونجح فحص الحفظ. السجلات النهائية المذكورة أعلاه هي المعتمدة.

## نماذج التقارير

النماذج الآتية بيانات اختبار ثابتة، وليست توقعات حية:

{examples[0].split(chr(10)+chr(10),1)[1]}

{examples[8].split(chr(10)+chr(10),1)[1]}

نماذج مختصرة ومفصلة، للتقارير الثلاثة والنص المكتوب، بالعربية والإنجليزية: docs/weather_801/report_examples.md. روجعت النصوص الناتجة فعليًا، بما فيها عينات الاتصال الحي. يبقى تقييم سلاستها عند الاستماع من اختصاص المالك.

## الحزمة

- المسار المحلي: {package}
- الحجم: {package.stat().st_size:,} بايت.
- SHA-256: {digest(package)}
- بصمة 8.0.0 المحفوظة: {digest(ROOT/'dist/awqati-8.0.0.nvda-addon')}
- بيانات التحقق الآلية: docs/weather_801/artifact.json.

## الملفات المتغيرة

'''+ '\n'.join('- '+name for name in files) + '''

أدلة الاختبار والتقرير تحت docs/weather_801. لم تُلغَ التعديلات السابقة الموجودة في مساحة العمل. ملفات التهيئة التي تبدأ prepare أو improve أدوات تنفيذ هذه المهمة مرة واحدة؛ ليست طريقة تشغيل الإضافة.

## طريقة التثبيت والتشغيل والتحقق

1. من قائمة NVDA افتح «أدوات»، ثم «مستودع الإضافات»، وانتقل بـTab إلى «تثبيت من مصدر خارجي» (Install from external source). في حوار اختيار الملف الصق المسار الكامل للحزمة المذكور أعلاه، ثم وافق على التثبيت وأعد تشغيل NVDA. لا حاجة إلى إنشاء نسخة تجريبية أو تشغيل Python.
2. اضغط NVDA+Alt+W. تأكد أن قسم الطقس محدد، ثم فعّل الخدمة واختر موقعًا ومستوى مختصرًا واحفظ. إذا احتجت تحديد الموقع العام استخدم NVDA+Alt+A؛ سيبدأ على مواقيت الصلاة.
3. بعد الجلب، اضغط NVDA+W مرة للحالي، ومرتين لليوم، وثلاثًا للأيام القادمة ضمن مهلة الضغط المتعدد. المختصر الحالي يذكر الحالية والعظمى والصغرى دون محسوسة أو رياح أو مصادر. أعد الاختبار بالمفصل، وعطّل المحسوسة ثم تحقق من اختفائها.
4. فعّل «تضمين أحوال الطقس في معلومات اليوم»، ثم جرّب معلومات اليوم بالمستويين؛ ينبغي أن تأتي بعد الفلك والتراث وتتبع اختيارات الحالي، دون توقعات مفصلة للأيام القادمة.
5. من قائمة NVDA، أدوات، أوقاتي، الطقس، افتح التقرير النصي. اقرأ بالأسهم وبرايل إن توفر، واستخدم Control+Home وControl+End. انتقل بـTab إلى «نسخ التقرير» ثم «إغلاق»؛ اختبر الزر وControl+A وControl+C. الإسناد في نهاية النص. اضغط Escape وتحقق من عودة التركيز.
6. اختر أفق 12 ساعة في المفصل واستمع إلى امتداد العينات عبر المدة. جرّب الوحدات المخصصة والكلفن، ثم بدّل لغة NVDA لاختبار الإنجليزية. تحقق من أسماء المدن والأسماء المخصصة.
7. افتح الإعدادات بالاختصار المباشر والطقس معطل، ثم عدّل وألغِ؛ ينبغي ألا يطبّق الإلغاء التعديل. اختبر اختصارات الصلاة القديمة ومعلومات الفلك والتراث.
8. تعطيل الطقس: أزل تحديد تمكين الخدمة واحفظ. تحديث الإضافة: ثبّت الحزمة الأحدث دون حذف إعداداتك. تعطيل الإضافة أو حذفها: من مستودع إضافات NVDA، الإضافات المثبتة، أوقاتي، ثم الإجراء المطلوب. الحزمة السابقة 8.0.0 محفوظة محليًا وفي Drive.

## المزامنة والقيود المتبقية

المزامنة غير مكتملة. رفض فحص الموافقة الآلي رفع الحزمة إلى Google Drive، وذكر أن التفويض وملكية الوجهة لم يثبتا لديه بما يكفي، وأن الرفع قد يكشف محتوى المشروع الخاص. أعاد الرفض بعد تحقق الموصل من كون مجلد dist خاصًا ومملوكًا للحساب. لم يُستخدم مسار بديل لتجاوز الرفض، ولم تُحذف إصدارات أو ملفات سحابية.

الخطوة الوحيدة المعلقة قبل اكتمال التسليم السحابي هي إذن المالك الصريح بمزامنة الحزمة والمصدر والتقرير إلى مجلد «إضافة أوقاتي» في حسابه، ثم التحقق من البصمات بعد الرفع. جميع الملفات جاهزة محليًا. لا تُعد البصمات المحلية إثباتًا للرفع السحابي.

العمل البرمجي متوقف بعد التسليم للمراجعة والتجربة البشرية، مع بقاء إجراء المزامنة المذكور معلقًا. لا تطوير لوضع السفر أو المواقع المحفوظة، ولا نشر للمتجر.
'''
if cloud_complete:
    report = report.replace('أُنجز التنفيذ والاختبار المحلي؛ المزامنة السحابية معلّقة على موافقة صريحة بسبب رفض فحص الموافقة الآلي.',
        'أُنجز التنفيذ والاختبار المحلي والمزامنة إلى Google Drive بعد موافقة المالك الصريحة. إيصالات المزامنة والتحقق من البصمات في docs/weather_801.')
    report = report[:report.index('## المزامنة والقيود المتبقية')] + '''## المزامنة والقيود المتبقية

تمت مزامنة الملفات المعدلة والحزمة والتقرير ونسخة مصدر وأدلة مستقلة إلى مجلد «إضافة أوقاتي» في Google Drive، بعد موافقة المالك الصريحة. استخدم النسخ والتحديث فقط؛ لم تُحذف ملفات أو تُستبدل حزم تاريخية أو تُمس النسخ الاحتياطية والملفات المحمية.

الحزمة: https://drive.google.com/file/d/1H1MIJurlADve37gQBQ71J6AvmCZE_OWy/view
المصدر والأدلة محليًا: delivery-local/awqati-8.0.1-source-and-evidence.zip. حجم الأرشيف وبصمته في docs/weather_801/source_archive.json. نُفذت المزامنة عبر موصل Google Drive مباشرة، دون كتابة إلى المسار المركب G:. إيصال الملفات المرفوعة drive_sync.json، والتحقق من البايتات الأصلية المسترجعة عبر الموصل في cloud_hashes.json وdelivery_cloud_hashes.json.

رُفضت محاولة الرفع الأولى آليًا بسبب عدم ثبوت التفويض لدى مراجع الموافقة، ثم سمح الرفع بعد رد المالك «موافق». لا يوجد إجراء سحابي معلّق عند التسليم النهائي.

الإصدار مكتمل وجاهز للتثبيت والاستخدام وفق طلب المالك. التحقق الآلي لا يدّعي استماعًا بشريًا أو تجربة بجهاز برايل فعلي. لا تطوير لوضع السفر أو المواقع المحفوظة، ولا نشر للمتجر. يتوقف العمل بعد تسليم الحزمة والتقرير.
'''
(ROOT/'AWQATI_8_0_1_RELEASE_REPORT.md').write_text(report, 'utf-8')
print(json.dumps(result, ensure_ascii=True))
