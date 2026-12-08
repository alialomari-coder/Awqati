"""Document only the naming correction, preserving all previous delivery files."""
from pathlib import Path
import difflib,hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'delivery-local/sound-unified'

def read(name):return json.loads((OUT/name).read_text('utf8'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    package=read('labels-package-verification.json')
    target=Path(package['file'])
    assert digest(target)==package['sha256']
    # Preserve the earlier package, report, source snapshot and evidence ZIP.
    for line in (OUT/'SHA256SUMS.txt').read_text('utf8').splitlines():
        expected,name=line.split('  ',1)
        assert digest(OUT/name)==expected,('Previous delivery changed',name)
    source=read('labels-source-tests.json');packaged=read('labels-packaged-tests.json')
    assert source['passed'] and packaged['passed']
    native=[]
    for version in ('2026_1','2026_3_1'):
        for language in ('ar','en'):
            for restart in (False,True):
                name=f"labels_{'restart_' if restart else ''}nvda_{version}_{language}.json"
                r=read(name)
                assert r['passed'] and r['exitCode']==0 and not r['errorsInLog']
                assert r['packageSHA256']==package['sha256']
                native.append(dict(version=r['version'],language=r['language'],restart=restart,checks=len(r['checks'])))
    state=read('labels_nvda_user_state.json');assert all(state.values())
    checks=sum(r['checks'] for r in native)
    summary=dict(package=package,sourceTests=source['tests'],packageTests=packaged['tests'],
        nativeSessions=native,nativeChecks=checks,previousDeliveryPreserved=True,userState=state,
        allPassed=True,newManualScreenReaderAcceptance=False)
    (OUT/'labels-final-test-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
    module='globalPlugins/awqati/nvda_adapter/sound_choices.py'
    with zipfile.ZipFile(OUT/'awqati-8.2.14-dev20261208.1.nvda-addon') as previous,zipfile.ZipFile(target) as current:
        assert previous.namelist()==current.namelist()
        assert sorted(name for name in previous.namelist() if previous.read(name)!=current.read(name))==[module,'manifest.ini']
        assert current.read(module)==(ROOT/'addon'/module).read_bytes()
        patch=''.join(difflib.unified_diff(previous.read(module).decode('utf8').splitlines(True),
            current.read(module).decode('utf8').splitlines(True),fromfile='8.2.14.1/'+module,tofile='8.2.14.2/'+module))
    (OUT/'labels-source.patch').write_text(patch,'utf8')
    report=f'''أوقاتي — تقرير تصحيح أسماء الأصوات
التاريخ: 8 ديسمبر 2026، بتوقيت الرياض.
الإصدار: {package['version']}.

التغيير
تعديل عرض فقط في addon/globalPlugins/awqati/nvda_adapter/sound_choices.py، وهو المصدر المشترك للقوائم في الإعدادات ومحرر المنبهات والمؤقت وتجربة الأصوات والاختيارات الحالية.
تأتي الأوصاف الزائدة من إلحاق التصنيف أو المصدر بالاسم في هذه الطبقة، لا من الفهرس. أوقف الإلحاق المعتاد، دون حذف نصوص من الاسم الأصلي ودون تعديل الفهرس.
أصبحت الأمثلة: «المسجد الحرام»، «عبد العزيز بن ماجد»، «صياح الديك»، «دخول وقت صلاة الظهر — صوت رجالي». بقي «أذان مختار» وأوصاف الأصوات الرجالية والنسائية كما وردت في بياناتها، ونُفذ المبدأ نفسه بالإنجليزية.
عند تطابق اسمين فقط داخل القائمة، يضاف وصف المصدر المترجم عند الحاجة، ورقم ثابت إذا ظل التطابق قائمًا. تُحجز الأسماء الأصلية كي لا يطابق وصف مولَّد اسم تسجيل آخر. لا تُعرض الأوصاف التصنيفية في القوائم الرسمية الحالية لأن أسماءها متميزة أصلًا.
الأسماء الشخصية تُعرض كما هي، دون لاحقة «هذا الحدث» المعتادة. احتُفظ بمعلومات المصدر والتصنيف داخل النموذج.
الوضع الافتراضي التلقائي محفوظ: «الاختيار الافتراضي التلقائي — حاليًا: ...»، ويستخدم اسم التسجيل نفسه المعروض في القائمة، بما فيه أي تمييز ضروري عند التطابق. لم تتغير طريقة تحديد الافتراضي أو تجربة الأصوات أو حفظ الاختيارات.

التحقق من النطاق
مقارنة الحزمتين كاملةً: الاختلاف في ملف sound_choices.py وmanifest.ini الخاص برقم الإصدار فقط.
121 MP3 و12 WAV مطابقة بايتًا ببايت؛ الفهرس والمعرفات والسياقات والتصنيفات والأصوات الافتراضية والترتيب وبقية شيفرة التشغيل والإعدادات مطابقة للنسخة السابقة.
لم يُعد إنشاء الفهرس أو ترجمة التسجيلات أو تعديل ملفات المستخدم. لا مجلد تسليم إضافي، ولا نسخة مصدر كاملة مكررة؛ الفروق البرمجية واختبارات التصحيح محفوظة في الأرشيف الصغير labels-test-evidence.zip.
الحزمة السابقة والتقرير السابق ونسخة المصدر السابقة وأرشيف الأدلة السابق مطابقة لبصمات تسليمها المحفوظة.

الاختبارات البرمجية
نجح {source['tests']} اختبارًا على المصدر و{packaged['tests']} على الحزمة، دون إخفاق أو خطأ أو اختبار متخطى.
تشمل مجموعة الاختبارات المعتمدة للمكتبة الموحدة مع سبعة اختبارات انحدار للتصحيح: الأسماء الدقيقة في جميع السياقات واللغتين، وصف الافتراضي المطابق للاختيار، الحفاظ على الكلمات الأصلية وأوصاف التمييز، ترتيب المساجد، عدم تغيير الفهرس والمعرفات، استيراد الاسم الشخصي وحفظه، منع تطابق الأسماء، وحالة التسجيل غير المتاح.
توقع أولي في اختبار جديد افترض وجود وصف رجالي/نسائي في الإنجليزية؛ الفهرس المعتمد لا يضم هذا الوصف لتلك التسجيلات الإنجليزية. صُحح توقع الاختبار دون تعديل الأسماء الأصلية، واحتُفظ بالسجل الأولي. النتائج النهائية كلها ناجحة.
المجموعة التاريخية الكاملة خارج مجموعة المهمة المعتمدة لم تُعد في هذا التصحيح المحدود.

اختبارات NVDA الفعلية
NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية، بدء وإعادة تشغيل: {len(native)} جلسات، {checks} تحققًا ناجحًا.
تأكدت الأسماء المختصرة في قوائم wx الفعلية لكل سياق، وعدم تطابق الأسماء، والاسم المطابق في وصف الافتراضي، وإتاحة التركيز والاسم عبر NVDA Accessibility، وتجربة التشغيل والتوقف والحفظ والاستيراد الشخصي في الإعدادات ومحرر المنبهات. بقيت الأصوات التشغيلية تعمل.
الاختبارات على أسطح مكتب معزولة وملفات إعدادات اصطناعية؛ ملف NVDA الشخصي وعملياته وسطح المكتب النشط محفوظة.
أفاد المالك في نص التكليف بنجاح جميع الاختبارات اليدوية للإصدار السابق 8.2.14-dev20261208.1؛ سُجل ذلك بوصفه تأكيد المالك للنسخة السابقة. لم يُجر اختبار بشري جديد لقراءة أسماء النسخة التصحيحية، ولا يُنسب هذا التأكيد إلى النسخة الجديدة.

التسليم
الحزمة: {target.name}
الحجم: {package['bytes']:,} بايت.
SHA-256: {package['sha256']}
الحزمة السابقة محفوظة دون استبدال. لا تثبيت شخصي أو رفع أو نشر أو بدء مراجعة نهائية للنشر.

طريقة التجربة المختصرة
1. افتح الحزمة الجديدة واضغط Enter، واتبع رسائل تثبيت NVDA وأعد تشغيله حين يطلب ذلك.
2. افتح قائمة NVDA ثم تفضيلات، الإعدادات، أوقاتي. انتقل بـTab وShift+Tab وبالأسهم داخل القوائم.
3. راجع قائمة الظهر والفجر والإقامة وما قبل الفجر، ثم المنبهات والمؤقت: اسم التسجيل وحده، مع بقاء «صوت رجالي/صوت نسائي» و«أذان مختار» في أسمائها الأصلية، والحرام ثم النبوي ثم الأقصى.
4. تحقق من «الاختيار الافتراضي التلقائي — حاليًا: ...»، وجرّب صوتًا ثم احفظه وأعد تشغيل NVDA. كرر مراجعة الأسماء بالإنجليزية.

ملفات الاختبارات والأدوات
tests/test_sound_label_display.py: اختبارات التصحيح السبعة.
tools/package_sound_labels.py: بناء مقيد باختلاف ملف العرض ورقم الإصدار فقط.
tools/run_sound_label_checks.py: فحص المصدر والحزمة مع استخراج مؤقت للحزمة.
tools/run_sound_labels_nvda_checks.py وtools/sound_labels_nvda_probe.py: تمديد الفحص الفعلي دون تغيير أدلة النسخة السابقة.
tools/finalize_sound_labels.py: جمع النتائج والتوثيق والتحقق من البصمات.
حدّث STATUS.md وdocs/TASK_LOG.md؛ بقيت تقارير وأدلة التسليم السابق كما هي.

إعادة الاختبار من مجلد المشروع
.\\development_baseline\\python-test-runner\\python.exe tools/run_sound_label_checks.py
.\\development_baseline\\python-test-runner\\python.exe tools/run_sound_label_checks.py --package
.\\development_baseline\\python-test-runner\\python.exe tools/run_sound_labels_nvda_checks.py
الأمر الأخير يحتاج صلاحية إنشاء سطح مكتب الاختبار المعزول.
'''
    report_path=OUT/'تصحيح-أسماء-الأصوات.txt';report_path.write_text(report,'utf8')
    heading='## تصحيح أسماء الأصوات — تسليم 8.2.14-dev20261208.2'
    note=f'''{heading}

تاريخ التسليم: 8 ديسمبر 2026، بتوقيت الرياض. تصحيح عرض محدود في sound_choices.py: أسماء التسجيلات وحدها، والتمييز بالمصدر عند تكرار الاسم فقط؛ وصف الاختيار الافتراضي التلقائي باقٍ ومتسق. جميع الصوتيات والفهرس والمعرفات والتصنيفات والافتراضيات والترتيب والإعدادات وشيفرة التشغيل الأخرى مطابقة لـ8.2.14.1. أفاد المالك في تكليف التصحيح بنجاح الاختبارات اليدوية للنسخة السابقة؛ لا يُفترض إجراء اختبار يدوي جديد للنسخة التصحيحية.

الحزمة: `delivery-local/sound-unified/{target.name}`؛ SHA-256: `{package['sha256']}`. نجح {source['tests']} اختبار مصدر و{packaged['tests']} اختبار حزمة، و8 جلسات NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية تشمل إعادة التشغيل، بإجمالي {checks} تحققًا ناجحًا. التقرير: `delivery-local/sound-unified/تصحيح-أسماء-الأصوات.txt`.

الحزمة والأدلة السابقة محفوظة ببصماتها. التسليم في المجلد نفسه، دون نشر أو تثبيت شخصي أو بدء مراجعة نهائية للنشر. اكتمل التصحيح المطلوب؛ لا يُسجل اعتماد نهائي للنسخة الجديدة نيابة عن المالك.

'''
    for name in ('STATUS.md','docs/TASK_LOG.md'):
        p=ROOT/name;text=p.read_text('utf8')
        if heading not in text:p.write_text(note+text,'utf8')
    evidence=OUT/'labels-test-evidence.zip'
    with zipfile.ZipFile(evidence,'w',zipfile.ZIP_DEFLATED) as archive:
        for p in OUT.iterdir():
            if p.is_file() and p.name.startswith('labels') and p.suffix in ('.json','.log','.patch','.py'):
                archive.write(p,p.name)
        for name in ('addon/'+module,'tests/test_sound_label_display.py','tools/package_sound_labels.py',
                     'tools/run_sound_label_checks.py','tools/run_sound_labels_nvda_checks.py','tools/sound_labels_nvda_probe.py',
                     'tools/unified_sound_nvda_probe.py','tools/run_unified_sound_checks.py','tools/run_unified_sound_nvda_checks.py',
                     'tools/finalize_sound_labels.py'):
            archive.write(ROOT/name,name)
    with zipfile.ZipFile(evidence) as archive:assert archive.testzip() is None
    (OUT/'labels-SHA256SUMS.txt').write_text('\n'.join(digest(p)+'  '+p.name for p in (target,report_path,evidence))+'\n','utf8')
    print(json.dumps(dict(version=package['version'],tests=source['tests'],packageTests=packaged['tests'],
        nativeSessions=len(native),nativeChecks=checks,sha256=package['sha256'],allPassed=True),indent=2))

if __name__=='__main__':main()
