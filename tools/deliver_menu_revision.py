"""Freeze the limited revision with explicit automated/browser test boundaries."""
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'reports/menu-revision'
OUT=ROOT/'delivery-local/8.2.3-updated-candidate'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for ext in ('json','log'):
        shutil.copyfile(ROOT/f'reports/menu-final/menu-revision.{ext}',EVIDENCE/f'regression.{ext}')
    summary=json.loads((EVIDENCE/'regression.json').read_text('utf8'))
    assert summary['passed'] and not any(summary[k] for k in ('failures','errors','skipped'))
    audit=json.loads((EVIDENCE/'package-verification.json').read_text('utf8'))
    native=[]
    for label,version in (('2026.1','2026.1'),('installed','2026.3.1')):
        for language in ('ar','en'):
            result=json.loads((EVIDENCE/f'native/{label}-{language}.json').read_text('utf8'))
            assert result['passed'] and not result['errorsInLog'] and result['exitCode']==0
            assert result['version']==version and result['language']==language
            native.append(dict(version=version,language=language,checks=len(result['checks'])))
    for label in ('native','browser'):
        assert all(json.loads((EVIDENCE/f'{label}/preservation.json').read_text('utf8')).values())
    assert not json.loads((EVIDENCE/'browser/cleanup.json').read_text('utf8'))['remaining']
    package=ROOT/'dist/awqati-8.2.3.nvda-addon'
    assert hashlib.sha256(package.read_bytes()).hexdigest()==audit['sha256']
    shutil.copyfile(package,OUT/package.name)
    shutil.copyfile(package.with_name(package.name+'.sha256'),OUT/(package.name+'.sha256'))
    investigation=(EVIDENCE/'page-reading-investigation.txt').read_text('utf8')
    report=f'''أوقاتي 8.2.3 — المرشح المحدث بعد الاختبار البشري
التاريخ: 22 نوفمبر 2026، بتوقيت الرياض.
الحالة: مرشح للمراجعة والقبول، وليس إصدارًا منشورًا.

1. الأساس والنطاق
الأساس هو حزمة 8.2.3 المرشحة السابقة نفسها، وليس إصدار التطوير .6.
بصمة الأساس: {audit['baselineSHA256']}
الحزمة الجديدة: {package.name}
الحجم: {audit['bytes']} بايت.
SHA-256: {audit['sha256']}
رقم الإصدار الداخلي بقي 8.2.3، والتوافق المعلن 2026.1.0 إلى 2026.3.1.
تم إنشاء الحزمة من أرشيف الأساس مع استبدال الملفات الخمسة المقصودة فقط.
حُفظ المرشح السابق دون استبداله في مجلد التسليم السابق أو Google Drive.

2. التعديل المنفذ
حذف سطر إضافة «عرض اتجاه القبلة» من القائمة فقط. لم يتغير ملف plugin.py أو
أي اختصار أو حساب أو زر إعدادات. أُبقيت ترجمة زر القبلة واختصار NVDA+G
بسلوك ضغطاته المتعددة. الضغط مرتين ما زال يطلب اتجاه القبلة.
القائمة أصبحت بستة عناصر بالترتيب:
مواقيت اليوم؛ أدوات الساعة؛ محوّل التاريخ؛ معلومات اليوم؛ حدث في مثل هذا اليوم؛ الطقس.
القوائم الفرعية الثلاث كما كانت: أدوات الساعة (4)، حدث في مثل هذا اليوم (4)، والطقس (3).
تم تصحيح وصف القائمة في المساعدة العربية والإنجليزية، مع بيان طرق القبلة الباقية.

3. الملفات المتغيرة في الحزمة
globalPlugins/awqati/nvda_adapter/clock_tools_menu.py: حذف إضافة عنصر القبلة فقط.
doc/ar/readme.md وdoc/ar/readme.html: تصحيح وصف القائمة وإبقاء توثيق القبلة.
doc/en/readme.md وdoc/en/readme.html: التغيير نفسه بالإنجليزية.
عدد ملفات الحزمة {audit['entries']}؛ عدد الملفات المطابقة بايتًا للأساس {audit['unchangedEntries']}.
جميع ملفات المنبهات وأدوات الساعة والمواقيت والطقس والحسابات والبيانات والترجمة
وطرق توليد صفحات الأحداث وفتحها مطابقة للأساس. لم تتغير مخططات حفظ البيانات.

4. الاختبارات الناجحة
نجحت مجموعة الانحدار الكاملة: {summary['tests']} اختبارًا، بلا فشل أو أخطاء أو تخطٍّ.
نجحت الاختبارات الآلية الفعلية داخل NVDA على التركيبات التالية:
'''
    for item in native:
        report+=f"NVDA {item['version']}، اللغة {item['language']}: {item['checks']} تحققًا، بلا ERROR في السجل.\n"
    report+='''تشمل سلامة القائمة، التوجيه الأصلي للأوامر، استقلال النوافذ، الاختصارات،
عمل أمر القبلة وزره الحقيقي في الإعدادات، فتح التقارير، إعادة التحميل وإغلاق النوافذ.
اختبارات الأقسام الأربعة: الأحداث والمواليد والوفيات والأعياد والمناسبات، بكلتا
اللغتين وفي وضعي إعداد العرض. استخدم الاختبار مولد HTML الأصلي، واستبدل
إطلاق المتصفح بتسجيل المسار فقط؛ هذه ليست شهادة فتح فعلي في المتصفح.
تحققت سلامة ZIP وتطابق قائمة الملفات وتجميع جميع ملفات Python في الأرشيف.
حزمة الاختبارات بقيت ثابتة خلال اختبارات NVDA. الإعدادات الشخصية وعمليات NVDA
الأصلية محفوظة، ولم يتحول سطح مكتب المالك إلى سطح الاختبار.

5. حدود الفحص وقرار تحسين بداية القراءة
لم يُعتمد تعديل لموضع القراءة؛ استُخدم الخيار الاحتياطي المصرح به من المالك.
محاولة اختبار Edge الحقيقي في البيئات المعزولة الأربع انتهت بمهلة انتظار
تركيز مستند التصفح الأول. لم تنجح هذه المحاولة ولم تثبت موضع القراءة أو النطق.
السجلات محفوظة محليًا في reports/menu-revision/browser؛ وليست ضمن الاختبارات الناجحة أعلاه.
لا توجد موافقة سمعية أو برايلية بشرية جديدة. تفاصيل الفحص والأسباب والمصادر:

'''+investigation+'''

6. طريقة التشغيل والقبول اليدوي عند رغبة المالك
لم تُثبت الحزمة تلقائيًا في ملف المستخدم. للتثبيت اليدوي بعد قرارك:
نزّل ملف nvda-addon ثم افتحه من مستكشف الملفات بضغط Enter، واتبع حوار NVDA
لتحديث أوقاتي ثم أعد تشغيل NVDA. لا يلزم حذف الإعدادات القديمة.
للتعطيل أو الحذف: افتح NVDA+N، ثم أدوات، ثم متجر الإضافات، واعثر على أوقاتي
ضمن الإضافات المثبتة، واختر تعطيل أو إزالة من إجراءاتها ثم أعد تشغيل NVDA.

اختبار يدوي مقترح بالعربية والإنجليزية وعلى نسختي NVDA:
أ. افتح NVDA+N ثم أدوات ثم أوقاتي. تنقل بالأسهم وتحقق من العناصر الستة
   بالترتيب المذكور والقوائم الفرعية الثلاث، وعدم وجود عنصر القبلة.
ب. اضغط NVDA+G مرتين متتاليتين وتحقق من اكتمال نطق اتجاه القبلة. افتح إعدادات
   أوقاتي واختبر زر «عرض اتجاه القبلة»، ثم أغلق الإعدادات دون تغييرها.
ج. من قائمة «حدث في مثل هذا اليوم»، افتح الأقسام الأربعة واحدًا بعد الآخر.
   تحقق من العنوان والمحتوى والروابط. Ctrl+W يغلق تبويب الصفحة. دوّن أول
   عبارة تُقرأ تلقائيًا؛ بقاء مشكلة موضع البداية معروف ولم يُدّعَ إصلاحه.
د. اختبر NVDA+Windows+F12 بضغطة وضغطتين وثلاث وأربع وفق إعداد العرض
   المعتاد، ثم اختصاراتك المعتادة للمواقيت والطقس وأدوات الساعة.
لا تعتمد خطوات القبول على اللون أو موضع عنصر بصري.

7. ملفات المصدر وأوامر إعادة الفحص
المصدر الوظيفي: addon/globalPlugins/awqati/nvda_adapter/clock_tools_menu.py.
مصدر المساعدة: docs/دليل_أوقاتي_العربي_المعتمد.md وdocs/awqati_user_guide_en.md.
اختبارات محدثة: tests/test_final_menu.py وtests/test_final_help.py.
أدوات البناء والتحقق: tools/build_menu_revision.py وtools/deliver_menu_revision.py.
التكامل المعزول: tools/run_menu_revision_native.py وtools/menu_revision_nvda_probe.py.
محاولة المتصفح وحدودها: tools/run_menu_revision_browser.py وtools/menu_revision_browser_probe.py.
تنظيف المتصفح التجريبي: tools/cleanup_menu_revision_browsers.py؛ لا توجد عمليات تجريبية باقية.
الأدلة: reports/menu-revision، وتشمل السجلات الناجحة ومحاولة المتصفح الفاشلة.
إعادة الاختبارات من PowerShell بعد الانتقال إلى مجلد المشروع:
'''
    python=ROOT/'development_baseline/python-test-runner/python.exe'
    report+=f"$env:AWQATI_TEST_PACKAGE='{package}'\n& '{python}' '{ROOT/'tools/run_final_menu_tests.py'}' 'review-updated-823'\n"
    report+=f"& '{python}' '{ROOT/'tools/build_menu_revision.py'}'\n"
    report+='''أمر البناء الأخير يعيد إنشاء الحزمة المحلية من الأساس المحفوظ مع التحقق من النطاق.
اختبارات NVDA المعزولة تتطلب صلاحية إنشاء سطح مكتب Windows تجريبي، وتُشغَّل
بأداة run_menu_revision_native.py المذكورة. ليست مطلوبة لتشغيل الإضافة المعتاد.

8. التسليم
الرفع مخصص لمجلد مراجعة مستقل داخل مجلد «إضافة أوقاتي» الخاص في Google Drive.
مجلد المراجعة:
https://drive.google.com/drive/folders/1nnbKGr2v928A8bSPUbYm3lOhz1_iVv1E
يتضمن الحزمة والتقرير وبصمة SHA-256 فقط.
أرشيف أدلة الاختبار وملف delivery.json محفوظان محليًا. رفضت مراجعة الموافقة
الآلية رفعهما لاحتوائهما على مصادر وأدوات اختبار ومسارات محلية إضافية تتجاوز
ملفات التسليم المطلوبة؛ لم تُستخدم أي وسيلة أخرى لرفعهما.
لم يُجرَ تثبيت في ملف المالك، ولا نشر على GitHub أو متجر إضافات NVDA.
الخطوة التالية: مراجعة المالك وقبوله النهائي قبل أي نشر.
'''
    (OUT/'AWQATI_8.2.3_UPDATED_CANDIDATE_REPORT_AR.txt').write_text(report,'utf-8-sig')
    names=['tools/build_menu_revision.py','tools/deliver_menu_revision.py',
        'tools/run_final_menu_tests.py','tools/run_menu_revision_native.py','tools/menu_revision_nvda_probe.py',
        'tools/run_menu_revision_browser.py','tools/menu_revision_browser_probe.py',
        'tools/cleanup_menu_revision_browsers.py','tests/test_final_menu.py','tests/test_final_help.py',
        'tests/test_qibla_settings_button.py','tests/test_on_this_day_presentation.py',
        'addon/globalPlugins/awqati/nvda_adapter/clock_tools_menu.py']
    with zipfile.ZipFile(OUT/'awqati-8.2.3-updated-test-evidence.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(EVIDENCE.rglob('*')):
            if path.is_file():archive.write(path,path.relative_to(ROOT).as_posix())
        for name in names:archive.write(ROOT/name,name)
    receipt=dict(audit,unitTests=summary['tests'],native=native,browserProbePassed=False,
        browserReadPositionImproved=False,optionalFallbackUsed=True,
        artifacts={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            for p in OUT.iterdir() if p.is_file() and p.name!='delivery.json'})
    (OUT/'delivery.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),'utf8')
    print(json.dumps(dict(out=str(OUT),tests=summary['tests'],native=native,sha256=audit['sha256'])))


if __name__=='__main__':
    main()
