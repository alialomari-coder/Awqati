"""Emit the Arabic release decision only after all required machine gates pass."""
from pathlib import Path
import hashlib,json,shutil
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/final-review/acceptance'
def read(path):return json.loads((OUT/path).read_text('utf8'))
suite=read('final-source/summary.json')
assert suite['tests']==1885 and not suite['failureRecords'] and not suite['errorRecords'] and not suite['skipped'] and not suite['missingResults']
assert all(r.get('exitCode')==0 for r in suite['results'])
groups={}
for mode in ('source','package'):
    for name in ('astronomy','integration','sounds','services'):
        label=name+'-'+mode;row=read('groups/'+label+'.json')
        assert row['passed'] and row['allModulesFromExpectedRuntime'] and not row['skipped'],label
        groups[label]=row['tests']
def sessions(folder,patterns,expected):
    files=[]
    for pattern in patterns:files+=list((OUT/folder).glob(pattern))
    assert len(files)==expected,(folder,len(files))
    data=[json.loads(p.read_text('utf8')) for p in sorted(files)]
    assert all(d['passed'] and d['exitCode']==0 and not d['errorsInLog'] for d in data),folder
    return {'sessions':len(data),'checks':sum(len(d['checks']) for d in data)}
native=sessions('native',['nvda_2026*.json','restart_nvda_*.json'],8)
keyboard=sessions('native-keyboard',['keyboard_nvda_2026*.json'],4)
life=sessions('lifecycle',['2026*.json'],20)
public=sessions('lifecycle-public823',['2026*.json'],20)
for path in ('native/nvda_user_state.json','native-keyboard/keyboard_nvda_user_state.json',
             'lifecycle/user-state.json','lifecycle-public823/user-state.json'):
    assert all(read(path).values()),path
audit=json.loads((ROOT/'reports/final-review/package-audit.json').read_text('utf8'))
package=ROOT/'delivery-local/final-review/awqati-8.2.14.nvda-addon'
assert hashlib.sha256(package.read_bytes()).hexdigest()==audit['sha256']
assert audit['sourceFilesMatch'] and audit['audioUnchanged']
assert read('payload-comparison.json')['changedPayloadEntries']==['locale/ar/LC_MESSAGES/calendar_converter.mo']
assert read('translation-payload-comparison.json')['sameTranslatedEntries']
inventory=read('inventory-summary.json')
summary={'decision':'جاهز للنشر بعد استكمال اختبار قبول محدد.','version':'8.2.14',
         'sourceSuite':{k:v for k,v in suite.items() if k not in ('results','passingModules','failingModules')},
         'groups':groups,'native':native,'nativeKeyboardMessages':keyboard,'lifecyclePreviousTrial':life,
         'lifecycle823':public,'failureInventory':inventory,'package':audit,
         'humanAcceptanceComplete':False,'published':False}
(OUT/'acceptance-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
text=f'''أوقاتي — تقرير معالجة الاختبارات والاعتماد للإصدار 8.2.14
التاريخ: 8 ديسمبر 2026، بتوقيت الرياض
الحكم: جاهز للنشر بعد استكمال اختبار قبول محدد.
الحزمة محلية ولم تُنشر أو ترفع إلى GitHub أو المتجر.

1. ما أنجز مقارنة بالمراجعة السابقة
عولجت جميع طرق الاختبار الـ64 معالجة موثقة دون skip أو xfail ودون إعادة موارد متقاعدة. نجحت المجموعة الشاملة الحالية بالكامل. لم تثبت التحقيقات عيبًا جديدًا في الشيفرة الإنتاجية، ولم تُعدل الحسابات أو اعتمادياتها أو الزوايا الافتراضية أو موارد الصوت أو تصميم الواجهة أو رقم الإصدار.
أصلح مشغل المجموعة لمنع استعمال نتيجة قديمة بعد تعطل عملية اختبار، ولإرجاع حالة فشل عند غياب النتيجة، مع اختباري انحدار لهاتين الحالتين. عولج تعارض تنظيف مجلد اختبار صوتي مع خيط تنظيف الخلفية بانتظار انتهاء الخيط قبل إزالة المجلد المؤقت.
أعيد بناء الحزمة بالمسار المعتاد SCons؛ تحققت الترجمة أثناء البناء من 1530 مدخل gettext. ملفاتها الـ1773 بأسماء المرجع نفسها؛ اختلاف المحتوى الوحيد عن مرشح المراجعة السابق هو pot-creation-date في رأس calendar_converter.mo. جميع مدخلات الترجمة الفعلية متطابقة. تغيرت أيضًا تواريخ أربعة عناصر ZIP. لذلك تغير SHA-256 رغم ثبات شيفرة المنتج والموارد.
المرجع السابق محفوظ في delivery-local/final-review/awqati-8.2.14-reference.nvda-addon، وبصمته 22eb9f8159773cb4b717beef81f8c912d84f03538e3390934392c70227b8da78.

2. جرد الاختبارات السابقة وأسبابها
الأعداد تخص الطرق الفريدة، ولا تمثل عدد سجلات الحالات الفرعية:
سلوك أو موارد متقاعدة: {inventory['categories']['سلوك أو موارد متقاعدة']} طريقة.
توقعات تاريخية متجاوزة: {inventory['categories']['توقعات تاريخية متجاوزة']} طريقة.
تجهيز اختبار لا يطابق التركيب الحالي: 5 طرق.
عيوب إنتاجية مثبتة ضمن هذه المجموعة: صفر.
تحقيقات غير محسومة: صفر.
المجموع: 64 طريقة فريدة ظهرت في 65 تنفيذًا؛ إحدى الطرق مستوردة وتنفذ في ملفين. أبقي عدد 1883 السابق بوصفه عدد تنفيذات الاختبارات، لا عددًا مضمونًا لطرق فريدة. لا تجمع 115 سجل إخفاق فرعي و39 سجل خطأ بوصفها عيوبًا مستقلة.
صُححت توقعات أو تجهيزات 49 طريقة، واستُبدلت أجسام 15 طريقة بمتطلبات العقد الحالي مع توثيق البديل. بقيت أسماء بعض الطرق التاريخية لتسهيل تتبعها؛ الاسم القديم لا يصف السلوك الحالي المختبر.
الجرد الكامل لكل طريقة وسببها وإجرائها والربط بالتغطية الحالية في acceptance/FAILURE-INVENTORY-AR.txt وfailure-inventory.csv وfailure-inventory.json؛ يحتفظ JSON بالآثار الأصلية كاملة. أسباب التعديلات في test-maintenance-reasons.json. لا يُكتفى بهذا الملخص بديلًا عن الجرد.
التغطية الباقية تشمل عزل كل حدث ولغة، والموارد الافتراضية والصريحة، والحفظ والإلغاء والتراجع والتعارض والتلف والمدة وعدم حذف الملفات. استُبدل السماح بمجلد shared المتقاعد بتحقق رفضه واستقلال الاستيرادات الحالية. احتُفظ بفحوص PCM لأصوات التأكيد والتكتكة، وفُحص مورد انتهاء المؤقت الرسمي وفكه وبصمته وحد 30 ثانية بدل إيقاع متقاعد.
بالدليل: استُثنيت أربع فقرات فقط من مرجع Word القديم لأنها تصف قسمًا ثابتًا وخمس صفحات؛ ثُبتت نصوص بدائلها الحالية حرفيًا لستة أقسام. بقيت بقية الفقرات وترتيبها وبصماتها، وتطابق المصدر وHTML وبنية العناوين والقوائم والروابط واللغتين.

3. المجموعة الشاملة
147 ملفًا؛ 1885 تنفيذ اختبار ناجح؛ صفر إخفاق، صفر خطأ، صفر تجاوز، صفر نتائج مفقودة. تشمل الزيادة اختباري مشغل المجموعة الجديدين؛ لم تنقص التغطية العددية للحصول على نتيجة ناجحة.
الدليل: acceptance/final-source/summary.json وملفات test_*.json وtest_*.log.
تشغل الملفات في عمليات مستقلة لأن بعض الاختبارات التاريخية تثبت وحدات NVDA/wx/COM مختصرة في sys.modules عند الاستيراد. تلك افتراضات تجهيز اختبارات، لا واجهات إنتاج مشتركة. تشغيلها جميعًا في مفسر واحد لا يحقق بيئة الاختبار المقصودة. لا تُعتبر هذه النتيجة ادعاء نجاح discovery مشترك لجميع الوحدات في مفسر واحد.
لمنع العزل من إخفاء مشاكل التكامل شُغلت مجموعات التكامل والخدمات والأصوات والفلك داخليًا بوحداتها مجتمعة، وفُحص جذر كل وحدة محملة في المصدر وفي الحزمة، ثم اختُبرت الحزمة داخل NVDA الفعلي. مشغل العزل يحذف نتيجة الوحدة السابقة قبل البدء، ويكشف تعطل العملية والمهلة والنتيجة المفقودة ويعيد رمز فشل.

4. نتائج المجموعات — لا تجمع الأعداد المتداخلة
الفلك الموسع: {groups['astronomy-source']} مصدر و{groups['astronomy-package']} حزمة؛ جميعها ناجحة.
التكامل، بما فيه الإعدادات والصلاة والجدولة والأدوات الزمنية: {groups['integration-source']} مصدر و{groups['integration-package']} حزمة؛ جميعها ناجحة.
الأصوات الحالية، بما فيها الفك والموارد والعزل وأسماء العرض: {groups['sounds-source']} مصدر و{groups['sounds-package']} حزمة؛ جميعها ناجحة.
الخدمات، بما فيها البيانات والساعة العالمية والمعلومات اليومية: {groups['services-source']} مصدر و{groups['services-package']} حزمة؛ جميعها ناجحة.
جميع المجموعات: صفر إخفاق وخطأ وتجاوز، وجميع الوحدات المحملة من جذر البيئة المحددة. الأدلة في acceptance/groups.
فحوص التوافق والأوامر والترجمة ونظافة الحزمة ضمن المجموعة الشاملة، ولم تضف أعدادها مرة أخرى إلى إجماليها.

5. فحص بصمات القمر، مستقلًا
فُحص الاختباران test_lunar_horizon وtest_lunar_transit. السجلات الاثنا عشر السابقة تخص ستة اعتماديات مشتركة، وليست بصمات محرك القمر نفسه. الاختلافات اللاحقة الموثقة هي: إقامة عند الوقت، مخطط الأصوات 3 والتحقق من النطاق، منتقي الأصوات والأقسام، تخصيص الزوايا وإصلاح تقريب DST.
استُخدمت حزمة المراجعة السابقة ذات SHA-256 الثابت مرجعًا لهذه الملفات الستة فقط؛ لا يُولّد الاختبار مرجعه من شجرة العمل. بقيت بصمات محركات القمر وبياناته القديمة، والمقارنات العددية المستقلة بـUSNO وJPL، دون تعديل. التفاصيل في reviewed-engine-differences.diff وtests/reviewed_release.py، مع اختبارات الحالة والسلوك الحالية. اجتاز الاختباران والمجموعة الفلكية الموسعة بالكامل.

6. سلامة الفجر والعشاء
لم تُعد المراجعة الفلكية المستقلة الشاملة أو طلبات الشبكة؛ لم تتغير شيفرة الحسابات أو بيانات طرق الحساب أو اعتمادياتها عن المرشح السابق. مقارنة محتويات الحزمة تثبت ذلك بايتًا ببايت.
أعيدت اختبارات الحساب والمراجع العددية والزوايا والمقارنة بالمرجع السابق ضمن مجموعة الفلك 265، في المصدر والحزمة. نجحت اختبارات تقريب DST الثلاثة، ومنها 7440 لحظة محيطة بالانتقالين. لم تتغير الزوايا الافتراضية ولا النتائج الخام دون مبرر.
يبقى تقرير FAJR-ISHA-VERIFICATION-AR.txt وأدلته السابقة أساس المرجع المستقل: 567 عبورًا شمسيًا و81 مقارنة لعشاء المدة، و168 مقارنة خام بلا اختلاف، و486 حالة حساسية، وأكبر فرق أقل من 3.311 ثانية. هذه نتائج سابقة موثقة وليست أعداد اختبارات جديدة في هذه المهمة.

7. اختبارات NVDA الفعلية
الإصدارات الفعلية: 2026.1 و2026.3.1؛ اللغتان: العربية والإنجليزية.
أ. {native['sessions']} جلسات بدء وإعادة تشغيل؛ {native['checks']} تحققًا ناجحًا. شملت أسماء وقيم وأدوار MSAA، المكتبة الصوتية والمشغل الفعلي WavePlayer، ستة أقسام إعدادات، طرق الحساب وزاويتين مستقلتين وحفظهما، إلغاء التعديل، بقاء الإعدادات عبر إعادة تشغيل NVDA، التقارير اليومية والفلكية والتراثية ومواقيت الصلاة، تحديد النص، ومعالج Escape واستعادة التركيز، والنوافذ المستقلة للمنبه والمؤقت وساعة الإيقاف والساعة العالمية وإغلاقها.
ب. {keyboard['sessions']} جلسات رسائل مفاتيح Windows الأصلية؛ {keyboard['checks']} تحققًا ناجحًا. شملت سهم القائمة والتنقل الأمامي والخلفي وأسماء NVDA والتجربة وإيقافها مع طلبات نطق. الأدلة في acceptance/native-keyboard.
ج. {life['sessions']} مرحلة تثبيت وترقية وإزالة وإعادة تثبيت من 8.2.14-dev20261208.2؛ {life['checks']} تحققًا ناجحًا، باستخدام AddonBundle وواجهات تثبيت NVDA الأصلية.
د. {public['sessions']} مرحلة مماثلة من 8.2.3؛ {public['checks']} تحققًا ناجحًا. استُخدم إعداد متوافق مع مخطط الإصدار القديم دون مفاتيح زوايا أو إقامة أحدث، ثم تحقق حفظ البيانات خلال الترقية.
كل هذه نتائج الحزمة النهائية ذات البصمة أدناه، لا نتائج الحزمة السابقة. سجلات ERROR النهائية خالية؛ فحوص بقاء إعدادات المستخدم وعملياته التي يتابعها المشغل ناجحة. لم يُستخدم ملف المستخدم الشخصي للتثبيت، ولم يُبدّل سطح المكتب النشط.
هذا اختبار آلي/برمجي داخل NVDA الحقيقي، وليس تجربة بشرية. أحداث wx ورسائل Windows واستدعاءات النطق لا تثبت الاستماع البشري أو ضغطات SendInput كاملة. فشل تشغيل تمهيدي للمشغل لأن حدث Escape أُنشئ بخاصية غير صحيحة؛ صُحح إلى SetKeyCode وأعيدت الجلسات كاملة بنجاح. نتيجته التمهيدية محفوظة في native/initial-harness-2026_1_ar.json ولا تُحسب نجاحًا نهائيًا.

8. حدود القبول والتجربة البشرية المتبقية
استُخدمت أداة Windows Computer Use الفعلية (@oai/sky) لجرد النوافذ. لم تكشف نوافذ جلسات NVDA على أسطح المكتب الخاصة، ولذلك تعذر استهدافها للتفاعل العام دون نقل الاختبار إلى سطح المستخدم. لم يُنقل الاختبار لحماية الجلسة الشخصية. الدليل: acceptance/computer-use-limit.json.
البديل المنفذ هو الاختبار الأصلي داخل NVDA أعلاه. لا يُعلن اكتمال القبول البشري.
يلزم اختبار بشري مختصر بالعربية والإنجليزية في ملف اختبار محمول: Tab وShift+Tab والأسهم، سماع الأسماء والحالات والقيم، Enter وEscape والاختصارات، الحفظ والإلغاء وإعادة التشغيل، نسخ تقرير فعلي ولصقه، وتجربة تشغيل مؤقت ومنبه وساعة إيقاف. يكفي فحص صوت واحد وإيقافه للتحقق من التجربة النهائية؛ لا يُطلب إعادة الاستماع إلى المكتبة كاملة بعد ثباتها وتأكيد المالك السابق.
لا جهاز برايل مادي متاح، ولا اختبار ARM64؛ لا تدّعى نتيجتهما. لم يُعد تشغيل الاختبار الحي لأيام أو مراجعة الأداء السابقة لعدم تغير شيفرة المنتج.
التعليمات المناسبة لقارئ الشاشة في delivery-local/final-review/اختبار-القبول-المتبقي.txt.

9. الحزمة
الإصدار: 8.2.14؛ لم يتطلب هذا التصحيح الاختباري تغيير الرقم.
المسار: {package}
الحجم: {audit['bytes']} بايت.
SHA-256: {audit['sha256']}
ZIP سليم؛ {audit['entries']} عنصرًا فريدًا؛ تجميع {audit['pythonModulesCompiled']} وحدة Python بنجاح؛ مطابقة جميع ملفات المصدر غير المولدة؛ 121 MP3 و12 WAV ثابتة بايتًا، مع بصمات الفهرس؛ ترجمات كاملة؛ manifest والنسخة والحد الأدنى 2026.1.0 وآخر اختبار 2026.3.1 متسقة.
لا ملفات اختبار أو تطوير أو سجلات أو caches داخل الحزمة، ولا تطابقات مسارات الجهاز أو أنماط رموز الوصول المفحوصة. هذا فحص محتوى وأنماط، لا شهادة تدقيق أمني خارجي.
فحص المصدر والحزمة: reports/final-review/package-audit.json، والمقارنة بالمرشح السابق: acceptance/payload-comparison.json وtranslation-payload-comparison.json. البصمة في delivery-local/final-review/SHA256SUMS.txt.

10. إعادة التنفيذ وحالة المشروع
من C:\\Users\\alial\\Awqati، شغل الأوامر التالية كاملة. مشغلات NVDA تُشغل واحدًا بعد الآخر وتتطلب صلاحية إنشاء سطح مكتب خاص:
$env:AWQATI_SUITE_OUTPUT='C:\\Users\\alial\\Awqati\\reports\\final-review\\acceptance\\rerun'; .\\development_baseline\\python-test-runner\\python.exe tools/final_isolated_suite.py
.\\development_baseline\\python-test-runner\\python.exe tools/acceptance_groups.py
.\\development_baseline\\python-test-runner\\python.exe tools/final_native_audit.py --candidate --acceptance
.\\development_baseline\\python-test-runner\\python.exe tools/acceptance_native_remaining.py
البناء: .\\development_baseline\\python-test-runner\\python.exe tools/run_scons.py
لا تعِد توليد مرجع tests/reviewed_release.py أو بصمته من البناء الجديد؛ هو مرجع ثابت من المراجعة السابقة. سكربتات maintain_* سجل صيانة لمرة واحدة وليست خطوة مطلوبة لإعادة الاختبار.
حُدث STATUS.md وdocs/TASK_LOG.md بهذه النتائج. لم ينفذ تنظيف أو أرشفة للمشروع، أو نشر أو مزامنة سحابية.

قرار الاعتماد: لا توجد عيوب تقنية مانعة مثبتة، وجميع الاختبارات الآلية المطلوبة ناجحة. الحزمة جاهزة للنشر بعد استكمال اختبار القبول البشري المحدد في القسم 8. لا تعني هذه العبارة تنفيذ النشر أو اكتمال قبول بشري لم يحدث.
'''
(ROOT/'reports/final-review/FINAL-REPORT-AR.txt').write_text(text,'utf8')
(OUT/'ACCEPTANCE-REPORT-AR.txt').write_text(text,'utf8')
entry=f'''## معالجة الاختبارات واعتماد 8.2.14 — 8 ديسمبر 2026

اكتملت معالجة الطرق الـ64: {inventory['categories']['سلوك أو موارد متقاعدة']} لسلوك/موارد متقاعدة، و{inventory['categories']['توقعات تاريخية متجاوزة']} لتوقعات قديمة، و5 لتجهيزات اختبار. استبدلت تغطية 15 طريقة بالعقد الحالي وصححت توقعات/تجهيزات 49، دون skip أو xfail. نجح 1885 تنفيذًا في 147 ملفًا، مع اختباري انحدار لمشغل المجموعة. نجحت مجموعات الفلك 265 والتكامل 551 والأصوات 39 والخدمات 237، لكل من المصدر والحزمة، دون جمع أعدادها المتداخلة.

لم تتغير شيفرة المنتج أو موارده أو حسابات الفجر والعشاء. نجح انحدار DST والمراجع الفلكية. نجحت {native['sessions']} جلسات NVDA عربية/إنجليزية بالإصدارين 2026.1 و2026.3.1 ({native['checks']} تحققًا)، و{keyboard['sessions']} جلسات رسائل مفاتيح Windows ({keyboard['checks']} تحققًا)، و40 مرحلة تثبيت وترقية وإزالة من المرجع التجريبي و8.2.3. هذه اختبارات برمجية داخل NVDA حقيقي، وليست قبولًا بشريًا.

الحزمة: `delivery-local/final-review/awqati-8.2.14.nvda-addon`؛ {audit['bytes']} بايت؛ SHA-256: `{audit['sha256']}`. المرجع السابق محفوظ في المجلد نفسه. اختلاف الحمولة الوحيد تاريخ رأس calendar_converter.mo مع ثبات مدخلاته؛ توجد أيضًا فروق تواريخ ZIP.

القرار الحالي: **جاهز للنشر بعد استكمال اختبار قبول محدد**. تعذر وصول Computer Use إلى سطح الاختبار الخاص؛ بقي تحقق لوحة المفاتيح والنطق البشري بالعربية والإنجليزية وفق `delivery-local/final-review/اختبار-القبول-المتبقي.txt`. لا عيوب تقنية مانعة مثبتة. التقرير: `reports/final-review/FINAL-REPORT-AR.txt`، والجرد والأدلة: `reports/final-review/acceptance`. يحل هذا القرار محل نتيجة الإخفاقات السابقة؛ لا يدعي اكتمال القبول البشري. لم تُمس إعدادات المستخدم، ولم تنشر الحزمة أو يبدأ تنظيف المشروع.

'''
for relative in ('STATUS.md','docs/TASK_LOG.md'):
    path=ROOT/relative
    original=path.read_text('utf8')
    if not original.startswith('## معالجة الاختبارات واعتماد 8.2.14'):
        path.write_text(entry+original,'utf8')
print(json.dumps({k:v for k,v in summary.items() if k not in ('package','sourceSuite')},ensure_ascii=False,indent=2))
