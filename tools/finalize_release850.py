"""Produce the local release receipt only after every required result is present."""
from pathlib import Path
import hashlib,json,shutil

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/release-8.5.0'

def read(path):return json.loads((OUT/path).read_text('utf8'))

def main():
    package=read('package-verification.json');tests=read('test-summary.json')
    if not tests['passed'] or tests['skipped']:raise AssertionError(tests)
    native=[];lifecycle=[]
    for version in ('2026_1','2026_3_1'):
        for language in ('ar','en'):
            r=read(f'audio-stop/nvda_{version}_{language}.json')
            if not r['passed'] or r['exitCode'] or r['errorsInLog'] or r['packageSHA256']!=package['sha256']:raise AssertionError(r)
            native.append(r)
    for version in ('2026.1','2026.3.1'):
        for language in ('ar','en'):
            for phase in ('install','baseline','upgraded','removed-install','reinstalled'):
                r=read(f'lifecycle-public823/{version}-{language}-{phase}.json')
                if not r['passed'] or r['exitCode'] or r['errorsInLog'] or r['candidateSHA256']!=package['sha256']:raise AssertionError(r)
                lifecycle.append(r)
    states=[read('audio-stop/nvda_user_state.json'),read('lifecycle-public823/user-state.json')]
    if not all(all(s.values()) for s in states):raise AssertionError(states)
    source=Path(package['path'])
    if hashlib.sha256(source.read_bytes()).hexdigest()!=package['sha256']:raise AssertionError('Package changed since validation')
    delivery=ROOT/'delivery-local/final-review';delivery.mkdir(exist_ok=True)
    target=delivery/source.name
    if target.exists() and target.read_bytes()!=source.read_bytes():raise AssertionError('Refusing to overwrite different delivered 8.5.0 package')
    shutil.copy2(source,target)
    checks=sum(len(r['checks']) for r in native)
    lifecycle_checks=sum(len(r['checks']) for r in lifecycle)
    receipt=dict(version='8.5.0',package=str(target),bytes=package['bytes'],sha256=package['sha256'],
                 unitAndPackageTests=tests,audioStopSessions=len(native),audioStopChecks=checks,
                 lifecyclePhases=len(lifecycle),lifecycleChecks=lifecycle_checks,personalStatePreserved=True,
                 runtimeUnchanged=True,published=False,activeDesktopKeyAcceptance=False,humanListening=False)
    (OUT/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n','utf8')
    report=f'''أوقاتي 8.5.0 — تقرير التسليم المحلي
التاريخ: 8 ديسمبر 2026، بتوقيت الرياض.
النتيجة: حزمة موثقة ومتسقة مع المصدر، اجتازت الفحوص المطلوبة المتاحة، وجاهزة للانتقال إلى مرحلة النشر بعد استكمال القبول النهائي المبين أدناه. لم تُنشر الحزمة.

1. الملفات التي حُدثت

- docs/دليل_أوقاتي_العربي_المعتمد.md: المصدر العربي الفعلي.
- docs/awqati_user_guide_en.md: المصدر الإنجليزي الفعلي.
- addon/doc/ar/readme.md وreadme.html، وaddon/doc/en/readme.md وreadme.html: نواتج توليد الدليلين.
- tools/build_release_docs.py: رقم الإصدار في عنوان HTML باللغتين، مع بقاء طريقة توليد الدليل.
- changelog.md: مدخل عربي وإنجليزي للإصدار 8.5.0؛ التاريخ السابق محفوظ بعده.
- buildVars.py: الإصدار الجاري والمستجدات الموجزة التي تدخل البيان.
- addon/locale/ar/LC_MESSAGES/nvda.po وnvda.mo: ترجمة المستجدات الجديدة وتجميعها.
- addon/locale/ar/LC_MESSAGES/calendar_converter.mo: مزامنة الناتج المولد مع الحزمة؛ جميع ترجماته الـ45 مطابقة للسابقة، والفرق في ترويسة تاريخ التوليد فقط.
- sconstruct: إدراج changelog.md ضمن ملفات الحزمة؛ بقية آلية البناء محفوظة.
- README.md وSTATUS.md: تعريف الإصدار الجاري ومسار تقريره، مع حفظ معلومات التنزيل المنشور والسجلات السابقة.
- docs/release/8.5.0-store-submission.md: بيانات جاهزة للمراجعة قبل النشر، بروابط مقترحة موسومة بأنها غير منشورة.
- tests/test_final_help.py وtests/test_manifest_metadata_822.py: توقعات الإصدار والتوثيق الجديد. الملف tests/release850_help_changes.json يحدد الفقرات المستبدلة والمضافة صراحة؛ لا إعادة تثبيت عمياء لبصمات الدليل.
- أدوات هذه المهمة: prepare_release850.py، verify_release850.py، release850_lifecycle.py، release850_lifecycle_probe.py، release850_stop_probe.py، run_release850_stop_checks.py، finalize_release850.py داخل tools. نتائجها محفوظة تحت reports/release-8.5.0.
- البيانان المولدان: build/awqati/manifest.ini وbuild/awqati/locale/ar/manifest.ini؛ مصدر الإصدار buildVars.py وليس تعديل البيان يدويًا.

لم تتغير شيفرة التشغيل أو الحسابات أو الصوتيات أو بياناتها عن الحزمة السابقة ذات البصمة {package['previousPackageSHA256']}. حزمة 8.2.14 السابقة محفوظة في موضعها.

2. موضع فقرة المكتبة الصوتية

العربية: «التنبيهات وساعات الهدوء»، ثم «مكتبة الأصوات والتنبيهات»، بعد التنبيهات المنطوقة والصوتية وقبل تفعيل ساعات الهدوء. أدرج النص العربي المعتمد بفقراته الثلاث حرفيًا، بعنوان فرعي من المستوى الثاني.
الإنجليزية: Alerts and Quiet Hours، ثم Sound and Notification Library، في الموضع المقابل، بترجمة مكافئة للمعاني المطلوبة.
لم يُنشأ قسم رئيسي للمكتبة، ولم تتكرر الفقرة. لا يحتوي الدليل الحالي فهرس روابط داخليًا يستلزم تحديثه. حافظت النسختان على ترتيب متماثل للعناوين والقوائم.

3. موضع أمر إسكات الأذان واسمه ونطاقه

في الدليلين: اختصارات لوحة المفاتيح، ثم الأوامر التي لا تمتلك اختصارات افتراضية. أضيف الأمر إلى القائمة، ثم شرح فرعي «إسكات صوت الأذان — إيقاف الصوت الجاري»، ومقابله Stop current audio — Stop Adhan Playback.
الاسم الفعلي في واجهة NVDA: «إيقاف الصوت الجاري» / Stop current audio، ضمن فئة «أوقاتي» / Awqati.
لا يوجد اختصار افتراضي. يوضح الدليل فتح قائمة NVDA، تفضيلات، إيماءات الإدخال، تحديد الأمر، إضافة اختصار وحفظه وإمكان إزالته.
النطاق المثبت في الشيفرة أوسع من الأذان: أصوات أوقاتي الحالية ومعايناتها، وكذلك TickingAudio المستخدم للتكتكة. لا يستدعي الأمر إيقاف نطق NVDA أو صوت النظام العام، ولا يحفظ تغييرات أو يعطل مجدول التنبيهات. لذلك لم يوصف بأنه خاص بالأذان وحده. يشمل الإيقاف الأصوات الأخرى التابعة لأوقاتي؛ لا يصح الادعاء بأنها مستثناة.

4. مراجعة المواضع الأخرى في الدليل

صححت مواضع التنبيه عند الإقامة والمنبهات والمؤقتات التي حصرت الملفات في WAV، لتشمل MP3 والأصوات المضمنة بحسب السياق. صححت أوصاف اختيار الصوت التي تحدثت عن زر إزالة لم يعد جزءًا من عناصر الاختيار الحالية، إلى القائمة والإضافة والتجربة وإيقاف التجربة. جُمّع شرح تعيين اختصار الإيقاف في موضع الاختصارات لتجنب التكرار. بقيت تعليمات حفظ الملفات المستوردة وإلغاء المسودات وحد الثلاثين ثانية للمؤقت وسلوك الأصوات القديمة محفوظة.
حُولت عناوين ملحق الأصوات التجريبي إلى عناوين استخدام مستقرة؛ لا تزال أرقام الإصدارات التاريخية في سجلها دون استبدال شامل.

5. سجل التغييرات ونطاقه

آخر إصدار منشور رسميًا عند التحقق: 8.2.3، وفق https://github.com/alialomari-coder/Awqati/releases/tag/v8.2.3 . لذلك يغطي المدخل الجديد التطوير اللاحق لذلك الإصدار، لا الفروق منذ 8.2.14 وحدها.
المستجدات: المكتبة الصوتية وتعدد التسجيلات، WAV وMP3، الاختيار والمعاينة والاستيراد والحفظ، أمر الإيقاف، والتنبيه الاختياري المستقل عند الإقامة؛ تخصيص زاويتي الفجر والعشاء؛ إصلاح تقريب التوقيت الصيفي؛ إصلاح تسمية قائمة المنبهات. فُصلت نتائج التحقق والتوثيق عن إصلاحات الشيفرة. نُسبت الاختبارات الفلكية الشاملة إلى المراجعات السابقة ولم يعاد ادعاؤها للحزمة الجديدة.
أضيف ملخص 8.5.0 في صدر قسم سجل التغييرات داخل كل دليل، ومدخلان عربي وإنجليزي متكافئان في changelog.md وفي بيانات البيان الموجزة.
الأدلة: تقارير sound_choices_task2 وsound_choices_retention_fix وpersonal_timer_sound_choices_task3 وsound_final_task4 وsound-unified، وتقرير docs/AWQATI_PRAYER_ANGLES_REPORT.md، وتقارير reports/final-review ومنها FINAL-REPORT-AR.txt وFAJR-ISHA-VERIFICATION-AR.txt. لم تستخدم خطط غير منفذة لإثبات وظيفة.

6. فحص رقم الإصدار والبيانات

الرقم 8.5.0 دون لاحقة تطوير في buildVars.py والبيان النهائي واسم الحزمة والمستجدات والدليلين وعناوين HTML وبيانات المتجر الجديدة واختبارات الإصدار الجاري. الحد الأدنى NVDA 2026.1.0 وآخر إصدار مختبر 2026.3.1 والقناة stable بقيت كما كانت. أسماء الأرشيفات السابقة وأرقام التاريخ لم تتغير.

7. فحص البناء

نجح البناء بواسطة Python المحلي وأداة tools/run_scons.py والمكتبات الموجودة في .build-deps دون تثبيت حزم جديدة. أضيف سجل التغييرات للحزمة. نجاح تجميع {package['pythonModulesCompiled']} وحدة Python من محتوى الحزمة، دون تشغيل المجموعة الشاملة أو إعادة الحسابات الفلكية.
أمر البناء الكامل من PowerShell داخل C:\\Users\\alial\\Awqati:
& '.\\development_baseline\\python-test-runner\\python.exe' tools/run_scons.py

8. فحص سلامة الحزمة

اجتازت الحزمة CRC لملف ZIP؛ عدد الملفات {package['entries']}. تطابقت مجموعة الملفات مع ملفات المصدر والبيانين والموارد القانونية وسجل التغييرات المصرح بإرفاقه. لا ملفات Python مؤقتة أو __pycache__ أو ملفات اختبار مضافة إلى الحزمة. التغيير الإضافي الوحيد في قائمة الملفات قياسًا إلى السابقة هو changelog.md؛ باقي التغييرات في المساعدة والترجمة والبيانين.

9. فحص ملفات المساعدة

نجحت اختبارات مطابقة مصدري Markdown مع HTML والنواتج المرفقة، وسلامة البنية الدلالية والعناوين والقوائم والروابط واتجاه rtl للعربية وltr للإنجليزية. النص العربي المعتمد موجود مرة واحدة. بقيت الفقرات التاريخية الصحيحة محفوظة، مع استثناءات تحريرية محددة حرفيًا في عقد الاختبار.

10. فحص الترجمة

تحقق البناء من اكتمال 1530 رسالة gettext، دون ترجمة مفقودة أو fuzzy في الرسائل المطلوبة. اجتازت البيانات العربية والإنجليزية فحوص البيان، والمستجدات، وتجميع كتالوج محول التقويم المستقل. تطابقت اختيارات الأسماء العربية والإنجليزية وأسماء أمر الإيقاف مع واجهة NVDA الفعلية في الجلسات المعزولة.

11. فحص اتساق المصدر والحزمة

مطابقة بايتية لكل ملف مصدر داخل addon مع نظيره في الحزمة، بما فيها ملفات MO المولدة، وفحص دقيق للملفات الإضافية. لا اختلاف في ملفات globalPlugins التشغيلية أو البيانات أو الصوتيات عن 8.2.14. فرق ملف ترجمة المحول المولد محصور في ترويسة التاريخ مع ثبات جميع الترجمات. التفاصيل في package-verification.json وconverter-catalog-equivalence.json.

12. فحص التثبيت والترقية

نجحت {len(lifecycle)} مرحلة فعلية باستخدام واجهات AddonBundle الرسمية في NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية: تثبيت 8.2.3 في ملف اختبار فارغ، تشغيله ثم الترقية إلى 8.5.0، تشغيل النسخة الجديدة والتحقق من الإعدادات، طلب الإزالة، إعادة التثبيت، ثم التشغيل مجددًا. إجمالي {lifecycle_checks} تحققًا تفصيليًا، دون أخطاء في السجلات. لم يحدث تثبيت في ملف المستخدم الشخصي.
الاختبارات داخل ملفات شخصية مصطنعة وعلى أسطح Windows خاصة لم تصبح نشطة. تحققت بصمات ملفات المستخدم وبقاء عمليات NVDA الشخصية. منعت بيئة العزل الأولية إنشاء سطح Windows بخطأ 5؛ نجح التشغيل المصرح خارج عزل الأوامر مع استمرار العزل بملف شخصي وسطح اختبار خاصين.

13. فحص أمر إسكات صوت الأذان

نجحت {len(native)} جلسات على الإصدارين واللغتين، بإجمالي {checks} تحققًا. فُتحت نافذة إيماءات الإدخال الفعلية، واستُخدم حقل التصفية وشجرة الأوامر للتحقق من الاسم والظهور وعدم وجود تعيين افتراضي. فُعّل زر إضافة الأصلي، وأُرسلت إيماءة اختبار مصطنعة إلى آلية الالتقاط الفعلية، وحُفظ الاختصار من زر موافق. ثم شُغّل تسجيل أذان مضمن عبر WavePlayer الحقيقي، ونُفذ الاختصار عبر InputManager فتوقف التشغيل. نجح إيقاف المعاينة أيضًا، واستمرار نطق NVDA دون استدعاء إلغائه، واستمرار تشغيل لاحق، وثبات ملف الإعدادات. أُعيد فتح النافذة وأزيل التعيين بالزر الأصلي وحُفظت الإزالة؛ عاد الأمر بلا اختصار.
الاختصار التجريبي Control+Shift+F12 كان داخل ملفات الاختبار فقط. لا ضغطات مادية أو قبول سمعي بشري في هذا الفحص. نطاق التكتكة والأصوات الخارجية تحقق أيضًا بمراجعة الاستدعاءات الفعلية في AudioService.stop_current_audio؛ لم يدع الاختبار تشغيل جميع أنواع الصوت بالتزامن أو قياس أصوات برامج خارجية.

14. نتائج الاختبارات وحدود نسبتها

نجح {tests['tests']} اختبارًا موجّهًا للمصدر والبيانات والمساعدة والترجمة والنقل الصوتي ومراجعة الحزمة، بلا إخفاق أو خطأ أو تجاوز. الجلسات الأصلية ومراحل دورة التثبيت مقاييس منفصلة ولا تجمع مع عدد الاختبارات باعتبارها اختبارات وحدة.
نتيجة 1885 تنفيذًا من المراجعة السابقة بقيت مرجعًا تاريخيًا ولم تُنسب إلى إعادة اختبار هذا الإصدار. إخفاقا مشغل التوثيق الأوليان وتوقع الترتيب بعد تغيير عنوان مكرر صُححا في الاختبار؛ لا تغيير في شيفرة التشغيل. واحتفظت نتائج المشغل الصوتي قبل تصحيح قراءة جذر الشجرة الافتراضي في audio-stop/attempts. لم يُعدّل المنتج لإرضاء مشغلات الاختبار.
يمكن إعادة الفحوص الموجهة بالأمر:
& '.\\development_baseline\\python-test-runner\\python.exe' tools/verify_release850.py
عند إعادة البناء تتولد ملفات MO من جديد، وقد يتغير تاريخ ترويسة المحول؛ للمطابقة البايتية يجب مزامنة ملفات MO المولدة من build/awqati/locale/ar/LC_MESSAGES إلى موضعها المقابل في addon قبل فحص الاتساق. لا تغير ذلك أثناء اختبار حزمة مثبتة ذات بصمة مسجلة.

15. الحزمة النهائية

المسار: {target}
الحجم: {package['bytes']} بايت، نحو {package['bytes']/1024/1024:.2f} MiB.
SHA-256:
{package['sha256']}

نسخة مطابقة موجودة في dist. حُفظ ملف بصمة مستقل باسم awqati-8.5.0.nvda-addon.sha256.txt بجانب الحزمة. لم تستبدل حزمة 8.2.14 أو أي أرشيف سابق.

16. التثبيت والقبول النهائي المتبقي

عند اعتماد الاختبار أو التثبيت: افتح ملف awqati-8.5.0.nvda-addon باستخدام Enter، واتبع تأكيد NVDA ثم أعد تشغيله. لا يحتاج المستخدم Python. التحديث يثبت فوق الإضافة السابقة؛ لا تزلها أولًا. التعطيل والإزالة من متجر إضافات NVDA، قائمة الإضافات المثبتة، أوقاتي، ثم الإجراء المناسب.
لم يُستكمل في هذه المهمة القبول البشري المحدود السابق: سماع وضوح نطق أسماء العناصر وحالتها وقيمتها بالعربية والإنجليزية، وتجربة Tab ثم Shift+Tab ثم Escape في تحذير الزوايا على بيئة اختبار نشطة آمنة، مع التأكد من عودة التركيز وعدم حفظ التغيير الملغى. عينتا النطق السابقتان في delivery-local/final-review/NVDA-sample-ar.wav وNVDA-sample-en.wav هما دليل تاريخي على شيفرة التشغيل المطابقة، وليستا تسجيلًا جديدًا لهذه الحزمة.
للتحقق المادي الإضافي من الاختصار عند القبول: في ملف NVDA تجريبي افتح تفضيلات، إيماءات الإدخال، وابحث عن «إيقاف الصوت الجاري»، وأضف مفتاحًا مناسبًا. شغّل معاينة أذان من إعدادات الصلاة ثم اضغطه؛ ينبغي توقف الصوت وبقاء النطق. أزل التعيين التجريبي بعد الانتهاء. هذا يكمل جانب الإدخال المادي الذي لا تثبته الإيماءات المصطنعة.
لم يُختبر برايل مادي. لا يتطلب إغلاق إعداد الحزمة اقتناء جهاز. لا نشر أو تنظيف أو مزامنة Google Drive أو تغيير إعدادات المستخدم ضمن هذه المهمة.
'''
    (OUT/'DELIVERY-AR.txt').write_text(report,'utf8')
    shutil.copy2(OUT/'DELIVERY-AR.txt',delivery/'awqati-8.5.0-delivery-ar.txt')
    (delivery/(target.name+'.sha256.txt')).write_text(package['sha256']+'  '+target.name+'\n','ascii')
    print(json.dumps(receipt,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
