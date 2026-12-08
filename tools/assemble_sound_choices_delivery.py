"""Assemble authorized report, test-only evidence and SHA-256 manifest."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/sound_choices_task2'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    package = OUT / 'awqati-8.2.9-dev20261201.1.nvda-addon'
    pin = sha(package)
    sources = json.loads((OUT/'source-tests.json').read_text('utf8'))
    extracted = json.loads((OUT/'packaged-tests.json').read_text('utf8'))
    assert sources['passed'] and extracted['passed']
    runs = []
    for version in ('2026_1', '2026_3_1'):
        for language in ('ar', 'en'):
            result = json.loads((OUT/f'nvda_{version}_{language}.json').read_text('utf8'))
            assert result['passed'] and result['exitCode'] == 0 and not result['errorsInLog']
            assert result['packageSHA256'] == pin
            runs.append(result)
    state = json.loads((OUT/'nvda_user_state.json').read_text('utf8'))
    assert all(state.values())
    verification = json.loads((OUT/'package-verification.json').read_text('utf8'))
    assert verification['sha256'] == pin
    base = ROOT/'docs/sound_layout_task1/awqati-8.2.8-dev20261201.1.nvda-addon'
    assert sha(base) == verification['baselineSHA256']
    with zipfile.ZipFile(base) as before, zipfile.ZipFile(package) as after:
        protected = [n for n in before.namelist() if n.startswith('globalPlugins/awqati/domain/') or n.endswith(('.wav','.mp3'))]
        assert all(before.read(n) == after.read(n) for n in protected)
        assert before.read('locale/ar/LC_MESSAGES/calendar_converter.mo') == after.read('locale/ar/LC_MESSAGES/calendar_converter.mo')
        assert after.testzip() is None
    scope = dict(allDomainAndAudioBytesUnchanged=True, protectedEntries=len(protected),
                 converterCatalogBytesUnchanged=True, baselineSHA256=sha(base))
    (OUT/'scope-verification.json').write_text(json.dumps(scope,indent=2),'utf8')
    summary = dict(package=str(package),sha256=pin,bytes=package.stat().st_size,
                   sourceTests=sources['tests'],packagedTests=extracted['tests'],
                   nvdaSessions=len(runs),nvdaChecks=sum(len(r['checks']) for r in runs),
                   allFinalTestsPassed=True,humanListening=False,physicalBraille=False,ARM64=False,
                   personalProfileNotOpened=True,installedInPersonalNVDA=False,published=False,
                   all43SettingsOutputsVerified=True,task3Started=False)
    (OUT/'final-test-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
    live = '\n'.join(f"- NVDA {r['version']}، اللغة {r['language']}: {len(r['checks'])} تحققًا، خروج صفر، دون ERROR في السجل." for r in runs)
    report = f'''إضافة أوقاتي — تقرير المهمة الثانية: القوائم المنسدلة للأصوات
تاريخ التسليم: 1 ديسمبر 2026، توقيت الرياض
الإصدار التجريبي: 8.2.9-dev20261201.1

1. النتيجة وحدود النطاق
أُنجز ربط القائمة الأصلية wx.Choice بمواضع الصوت الثلاثة والأربعين: 20 موضعًا للصلوات الخمس، و9 للشروق ومنتصف الليل والثلث الأخير، وموضع الساعة، و13 للأذكار. البنية مشتقة من الحزمة المرجعية 8.2.8-dev20261201.1. لم تُثبّت في NVDA الشخصي ولم تُنشر، ولم تبدأ المهمة الثالثة. لا تعني نتائج الأتمتة اكتمال تجربة الاستماع البشرية أو سطر برايل المادي.

2. مراجعة البنية المرجعية
استُخدمت context وenumerate وSoundEntry.label وvalidate_reference من طبقة المهمة الأولى، وSoundStagingSession للتجهيز والتثبيت والتراجع. بقيت domain/sound_layout.py وdomain/settings.py وسائر ملفات المجال مطابقة بايتًا ببايت للحزمة المرجعية. لا تغيير للمخطط أو لمحرك فك MP3 أو جدولة التنبيهات. بقيت التسجيلات المرفقة الخمسة عشر كما هي، وهي موارد تجريبية مؤقتة وليست تسجيلات نشر معتمدة. بقي كتالوج محوّل التواريخ الثنائي مطابقًا أيضًا.

3. الملفات البرمجية
جميع المسارات التالية داخل {ROOT / 'addon/globalPlugins/awqati'}:
- nvda_adapter/sound_choices.py: نموذج قائمة قابل للاختبار، مبني على الكتالوج الموحد والمسودة، وترتيب ثابت ومراجع مستقرة وأسماء نطاقات وحالة الملف غير المتاح.
- nvda_adapter/settings_panel.py: توسيع AlertOutputEditor المشترك بجميع المواضع؛ قائمة صوت، إضافة، تجربة، إيقاف؛ فحص الكتالوج في الخلفية؛ وجهات محدودة؛ حماية التركيز عند اكتمال الإضافة؛ إيقاف التجربة عند إزالة موضعها أو إغلاقه والحفظ والإلغاء.
- nvda_adapter/sound_staging.py: لقطة للملفات المجهزة بحسب السياق، واحترام وجهة المشاركة المختارة صراحةً عند كون المصدر ملفًا خاصًا موجودًا؛ لا حذف أو نقل للمصدر.
- infrastructure/audio_files.py: استبعاد الملفات المؤقتة والاحتياطية الشائعة والمراجع غير الآمنة من التعداد؛ استمرار استبعاد الملفات التالفة بالفحص المعتمد.
- nvda_adapter/audio_service.py: خيار strict للمعاينة يمنع تشغيل بديل إذا اختفى الملف المختار بين تحميل القائمة والضغط على التجربة. بقية المستهلكين يحتفظون بالسلوك السابق، ومحرك WAV/MP3 نفسه لم يُعد بناؤه.
حُدث كتالوج الواجهة العربية nvda.po، وجُمّع nvda.mo داخل الحزمة. الإنجليزية هي لغة المصدر. حُدث دليلا addon/doc/ar وaddon/doc/en بصيغتي Markdown وHTML، ومصدراهما في docs، وسجل changelog.md.
الاختبارات: tests/test_sound_choices.py، وتعديل محدد في tests/test_settings_reorganization.py للسماح باستدعاء إيقاف المعاينة قبل الحفظ مع استمرار مقارنة بقية مسار الحفظ بالمرجع. أدوات البناء والفحص والتقرير تبدأ بأسماء sound_choices أو run_sound_choices أو package_sound_choices أو assemble_sound_choices داخل tools. الفرق النصي التفصيلي مع 8.2.8 محفوظ محليًا في source-changes.patch؛ لا يدخل أرشيف نتائج الاختبارات المرفوع.

4. سلوك القوائم ونطاقات المشاركة
الترتيب: الاختيار الافتراضي المناسب، ثم الملفات الخاصة بالحدث، ثم المشتركة بحسب ترتيب السياق، ثم الموارد المرفقة المناسبة المتاحة. ملفات المستخدم تحتفظ باسمها وامتدادها، وتضاف عبارة «هذا الحدث» أو «تنبيهات مشتركة» أو «أذان مشترك» أو «أذكار مشتركة» لتمييز الأسماء المتكررة. أسماء المرفقات تأتي من هوية المورد ولغة NVDA، وليس من تخمين الاسم.
قوائم الأذان تعرض مجلد الصلاة والمرحلة وshared/adhan. تحتفظ طبقة التخزين بصلاحية shared/alerts القديمة؛ ويظهر الاختيار المحفوظ من ذلك النطاق إذا كان محددًا بالفعل. لا تعرضه القائمة لاختيارات أذان جديدة ولا كوجهة إضافة جديدة. هذا قيد عرض محدود يحافظ على إعدادات المهمة الأولى دون مسحها أو تغيير مخططها.
بقية مراحل الصلاة والمراحل التسع للأحداث تستعمل مجلدها الخاص وshared/alerts. الساعة تستعمل time/clock وshared/alerts والمورد clock.chime. الأذكار الثلاثة عشر تستعمل مجلداتها المعرفة وshared/adhkar وshared/alerts. لا تُضاف خدمات ربع ساعة أو أنواع تنبيه جديدة، ولا إجراء صوت ونطق للأذكار المتكررة.
غياب المجلد أو فراغه لا يعطّل القائمة ولا ينشئ مجلدات. الملف المحفوظ المفقود أو التالف يبقى محددًا بعبارة «غير متاح» دون تبديل المرجع؛ تتعطل تجربته. عند تعذر قراءة الكتالوج تظهر رسالة نصية ويظل الاختيار الافتراضي والاختيار المحفوظ وإضافة الملف متاحة. تُفحص الأصوات الجديدة في عامل خلفي، ولا يبدأ أي صوت بمجرد التنقل بالأسهم.

5. الإضافة والمعاينة والحفظ
زر الإضافة يستعمل wx.FileDialog الأصلي لـWindows مع WAV وMP3، ثم wx.SingleChoiceDialog لوجهة الحدث أو نطاق مشاركة مناسب فقط. الوجهة الأولى خاصة بالحدث. لا إدخال لمسارات وجهة عشوائية. يتم فحص الملف وتجهيزه في .settings-staging، وتعلن الواجهة جاهزيته في المسودة؛ لا يُنشأ المجلد النهائي حتى الحفظ. الاسم والمحتوى المتطابقان يعيدان استخدام النسخة الموجودة في الوجهة؛ المحتوى المختلف بالاسم نفسه ينتج تعارضًا واضحًا دون استبدال أو إعادة تسمية خفية. عند اختيار وجهة مشتركة صراحةً من مصدر خاص، تُجهز نسخة للوجهة المشتركة مع بقاء الأصل.
التجربة يبدؤها الزر وحده وتعمل مع WAV/MP3 داخل NVDA. الإيقاف متاح أثناء المعاينة، ويعمل الأمر العام «إيقاف الصوت الجاري» أيضًا. لا اختصار افتراضي جديد. التنبيهات الفعلية تتقدم على المعاينات وفق آلية AudioService الموجودة. لا مشغّل خارجي ولا إيقاف لنطق NVDA أو صوت البرامج الأخرى. اختبار عدم إلغاء النطق يراقب speech.cancelSpeech؛ لا يدعي اختبار أصوات جميع البرامج الخارجية فعليًا.
الاختيار والتجربة يعدّلان المسودة وحدها. تطبيق يثبت الملف المحدد ويحفظ؛ موافق يستخدم مسار الحفظ نفسه ثم يغلق وفق NVDA؛ إلغاء يهمل ما لم يطبق. تطبيق ثم تعديل ثم إلغاء يحتفظ بالمطبق فقط. فشل التثبيت أو حفظ الإعدادات يستخدم التراجع المعتمد دون مراجع معلقة. تغيير الصوت أو الرجوع إلى الافتراضي لا يحذف الملفات النهائية. الملفات التي أضيفت في مسودة ثم أُلغيت أو لم تُحدد عند الحفظ لا تصبح ملفات مكتبة نهائية.

6. نتائج اختبارات المصدر
نجح {sources['tests']} اختبارًا دون فشل أو أخطاء أو اختبارات متخطاة. تشمل مصفوفة جميع السياقات الـ43، ترتيب الأصوات وعزلها، الملفات الفارغة والمفقودة والتالفة، الأسماء العربية والإنجليزية واسم Windows طويل مختلط بالعربية والإنجليزية، التعارض وإعادة الاستخدام، الخاصة والمشتركة، التجهيز والتراجع وفشل الحفظ، والاحتفاظ بالملف النهائي. تشمل أيضًا سلامة الجدولة والإقامة والكتم وساعات الهدوء وإعدادات الأذكار والساعة والمنبهات والمؤقتات الموجودة ودعم MP3. لم تُعد الحسابات الفلكية الموسعة غير المتأثرة.

7. نتائج اختبارات الحزمة
نجح {extracted['tests']} اختبارًا على وحدات الحزمة المستخرجة دون فشل أو أخطاء أو تخطٍّ. يتحقق العداء من مصدر كل وحدة awqati المستوردة وأنها من مجلد الحزمة. الحزمة سليمة ZIP، وجميع ملفات Python فيها قابلة للترجمة. تمت مقارنة {len(protected)} عنصرًا من ملفات المجال والصوت مع المرجع دون اختلاف.

8. نتائج NVDA الفعلية المعزولة
{live}
الإجمالي {summary['nvdaChecks']} تحققًا في أربع جلسات نهائية على بصمة الحزمة المذكورة أدناه. جرى إنشاء القوائم الفعلية في إعدادات NVDA، وقراءة أسمائها عبر واجهة NVDA للإتاحة، والتحقق من ترتيب العناصر وأسمائها وحالة الإيقاف. شملت التجربة إضافة MP3 إلى مجلد الساعة وWAV إلى نطاق مشترك، والتجربة والإيقاف، وتطبيق ثم تعديل ثم إلغاء، وإعادة فتح الإعدادات، وبقاء الملف بعد العودة للافتراضي. استُبدلت استجابات نوافذ اختيار الملف والوجهة بقيم اختبار آلية في سيناريو الإضافة؛ أما عناصر القوائم والأزرار والإعدادات والتجهيز والحفظ والصوت فهي حقيقية. أنشئ أيضًا FileDialog الأصلي للتحقق من مرشّح WAV/MP3، دون اختيار يدوي بشري.
شملت انحدارات الصوت WavePlayer الحقيقي، وWAV وMP3 بصيغ CBR/VBR وملفات ستيريو، واستجابة حلقة الواجهة، وأمر الإيقاف العام عبر مسار أوامر NVDA، وعدم إلغاء نطقه، وعدم تشغيل برنامج خارجي. بقيت عمليات NVDA الشخصية موجودة، ولم يُفتح ملفها الشخصي، ولم ينتقل سطح المكتب النشط.
لا إثبات هنا للاستماع البشري الفعلي أو جودة التسجيلات أو جهاز برايل مادي أو ARM64. لم تختبر الجلسة ضغط مستخدم حقيقي على جميع الأسهم وTab؛ ترتيب العناصر وأسماؤها وأحداث الاختيار فُحصت آليًا بعناصر أصلية. زر موافق يعتمد مسار onSave نفسه الذي اختُبر بتطبيق ثم إغلاق؛ لم يُحقن ضغط يدوي مستقل على موافق.

9. المحاولات الأولية المحفوظة
ظهر أولًا توقع قديم في اختبار ثبات مسار الحفظ؛ عُدل بدقة لتوثيق إيقاف المعاينة قبل الحفظ ومقارنة ما عداه. احتاج إنشاء سطح المكتب الخاص إلى تشغيل العداء خارج قيد العزل المعتاد؛ نجحت المراجعة التلقائية ولم يُفتح سطح المكتب الشخصي. صُحح استدعاء أداة NVDA للإتاحة إلى getNVDAObjectFromEvent، وصُحح تحقق وجود MP3 في الأداة ليجري دون فكّه على خيط COM الخاص بالواجهة. زيد حد زمن العملية الاختبارية لأن فحص 43 واجهة مع اختبارات الصوت تجاوز الحد القديم. في حزمة وسيطة ظهرت مهلة واحدة لإيقاف MP3 عبر توجيه الإيماءة على 2026.3.1 بالإنجليزية، وهو نمط سُجل أيضًا في المهمة الأولى؛ تبقى المحاولة ضمن أدلة النتائج ولا تُحسب نجاحًا. النتائج النهائية أعلاه منفصلة ومثبتة ببصمتها. تُحفظ المحاولات الوسيطة والفاشلة في أرشيف النتائج مع توضيح بصماتها.

10. طريقة المراجعة البشرية وإعادة الاختبار
استخدم نسخة NVDA تجريبية مستقلة أو بيئة Windows اختبارية منفصلة عن ملفك الشخصي. لا تثبت هذه الحزمة في نسختك الشخصية الآن. افتح قائمة NVDA، ثم التفضيلات، ثم الإعدادات، ثم فئة أوقاتي. اختر قسم الصلاة، وحدد كل صلاة ومرحلة، ثم إجراءً يدعم الصوت. تحقق أن NVDA وبرايل يقرآن اسم الحدث والمرحلة عند الوصول إلى قائمة الصوت. تنقل بالأسهم وتأكد أن الصوت لا يبدأ تلقائيًا. انتقل بـTab إلى الإضافة والتجربة والإيقاف. كرر مع الشروق ومنتصف الليل والثلث الأخير، والساعة، والأذكار الأربعة والتسعة المتكررة، ثم كرر بعد تغيير لغة NVDA إلى الإنجليزية وإعادة تشغيل النسخة الاختبارية.
أضف WAV ثم MP3؛ جرّب وجهة خاصة وأخرى مشتركة. استمع، وأوقف بزر الإيقاف وبالأمر العام بعد تخصيصه من تخصيص اختصارات الإدخال. جرّب ملفًا بالاسم نفسه ومحتوى مختلف، وتحقق من قراءة رسالة التعارض. جرّب تطبيق ثم اختيارًا جديدًا ثم إلغاء، وأعد فتح الإعدادات للتحقق من بقاء المطبق. اختبر موافق والإغلاق، وفقد ملف محفوظ، وبقاء التركيز عند الانتقال إلى إعداد آخر أثناء التحضير. يبقى هذا قبولًا بشريًا مطلوبًا، ولا تستنتجه الأتمتة.
أمر المصدر الكامل:
& '{ROOT / 'development_baseline/python-test-runner/python.exe'}' -B '{ROOT / 'tools/run_sound_choices_checks.py'}'
أمر الحزمة المستخرجة:
& '{ROOT / 'development_baseline/python-test-runner/python.exe'}' -B '{ROOT / 'tools/run_sound_choices_checks.py'}' --package
أمر جلسات NVDA المعزولة، وقد يتطلب إذن تشغيل سطح مكتب اختبار:
& '{ROOT / 'development_baseline/python-test-runner/python.exe'}' -B '{ROOT / 'tools/run_sound_choices_nvda_checks.py'}'
هذه الأوامر لا تشغّل run_checks.py العام ولا تعيد بناء الإصدارات المستقرة.
للتعطيل أو الحذف لاحقًا داخل النسخة الاختبارية: متجر إضافات NVDA ثم الإضافات المثبتة، ثم أوقاتي، ثم تعطيل أو إزالة وإعادة تشغيل النسخة الاختبارية. للتحديث التجريبي اختر حزمة أحدث داخل تلك النسخة فقط. لا يلزم حذف ملفات أصوات المستخدم عند تغيير الاختيار.

11. ملفات التسليم
المجلد المحلي: {OUT}
الحزمة المتحقق منها: {package}
حجمها: {package.stat().st_size} بايت.
SHA-256: {pin}
الحزمة المرجعية السابقة بقيت دون تغيير: {sha(base)}.
ملفات التسليم: الحزمة، sound-choices-task2-report-ar.txt، sound-choices-task2-test-results.zip، SHA256SUMS.txt.
مجلد Google Drive المعثور عليه عبر البحث: https://drive.google.com/drive/folders/1xYHh4gJ8kAdRXf875CYU2oa--7vAVCGY
يُحفظ إيصال الرفع والتحقق من البصمات والأحجام محليًا في drive-verification.json بعد اكتمال الرفع. لا يُعد وجود رابط المجلد في التقرير وحده إثباتًا للرفع؛ الإيصال هو دليل التحقق.
التسليم للتقييم، مع توقف التطوير بعد المهمة الثانية وعدم بدء المهمة الثالثة.
'''
    (OUT/'sound-choices-task2-report-ar.txt').write_text(report,'utf8')
    evidence = OUT/'sound-choices-task2-test-results.zip'
    names = ['source-tests.json','source-tests.log','packaged-tests.json','packaged-tests.log',
             'final-test-summary.json','scope-verification.json','package-verification.json','translation-verification.json','prior-package-preservation.json',
             'nvda_user_state.json','initial-nvda-failure.json','initial-nvda-failure.log',
             'initial-MF-probe-failure.json','initial-MF-probe-failure.log','initial-timeout.log']
    names += [f'nvda_{v}_{l}.{ext}' for v in ('2026_1','2026_3_1') for l in ('ar','en') for ext in ('json','log')]
    with zipfile.ZipFile(evidence,'w',zipfile.ZIP_DEFLATED) as archive:
        for name in names:
            archive.write(OUT/name,name)
        for path in (OUT/'intermediate-package-checks').glob('*'):
            if path.suffix in ('.json','.log'):
                archive.write(path,'intermediate-package-checks/'+path.name)
    delivery = [package,OUT/'sound-choices-task2-report-ar.txt',evidence]
    (OUT/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in delivery),'utf8')
    print(json.dumps(summary,ensure_ascii=True))


if __name__ == '__main__':
    main()
