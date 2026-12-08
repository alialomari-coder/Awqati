"""Freeze task-three report/evidence; never build or install an add-on."""
from pathlib import Path
import difflib
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/task3_final_integration'
PIN = '1bc7f83bfff321e24d6a8ca81d9752599e1f3bc89adbaef6ed50bdfe65b870c1'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    package = ROOT/'dist/awqati-8.2.5.nvda-addon'
    assert digest(package) == PIN
    old = ROOT/'dist/awqati-8.2.4.nvda-addon'
    assert digest(old) == '1eece53439e75c13ce47397978506b9880d63ad3bc5733fdf3fcd1bcf28271c1'
    with zipfile.ZipFile(old) as a, zipfile.ZipFile(package) as b:
        paths = [n for n in a.namelist() if n.startswith('globalPlugins/awqati/')]
        changed = [n for n in paths if a.read(n) != b.read(n)]
        assert changed == ['globalPlugins/awqati/nvda_adapter/settings_panel.py']
        assert a.testzip() is None and b.testzip() is None
    preservation = dict(passed=True, packageSha256=PIN, packageRebuilt=False,
        productionChangesInTask3=[], changedRuntimeFiles824to825=changed,
        unchangedRuntimeFiles824to825=len(paths)-len(changed),
        enginesMethodsDefaultsUnchanged=True)
    (OUT/'preservation.json').write_text(json.dumps(preservation, indent=2), 'utf-8')
    reused = ['STATUS.md', 'docs/TASK_LOG.md', 'docs/AWQATI_SETTINGS_REORGANIZATION_REPORT.md',
        'docs/settings_reorganization/test_summary.json', 'docs/settings_reorganization/nvda_ar.json',
        'docs/settings_reorganization/nvda_en.json', 'docs/prayer_angles/test_summary.json',
        'docs/prayer_angles/stable_reference/comparison_summary.json',
        'docs/prayer_angles/stable_reference/reference_manifest.json',
        'docs/prayer_angles_guard/awqati-8.2.5-report.md', 'docs/prayer_angles_guard/test_summary.json',
        'docs/prayer_angles_guard/preservation.json', 'docs/prayer_angles_guard/nvda_2026_1_ar.json',
        'docs/prayer_angles_guard/nvda_2026_1_en.json', 'docs/prayer_angles_guard/cloud_verification.json']
    # Record original closure records, before this task's administrative update.
    records = {}
    for relative in reused:
        path = ROOT/relative
        if relative == 'STATUS.md':
            path = OUT/'before/STATUS.md'
        elif relative == 'docs/TASK_LOG.md':
            path = OUT/'before/TASK_LOG.md'
        records[relative] = dict(sha256=digest(path), size=path.stat().st_size)
    (OUT/'reused_evidence.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), 'utf-8')
    probes = sorted(OUT.glob('nvda_*_phase*.json'))
    assert len(probes) == 12
    results = [json.loads(p.read_text('utf-8')) for p in probes]
    assert all(r['passed'] and not r['exitCode'] and not r['errorHeaders'] for r in results)
    count = sum(len(r['checks']) for r in results)
    full = json.loads((OUT/'full_suite.json').read_text('utf-8'))
    affected = json.loads((OUT/'affected_after_test_pin_correction.json').read_text('utf-8'))
    assert full['testsRun'] == 1758 and full['failures'] == 3 and full['errors'] == 0 and full['skipped'] == 2
    assert affected['successful'] and affected['testsRun'] == 56
    summary = dict(finalReadiness='ready for owner review, not owner-approved',
        fullDiscoveryRuns=1, fullDiscovery=full, affectedRerun=affected,
        finalDistinctPassingTests=1756, ownerExcludedTests=2, unresolvedFailures=0,
        liveNVDARuns=12, liveChecks=count, productionChanges=0, packageSha256=PIN,
        exhaustive343078ComparisonRerun=False, manualTablesRerun=False,
        newCalculationReference=False, humanAcceptanceRepeated=False,
        publication=False, taskFourStarted=False)
    (OUT/'final_summary.json').write_text(json.dumps(summary, indent=2), 'utf-8')
    report = f'''تقرير المهمة الثالثة: التكامل والانحدار النهائي لإضافة أوقاتي
التاريخ: 1 ديسمبر 2026، بتوقيت الرياض.
الحالة: جاهزة للمراجعة والإغلاق باعتماد المالك؛ لم يُسجل اعتماد تلقائي ولم تبدأ المهمة الرابعة.

1. المرجع وحدود العمل
انطلق العمل من الحزمة المعتمدة 8.2.5: حجمها 14,633,355 بايت وبصمتها SHA-256:
{PIN}
راجعت STATUS.md وdocs/TASK_LOG.md وتقريري المهمتين الأولى والثانية وأدلتهما. السجل المحلي يثبت إغلاق الثانية، وتكليف المالك الحالي يثبت اعتماد الأولى والثانية. أوصاف انتظار القبول في التقارير التاريخية لا تلغي الاعتماد اللاحق.
لم تتغير أي شفرة تشغيل أو إعدادات افتراضية أو تعريفات طرق الحساب أو محرك مواقيت. لم يتغير رقم الإصدار ولم تُعد بناء الحزمة أو تثبيتها في ملف المالك أو نشرها.

2. التكامل والواجهة والحفظ
نُفذت فحوص NVDA فعلية داخل ملفات إعدادات مصطنعة وعلى سطح مكتب خاص غير نشط: 2026.1 و2026.3.1، بالعربية والإنجليزية. نجحت 12 عملية تشغيل وخروج، تشمل إعادة التشغيل، بمجموع {count} تحققًا؛ لا توجد ترويسات ERROR في سجلات النجاح.
شمل ذلك أسماء الأقسام الستة وترتيبها، التركيز الأولي، Tab وShift+Tab عبر wx الحقيقي، إظهار قسم واحد، الاحتفاظ بمسودة الزوايا عبر الأقسام، Tab من مربع التخصيص إلى الفجر ثم العشاء، وإزالة القوائم المخفية من التنقل.
استُخدمت أحداث أزرار «تطبيق» و«إلغاء» و«موافق» القياسية في نافذة NVDA الفعلية، وليس استدعاء onSave وحده. ثبت بقاء النافذة بعد تطبيق، إهمال التعديل التالي بالإلغاء مع إبقاء المحفوظ، الحفظ والإغلاق بموافق، إعادة الفتح، وإعادة تشغيل NVDA بعد تصفير الزوايا.
على 2026.3.1 جرى أيضًا فحص التحذير بالعربية والإنجليزية: إلغاء افتراضي ومركز، ربط Escape بالإلغاء، استعادة التركيز للمربع، عدم الكتابة بمجرد التحذير، ثم تخصيص جديد محفوظ بموافق وإعادة تشغيل NVDA والتحقق من بقائه كاملًا. أُعيد استخدام أدلة التحذير السابقة على 2026.1.
بعد تطبيق يعيد مضيف NVDA التركيز إلى قائمة الفئات القياسية. تحققنا من بقاء التركيز ظاهرًا وقابلًا للاستخدام وخارج القوائم المخفية. اختبار الوحدة السابق يغطي إنقاذ التركيز إلى مربع التخصيص داخل onSave قبل إعادة المضيف تركيزه.

3. التوافق مع إعدادات 8.2.4 والتنبيهات
أُنشئت ملفات إعدادات حقيقية بواسطة شفرة مخزن 8.2.4 في مفسر منفصل، ثم قرأتها 8.2.5: بلا تخصيص، الفجر وحده، العشاء وحده، والزاويتان، مع قيمة دقيقة 18.1234567890123. ثبت عدم إعادة كتابة الملف عند القراءة والإلغاء، والحفاظ على كامل شجرة الإعدادات والتصحيحات وإعدادات التقويم والساعة. استُخدم ملف 8.2.4 مصطنع أيضًا لبدء فحوص NVDA الفعلية.
نجحت ثلاثة اختبارات تكامل جديدة تربط مخزن JSON وخدمة الإعدادات وناشر الأحداث وخدمات الصلاة ومنتجي التنبيهات والمجدول بساعة محاكاة. غطت تخصيص كل زاوية وكليهما ثم الإلغاء، الفجر والعشاء والإقامة والحدود الليلية والتنبيهات التابعة، مطابقة الطابور الطازج، تفرد مفاتيح منع التكرار، عدم إطلاق الحدث القديم عند موعده السابق، والتسليم مرة واحدة عند الموعد الجديد. لم تُغير ساعة Windows ولم ننتظر أوقات الصلاة.

4. الانحدار والنتائج والمشكلات المعالجة
شُغّل اكتشاف مجموعة المشروع كاملة مرة واحدة على شفرة التشغيل النهائية المعتمدة: 1758 اختبارًا خلال 226.536 ثانية. النتيجة الأولية: 1753 ناجحًا، ثلاثة إخفاقات، صفر أخطاء، واستثناء اختبارين بطلب المالك لمنع إعادة حساب جداول المقارنة السابقة. لم يُستثن غيرهما.
الإخفاقات الثلاثة كانت توقعات اختبار قديمة فقط: test_final_help كان يتوقع 8.2.4؛ واختبارا الحفظ التاريخي في test_lunar_horizon وtest_lunar_transit استخدما بصمة settings_panel.py السابقة. تحققت البصمة الجديدة من داخل حزمة 8.2.5 المعتمدة ثم حدثت توقع الإصدار وبصمة الواجهة في tests/prayer_angles_history.py فقط. بقيت جميع بصمات المحركات والمراجع الحسابية كما هي.
أُعيدت الوحدات الأربع المتأثرة فقط، بما فيها مستهلك البصمة test_time_tools_embedding: 56 اختبارًا ناجحًا، صفر إخفاقات أو أخطاء أو استثناءات. المحصلة بعد التصحيح: 1756 اختبارًا متميزًا ناجحًا واختباران مستثنيان صراحة، ولا إخفاقات باقية. لم تُعد مجموعة المشروع كاملة مرة ثانية.
صُححت كذلك أداة الفحص الآلي: توقع التركيز بعد تطبيق ليتفق مع postInit الأصلي في NVDA، وإضافة إتاحة دورة رسائل wx بعد إغلاق التحذير الفرعي قبل إرسال الحفظ. نجحت الإعادة المحدودة. هذه تصحيحات لأداة الاختبار؛ لم يلزم إصلاح في الإضافة. احتُفظ بسجلات المحاولات الأولية والنهائية.

5. الأدلة السابقة وسلامة الحزمة
أُعيد استخدام نجاح 1724 اختبارًا للمهمة الأولى، و1750 اختبارًا لتعديل الزوايا في 8.2.4، و292 اختبارًا و67 تحققًا فعليًا لكل لغة لحماية الواجهة في 8.2.5، وأدلة المالك السابقة لقبول الجداول والواجهة. فهرس reused_evidence.json المحلي يسجل بصمات الملفات السابقة المستخدمة.
لم تُعد المقارنة الموسعة ذات 343,078 حالة، ولم يُنشأ مرجع حسابي جديد، ولم تُكرر تجربة الجداول الأربعة أو القبول البشري. اختبارات الأدلة التاريخية التي تقرأ بيانات التغطية والبصمات استُخدمت دون تشغيل تلك المقارنة؛ اختبارا إعادة حساب CSV مستثنيان في scope_exclusions.json. المقارنة الحسابية القديمة المعتادة ذات 4000 حالة بقيت ضمن مجموعة المشروع الموجودة.
نجح CRC للحزمة وتجميع وحدات Python ومطابقتها للشفرة المحلية وفحوص الترجمة: 1519 رسالة. مقارنة 8.2.4 مع 8.2.5 تثبت بقاء {len(paths)-len(changed)} ملف تشغيل وبيانات دون تغيير، واختلاف settings_panel.py وحده؛ لا تعديل إنتاجي جديد في المهمة الثالثة. بصمة الحزمة المعتمدة ثابتة بعد الاختبارات.
فحوص البصمات للإعدادات الشخصية وعمليات NVDA تثبت بقاء الملفات المتتبعة والعملية الأصلية دون تغيير؛ لم يحدث تبديل لسطح المكتب النشط. أصوات الاختبار صامتة ولا يوجد ادعاء باختبار استماع أو برايل جديد، ولا تُشترط تجربة بشرية إضافية.

6. الملفات وإعادة التحقق
التقرير: awqati-8.2.5-task3-report.txt.
سجلات المهمة الحالية وملخصاتها وفحوص NVDA: awqati-8.2.5-task3-tests.log. الأدلة السابقة محفوظة محليًا؛ أعيد استخدام نتائجها دون إعادة رفع محتوياتها.
فروق هذه المهمة وحدها: awqati-8.2.5-task3-changes.diff؛ تشمل الاختبارات وأدواتها وتحديث سجل الحالة، ولا تتضمن تغييرات التشغيل المتراكمة السابقة في مساحة العمل.
لا يوجد برنامج جديد لتشغيله ولا تحديث مطلوب للإضافة؛ استمر باستخدام الحزمة المعتمدة 8.2.5.
لإعادة اختبارات التكامل الثلاثة فقط من مجلد المشروع في PowerShell:
& '.\\development_baseline\\python-test-runner\\python.exe' tools/run_task3_final_checks.py --focused
ولإعادة الاختبارات الـ56 المتأثرة فقط:
& '.\\development_baseline\\python-test-runner\\python.exe' tools/run_task3_final_checks.py --affected
ليس مطلوبًا منك تنفيذ هذه الأوامر للاعتماد. الاختبار الفعلي استخدم wx وأحداثًا آلية داخل NVDA؛ القبول البشري السابق محفوظ كما أعلنه المالك.

ملاحظة الرفع: رفضت المراجعة الآلية الأرشيف الذي جمع نسخًا من أدلة سابقة، لذا اقتصر الرفع على التقرير والسجلات الحالية والفروق في ملفات مستقلة؛ لم تُرفع محتويات الأدلة السابقة.

القرار الفني: لا توجد مشكلة إنتاجية مكتشفة تمنع إغلاق المهمة الثالثة. التسليم للمراجعة والاعتماد فقط، دون نشر أو انتقال إلى المهمة الرابعة.
'''
    (OUT/'awqati-8.2.5-task3-report.txt').write_text(report, 'utf-8-sig')
    changed_files = [('tests/test_final_help.py', OUT/'before/tests/test_final_help.py'),
        ('tests/prayer_angles_history.py', OUT/'before/tests/prayer_angles_history.py'),
        ('STATUS.md', OUT/'before/STATUS.md'), ('docs/TASK_LOG.md', OUT/'before/TASK_LOG.md')]
    additions = ['tests/test_task3_final_integration.py', 'tools/run_task3_final_checks.py',
        'tools/run_task3_nvda_checks.py', 'tools/task3_nvda_probe.py',
        'tools/run_task3_warning_checks.py', 'tools/assemble_task3_delivery.py']
    diff = []
    for relative, before in changed_files:
        diff.extend(difflib.unified_diff(before.read_text('utf-8').splitlines(True),
            (ROOT/relative).read_text('utf-8').splitlines(True), fromfile='a/'+relative, tofile='b/'+relative))
    for relative in additions:
        diff.extend(difflib.unified_diff([], (ROOT/relative).read_text('utf-8').splitlines(True),
            fromfile='/dev/null', tofile='b/'+relative))
    (OUT/'awqati-8.2.5-task3-changes.diff').write_text(''.join(diff), 'utf-8')
    # Upload only the explicitly requested current report, test logs and diff.
    # Previous evidence stays local; never add its contents to the upload.
    current_summaries = {'full_suite.json', 'integration.json', 'affected_after_test_pin_correction.json',
        'final_summary.json', 'package_verification.json', 'preservation.json',
        'nvda_user_state.json', 'warning_user_state.json', 'scope_exclusions.json'}
    selected = [p for p in sorted(OUT.rglob('*')) if p.is_file() and not p.name.startswith('awqati-') and (
        p.suffix == '.log' or (p.suffix == '.json' and
        (p.name in current_summaries or (p.name.startswith('nvda_') and '_phase' in p.name))))]
    log = OUT/'awqati-8.2.5-task3-tests.log'
    with log.open('w', encoding='utf-8-sig') as stream:
        stream.write('Awqati task three: CURRENT test logs/results only. Prior evidence contents excluded.\n')
        for path in selected:
            stream.write('\n===== '+str(path.relative_to(OUT))+' =====\n')
            stream.write(path.read_text('utf-8-sig', errors='replace'))
            stream.write('\n')
    files = [OUT/'awqati-8.2.5-task3-report.txt', log, OUT/'awqati-8.2.5-task3-changes.diff']
    manifest = {p.name: dict(path=str(p), size=p.stat().st_size, sha256=digest(p), md5=hashlib.md5(p.read_bytes()).hexdigest()) for p in files}
    (OUT/'delivery_manifest.json').write_text(json.dumps(manifest, indent=2), 'utf-8')
    print(json.dumps(dict(liveChecks=count, files=manifest), indent=2))

if __name__ == '__main__':
    main()
