"""Assemble the review handoff only after all frozen-package checks pass."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery-local/final-menu-8.2.3'
EVIDENCE=ROOT/'reports/menu-final'
def main():
    OUT.mkdir(exist_ok=True)
    summary=json.loads((EVIDENCE/'final.json').read_text('utf8'))
    assert summary['passed'] and not summary['failures'] and not summary['errors'] and not summary['skipped']
    audit=json.loads((EVIDENCE/'package-verification.json').read_text('utf8'))
    native=[]
    for name in ('2026.1-ar','2026.1-en','installed-ar','installed-en'):
        result=json.loads((EVIDENCE/'native-final'/(name+'.json')).read_text('utf8'))
        assert result['passed'] and not result['errorsInLog'] and result['exitCode']==0
        native.append(dict(version=result['version'],language=result['language'],checks=len(result['checks'])))
    preservation=json.loads((EVIDENCE/'native-final/preservation.json').read_text('utf8'))
    assert all(preservation.values())
    package=ROOT/'dist/awqati-8.2.3.nvda-addon'
    assert hashlib.sha256(package.read_bytes()).hexdigest()==audit['sha256']
    shutil.copyfile(package,OUT/package.name)
    shutil.copyfile(ROOT/'dist'/(package.name+'.sha256'),OUT/(package.name+'.sha256'))
    report=f'''تقرير تسليم أوقاتي 8.2.3 — حزمة مرشحة للمراجعة والقبول
التاريخ: 22 نوفمبر 2026، بتوقيت الرياض.

النتيجة
اكتمل التنظيم المطلوب، ونجحت الاختبارات الآلية والتكاملية المبينة أدناه.
لم تُثبّت الحزمة في ملف المستخدم، ولم تُنشر في GitHub Releases أو متجر NVDA.
رقم الحزمة 8.2.3 وفق سياسة أرقام الإصدارات الثلاثية؛ هو مرشح الإصدار المستقر حتى قبول المالك.
التوافق المعلن: من NVDA 2026.1.0 إلى آخر إصدار مختبر 2026.3.1، بالقناة stable.

1. أساس العمل والمحافظة على الوظائف
الأساس الفعلي: awqati-8.2.3-dev20261122.6.nvda-addon.
بصمة الأساس: 6cac8e02122bb4069753778e578c96665b03b4155739fb539940971cf5981780.
تحتوي الحزمة على 1648 ملفًا؛ 1636 ملفًا مطابقة بايتًا للأساس، و12 ملفًا تغيّرت.
التغيير البرمجي محصور في ثلاثة ملفات: clock_tools_menu.py وplugin.py وon_this_day_presentation.py.
جميع أوامر script_ البالغ عددها 55 مطابقة للأساس بشيفرتها ومعلومات اختصاراتها؛ يوجد 34 اختصارًا افتراضيًا فريدًا.
لم تتغير ملفات المنبهات أو أدوات الساعة أو حسابات المواقيت والتقاويم والفلك والتراث أو إعدادات المستخدم أو تقارير الطقس وخدماتها.
أعيد تجميع ترجمة محوّل التاريخ؛ تغير ملف MO الثنائي لكن جميع ترجماته مطابقة دلاليًا للأساس.

2. تنظيم القائمة النهائي
مواقيت اليوم: النافذة الحالية بمحتواها نفسه.
أدوات الساعة: المنبهات، المؤقتات، ساعة الإيقاف، الساعة العالمية؛ النوافذ والإعدادات المستقلة الحالية.
محوّل التاريخ: المحوّل الأساسي الحالي، ومنه التحويل المتقدم.
معلومات اليوم: التقرير اليومي الموحد الحالي، مع احترام خيارات التضمين دون تغيير الحسابات.
حدث في مثل هذا اليوم: الأحداث، المواليد، الوفيات، الأعياد والمناسبات. تفتح القائمة صفحات HTML الحالية مباشرة، دون تغيير إعداد العرض أو سلوك الاختصار متعدد الضغطات.
الطقس: الحالة الجوية الحالية، توقعات اليوم، توقعات الأيام القادمة فقط. تعرض التقارير الحالية المنسقة في أسطر قابلة للتحديد والنسخ.
عرض اتجاه القبلة: وظيفة العرض والنطق الحالية دون نافذة جديدة.
لم يُعَد تحديث الطقس أو التقرير القديم إلى القائمة. بقي زر التحديث بالإعدادات والأمر القابل لتخصيص اختصار، وكذلك وظائف الضبط والصيانة.

3. إدارة القائمة والنطق والأخطاء
تُنشأ القائمة من مالك مستقل عن خدمة الطقس. جميع عناصرها موجودة حتى عند فشل أمر خدمة معينة.
تُنفذ الأوامر بعد مغادرة معالج اختيار القائمة بتأجيل 150 مللي ثانية مطابق لتأجيل .6 المعتمد.
لا توجد محاكاة ضغطات أو تعطيل لأحداث التركيز أو رفع عام لأولوية النطق.
تُلغى الأوامر المعلقة عند الإنهاء، ويُزال المالك القديم عند استبداله لمنع تكرار القائمة.
تعرض أخطاء الأمر رسالة مفهومة مع إبقاء بقية القائمة قابلة للاستخدام. أضيف عزل فشل تهيئة خدمة حدث في مثل هذا اليوم.

4. نتائج الاختبارات
المجموعة الشاملة: {summary['tests']} اختبارًا؛ صفر إخفاقات، صفر أخطاء، صفر اختبارات متجاوزة.
اختبارات التكامل الفعلية، على أسطح مكتب Windows خاصة وملفات NVDA تجريبية:
'''
    for row in native:
        report+=f"NVDA {row['version']}، اللغة {row['language']}: نجح {row['checks']} تحققًا؛ خروج طبيعي وسجل بلا أخطاء ERROR.\n"
    report+='''تشمل اختبارات التكامل: الأوامر الأصلية في قوائم wx، تأجيل فتح النوافذ، التقارير الحالية، تركيز النص، Tab إلى الإغلاق، العودة إلى عنصر الفتح، المحوّل الأساسي وإغلاقه، توليد صفحات أقسام الأحداث الأربعة في وضعي الإعداد، رسائل الطقس المعطل، تقارير الطقس الناجحة من بيانات محلية، تركيزها وأسطرها وزر النسخ، وتأجيل نطق القبلة.
وتشمل: فتح أدوات الساعة الأربع باختصاراتها وقوائمها، التنقل الأمامي والخلفي، حفظ منبه ومؤقت ومدينة وتفضيلات ساعة الإيقاف، استمرار المؤقت والساعة بعد إغلاق نوافذهما، وفك النوافذ المتداخلة عند الإنهاء وإعادة إنشاء الإضافة دون تكرار مع استرجاع البيانات.
اجتاز الفحص كذلك سلامة ZIP ومسارات ملفاته وترجمة 1511 رسالة gettext وعدم وجود ملفات مفاتيح أو ذاكرة Python المؤقتة في الحزمة وتجميع جميع ملفات Python وفحص المسافات git diff --check.
أكد فحص الحماية بقاء إعدادات المستخدم وعمليات NVDA الأصلية دون تغيير، وعدم تبديل سطح المكتب النشط، وعدم تغير الحزمة المجمدة أثناء الاختبار النهائي.

5. إخفاقات الفحص السابقة وكيف عولجت
احتُفظ بالسجلات السابقة كاملة ضمن أدلة الفحص، ولم تُحوّل الاختبارات الفاشلة إلى اختبارات متجاوزة.
كانت المحاولة الأولى غير المكتملة تستخدم مكتبة unittest مختصرة من NVDA؛ أصلح مسار المكتبات في مشغل الاختبارات، دون تعديل المنتج لهذا السبب.
أظهرت الجولة الموسعة الأولى 49 إخفاقًا وخطأ واحدًا، في ظل مراجع قديمة ومقارنة شيفرة متغيرة بحزمة .6. ثم أظهرت الجولة التالية 11 إخفاقًا وخطأ واحدًا.
حُدثت مراجع عدد الأوامر والاختصارات لتشمل فتح الساعة العالمية وتحديث الطقس المعتمدين سابقًا، وأزيل توقع وجود عنصر تحديث الطقس المحذوف من القائمة مع إبقاء اختبار تحديث الإعدادات والاختصار.
ثُبتت اختبارات نطاق .4 إلى .5 و.5 إلى .6 على حزمها التاريخية، وأضيف عقد صارم مستقل يقارن الإصدار الجديد بـ.6 ويحمي بقية الملفات والاختصارات.
حُدث مرجع إعدادات الساعة المضمنة إلى بصمة .6 المعتمدة، دون تعديل ملف الإعدادات نفسه.
اختبار المساعدة ما زال يتحقق من بقاء جميع فقرات الدليل المعتمد بنصها وترتيبها؛ يسمح فقط بإضافات القائمة الجديدة واختصار الساعة العالمية وسجل الإصدار.
نجحت أربع تجارب تكامل سابقة، لكن فحص تجميد الحزمة رفض جولتها لأن إعادة بناء نهائية تزامنت معها. احتُفظ بالدليل، ثم أعيدت الاختبارات الأربعة على الحزمة المجمدة فنجحت جميعها مع فحص الحماية.

6. حدود الأدلة والقبول العملي المتبقي
لم يُجرَ استماع بشري للنطق أو اختبار برايل، ولم تُفتح القائمة المنبثقة الفعلية في جلسة المستخدم بلوحة مفاتيحه. الاختبارات تستخدم أحداث أوامر wx ونوافذ NVDA حقيقية في سطح مكتب خاص، وليست شهادة قبول سمعي.
وُلّدت صفحات الأحداث بالمولد الأصلي من لقطات مصدر محفوظة؛ اعتُرض إطلاق المتصفح للحفاظ على عزل الاختبار. لذلك تبقى قراءة الصفحة في متصفح المستخدم والعودة منه للاختبار العملي.
اختبارات الطقس الناجح استخدمت بيانات محلية ومحلل الإنتاج؛ لم تُختبر شبكة الطقس وويكيبيديا مباشرة في هذه المهمة. لم تتغير خدمات الشبكة عن .6.
لا يوجد خلل برمجي متبقٍ معروف من الاختبارات المنفذة. الموافقة على النطق والتركيز الفعليين في جلستك لازمة قبل النشر.

7. طريقة التجربة عند رغبتك
أ. لا توجد حاجة إلى Python لاستخدام الحزمة. افتح ملف awqati-8.2.3.nvda-addon يدويًا مع تشغيل NVDA، واقبل التحديث ثم أعد تشغيل NVDA. لم أنفذ ذلك نيابة عنك.
ب. افتح NVDA+N، ثم أدوات ثم أوقاتي. اقرأ العناصر بالأسهم وتحقق من الترتيب السابق ومن وجود سبعة عناصر فقط. ادخل كل فرع بالسهم الأيمن، وافتح العنصر بـEnter.
ج. افتح مواقيت اليوم ثم معلومات اليوم. تنقّل بالأسهم في النص وTab بين العناصر، ثم Escape؛ تحقق من عودة التركيز وعدم انقطاع النطق المطلوب.
د. افتح أدوات الساعة الأربع واحدة بعد الأخرى؛ جرّب إعداداتك المعتمدة وإغلاق كل نافذة. اختصار فتح الساعة العالمية NVDA+Alt+O؛ وبقية الاختصارات كما في المساعدة.
هـ. افتح محوّل التاريخ، ثم التحويل المتقدم منه، وأغلق النوافذ بـEscape دون تغيير إعداداتك.
و. من إعدادات التاريخ اختر العرض الصوتي، ثم افتح أقسام حدث في مثل هذا اليوم الأربعة من القائمة وتحقق من فتح صفحاتها. اختبر الاختصار NVDA+Windows+F12 بضغطة وضغطتين وثلاث وأربع، ثم كرر بعد اختيار صفحات الويب. استخدم Alt+السهم الأيسر للعودة في المتصفح أو Ctrl+W لإغلاق علامة تبويبه.
ز. عند تفعيل الطقس وموقعك، افتح التقارير الثلاثة؛ اقرأ الأسطر وحدد نصًا وانسخه، وجرّب زر النسخ ثم الإغلاق. اختبر NVDA+W بضغطة وضغطتين وثلاث. زر تحديث الآن باقٍ في إعدادات الطقس؛ ويمكن تخصيص اختصار لأمر التحديث من تخصيص اختصارات NVDA.
ح. اختر عرض اتجاه القبلة وتحقق من اكتمال النطق. اختبر أيضًا حالة تعطيل الطقس أو انقطاع الشبكة، ثم افتح خدمة أخرى للتأكد من بقائها متاحة.
ط. أعد تحميل الإضافات بواسطة NVDA+Control+F3، أو أعد تشغيل NVDA؛ تحقق من وجود قائمة واحدة وبقاء الإعدادات والمنبهات والمؤقتات والمدن. هذا إجراء تجريه يدويًا في الوقت المناسب لك.
ي. كرر التجربة بالعربية والإنجليزية وعلى نسختي NVDA إن كانتا متاحتين لك. لتعطيل الحزمة أو حذفها، استخدم إجراء أوقاتي في قائمة الإضافات المثبتة في متجر إضافات NVDA، ثم أعد التشغيل. للتحديث لاحقًا تثبت الحزمة المعتمدة فوقها دون حذف بياناتك.

8. الملفات المهمة وإعادة الاختبار
المنتج: addon/globalPlugins/awqati/nvda_adapter/clock_tools_menu.py وplugin.py، وapplication/on_this_day_presentation.py.
الإصدار والترجمة: buildVars.py وaddon/locale/ar/LC_MESSAGES/nvda.po وnvda.mo.
المساعدة: docs/دليل_أوقاتي_العربي_المعتمد.md وdocs/awqati_user_guide_en.md، وملفات readme.md وreadme.html في addon/doc/ar وaddon/doc/en، مع tools/build_release_docs.py وREADME.md وchangelog.md.
الاختبارات: tests/test_final_menu.py، وتحديث المراجع في test_final_help وtest_manifest_metadata_822 وtest_weather_menu_822 وtest_weather_menu_fallback وtest_alarm_weather_fix وtest_task51_contract وtest_corrective_followup وtest_command_cleanup وtest_lunar_horizon وtest_lunar_transit وtime_tools_history وweather_history.
أدلة النجاح: reports/menu-final/final.json وfinal.log وpackage-verification.json، وnative-final/*.json و*.log.
أوامر PowerShell جاهزة من مجلد المشروع:
$env:AWQATI_TEST_PACKAGE='C:\\Users\\alial\\Awqati\\dist\\awqati-8.2.3.nvda-addon'
& 'C:\\Users\\alial\\Awqati\\development_baseline\\python-test-runner\\python.exe' 'C:\\Users\\alial\\Awqati\\tools\\run_final_menu_tests.py' 'review'
& 'C:\\Users\\alial\\Awqati\\development_baseline\\python-test-runner\\python.exe' 'C:\\Users\\alial\\Awqati\\tools\\verify_final_menu_package.py'
إعادة البناء تستخدم tools/run_scons.py بالمفسر نفسه. أدوات prepare وdocument وupdate ذات أسماء final_menu هي سجلات إجراءات الإعداد لمرة واحدة؛ لا يلزم تشغيلها للاستخدام أو الفحص.

9. التسليم
'''
    report+=f"اسم الحزمة: {package.name}\nالحجم: {audit['bytes']} بايت.\nSHA-256: {audit['sha256']}\n"
    report+='''رابط الحزمة على Google Drive:
https://drive.google.com/file/d/14JgpYzt8CrErH_fJSjCCJMvftKQ5Od6Q/view?usp=drivesdk
تحقق الرفع: تمت قراءة الاسم والحجم والمجلد والصلاحيات بعد الرفع؛ المجلد خاص ويملكه الحساب المتصل. البصمة أعلاه محسوبة محليًا على الحزمة المسلّمة.
توقف العمل عند تسليم المرشح. لا تثبيت في حسابك ولا نشر قبل قبولك النهائي.
'''
    (OUT/'AWQATI_8.2.3_REVIEW_REPORT_AR.txt').write_text(report,'utf-8-sig')
    english=f'''Awqati 8.2.3 review candidate — 22 November 2026 (Riyadh)

Based on exact 8.2.3-dev20261122.6, SHA-256 {audit['baselineSHA256']}.
Final package SHA-256: {audit['sha256']}.
{summary['tests']} automated tests passed; zero failures, errors or skips.
Four real isolated NVDA integrations passed: 2026.1 ar/en and 2026.3.1 ar/en, 152 assertions each, no ERROR log records.
The final preservation check confirms unchanged personal settings, surviving owner processes, no desktop switch and an unchanged frozen candidate.

Menu: Today's prayer times; Clock Tools (Alarms, Timers, Stopwatch, World clock); Date converter; Daily information; On This Day (Events, Births, Deaths, Holidays and observances); Weather (Current weather, Today's forecast, Coming days forecast); Show Qibla direction.
Uses the existing windows, service controllers, HTML writer and report formatters. Direct On This Day menu actions force HTML without modifying settings or shortcut presses. Menu dispatch retains the accepted 150ms delay and cancels on shutdown; replacing a stale menu owner prevents duplication. Weather initialization failure cannot own or remove the main menu; individual command failures report a localized error. The On This Day startup is also guarded.

All 55 script methods and their gesture metadata are AST-identical to .6, with 34 unique defaults. All calculations, stored data schemas, alarms, clock tool internals and weather service/formatter code are byte-identical. Of 1648 package entries, 1636 remain byte-identical. The changed converter MO retains identical translations; other changed entries are menu integration, bilingual help, translation and manifest metadata.
Updated historical test expectations for the accepted world clock gesture, manual weather refresh command, three-item weather menu, extracted clock settings and new release metadata. Historical .4/.5/.6 scope tests still target their immutable artifacts; a new contract strictly protects the current candidate against .6. Every original approved guide paragraph remains verbatim and in order.

Limitations: no human listening or braille acceptance; no keyboard-driven foreground system popup in the owner's session. Native tests dispatch real wx menu command events on private desktops. Browser launching was intercepted while the original HTML writer produced all pages. Weather success used local provider fixtures rather than live network. The final package has not been installed in the owner's profile or published. Practical owner acceptance is required before GitHub Releases or NVDA Store publication.

The Arabic companion report contains complete accessible installation, keyboard acceptance, disable/update/removal instructions, modified-file inventory, initial-failure audit and test commands. Both bundled guides document the complete menu and all existing shortcuts.
'''
    (OUT/'AWQATI_8.2.3_REVIEW_REPORT_EN.txt').write_text(english,'utf8')
    with zipfile.ZipFile(OUT/'awqati-8.2.3-test-evidence.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(EVIDENCE.rglob('*')):
            if path.is_file():archive.write(path,'reports/menu-final/'+path.relative_to(EVIDENCE).as_posix())
        for name in ('tests/test_final_menu.py','tools/run_final_menu_tests.py','tools/run_final_menu_native.py','tools/final_menu_nvda_probe.py','tools/verify_final_menu_package.py'):
            archive.write(ROOT/name,name)
    receipt=dict(audit,native=native,unitTests=summary['tests'],preservation=preservation,
        artifacts={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in OUT.iterdir() if p.is_file() and p.name!='delivery.json'})
    (OUT/'delivery.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),'utf8')
    print(json.dumps(dict(directory=str(OUT),tests=summary['tests'],native=native,sha256=audit['sha256']),ensure_ascii=True))
if __name__=='__main__':main()
