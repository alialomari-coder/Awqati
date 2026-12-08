"""Validate final evidence, assemble an Arabic report and hash delivery files."""
from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'docs/sound_final_task4'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text('utf8'))
def main():
 package=OUT/'awqati-8.2.10-dev20261202.1.nvda-addon'
 pin=sha(package);code=[read(OUT/(n+'-tests.json')) for n in ('source','packaged')]
 assert all(x['passed'] and not x['errors'] and not x['failures'] and not x['skipped'] for x in code)
 native=[]
 for prefix in ('','keyboard_','delivery_'):
  for version in ('2026_1','2026_3_1'):
   for lang in ('ar','en'):
    path=OUT/f'{prefix}nvda_{version}_{lang}.json';r=read(path)
    assert r['passed'] and not r['errorsInLog'] and r['exitCode']==0 and r['packageSHA256']==pin,path
    assert r['language'].startswith(lang)
    assert r['version'].startswith(version.replace('_','.'))
    native.append(dict(file=path.name,version=r['version'],language=r['language'],checks=len(r['checks'])))
 for name in ('nvda_user_state.json','keyboard_nvda_user_state.json','delivery_nvda_user_state.json'):
  assert all(read(OUT/name).values()),name
 before=read(OUT/'keyboard-process-before.json');after=read(OUT/'keyboard-process-after.json');assert set(before)<=set(after)
 log=(OUT/'source-tests.log').read_text('utf8')
 unique=len(set(re.findall(r'^(test_\S+ \([^\n]+\)) \.\.\.',log,re.M)))
 summary=dict(version='8.2.10-dev20261202.1',sourceTests=code[0]['tests'],packagedTests=code[1]['tests'],
   uniqueTestsPerRuntime=unique,nativeSessions=len(native),nativeChecks=sum(x['checks'] for x in native),nativeRuns=native,
   allFinalChecksPassed=True,productionCodeChanged=False,ownerReportedAlarmTimerHumanAcceptance=True,
   humanListeningThisTask=False,physicalKeyboardHumanWalkthrough=False,physicalBraille=False,arm64=False,
   personalProfileOpened=False,officiallyPublished=False,packageSHA256=pin)
 (OUT/'final-test-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
 (OUT/'initial-attempts.txt').write_text('''محاولات أدوات التحقق، وليست أعطالًا إنتاجية:
1. أداة التغليف توقعت تغيير manifest العربي؛ تبين أنه لا يحتوي حقل version. صُحح التوقع إلى manifest الرئيسي وحده قبل بدء الاختبارات. الحزمة الحالية تغيّر version فقط.
2. رفض Windows إنشاء سطح مكتب خاص ضمن العزل المعتاد (WinError 5). شُغل العداء بصلاحية معتمدة دون تبديل سطح مكتب المستخدم.
3. نجحت 76 حالة لوحة مفاتيح أولية، لكن مراقب العمليات عدّ عملية NVDA من عداء التكامل المتزامن ضمن العمليات الواجب حفظها. انتهى ذلك العداء طبيعيًا، فأظهر المراقب personalNVDAProcessPreserved=False. حُفظت الجولة في initial-keyboard-monitor، ولا تدخل في إجمالي النجاح النهائي.
4. رفضت المراجعة الآلية إعادة التشغيل لهذا السبب. فُحصت العمليات للقراءة فقط، وأضيف قفل التنفيذ المتتابع وحفظ PID قبل وبعد وفحص تمهيدي لسطح المكتب وتقييد ملف التعريف. وافقت المراجعة على إعادة الفحص بعد هذه الضمانات؛ نجحت البيئات الأربع، وبقيت مجموعة عمليات البداية محفوظة في النهاية. لم يُستخدم إنهاء عمليات بالاسم أو إرفاق بنسخة المستخدم؛ مهلة العداء تملك فقط مقبض الطفل الذي أنشأته.
''','utf8')
 report=OUT/'sound-final-task4-report-ar.txt'
 report.write_text(REPORT.format(tests=code[0]['tests'],unique=unique,native=summary['nativeChecks'],sha=pin,bytes=package.stat().st_size),'utf8')
 evidence=OUT/'sound-final-task4-test-evidence.zip'
 prior=[('sound_layout_task1','sound-layout-task1-report-ar.txt'),('sound_choices_task2','sound-choices-task2-report-ar.txt'),
        ('sound_choices_retention_fix','sound-retention-report-ar.txt'),('personal_timer_sound_choices_task3','editor-sound-report-ar.txt')]
 # Inventory actual report names instead of fabricating a prior report filename.
 with zipfile.ZipFile(evidence,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in sorted(OUT.rglob('*')):
   if p.is_file() and not any(x in ('package','cloud-readback') for x in p.relative_to(OUT).parts) and p.suffix in ('.log','.json','.txt') and p.name not in (report.name,'sound-final-task4-SHA256SUMS.txt','local-delivery-verification.json','drive-upload-metadata.json','download-comparison.json'):
    z.write(p,'current/'+p.relative_to(OUT).as_posix())
  for folder,_ in prior:
   base=ROOT/'docs'/folder
   for p in sorted(base.glob('*')):
    if p.is_file() and ('report' in p.name or p.name in ('final-test-summary.json','package-verification.json')):
     z.write(p,'prior/'+folder+'/'+p.name)
  previous=ROOT/'docs/personal_timer_sound_choices_task3'
  for p in sorted(previous.glob('*without_resources.json')):z.write(p,'prior/personal_timer_sound_choices_task3/'+p.name)
  for p in sorted((ROOT/'tools').glob('*sound*')):
   if p.is_file() and p.suffix=='.py':z.write(p,'reproduction/tools/'+p.name)
  z.write(ROOT/'tools/run_on_this_day_nvda_probe.py','reproduction/tools/run_on_this_day_nvda_probe.py')
  names=re.findall(r'"(test_[^"]+)"',(ROOT/'tools/run_sound_final_checks.py').read_text('utf8'))
  for name in sorted(set(names)):
   p=ROOT/'tests'/(name+'.py')
   if p.exists():z.write(p,'reproduction/tests/'+p.name)
  for p in sorted((ROOT/'tests/fixtures/audio_mp3').glob('*')):
   if p.is_file():z.write(p,'reproduction/tests/fixtures/audio_mp3/'+p.name)
 sums=OUT/'sound-final-task4-SHA256SUMS.txt'
 sums.write_text(''.join(f'{sha(p)}  {p.name}  {p.stat().st_size} bytes\n' for p in (package,report,evidence)),'utf8')
 files=[dict(path=str(p.resolve()),bytes=p.stat().st_size,sha256=sha(p)) for p in (package,report,evidence,sums)]
 (OUT/'local-delivery-verification.json').write_text(json.dumps(dict(files=files),ensure_ascii=False,indent=2),'utf8')
 print(json.dumps(summary,ensure_ascii=True))

REPORT='''إضافة أوقاتي — المهمة الرابعة: التكامل النهائي واختبارات الانحدار وتجهيز التسليم
2 ديسمبر 2026، الرياض — إصدار تجريبي 8.2.10-dev20261202.1

النتيجة والتوصية
اجتازت الحزمة اختبارات التكامل والانحدار المحددة. لم يثبت خلل إنتاجي يستلزم تعديل الشفرة. أوصي باعتماد التكامل تقنيًا كحزمة تجريبية مسلّمة للمراجعة؛ يظل قرار الاعتماد النهائي للمالك. لا يُعد ذلك نشرًا رسميًا أو شهادة باختبار بشري شامل لجميع الواجهات.
يُسجل تأكيد المالك الوارد في طلب المهمة بنجاح الاختبار العملي للقوائم في المنبهات الشخصية والمؤقتات بوصفه دليلًا بشريًا سابقًا، ولا ينسب إلى الاختبارات الآلية الحالية ولا يفترض أنه شمل كل لغة وإصدار.

الأساس والإصدار
الأساس المعتمد 8.2.10-dev20261201.1، ببصمة 51b80f9349b243129f174cd377ae6aefa260c665b50e1f3654998a0463a840cb.
احتُفظ بتقارير المهام الأولى والثانية وتصحيح الاحتفاظ والثالثة مرجعًا. لم تُعدل الحزم أو التقارير السابقة. رُفع تسلسل الإصدار التجريبي إلى تاريخ المهمة، مع تغيير version في manifest.ini الرئيسي فقط؛ ملف manifest العربي لا يملك حقل إصدار. ظلت بقية عناصر الحزمة الـ1652 مطابقة بايتًا ببايت، وكذلك جميع ملفات Python الـ151 بين المصدر والحزمة. الموارد الصوتية الخمسة عشر بقيت مرفقة كما هي، ولم تدخل الحزمة بيانات الاختبار.
الحزمة: awqati-8.2.10-dev20261202.1.nvda-addon
الحجم: {bytes} بايت. SHA-256: {sha}

مراجعة التكامل
تغطي البنية 45 سياقًا: 20 للصلوات الخمس ومراحلها الأربع، و9 للشروق ومنتصف الليل والثلث الأخير ومراحلها الثلاث، و1 للساعة، و4 للأذكار والأوراد و9 للدورية، و1 للمنبهات و1 للمؤقتات.
تُعرض الملفات المباشرة من مجلد السياق والمجلدات المشتركة المسموح بها. قائمة الأذان الجديدة تعرض shared/adhan؛ المرجع القديم المحفوظ في shared/alerts يبقى ظاهرًا وصالحًا إذا كان محددًا سابقًا. بقية التنبيهات تشترك في shared/alerts، والأذكار تضيف shared/adhkar. لم تتسع هذه الحدود.
عرض أسماء ملفات المستخدم وامتداداتها يبقى كما هو بالعربية والإنجليزية؛ تترجم أسماء الموارد المرفقة وتسميات النطاق فقط. اختبار إضافي مر على 45 سياقًا باللغتين. واختبار تكامل إضافي حفظ ملفًا مشتركًا واحدًا في الإعدادات والمنبه والمؤقت، ثم غير اختيار الساعة وألغى تغيير الذكر؛ بقيت بقية المراجع مستقلة ولم يظهر ملف صوتي إضافي أو يتغير محتوى الملف.

سلامة الملفات والحفظ
نجحت حالات عدم إنشاء المجلدات عند الفتح أو التعداد، إضافة WAV وMP3 وتجهيزهما، المعاينة والإيقاف، حفظ جميع الإضافات الناجحة حتى غير المحددة، والإلغاء دون مساس بالمحفوظ. تغيير الصوت أو العودة للافتراضي لا يحذف ملفًا نهائيًا. اختيار المرجع المشترك في وظيفة أخرى لا ينسخه.
شملت اختبارات البيانات الاصطناعية فشل النسخ وفشل نقل منتصف المجموعة وفشل حفظ JSON وإعادة المحاولة وفقد ملف مجهز وتعارض الأسماء باختلاف المحتوى والملفات التالفة والمفقودة. التراجع يحافظ على الإعدادات والملفات السابقة ويرجع المنقول الجديد فقط. بقي حد صوت المؤقت 30 ثانية شاملاً التسجيلات المشتركة وMP3. اختُبرت المراجع الحالية والمرفقة والمشتركة والقديمة وفق سياسة التقاعد المعتمدة؛ لا هجرة جديدة أو كتابة عند مجرد القراءة.
بقي القيد الموثق سابقًا: لا ضمان لذرية ملفات الصوت وJSON إذا انقطعت الطاقة أو قُتلت العملية بين الخطوتين. التراجع يغطي الاستثناءات التشغيلية المكتشفة؛ لم يُختبر قتل العملية أو انقطاع الطاقة. وفشل حفظ المؤقت يغلق محرره وفق السلوك المعتمد ويتطلب إعادة فتحه للمحاولة؛ ليس تغييرًا في هذه المهمة.

الاختبارات الآلية خارج NVDA
نجح {tests} تنفيذ اختبار unittest على المصدر و{tests} على الحزمة المستخرجة؛ {unique} معرف اختبار فريد لكل تشغيل، إذ يجمع المحمل بعض الفئات المستوردة مرة أخرى. لا فشل ولا خطأ ولا تخطٍ. المجموع {tests} لكل نسخة، وليس عددًا مضاعفًا لاختبارات مستقلة. يُثبت العداء أن وحدات awqati المحملة من المسار الصحيح (86 وحدة لكل تشغيل).
شملت الاختبارات خدمات الصوت والتجهيز والحفظ والمراجع ومشغّل MP3، ومنتجي التنبيهات والمجدول والأولوية وإعادة بناء اليوم والإقامة، وحساب الصلاة والليل، والمنبه والغفوة والمؤقت والدقات وساعة الإيقاف والإعدادات واستعادتها. لا تغيير في المحركات الحسابية أو الاختصارات أو إصدار مخطط الإعدادات.
لا تحل الاختبارات الآلية الحسابية محل مقارنة مواقيت ميدانية جديدة؛ أعيدت فحوص الانحدار المحددة مع إثبات تطابق الشفرة الحسابية بايتًا ببايت.

الاختبارات الفعلية داخل NVDA (مؤتمتة)
نُفذت 12 جلسة: ثلاث مجموعات في كل من NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية. إجمالي {native} تحققًا ناجحًا، دون ERROR في سجلات الجولات النهائية أو خروج غير صفري.
أربع جلسات تكامل، كل منها 421 تحققًا: جميع قوائم الإعدادات الـ43 وأسماؤها عبر IAccessible الخاص بـNVDA، وفتح المحررات والقوائم وحفظ الاختيارات وإعادة الفتح والإضافة والمعاينة والإيقاف WAV/MP3 والإلغاء واستقلال المنبه والمؤقت، وتطبيق ثم تعديل ثم إلغاء.
أربع جلسات لوحة مفاتيح، كل منها 19 تحققًا: تركيز القائمة، رسائل VK_DOWN الموجهة إلى مقبض Windows للقائمة وتحديث المسودة دون تشغيل تلقائي، وتنقل wx الأمامي والخلفي بين القائمة والإضافة، وقراءة اسم العنصر بواسطة NVDA وطلب نطقه، وطلبات نطق أثناء إرسال PCM إلى WavePlayer وبعد إيقاف المعاينة. استُخدم synth=silence، ولا يعني نجاح طلب النطق سماعه أو جودة لفظه. لم يُحقن إدخال في سطح مكتب المالك.
أربع جلسات تسليم أحداث، كل منها 278 تحققًا: أحداث استحقاق اصطناعية تغطي السياقات الـ45، وتحويل كل حدث إلى سياقه وملفه الصحيح، وقبوله في المجدول وبدء عرضه وتمرير PCM إلى WavePlayer الحقيقي وإيقافه وتحرير حجز التشغيل؛ مع بدء ساعة الإيقاف وإيقافها واستئنافها، وتمرير الدقتين الحقيقيتين. هذه أحداث مصطنعة بمواعيد قصيرة وصياغة رسالة اختبارية ومجدول إنتاجي مستقل داخل NVDA، وليست انتظارًا ليوم صلوات حقيقي أو اختبارًا جديدًا لمحركات حساب المواقيت. اكتمال المؤقت والتنبيه والغفوة والأولوية مثبت أيضًا باختبارات الانحدار الحتمية خارج NVDA.
تُستبدل استجابة مربع اختيار الملف باستجابة اصطناعية في أداة التكامل؛ لا ندعي تشغيله بشريًا. فحص لوحة المفاتيح موجه للقائمة ومتنقل wx، ولا يعادل ضغط Tab بشريًا عبر كل واجهة.

العزل والمحاولات السابقة
استخدمت الجلسات ملفات تعريف اصطناعية داخل development_baseline وعلى سطح مكتب Windows خاص؛ لم يُفتح ملف NVDA الشخصي ولم تُثبّت الحزمة فيه ولم يُبدل سطح مكتب المستخدم. تعطلت التحديثات والاتصالات التلقائية في الملفات الاصطناعية. تُحفظ معرفات العمليات قبل وبعد الجولات المصححة.
أُصلح خلل في أدوات المراقبة فقط: تزامن عدّاءان جعل أحدهما يحسب عملية اختبار الآخر ضمن عمليات المالك، ثم يعتبر خروجها الطبيعي إخفاق حفظ. رفضت المراجعة الآلية الإعادة حتى التحقق؛ أضيف قفل وفحص تمهيدي لسطح المكتب وحفظ PID وتقييد الملف الاصطناعي، ثم أعيدت الجولات بنجاح. تُحفظ الجولة الأولية منفصلة ولا تدخل أعداد النجاح النهائية. لا تصحيح إنتاجي ولا تغيير في الإضافة لهذا السبب.

الاستفادة من الأدلة السابقة وما لم يُختبر
اعتمدت أدلة نجاح الحزمة المرجعية في البيئات الأربع بعد استبعاد الموارد المرفقة (ضمن المهمة الثالثة)، ولم تُعد مصفوفة الغياب الموسعة لأن الشفرة والموارد متطابقة تمامًا في هذه المهمة. أُرفقت نتائجها تحت prior؛ لا تُحسب في الأعداد الحالية.
لم يجر استماع بشري جديد أو مسار يدوي شامل بلوحة المفاتيح لكل الإعدادات أو برايل مادي أو ARM64 أو تجربة انقطاع طاقة. تظهر تحذيرات NVDA الخاصة بعدم انتقال النافذة الأمامية على سطح المكتب غير النشط؛ ليست ERROR ولا إثباتًا لنطق بشري كامل. اختبار جلسات خاصة لا يثبت غياب كل سباق داخلي في NVDA، ومنها العارض الموثق سابقًا في WavePlayer 2026.1.

طريقة التشغيل والمراجعة
الحزمة مخصصة لنسخة NVDA تجريبية منفصلة: افتح قائمة NVDA ثم الأدوات ثم متجر الإضافات، واختر تثبيت من مصدر خارجي أو ملف، وحدد الحزمة وأعد تشغيل النسخة الاختبارية. لا يلزم تنفيذ كود Python للاستعمال. التحديث بتثبيت الحزمة الأحدث في النسخة الاختبارية. التعطيل أو الحذف من الإضافات المثبتة ثم إعادة التشغيل.
للمراجعة البشرية المختصرة: افتح التفضيلات ثم الإعدادات ثم أوقاتي، وانتقل بلوحة المفاتيح إلى أقسام الصلاة والساعة والأذكار. تحقق من قراءة اسم السياق والمرحلة والصوت، ثم جرب الصوت وأوقفه، وطبّق اختيارًا، وعدّل غيره وألغِه، وأعد الفتح للتحقق من بقاء المطبق. كرر بالإنجليزية في النسخة المعزولة. نجاح المالك السابق للمنبه والمؤقت مثبت ولا يلزم تكرار اختباره الموسع بلا سبب.

إعادة الاختبار من المشروع الحالي
& 'C:\\Users\\alial\\Awqati\\development_baseline\\python-test-runner\\python.exe' -B 'C:\\Users\\alial\\Awqati\\tools\\run_sound_final_checks.py'
& 'C:\\Users\\alial\\Awqati\\development_baseline\\python-test-runner\\python.exe' -B 'C:\\Users\\alial\\Awqati\\tools\\run_sound_final_checks.py' --package
& 'C:\\Users\\alial\\Awqati\\development_baseline\\python-test-runner\\python.exe' -B 'C:\\Users\\alial\\Awqati\\tools\\run_sound_final_nvda_checks.py'
& 'C:\\Users\\alial\\Awqati\\development_baseline\\python-test-runner\\python.exe' -B 'C:\\Users\\alial\\Awqati\\tools\\run_sound_keyboard_nvda_checks.py'
& 'C:\\Users\\alial\\Awqati\\development_baseline\\python-test-runner\\python.exe' -B 'C:\\Users\\alial\\Awqati\\tools\\run_sound_delivery_nvda_checks.py'
شغل أوامر NVDA بالتتابع. قد تتطلب سماح إنشاء سطح مكتب خاص. لا تستخدم عداء البناء العام لتغليف هذه الحزمة.

ملفات التسليم والتحقق السحابي
المجلد المحلي C:\\Users\\alial\\Awqati\\docs\\sound_final_task4.
الحزمة، وهذا التقرير، وsound-final-task4-test-evidence.zip، وsound-final-task4-SHA256SUMS.txt.
يحتوي الأرشيف سجلات المحاولات النهائية والأولية ونتائج المصدر والحزمة والتقارير السابقة وأدوات إعادة الاختبار، مع فهرس final-test-summary.json. ملف SHA256SUMS يسرد الحزمة والتقرير والأدلة؛ بصمة ملف البصمات نفسه محفوظة في local-delivery-verification.json منعًا لمرجع ذاتي.
الوجهة المعتمدة: https://drive.google.com/drive/folders/1xYHh4gJ8kAdRXf875CYU2oa--7vAVCGY . تم التحقق أن المجلد غير مشترك وبصلاحية المالك فقط. لا تُعدل أذونات المشاركة.
تُعد الملفات مسلّمة سحابيًا بعد نجاح الرفع وإعادة تنزيل الأربعة ومقارنة الحجم وSHA-256. إثبات هذه الخطوة هو download-comparison.json وdrive-upload-metadata.json المحليان اللذان ينشآن بعد التقرير، وروابط النتيجة النهائية في المحادثة. لا يفترض التقرير نجاح رفع لم ينفذ بعد.
التوقف بعد التسليم لمراجعة المالك واعتماده؛ لا نشر رسمي ولا تطوير تنزيل مكتبة الأصوات.
'''

if __name__=='__main__':main()
