"""Report only observed acceptance evidence; keep physical-input limits explicit."""
from pathlib import Path
import json,hashlib,shutil,wave,csv
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/final-review/interactive-acceptance'
def read(path):return json.loads(path.read_text('utf8'))
audit=read(ROOT/'reports/final-review/package-audit.json');digest=audit['sha256']
records=[]
for version,folder in (('2026.1',OUT),('2026.3.1',OUT/'2026.3.1')):
    for language in ('ar','en'):
        first=read(folder/(language+'-first.json'));restart=read(folder/(language+'-restart.json'))
        for d in (first,restart):
            assert d['passed'] and not d['errorsInLog'] and d['exitCode']==0 and d['packageSHA256']==digest
            assert d['version']==version
        combined=set(first['checks']+restart['checks'])
        checks=[
            ('فتح الإعدادات باختصار NVDA المربوط فعليًا','native NVDA binding openSettings'),
            ('التنقل بالأقسام الستة وTab وShift+Tab والأسهم','Windows Down selects section 5'),
            ('أسماء وأدوار وقيم MSAA ومخرجات قراءة NVDA','NVDA generated value section 5'),
            ('تغيير طريقة الحساب من القائمة الأصلية','UI changed calculation method'),
            ('قبول تحذير الزوايا وإلغاؤه بالأزرار الأصلية','native OK accepts angle warning'),
            ('تغيير زاويتي الفجر والعشاء باستقلال','Windows keys change independent angles'),
            ('الحفظ بزر تطبيق الأصلي','Apply button persists angle'),
            ('إلغاء تعديل غير محفوظ وإبقاء القيم السابقة','Escape cancels changed unsaved angle'),
            ('بقاء الإعدادات والأدوات والصوت بعد إعادة التشغيل','UI alarm sound choice survives restart'),
            ('تقرير المواقيت وإغلاقه واستعادة التركيز','report restores original focus'),
            ('المعلومات الفلكية والتراثية واليومية في خرج NVDA','native close releases daily report'),
            ('ساعة الإيقاف: بدء ولفة وإيقاف مؤقت','native Pause stops stopwatch'),
            ('مؤقت ثانيتين وانتهاء فعلي وإيقاف التنبيه','native Stop acknowledges timer alert'),
            ('مؤقت قابل لإعادة الاستخدام محفوظ بعد إعادة التشغيل','UI reusable timer survives restart'),
            ('خطأ إدخال المنبه من نافذة Windows الأصلية','native validation text exposed through accessibility'),
            ('اختيار تسجيل صوتي من القائمة الأصلية','native sound selection updates alarm draft'),
            ('معاينة تصل إلى WavePlayer وإيقافها من الزر','native Preview sends actual PCM to WavePlayer'),
            ('حفظ المنبه واختياره الصوتي من المحرر','native alarm OK persists selected sound'),
            ('موعد منبه حقيقي ثم إيقافه من الواجهة','native Disable stops the active alarm'),
            ('إضافة مدينتين والتنقل والعودة من نوافذ الأدوات','native Add creates two world-clock city rows'),
        ]
        for title,marker in checks:
            assert marker in combined,(version,language,marker)
            records.append(dict(version=version,language=language,case=title,status='ناجح',evidence=marker))
        messages=[' '.join(row['text']) for row in first['speech']]
        if language=='ar':
            assert any(s.startswith('اليوم') and 'طول النهار' in s for s in messages)
            assert any(s.startswith('اليوم') and 'سهيل' in s for s in messages)
        else:
            assert any(s.startswith('Today') and 'Daylight lasts' in s for s in messages)
            assert any(s.startswith('Today') and 'Suhail year' in s for s in messages)
    assert all(read(folder/'user-state.json').values())
clipboard=read(OUT/'clipboard-functional-evidence.json')
assert clipboard['packageSHA256']==digest
assert 'native clipboard equals complete prayer report' in clipboard['checks']
assert 'native paste reproduces complete prayer report' in clipboard['checks']
records.append(dict(version='2026.1',language='ar',case='نسخ تقرير المواقيت ولصقه ومطابقة النص كاملًا',status='نجاح وظيفي؛ حدث خلل استعادة حافظة موثق',evidence='clipboard-functional-evidence.json'))
assert len(records)==81
samples={}
for language in ('ar','en'):
    d=read(OUT/'speech-samples'/(language+'-first.json'))
    assert d['passed'] and not d['errorsInLog'] and d['packageSHA256']==digest
    path=ROOT/f'delivery-local/final-review/NVDA-sample-{language}.wav'
    with wave.open(str(path)) as audio:
        pcm=audio.readframes(audio.getnframes())
        assert len(pcm)==d['bytes'] and any(pcm)
        samples[language]=dict(path=str(path),seconds=d['seconds'],voice=d['voice'],sha256=hashlib.sha256(path.read_bytes()).hexdigest())
related=read(OUT/'related-source/summary.json');package_checks=read(OUT/'package-checks/summary.json');sounds=read(OUT/'groups/sounds-package.json')
assert related['tests']==76 and not related['failureRecords'] and not related['errorRecords'] and not related['skipped']
assert package_checks['tests']==21 and not package_checks['failureRecords'] and not package_checks['errorRecords']
assert sounds['tests']==39 and sounds['passed'] and sounds['allModulesFromExpectedRuntime']
sessions=[read(folder/(language+'-'+phase+'.json')) for folder in (OUT,OUT/'2026.3.1') for language in ('ar','en') for phase in ('first','restart')]
summary=dict(version='8.2.14',package=audit,interactiveScenarioTypes=21,scenarioExecutions=81,sessions=8,
    detailedChecks=sum(len(d['checks']) for d in sessions),windowsInputActions=sum(len(d['actions']) for d in sessions),
    accessibleObjectSnapshots=sum(len(d['objects']) for d in sessions),humanAccepted=False,published=False,
    fixedProductionDefects=['Missing native MSAA name on Saved personal alarms list'],samples=samples,
    limits=sorted({line for d in sessions for line in d['limitations']}),clipboardIncident=True)
(OUT/'final-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
(OUT/'scenario-matrix.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),'utf8')
with (OUT/'scenario-matrix.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(['الإصدار','اللغة','السيناريو','النتيجة','الدليل'])
    for row in records:writer.writerow([row[k] for k in ('version','language','case','status','evidence')])

report=f'''أوقاتي 8.2.14 — استكمال القبول التفاعلي وتقليل تدخل المستخدم
التاريخ: 8 ديسمبر 2026، بتوقيت الرياض
الحكم الحالي: جاهز للنشر بعد تحقق سمعي قصير والتحقق المحدد من إدخال Escape والنطق التلقائي على سطح اختبار نشط. لم تُنشر الحزمة.

1. ما نفذ بالفعل
نُفذت 21 فئة من السيناريوهات الوظيفية، في 81 تنفيذًا: 20 سيناريو × إصدارَي NVDA × لغتين، مع تحقق نسخ ولصق عربي فعلي واحد. تضمنت 8 جلسات بدء وإعادة تشغيل على NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية، و{summary['detailedChecks']} تحققًا تفصيليًا ناجحًا. لا تجمع هذه الأرقام مع أعداد اختبارات الوحدة لأنها تصف مستويات مختلفة وتتداخل.
سُجل {summary['windowsInputActions']} إجراء إدخال/تفاعل و{summary['accessibleObjectSnapshots']} وصفًا لكائنات الوصول. الإجراءات موثقة بنوعها في JSON: رسائل Windows الفعلية WM_KEYDOWN/UP وWM_CHAR وBM_CLICK وWM_CLOSE، وترجمة اختصارات NVDA عبر Gesture dispatcher. ليست ضغطات مادية أو SendInput عامًا. لم تُكتف باستدعاءات save أو change الداخلية: شُغلت العناصر والنوافذ الأصلية، ثم قرئت الإعدادات والبيانات للتحقق من الأثر.
النتائج لكل سيناريو في scenario-matrix.csv وscenario-matrix.json. ملفات ar/en-first/restart تحت هذا المجلد وتحت 2026.3.1 تحمل البصمة النهائية وتفاصيل كل إجراء وكائن ومخرج نطق.

2. نتائج الوظائف
نجح فتح الإعدادات واختيار الأقسام الستة بأسهم Windows، وTab وShift+Tab، وقراءة الاسم والنوع والحالة والقيمة عبر MSAA. قورنت قيم القوائم بحالة عنصر Windows، وقورنت حالة الاختيار بقيمة مربع التحديد، وقورنت الأسماء والقيم بمقاطع النطق الفعلية المولدة بواسطة NVDA.
نجح تغيير طريقة الحساب إلى ISNA وزاويتي الفجر والعشاء إلى 19 و17، والتحذير بأزراره الأصلية، والحفظ بزر تطبيق، وإلغاء تعديل غير محفوظ، والتحقق بعد إعادة تشغيل NVDA. هذه قيم اختبار وليست توصية حسابية للمستخدم.
نجح فتح تقرير المواقيت ومطابقة النسخ واللصق حرفيًا، مع الحادثة المحددة في القسم 5. لم أكرر الكتابة إلى الحافظة الشخصية بعد اكتشافها. نجحت المعلومات الفلكية والتقويم التراثي ونافذة المعلومات اليومية؛ جرى التحقق من محتوى النطق المحفوظ، لا من وجود النص في الشيفرة فقط.
نجحت معاينة تسجيل صوتي بإرسال PCM إلى WavePlayer الحقيقي وإيقافه من الزر، وحفظ الاختيار في المنبه والتحقق منه بعد إعادة التشغيل. نجح مؤقت حقيقي مدته ثانيتان، وبلوغ الانتهاء وإيقاف التنبيه من الواجهة، وبدء ساعة الإيقاف وتسجيل لفة وإيقافها مؤقتًا وحفظ حالتها. نجح إنشاء منبه من محرره وانتظار موعده الحقيقي حتى دخوله العرض ثم إيقافه بتعطيله من الواجهة. نجحت إضافة مدينتين للساعة العالمية والتنقل بينهما، وإغلاق الأدوات واستعادة التركيز داخل سطح الاختبار.
نجح استخراج نص رسالة الخطأ من نافذة Windows الأصلية وشجرة الوصول، ومنها رسالة الوقت غير الصحيح للمنبه. لم يُعتبر نص gettext وحده دليلًا على ظهورها.

3. العيب المثبت والتصحيح
ظهرت قائمة المنبهات المحفوظة دون اسم على كائن MSAA الأصلي. الاسم الذي أعطي لـwx.ListBox لم يكن يصل إلى NVDA. أضيف استدعاء set_list_name باستخدام الآلية الموجودة أصلًا في الإضافة، دون تغيير الترتيب أو الاختصارات أو الإعدادات أو الحسابات. الملف الإنتاجي المعدل الوحيد: addon/globalPlugins/awqati/nvda_adapter/alarm_dialogs.py، بإضافة الاستيراد والاستدعاء فقط.
تحققت التسمية فعليًا بعد الإصلاح في الإصدارين واللغتين، وسُجل نطق NVDA: «المنبهات الشخصية المحفوظة، قائمة» و«Saved personal alarms, list». احتفظت الأدلة قبل الإصلاح بسبب الإخفاق، ولم تخف النتيجة.
عُدل tests/reviewed_release.py للسماح بهذه الإضافة الدقيقة فقط في التثبيت التاريخي؛ يُزال الاستيراد والاستدعاء المحددان ثم يقارن باقي AST بالمرجع الثابت السابق. لا تحديث آليًا لبصمات المصدر.
نجح 76 اختبارًا مرتبطًا في المصدر، و21 فحصًا للحزمة والبيانات، و39 اختبارًا صوتيًا على الحزمة الجديدة، دون تجاوز. أُعيد البناء والتحقق من ZIP وتجميع 152 وحدة Python ومطابقة المصدر والموارد و1530 مدخل gettext. لم أعد المجموعة الشاملة أو الحسابات الفلكية؛ اختلاف الحمولة عن المرشح السابق محصور في alarm_dialogs.py وتاريخ رأس calendar_converter.mo. الحسابات والبيانات والصوتيات مطابقة بايتًا.

4. ما تعذر تقنيًا وكيف غُطي
أداة Windows Computer Use (@oai/sky) لم تكشف نافذة NVDA على سطح الاختبار الخاص. لم يُبدل سطح المكتب النشط، ولم يستخدم --replace، ولم يوقف NVDA الشخصي. فحوص الملفات الشخصية وعمليات NVDA التي يتابعها المشغل ناجحة في الإصدارين.
رسائل Tab والأسهم عملت على العناصر الأصلية، وعمل Enter في التقرير. أما Escape المصطنع فلم يغلق بعض الحوارات على السطح غير النشط؛ لذلك اختُبرت أزرار إلغاء/إغلاق Windows الأصلية وWM_CLOSE وأثرها في الحفظ والتركيز. لا تُحسب هذه البدائل ضغطات Escape فعلية. تسجل سجلات NVDA أن النافذة الأمامية على سطح الاختبار بقيت 0، وهو قيد يمنع الجزم بوصول الإدخال كما يصل في جلسة نشطة.
النطق المحفوظ لخصائص الكائنات نطق صريح طلبه المشغل من NVDA على كائن MSAA الحقيقي، بالإضافة إلى نطق الأوامر والتنبيهات الفعلي. لا يثبت هذا وحده أن WinEvent للتركيز سيولد النطق التلقائي في كل انتقال على سطح المستخدم النشط.
المطلوب المتبقي بدقة: مرور قصير واحد في بيئة اختبار نشطة يختارها المستخدم أو مختبر مستقل: Tab ثم Shift+Tab مع سماع اسم العنصر، ثم Escape في تحذير الزوايا. النجاح يعني إعلان الاسم/الحالة/القيمة تلقائيًا، إغلاق التحذير بالإلغاء، وعودة التركيز دون حفظ التغيير. لا يلزم تكرار الحفظ أو المنبه أو المؤقت أو النسخ أو المكتبة الصوتية. إذا لم تتوفر بيئة نشطة آمنة، تبقى هذه النقطة غير محسومة؛ لا يُطلب استبدال الجلسة الشخصية لإتمام المهمة.
التحقق السمعي الباقي نحو {samples['ar']['seconds']+samples['en']['seconds']:.1f} ثانية فقط: NVDA-sample-ar.wav وNVDA-sample-en.wav. هما PCM حقيقي من NVDA/eSpeak لعنصري واجهة حقيقيين، مع تفويض النقل إلى WavePlayer الحقيقي. المطلوب الحكم على وضوح النطق والتمييز بين الاسم والنوع والحالة والقيمة. لم أدّع الاستماع البشري أو تعرفًا آليًا موثوقًا على الصوت. برايل مادي غير متاح ولم يختبر؛ لا يلزم اقتناء جهاز لهذا القبول.

5. حادثة الحافظة ومشكلات مشغّل الاختبار
في تشغيل تمهيدي، استبدل اختبار النسخ محتوى الحافظة بتقرير المواقيت، ولم ينفذ أمر الاستعادة لأن NVDA يعمل بدرجة تحسين Python تزيل assert. احتوى المشغل خطأً على أمر الاستعادة داخل assert. هذا خطأ في المشغل؛ لا توجد نسخة يمكنني بها استرجاع محتوى الحافظة الذي سبق تلك التشغيلات. لم تُكتب محتويات الحافظة الشخصية الأصلية إلى التقارير.
استبدلت الشروط المهمة بأوامر وفحوص صريحة، ومحاولة الاستعادة الصريحة عبر OLE كشفت خطأ CloseClipboard Failed. حاولت إنشاء window station منفصلة لعزل الحافظة، فرفض Windows ذلك بخطأ 5، حتى بأقل صلاحيات مطلوبة؛ الدليل في window-station-capability.json. لذلك توقف المشغل عن تكرار أي كتابة للحافظة الشخصية، وسُجل الامتناع في نتائج الجلسات النهائية. بقي الدليل الوظيفي لنجاح النسخ واللصق على البصمة النهائية في clipboard-functional-evidence.json، منفصلًا عن خلل استعادة الحافظة. ليس مطلوبًا من المستخدم إعادة اختبار النسخ.
صححت كذلك اختيار الكائن المركب للمؤقت إلى الحقل التحريري المرتبط بدل زر الزيادة، وأوقفت تنبيه المؤقت من واجهته قبل تجربة معاينة الصوت؛ رفض المعاينة أثناء تنبيه جارٍ كان سلوكًا صحيحًا ظهر في نطق NVDA، ولم يغيّر كود الإضافة لإرضاء المشغل. لم تدخل التشغيلات التمهيدية غير المكتملة في عداد الجلسات النهائية الناجحة.

6. الحزمة الحالية
الإصدار: 8.2.14، بقي الرقم لأن النسخة محلية لم تنشر، والتغيير تصحيح وصول محدود.
المسار: {audit['file']}
الحجم: {audit['bytes']} بايت.
SHA-256: {digest}
الحزمة السابقة ذات البصمة e581a38eba819fe3b1089a2a5f101b094b5cbf99e9b47cb7767708afd9ace01c محفوظة باسم awqati-8.2.14-before-interactive.nvda-addon. المرجع الأقدم محفوظ أيضًا. فحص المصدر والحزمة في reports/final-review/package-audit.json، والفرق المحدد في payload-differences.json.
لم تنشر الحزمة، ولم تنفذ مهمة تنظيف للمشروع. بقي نجاح 1885 تنفيذ الاختبارات السابق سجلًا تاريخيًا، ولا يُعرض باعتباره إعادة اختبار لهذه الحزمة. النتائج الجديدة المحددة أعلاه هي دليل التصحيح الحالي.

الحكم النهائي: جاهز للنشر بعد التحقق السمعي القصير ومرور الإدخال/التركيز المحدد في القسم 4. لا عيوب تقنية مانعة مثبتة بعد التصحيح؛ لا يُعلن اكتمال قبول بشري أو اختبار إدخال نشط لم يُنفذ.
'''
main=ROOT/'reports/final-review/FINAL-REPORT-AR.txt'
if not (OUT/'previous-final-report.txt').exists():shutil.copy2(main,OUT/'previous-final-report.txt')
main.write_text(report,'utf8');(OUT/'INTERACTIVE-REPORT-AR.txt').write_text(report,'utf8')

guide=f'''أوقاتي 8.2.14 — المتبقي للمستخدم فقط

نفذ الوكيل 81 سيناريو وظيفيًا في ثماني جلسات NVDA عربية وإنجليزية، وأصلح اسم قائمة المنبهات، واختبر الحفظ والإلغاء وإعادة التشغيل والنسخ والأصوات والمنبه والمؤقت وساعة الإيقاف والساعة العالمية. لا حاجة لإعادة تلك الخطوات.

1. التحقق السمعي: استمع إلى NVDA-sample-ar.wav وNVDA-sample-en.wav من المجلد نفسه. مدتهما معًا نحو {samples['ar']['seconds']+samples['en']['seconds']:.1f} ثانية. هل الأسماء والأنواع والحالات والقيم مفهومة بوضوح؟ هذه عينات NVDA/eSpeak من عناصر الواجهة الفعلية، وليست قراءة مصطنعة من نص دليل المستخدم.

2. عندما تتوفر بيئة اختبار نشطة آمنة تختارها، يكفي مرور واحد قصير: انتقل بـTab ثم Shift+Tab في إعدادات أوقاتي، وافتح تحذير تخصيص الزوايا ثم اضغط Escape. المطلوب: ينطق NVDA العنصر تلقائيًا، ويلغى التحذير وتعود البؤرة دون حفظ تغيير. تعذرت هذه الطبقة تحديدًا لأن الأداة لا تصل إلى سطح الاختبار الخاص ورسائل Escape المصطنعة لا تطابق إدخال جلسة نشطة. لا يلزم إجراء هذا المرور الآن إذا كان سيستبدل جلستك الشخصية، ولا يلزم تكراره مع كل وظيفة أو إعادة جميع الاختبارات باللغتين.

يكفي إرسال: «العربية واضحة/غير واضحة، الإنجليزية واضحة/غير واضحة»، ونتيجة المرور القصير إذا أتيح. لا تُعتبر هذه البنود ناجحة قبل إجابتك أو تجربة مختبر مستقل. لا اختبار برايل مطلوب إلا إذا توفر جهاز بالفعل.

ملفا Start-Acceptance-NVDA.cmd وReturn-To-Personal-NVDA.cmd القديمان عُطلا؛ لن يستبدلا جلسة NVDA. لا تستخدم خطوات التشغيل المطولة في النسخة السابقة من هذه التعليمات.

تنبيه موثق: اختبار تمهيدي استبدل محتوى الحافظة بتقرير مواقيت ولم يتمكن من استعادة المحتوى الأقدم. توقف أي تكرار لذلك. إعدادات NVDA الشخصية لم تتغير. التفاصيل في تقرير الاعتماد.
'''
(ROOT/'delivery-local/final-review/اختبار-القبول-المتبقي.txt').write_text(guide,'utf8')
backup=OUT/'prior-launchers';backup.mkdir(exist_ok=True)
for name in ('Start-Acceptance-NVDA.cmd','Return-To-Personal-NVDA.cmd'):
    path=ROOT/'delivery-local/final-review'/name
    if not (backup/(name+'.txt')).exists():shutil.copy2(path,backup/(name+'.txt'))
    path.write_bytes(b'@echo off\r\nrem Disabled: this acceptance task never replaces personal NVDA.\r\nexit /b 0\r\n')

entry=f'''## استكمال القبول التفاعلي — 8 ديسمبر 2026

صحح اسم قائمة المنبهات الأصلي عبر MSAA في alarm_dialogs.py. نجحت 8 جلسات NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية وإعادة التشغيل: {summary['detailedChecks']} تحققًا تفصيليًا، و81 تنفيذ سيناريو وظيفي. نجح 76 اختبارًا مرتبطًا و21 فحص حزمة و39 اختبار أصوات؛ لم تعد الحسابات أو المجموعة الشاملة. تقرير القبول الحالي: reports/final-review/FINAL-REPORT-AR.txt وأدلة interactive-acceptance.

الحزمة الحالية {audit['bytes']} بايت؛ SHA-256: `{digest}`. المصدر الحسابي والصوتيات لم تتغير؛ الحزمة السابقة محفوظة. بقي فقط حكم سمعي على عينتين مدتهما نحو 14 ثانية، ومرور قصير لإدخال Escape والنطق التلقائي على سطح اختبار نشط آمن. عُطلت ملفات التشغيل القديمة التي كانت تستعمل --replace.

فحوص الإعدادات والعمليات الشخصية ناجحة. حدثت حادثة حافظة في مشغل تمهيدي بسبب assert المحذوفة في NVDA؛ لا يمكن استرجاع المحتوى الأقدم، وأوقف أي تكرار لكتابة الحافظة. التفصيل الصريح في التقرير. القرار: جاهز للنشر بعد التحقق المحدد؛ لا ادعاء بقبول بشري مكتمل، ولا نشر أو تنظيف.

'''
for relative in ('STATUS.md','docs/TASK_LOG.md'):
    path=ROOT/relative;text=path.read_text('utf8')
    if not text.startswith('## استكمال القبول التفاعلي'):path.write_text(entry+text,'utf8')
print(json.dumps({k:v for k,v in summary.items() if k not in ('limits','samples','package')},ensure_ascii=False,indent=2))
