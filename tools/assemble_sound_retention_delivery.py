"""Create the retention correction report and test-only delivery evidence."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/sound_choices_retention_fix'
VERSION='8.2.9-dev20261201.2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    package=OUT/f'awqati-{VERSION}.nvda-addon'
    before=ROOT/'docs/sound_choices_task2/awqati-8.2.9-dev20261201.1.nvda-addon'
    assert sha(before)=='1c9c7560262474ebf4a95a5c98e31682128e5ff0a4611a34819407abbded4576'
    pin=sha(package)
    tests={n:json.loads((OUT/(n+'.json')).read_text('utf8')) for n in ('source-tests','packaged-tests')}
    assert all(t['passed'] and not t['failures'] and not t['errors'] and not t['skipped'] for t in tests.values())
    runs=[json.loads((OUT/f'nvda_{v}_{l}.json').read_text('utf8')) for v in ('2026_1','2026_3_1') for l in ('ar','en')]
    assert all(r['passed'] and not r['errorsInLog'] and r['exitCode']==0 and r['packageSHA256']==pin for r in runs)
    state=json.loads((OUT/'nvda_user_state.json').read_text('utf8'));assert all(state.values())
    with zipfile.ZipFile(before) as a,zipfile.ZipFile(package) as b:
        assert b.testzip() is None
        changed=[n for n in b.namelist() if n not in a.namelist() or a.read(n)!=b.read(n)]
        expected={f'doc/{l}/readme.{ext}' for l in ('ar','en') for ext in ('md','html')}
        expected.update(('manifest.ini','locale/ar/manifest.ini','globalPlugins/awqati/nvda_adapter/settings_panel.py','globalPlugins/awqati/nvda_adapter/sound_staging.py'))
        assert set(changed)==expected
        for n in b.namelist():
            if n.endswith('.py'):compile(b.read(n),n,'exec')
    scope=dict(changedPackageEntries=changed,allOtherEntriesIdenticalTo829=True,
               settingsSchemaUnchanged=True,domainUnchanged=True,enumerationAndChoiceModelUnchanged=True,
               wavMp3EngineUnchanged=True,personalAlarmAndCountdownPickersUnchanged=True,
               previousPackageSHA256=sha(before))
    (OUT/'scope-verification.json').write_text(json.dumps(scope,ensure_ascii=False,indent=2),'utf8')
    summary=dict(version=VERSION,package=str(package),sha256=pin,bytes=package.stat().st_size,
                 sourceTests=tests['source-tests']['tests'],packagedTests=tests['packaged-tests']['tests'],
                 nvdaSessions=len(runs),nvdaChecks=sum(len(r['checks']) for r in runs),
                 allFinalTestsPassed=True,all43OutputsCovered=True,
                 baselineBugReproducedInFourWavMp3PrivateSharedCases=True,
                 actualNvdaOKApplyCancelButtonsExercised=True,humanListening=False,physicalBraille=False,
                 installedInPersonalNVDA=False,published=False,task3Started=False)
    (OUT/'final-test-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
    sessions='\n'.join(f"- NVDA {r['version']}، {r['language']}: {len(r['checks'])} تحققًا، خروج صفر، دون ERROR في السجل." for r in runs)
    report=f'''إضافة أوقاتي — تصحيح الاحتفاظ بجميع الأصوات المضافة
المهمة الثانية، إصدار {VERSION}، 1 ديسمبر 2026، الرياض

1. النتيجة
عند تطبيق أو موافق تُثبّت جميع الملفات الجديدة التي أُضيفت بنجاح في جلسة الإعدادات، سواء كانت محددة أم غير محددة. يظل مرجع التنبيه مقتصرًا على الصوت المحدد. إضافة adhan-01.mp3 وadhan-02.mp3 وadhan-03.mp3، ثم تحديد الثاني وحفظ الإعدادات، يبقي الملفات الثلاثة متاحة عند إعادة الفتح مع تحديد الثاني. الملفات النهائية لا تُحذف عند تغيير الاختيار أو الرجوع إلى الافتراضي أو تعطيل التنبيه. لم تبدأ المهمة الثالثة ولم تُثبّت الحزمة في NVDA الشخصي أو تُنشر.

2. السبب الجذري المثبت
رُوجعت SoundStagingSession وbegin_commit وcomplete وdiscard، ونموذج sound_choices.py، ومسار onSave وonDiscard في settings_panel.py، وتعداد SoundFileService.enumerate. لم يكن السبب إخفاءً في القائمة أو خللًا في التعداد.
في 8.2.9-dev20261201.1 كان onSave يستدعي begin_commit مع collect_sound_reference_values(candidate)، أي مراجع الأصوات المحددة للتنبيهات فقط. وكان begin_commit يتجاوز كل ملف مجهز غير موجود في تلك المجموعة. بعد نجاح حفظ الإعدادات كانت complete تدير مخزن التجهيز وتفرغه وتحذف المسودة السابقة، فتضيع إضافات المستخدم غير المحددة فعليًا ولا تجدها القائمة عند إعادة الفتح.
قبل تعديل الشفرة أُعيد إنتاج الخلل باختبار يستخدم onSave وonDiscard الفعليين المستخرجين من الشفرة، وخدمات الإعدادات وJSON والتجهيز والتعداد الحقيقية. فشلت الحالات الأربع المتوقعة عند التحقق من بقاء الملفات الثلاثة: WAV خاص، WAV مشترك، MP3 خاص، MP3 مشترك. يحتوي reproduction-before-fix.log على الدليل. شُغلت تجربة الملفات الثلاثة وفك الصوت قبل الحفظ في الحالات الأربع؛ كان الفقد بعد الحفظ وإعادة الفتح.

3. التصحيح المحدود
- nvda_adapter/sound_staging.py: أضيف خيار صريح include_all_prepared إلى begin_commit لتثبيت جميع الملفات المجهزة ضمن معاملة واحدة قابلة للتراجع. إذا اختفى ملف مجهز يُرفض حفظ المجموعة بدل قبول حفظ ناقص. complete ينظف ملفات التجهيز فقط ولا يحذف الملفات النهائية. بقيت آلية discard كما هي لإهمال الإضافات غير المطبقة.
- nvda_adapter/settings_panel.py: فعّل onSave الخيار الجديد. وهو مسار الحفظ المشترك لتطبيق وموافق في إعدادات NVDA. لم يُضف حقل إعدادات أو مرجع مكتبة موازٍ؛ المجلد والتعداد هما مصدر الملفات المتاحة، ومرجع التنبيه هو الاختيار الحالي وحده.
بقي السلوك الافتراضي لواجهات begin_commit القديمة دون تغيير، لكي لا تُغير هذه المعالجة المنبهات الشخصية أو المؤقتات المؤجلة للمهمة الثالثة. فقط إعدادات الصلاة والأحداث والساعة والأذكار تستخدم تثبيت مجموعة الإضافات كاملة.
لم تتغير sound_choices.py أو SoundFileService.enumerate لأنهما يعرضان بالفعل ملفات المجلد والمسودة الصحيحة، ويظهر الملف المحفوظ تلقائيًا بعد إعادة الفتح. لم يتغير مخطط الإعدادات أو المجال أو محرك WAV/MP3 أو الجدولة أو نطاقات مشاركة الأصوات. مقارنة الحزمة أثبتت أن جميع العناصر الأخرى مطابقة لنسخة 8.2.9 السابقة، عدا الملفين البرمجيين وأربعة ملفات مساعدة وملفي manifest. بقيت التسجيلات المؤقتة المرفقة كما هي دون اعتمادها للنشر.

4. الحفظ والإلغاء والتراجع
تطبيق وموافق يثبتان مجموعة الإضافات كلها ويحفظان الاختيار المحدد فقط. الرجوع إلى الافتراضي أو جعل الإجراء نطقًا فقط أو تعطيل تنبيه الساعة لا يسقط الإضافات الناجحة من عملية الحفظ. إلغاء قبل أي تطبيق يحذف المسودة وحدها ولا ينشئ sounds. تطبيق ثم إضافة جديدة ثم إلغاء يبقي الملفات المطبقة ويهمل الإضافة اللاحقة.
فشل نقل ملف وسط المجموعة أو التعارض في ملف غير محدد يعيد الملفات التي نُقلت سابقًا إلى التجهيز ويزيل المجلدات الجديدة الفارغة؛ لا تُكتب إعدادات جزئية ولا يُستبدل ملف نهائي موجود. فشل كتابة الإعدادات بعد تثبيت المجموعة يستدعي rollback للمجموعة كلها، ويتيح إعادة المحاولة. اختُبرت أيضًا حالة اختفاء ملف مجهز غير محدد. بعد الإلغاء أو اكتمال الحفظ انتُظر تنظيف .settings-staging وتحقق الاختبار من زواله. لا تُحذف الملفات الأصلية التي اختارها المستخدم من خارج الإضافة.

5. ملفات التطوير والتوثيق
الشفرة المعدلة داخل:
{ROOT/'addon/globalPlugins/awqati/nvda_adapter/sound_staging.py'}
{ROOT/'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py'}
اختبار الانحدار الجديد: {ROOT/'tests/test_sound_retention.py'}.
عُدل اختبار test_settings_reorganization.py تعديلًا محددًا ليتحقق من خيار تثبيت كل الإضافات، مع استمرار مقارنة بقية مسار الحفظ بالمرجع.
حُدث شرح تطبيق وموافق وإلغاء في دليلي addon/doc/ar وaddon/doc/en بصيغتي Markdown وHTML، ومصدريهما في docs، وحُدث changelog.md. لا نصوص جديدة في واجهة البرنامج، لذلك لم تتغير كتالوجات الترجمة. أدوات إعادة الاختبار والبناء والتقرير تحمل sound_retention في أسمائها داخل tools. الفرق النصي التفصيلي مع الحزمة السابقة محفوظ محليًا في source-changes.patch، ولا يدخل أرشيف نتائج الاختبارات المرفوع.

6. اختبارات المصدر
نجح {summary['sourceTests']} اختبارًا دون فشل أو أخطاء أو تخطٍّ. شمل الاختبار الجديد مصفوفة WAV/MP3 والمجلدين الخاص والمشترك، وثلاث إضافات وتجربة كل ملف بفك الصوت الحقيقي مع جهاز إخراج اختباري، واختيار الثاني والحفظ وإعادة فتح الإعدادات، ثم تغيير الاختيار وحفظه، والعودة إلى الافتراضي، وتطبيق ثم إضافة ثم إلغاء، والإلغاء قبل التطبيق، والتراجع عند فشل الحفظ أو النقل أو التعارض أو فقد ملف مجهز.
شمل فحص مستقل المواضع الثلاثة والأربعين: ثلاث إضافات لكل سياق، بإجمالي 129 إضافة لكل صيغة WAV وMP3، أي 258 إضافة، وتحديد الثاني في كل موضع، وحفظها وإعادة فتحها وتعدادها من ملفاتها النهائية. هذه مصفوفة برمجية على مسار onSave الحقيقي وليست 43 تجربة بشرية. تشمل الانحدارات الإقامة والجدولة والكتم وساعات الهدوء والأذكار والساعة والإعدادات ودعم MP3 والمنبهات والمؤقتات الحالية. لم تُعد الحسابات الفلكية الموسعة غير المتأثرة.

7. اختبارات الحزمة المستخرجة
نجح {summary['packagedTests']} اختبارًا دون فشل أو أخطاء أو تخطٍّ، مع تحقق العداء من أن الوحدات المحملة من الحزمة نفسها. اختبار الانحدار يستخرج onSave/onDiscard من settings_panel.py الموجود بجانب وحدة sound_staging المستوردة، ولذلك يختبر مسار الحزمة في تشغيل الحزمة. سلامة ZIP وترجمة جميع ملفات Python ومطابقة بقية محتويات الحزمة مع المرجع موثقة في package-verification.json وscope-verification.json.

8. اختبارات NVDA الفعلية
{sessions}
الإجمالي {summary['nvdaChecks']} تحققًا في أربع جلسات على الحزمة نفسها وبصمتها أدناه، على سطح مكتب اختبار خاص دون نقله إلى سطح مكتب المستخدم ودون فتح ملف NVDA الشخصي. بقيت عمليات NVDA الشخصية موجودة.
في كل جلسة أُعيد سيناريو الثلاثة ملفات لأربع حالات WAV/MP3 خاص/مشترك. جرى تشغيل كل ملف فعلًا عبر WavePlayer الحقيقي، وتحديد الثاني، ثم توجيه حدث ضغط إلى زر موافق الأصلي في نافذة إعدادات NVDA، وإعادة فتح نافذة إعدادات جديدة والتحقق من الملفات الثلاثة والاختيار الثاني. ثم استُخدم زر تطبيق الأصلي لتبديل الاختيار وحفظ الافتراضي، وأضيف ملف جديد وأُلغي بزر إلغاء الأصلي، مع التحقق من بقاء المجموعة المطبقة وحدها وتنظيف المسودة. اختُبر أيضًا استمرار أمر إيقاف الصوت الجاري مع معاينة MP3 حقيقية.
اختيار الملف والوجهة داخل النوافذ استُبدل باستجابات آلية؛ أما الإعدادات والقوائم والأزرار وأحداثها والحفظ وإعادة الفتح والتجهيز والتعداد والصوت فهي حقيقية. لا تدعي هذه الجلسات أن إنسانًا استمع أو تنقل بكل الأسهم وTab أو استخدم جهاز برايل ماديًا. يبقى ذلك للتجربة البشرية؛ لم يُختبر ARM64.
ظهرت في الفحص المركز الأول حالة اختبار خاطئة حاولت اختيار إجراء Silent غير المسموح للساعة؛ صُححت الحالة إلى نطق فقط مع تعطيل التنبيه، ولم يُغير نطاق إجراءات الساعة. نتيجة ذلك الفحص محفوظة منفصلة في focused-tests.log، ولا تُحسب ضمن النجاحات النهائية. وفي أول جلسة 2026.3.1 بالعربية فشل تحقق أول معاينة. كان شرط الانتظار القديم يكتفي بإغلاق المشغل دون انتظار تحديث حالة busy؛ صُحح شرط انتظار الأداة ليشترط إغلاق المشغل وانتهاء busy معًا، وأُعيدت جلستا هذا الإصدار على الحزمة نفسها دون تغييرها. المحاولة الأولى محفوظة في initial-nvda-attempts ولا تُحسب نجاحًا.

9. طريقة التجربة البشرية
استخدم نسخة NVDA تجريبية مستقلة عن ملفك الشخصي. افتح إعدادات أوقاتي واختر تنبيهًا يدعم الصوت، ثم أضف ثلاثة ملفات بأسماء مختلفة. جرّب كل واحد بزر التجربة، وحدد الثاني، ثم اضغط موافق. أعد فتح الموضع نفسه؛ يجب أن تظهر الملفات الثلاثة وأن يكون الثاني محددًا. اختر الأول أو الثالث واضغط تطبيق؛ يجب أن تبقى الملفات كلها. اختر الافتراضي وطبّق؛ يجب ألا يختفي أي ملف. أضف رابعًا ثم ألغِ؛ يجب أن تبقى الثلاثة السابقة ويختفي الرابع غير المطبق. كرر مع WAV وMP3 والوجهات الخاصة والمشتركة، ومع الصلاة والأحداث والساعة والأذكار وباللغتين. تحقق من قراءة الأسماء وثبات التركيز وعمل Tab والأسهم وبرايل إن توفر.
الحزمة السابقة التي فقدت الإضافات غير المحددة لا تحتوي نسخها النهائية؛ التصحيح يمنع تكرار الفقد ولا يستعيد ملفات سبق تنظيفها. أعد إضافة الملفات من أصولها المحفوظة لديك؛ الإضافة لا تحذف تلك الأصول.

أوامر إعادة الاختبار كاملة:
& '{ROOT/'development_baseline/python-test-runner/python.exe'}' -B '{ROOT/'tools/run_sound_retention_checks.py'}'
& '{ROOT/'development_baseline/python-test-runner/python.exe'}' -B '{ROOT/'tools/run_sound_retention_checks.py'}' --package
& '{ROOT/'development_baseline/python-test-runner/python.exe'}' -B '{ROOT/'tools/run_sound_retention_nvda_checks.py'}'
الأمر الأخير قد يحتاج إذن تشغيل سطح مكتب الاختبار المعزول. لا تستعمل run_checks.py العام لهذه الحزمة التصحيحية؛ فهو يعيد بناء إصدار آخر.

10. التسليم
المجلد المحلي: {OUT}
الحزمة: {package}
الحجم: {package.stat().st_size} بايت.
SHA-256: {pin}
الحزمة السابقة محفوظة دون تغيير ببصمة {sha(before)}.
الملفات المرفوعة: الحزمة، sound-retention-fix-report-ar.txt، sound-retention-fix-test-results.zip، sound-retention-fix-SHA256SUMS.txt.
مجلد Google Drive: https://drive.google.com/drive/folders/1xYHh4gJ8kAdRXf875CYU2oa--7vAVCGY
بعد الرفع تُنزّل الملفات وتُقارن بصمات SHA-256 بأصولها؛ يُحفظ الإيصال النهائي في drive-verification.json محليًا. وجود رابط المجلد في هذا التقرير وحده لا يثبت الرفع؛ الإيصال يثبت المطابقة.
التصحيح ضمن المهمة الثانية، والتطوير متوقف بعد التسليم بانتظار مراجعتك وتجربتك البشرية واعتمادك. لا تثبيت شخصي ولا نشر ولا بدء للمهمة الثالثة.
'''
    report_path=OUT/'sound-retention-fix-report-ar.txt';report_path.write_text(report,'utf8')
    evidence=OUT/'sound-retention-fix-test-results.zip'
    names=['source-tests.json','source-tests.log','packaged-tests.json','packaged-tests.log',
           'final-test-summary.json','scope-verification.json','package-verification.json',
           'reproduction-before-fix.log','focused-tests.log','nvda_user_state.json']
    names += [f'nvda_{v}_{l}.{ext}' for v in ('2026_1','2026_3_1') for l in ('ar','en') for ext in ('json','log')]
    with zipfile.ZipFile(evidence,'w',zipfile.ZIP_DEFLATED) as z:
        for name in names:z.write(OUT/name,name)
        for p in (OUT/'initial-nvda-attempts').glob('*'):
            if p.suffix in ('.log','.json'):z.write(p,'initial-nvda-attempts/'+p.name)
    files=[package,report_path,evidence]
    (OUT/'sound-retention-fix-SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in files),'utf8')
    print(json.dumps(summary,ensure_ascii=True))


if __name__=='__main__':main()
