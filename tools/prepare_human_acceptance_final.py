"""Prepare, but NEVER launch, a personal-data-free foreground acceptance profile."""
from pathlib import Path
import hashlib,json,sys,zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'addon/globalPlugins'))
from awqati.domain import default_settings,Location,StoredLocation,LocationKind,CalculationMethod
from awqati.infrastructure import JsonSettingsRepository

delivery=ROOT/'delivery-local/final-review'
profile=ROOT/'development_baseline/human-final-8.2.14'
if profile.exists():raise SystemExit('Refusing to replace a human acceptance profile that may contain saved testing.')
profile.mkdir()
package=delivery/'awqati-8.2.14.nvda-addon'
with zipfile.ZipFile(package) as archive:archive.extractall(profile/'addons/awqati')
settings=default_settings()
settings.location=StoredLocation(LocationKind.CUSTOM,Location('acceptance-dammam','Dammam',26.4207,50.0888,'Asia/Riyadh'))
settings.prayer.calculation_method=CalculationMethod.MWL
settings.general.all_automatic_alerts_enabled=False
JsonSettingsRepository(profile/'awqati/settings.json').save(settings)
(profile/'awqati/world_clock_updates.json').write_text(json.dumps(dict(schemaVersion=1,enabled=False,lastSuccessfulCheck=None,lastDataUpdate=None,failures=0,nextAttempt=0,lastError=None)),'utf8')
(profile/'nvda.ini').write_text('''[general]
    language = ar
    showWelcomeDialogAtStartup = False
    saveConfigurationOnExit = True
    askToExit = True
[development]
    enableScratchpadDir = False
[update]
    autoCheck = False
    startupNotification = False
[addonStore]
    automaticUpdates = disabled
[speech]
    synth = espeak
[braille]
    display = noBraille
''','utf8')
portable=ROOT/'development_baseline/nvda-2026.1-portable/nvda_noUIAccess.exe'
installed=Path('C:/Program Files/NVDA/nvda.exe')
assert portable.exists() and installed.exists()
# --replace changes the active NVDA process only when the owner runs this file.
# There is deliberately no automatic start and no cleanup of either profile.
(delivery/'Start-Acceptance-NVDA.cmd').write_bytes(('@echo off\r\nstart "" "'+str(portable)+'" --replace --config-path "'+str(profile)+'" --log-file "'+str(profile/'nvda.log')+'" --minimal\r\n').encode('ascii'))
(delivery/'Return-To-Personal-NVDA.cmd').write_bytes(('@echo off\r\nstart "" "'+str(installed)+'" --replace\r\n').encode('ascii'))
instructions='''أوقاتي 8.2.14 — اختبار القبول البشري المتبقي

هذه التعليمات جزء من قرار «جاهز للنشر بعد استكمال اختبار قبول محدد».
لم يُسجل هذا الاختبار ناجحًا؛ لم تبدأ الجلسة البشرية تلقائيًا.

بدء الاختبار والعودة إلى جلستك
1. افتح مجلد التسليم: C:\\Users\\alial\\Awqati\\delivery-local\\final-review.
2. شغل Start-Acceptance-NVDA.cmd بالضغط على Enter.
تنبيه تشغيل مهم: سيستبدل هذا الأمر جلسة NVDA الجارية مؤقتًا بنسخة اختبار 2026.1 تتكلم بالعربية وتستعمل ملف إعدادات مستقلًا. تبقى إعداداتك وإضافاتك الشخصية خارج هذا الملف. الحزمة النهائية مثبتة مسبقًا داخل ملف الاختبار، ولا توجد سكربتات اختبار تلقائية فيه. التنبيهات التلقائية معطلة ابتداءً لتجنب تنبيهات غير مقصودة.
3. للعودة في أي وقت، شغل Return-To-Personal-NVDA.cmd من المجلد نفسه. يعيد NVDA المثبت بملفك الشخصي المعتاد. لا تحذف أي ملف يدويًا ولا تثبت حزمة الاختبار داخل ملفك الشخصي لإجراء هذه الخطوات.

خطوات القبول بالعربية
1. اضغط NVDA+Alt+A لفتح إعدادات أوقاتي. تنقل بـTab وShift+Tab والأسهم. راجع أقسام عام، ومواقيت الصلاة، والساعة، والتقويم، والطقس، وتنبيهات الأذكار. تحقق من سماع اسم كل عنصر وحالته وقيمته وعودة التركيز عند إغلاق النوافذ.
2. في مواقيت الصلاة، غيّر طريقة الحساب، وفعّل تخصيص زاويتي الفجر والعشاء واقرأ رسالة التحذير. اختر 19 للفجر و17 للعشاء ثم احفظ. أعد فتح الإعدادات وتحقق من القيم. غيّر قيمة ثم اختر إلغاء، وأعد الفتح للتأكد من بقاء القيمة المحفوظة. هذه قيم اختبار وليست توصية لتغيير إعدادات موقعك الشخصي.
3. اضغط NVDA+Alt+P لمواقيت اليوم. تحقق من ترتيب الصلوات ووضوح الفجر والعشاء. حدد النص بـControl+A وانسخه بـControl+C، ثم الصقه في مستند نصي مؤقت للتأكد من النسخ. أغلق التقرير بـEscape وتحقق من عودة التركيز.
4. افتح معلومات اليوم بضغط NVDA+Control+H ثلاث ضغطات متتابعة، واقرأ المعلومات اليومية والفلكية والتقويم التراثي. جرّب الإغلاق واستعادة التركيز. تعمل مهلة الضغطات حسب إعدادات NVDA.
5. في تنبيه صلاة، راجع ما قبل الصلاة والأذان والإقامة. جرّب اختيار صوت واحد، وتجربته وإيقافه، ثم الافتراضي التلقائي، والحفظ وإعادة الفتح. لا يلزم إعادة سماع المكتبة كاملة.
6. افتح المنبهات بـNVDA+Alt+F8 وأنشئ منبه اختبار قريبًا، ثم أوقفه. افتح المؤقتات بـNVDA+Alt+Y وجرّب مؤقتًا قصيرًا، ثم افتح ساعة الإيقاف بـNVDA+Control+J وجرب البدء والإيقاف ولفة. افتح الساعة العالمية بـNVDA+Alt+O وراجع التنقل داخل قائمتها. لا تستخدم أداة أو تنبيهًا مهمًا يعتمد عليه عملك الشخصي أثناء هذا الاختبار.
7. احفظ الإعدادات ثم أعد تشغيل جلسة الاختبار من NVDA+Q واختر إعادة التشغيل، أو أغلقها ثم شغل Start-Acceptance-NVDA.cmd مجددًا. تحقق من بقاء طريقة الحساب والزوايا واختيارات الأصوات.

التكرار بالإنجليزية
افتح قائمة NVDA بالضغط على NVDA+N، ثم تفضيلات، الإعدادات، عام، اللغة. اختر English، واحفظ ووافق على إعادة تشغيل نسخة الاختبار. كرر الفحوص الأساسية: أسماء العناصر وحالاتها، Tab وShift+Tab والأسهم، Enter وEscape، الحفظ والإلغاء، التقرير والنسخ، وفتح الأدوات وإغلاقها. لا يُطلب اختبار برايل إلا إن توفر لديك سطر برايل بالفعل.

تسجيل النتيجة
أرسل نتيجة موجزة: لغة الواجهة، إصدار NVDA، الخطوات الناجحة، وأي مشكلة مع اسم العنصر والاختصار أو الخطوات التي أظهرتها. لا يُعتمد القبول البشري بمجرد وجود هذا الملف أو فتح جلسة الاختبار.

التثبيت أو التعطيل أو الإزالة بعد انتهاء الاختبار
لتثبيت الحزمة لاحقًا في البيئة التي تختارها: افتح awqati-8.2.14.nvda-addon بالضغط على Enter، أكمل تعليمات NVDA، ثم أعد التشغيل. للتعطيل أو الإزالة: NVDA+N، أدوات، متجر الإضافات، الإضافات المثبتة، أوقاتي، ثم الإجراء المطلوب وإعادة التشغيل. للتحديث تثبت الحزمة الأحدث بالطريقة نفسها؛ لا تحذف مجلد بيانات أوقاتي الشخصية.
'''
(delivery/'اختبار-القبول-المتبقي.txt').write_text(instructions,'utf8')
(ROOT/'reports/final-review/acceptance/human-profile-preparation.json').write_text(json.dumps(dict(profile=str(profile),version='2026.1',language='ar',packageSHA256=hashlib.sha256(package.read_bytes()).hexdigest(),prepared=True,launched=False,humanAccepted=False),ensure_ascii=False,indent=2),'utf8')
print('Prepared human profile and two optional launch files; neither was run.')
