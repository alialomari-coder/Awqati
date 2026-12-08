"""Create reviewable task-one deliverables from successful final evidence."""
from pathlib import Path
import hashlib
import json
import shutil
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/official_sound_library_task1'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text('utf8'))

def main():
    package=OUT/'awqati-8.2.11-dev20261206.1.nvda-addon'
    pin=sha(package)
    suites=[read(OUT/(label+'-tests.json')) for label in ('source','packaged')]
    assert all(r['passed'] and not r['failures'] and not r['errors'] for r in suites)
    native=[]
    for version in ('2026_1','2026_3_1','2026_3_2'):
        for lang in ('ar','en'):
            for prefix in ('','restart_'):
                path=OUT/f'{prefix}nvda_{version}_{lang}.json'
                result=read(path)
                assert result['passed'] and not result['errorsInLog'] and result['exitCode']==0
                assert result['packageSHA256']==pin
                assert result['version']==version.replace('_','.')
                native.append(dict(file=path.name,version=result['version'],language=result['language'],checks=len(result['checks'])))
    assert all(read(OUT/'nvda_user_state.json').values())
    summary=dict(sourceTests=suites[0]['tests'],packagedTests=suites[1]['tests'],nativeSessions=len(native),
        nativeChecks=sum(r['checks'] for r in native),native=native,packageSHA256=pin,
        officialRecordings=101,operationalWAV=12,humanListening=False,
        physicalKeyboardWalkthrough=False,installerDialogTested=False,
        isolatedUpgradeByArchiveReplacement=True,personalNVDAProfileOpened=False,taskTwoImplemented=False)
    (OUT/'final-test-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
    shutil.copyfile(ROOT/'addon/globalPlugins/awqati/data/sound_catalog.json',OUT/'sound_catalog.json')
    report=OUT/'تقرير-المكتبة-الصوتية.txt'
    report.write_text(f'''أوقاتي — تسليم تجريبي للمكتبة الصوتية الأساسية
الإصدار: 8.2.11-dev20261206.1
التاريخ: 6 ديسمبر 2026

ما أنجز
استخدم أرشيف Sound-Library.zip المعتمد وحده. يحتوي 101 تسجيل MP3، وقد طابقت بايتات كل تسجيل وبصمته الأصل دون إعادة ترميز أو تغيير اسم الملف. لم يستخدم المجلد القديم -Sound-Library لأنه يتضمن تسجيلات أذان وإقامة مستبعدة. بصمة الأرشيف المعتمد:
a4ce15c14e04b89d32aee0623299319b8b6920553a6a29c0800e6e88383b5c1a

الفهرس sound_catalog.json يحدد المعرف المستقر والمسار والوظائف واللغات واسمي العرض والصيغة والبصمة. يسجل كذلك 49 مجلدًا وظيفيًا، بما فيها المجلدات الفارغة. ملف folder-mapping.tsv يربط المجلدات المصدرية بسياقات الإضافة ومجلدات المستخدم. يحافظ مولد الفهرس على المعرفات القائمة عند إضافة ملفات لاحقًا؛ لا تعاد مطابقة الملفات القديمة بتشابه الأسماء.

التسجيلات في ar للعربية، وفي en للإنجليزية، والتسجيلات المشتركة للغتين، مع أسماء عرض مترجمة. أذكار en تبقى للواجهة الإنجليزية حتى عندما تكون الكلمات المنطوقة عربية. فحص الخيارات يعتمد على الفهرس ووجود الملف؛ فك الترميز والتحقق الفعلي عند التشغيل يجريان في عامل خلفي.

قائمة صوت الأذان الحالية لكل صلاة أصبحت تعرض إعلانات دخول وقت الصلاة الخاصة بها. لا يوجد إعداد مستقل للإعلانات. تربط أصوات Shared Prayer Sounds بالمرحلة المناسبة لجميع الصلوات دون نسخ الملف خمس مرات. مجلد At Prayer Time فارغ في الأرشيف الحالي لكنه مدرج في الخريطة وجاهز لاستقبال إعلانات مشتركة لاحقًا. لا يوجد تسجيل أذان أو إقامة شرعي ضمن الملفات الـ101.

بقي حقل حفظ الاختيار ومراجع الأصوات الشخصية كما هما. تظل مجلدات prayers/fajr/adhan للأصوات الخاصة بالفجر، ومجلد shared/adhan للأصوات المشتركة، صالحة دون تغيير بنية الإعدادات. لم ينفذ أي مستودع أو واجهة تنزيل أو جزء من المهمة الثانية.

أزيلت الموارد الرسمية القديمة clock.wav وalarm.wav وfinished.wav بعد فحص استخداماتها وتوفير بدائل المكتبة. احتفظ باثني عشر صوت WAV داخليًا لبدء وإيقاف واستئناف المؤقت وساعة الإيقاف والدقات، لأنها ما زالت مستخدمة برمجيًا. إجمالي موارد الحزمة الصوتية: 101 MP3 رسمي و12 WAV تشغيلي.

الملفات المعدلة الأساسية
domain/sound_layout.py وdomain/official_sounds.py: سياقات التسجيلات والمعرفات وقواعد المراجع.
data/sound_catalog.json وsounds/official: الفهرس والتسجيلات الأصلية.
infrastructure/audio_files.py: الفهرسة والتصفية وحل المراجع والبدائل.
nvda_adapter/sound_choices.py وsound_staging.py: قوائم الاختيار والاستيراد والحفظ الآمن.
nvda_adapter/settings_panel.py وeditor_sound_picker.py وaudio_service.py: حوار المجلد الوظيفي وتجربة الصوت بحسب السياق.
tools/build_official_sound_catalog.py وpackage_official_sound_trial.py: استيراد المصدر وبناء الحزمة التجريبية.
tools/run_official_sound_tests.py وofficial_sound_nvda_probe.py وrun_official_sound_nvda_checks.py: الاختبارات.
source-changes.patch داخل أرشيف الشيفرة يوضح فروق Python عن الحزمة التجريبية السابقة.

الأصوات الشخصية
مسار الجذر مشتق برمجيًا من globalVars.appArgs.configPath ثم awqati/sounds، ويعمل مع ملفات NVDA المحمولة. لا يوجد اسم حساب أو حرف قرص ثابت في كود التشغيل.
زر إضافة ملف يفتح مجلد الوظيفة واللغة وينشئه عند الحاجة. مثال نسبي: sounds/events/sunrise/before/ar أو en. وللمنبهات: sounds/personal/alarms/ar أو en.
يمكن اختيار ملف من أي مكان. تجهز نسخة مؤقتة ثم تحفظ عند تطبيق أو موافق. الإلغاء يلغي الإضافات غير المحفوظة. لا تمس الملفات الشخصية عند تحديث الإضافة، وتبقى الملفات القديمة ذات المراجع الصالحة قابلة للاستخدام. تعارض اسم مع محتوى مختلف يعرض رسالة ويحافظ على الملف الموجود؛ أعد تسمية الملف الخارجي ثم أضفه إذا أردت الاحتفاظ بالنسختين.
الاختيار الرسمي القديم غير الصالح يصبح افتراضيًا للسياق المناسب. إذا غاب التسجيل أو تعذر قراءته تجرب البدائل الرسمية المناسبة، ثم تعود آلية العرض القائمة إلى معالجة غياب الصوت دون استثناء غير معالج. السياقات الفارغة لا تحصل على أصوات مصطنعة.

الاختبارات الفعلية
نجح {summary['sourceTests']} اختبارًا على المصدر و{summary['packagedTests']} على وحدات الحزمة المستخرجة. شملت مطابقة الأرشيف والمسارات والمعرفات وكل اللغات والوظائف، وفك MP3 لكل التسجيلات حتى النهاية، وحد 30 ثانية للمؤقت، وWAV الشخصي، وتعارض الأسماء والحفظ والإلغاء والتوافق وحسابات الصلاة وجدولة التنبيهات.
نجحت {summary['nativeSessions']} جلسات NVDA معزولة بإجمالي {summary['nativeChecks']} تحقق: NVDA 2026.1 و2026.3.1 و2026.3.2، بالعربية والإنجليزية، ثم إعادة تشغيل كل ملف اختباري. تحققت أسماء القوائم عبر NVDA IAccessible، واختيار وتشغيل وحفظ كل إعلان صلاة متاح للغة، وتشغيل WavePlayer الحقيقي، ومجلدات حوار الإضافة لكل من الإعدادات والمحررات، واستيراد MP3 وWAV، ومسار التنبيه الفعلي والبديل عند غياب مرجع قديم.
كانت النسخة المثبتة 2026.3.2 رغم تسمية عداء تاريخي توحي بـ2026.3.1؛ صححت أسماء النتائج، ثم نزلت 2026.3.1 من المصدر الرسمي وتحققت من SHA-256 وأعددت نسخة محمولة داخل المشروع لفحصها تحديدًا. مصدر التنزيل: https://www.nvaccess.org/post/nvda-2026-3-1/
أتمت أداة إعداد النسخة المحمولة نسخ الملفات ثم تجاوزت مهلة الإنهاء؛ فحصت الإصدار والملفات وأجريت اختبارات التشغيل وإعادة التشغيل بنجاح. أضيف خروج طبيعي مؤجل لأداة الإعداد لاستخدامها مستقبلًا. أداة إعداد النسخة نفسها ليست من اختبارات الحزمة الـ361.
لا تحتوي الملفات الاختبارية مكتبة أذان خارجية؛ لم يمنع ذلك ظهور الإعلانات أو تشغيلها. اختبرت محاكاة تحديث باستبدال ملفات الحزمة داخل ملف NVDA اختباري مع إبقاء بيانات المستخدم خارجه، ثم إعادة التشغيل. بقي ملف WAV السابق والإعداد التجريبي محفوظين. لم يفتح ملف NVDA الشخصي، ولم يبدل سطح مكتب المستخدم، وبقيت عمليات NVDA الأصلية قائمة. سجلات الجولات النهائية خالية من سطور ERROR.
المحاولات الأولية كشفت اعتماد بعض الاختبارات القديمة على الأصوات المحذوفة، وافتراضات في حاوية الاختبار وفلترة الأصوات الشخصية؛ صححت الاختبارات وأعيدت الجولات النهائية. أضيف التعامل مع عدم تهيئة لغة NVDA في بيئة الاختبار.

قيود يجب معرفتها
لم يجر اختبار الاستماع البشري أو استخدام لوحة مفاتيح فعلية أو شاشة برايل أو Windows ARM64. اختبارات الإتاحة والاختيار تمت برمجيًا في واجهات wx الأصلية، واستخدم بدل حوار الملفات لاختيار ملف اختباري والتحقق من مجلد البداية. لم يختبر حوار تثبيت الإضافة نفسه أو مسار تثبيت عبر متجر NVDA؛ اختبار التحديث هنا محاكاة استبدال الحزمة مع إعادة تشغيل NVDA. لم تشغل جميع الاختبارات التاريخية للمشروع؛ استخدمت مجموعة الانحدار المحددة في العداء الحالي. لم تغير الحزم السابقة أو تنشر إصدارًا رسميًا.

التثبيت والتجربة بالكيبورد
1. افتح ملف awqati-8.2.11-dev20261206.1.nvda-addon من مستكشف الملفات بالضغط على Enter، واتبع حوار NVDA للموافقة على التحديث ثم أعد تشغيل NVDA عندما يطلب ذلك.
2. افتح قائمة NVDA بالمفتاح NVDA+N، ثم التفضيلات، ثم الإعدادات، واختر فئة أوقاتي. استخدم Tab وShift+Tab للتنقل والأسهم لتغيير القوائم وSpace أو Enter للأزرار.
3. اختر قسم مواقيت الصلاة ثم صلاة الفجر، وانتقل إلى إعداد الصوت عند دخول وقت الصلاة في صفحة الأذان. اختر إعلانًا قصيرًا ثم زر التجربة. جرّب كل صلاة، واحفظ بموافق، ثم افتح الإعدادات مجددًا للتأكد من بقاء الاختيار.
4. كرر بالواجهة الإنجليزية بعد تغيير لغة NVDA وإعادة تشغيله. تحقق من أسماء القوائم المترجمة واختفاء تسجيلات اللغة الأخرى.
5. في تنبيه قبل الشروق، اضغط إضافة ملف صوتي وتحقق من مجلد before/ar أو before/en. اختر WAV أو MP3 من مكان آخر، وجربه واحفظه. كرر للمنبه الشخصي والمؤقت. ملفات المؤقت يجب ألا تتجاوز 30 ثانية.
6. جرب إلغاء الإعدادات بعد إضافة ملف آخر، وتعارض اسم مع ملف مختلف، وتنبيه صلاة أو منبه فعلي في وقت قريب، ثم إعادة تشغيل NVDA والتأكد من بقاء اختياراتك وملفاتك.
7. لتعطيل النسخة أو حذفها استخدم إدارة الإضافات أو تبويب الإضافات المثبتة في متجر NVDA، وحدد أوقاتي ثم إجراء التعطيل أو الإزالة وأعد تشغيل NVDA. التحديث يكون بتثبيت الحزمة التالية فوقها. لا تحذف مجلد awqati من إعدادات NVDA إذا أردت الاحتفاظ بأصواتك وإعداداتك.

إعادة الفحص للمطور
من مجلد الشيفرة، باستخدام Python 3.13 المتاح:
python -B tools/run_official_sound_tests.py
python -B tools/package_official_sound_trial.py
python -B tools/run_official_sound_tests.py --package
python -B tools/run_official_sound_nvda_checks.py
عداء NVDA يتطلب تثبيتات الاختبار ومساراتها الموضحة في ملفه، وصلاحية إنشاء سطح مكتب اختباري. الحزمة السابقة المضمنة في أرشيف الشيفرة تستخدم قاعدة للبناء للحفاظ على مواردها وبياناتها وملفات manifest. لا يلزم أي أمر لتثبيت النسخة التجريبية؛ يكفي فتح ملف الإضافة.

بصمة SHA-256 للحزمة النهائية
{pin}

توقف العمل عند التسليم التجريبي. اعتماد الاستماع وسير الاستخدام النهائي لك قبل أي عمل على المهمة الثانية.
''','utf8')
    source=OUT/'official-sound-source.zip'
    with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED) as archive:
        for folder in ('addon','tools','tests'):
            for path in (ROOT/folder).rglob('*'):
                if path.is_file() and '__pycache__' not in path.parts and path.suffix not in ('.pyc','.pyo'):
                    archive.write(path,path.relative_to(ROOT).as_posix())
        for name in ('buildVars.py','sconstruct','manifest.ini.tpl','manifest-translated.ini.tpl','requirements-build.txt','COPYING.txt','DATA_SOURCES.md','README.md','DEVELOPMENT_GUIDE.md',
            'data_sources/sound_library_task1/Sound-Library.zip','docs/sound_final_task4/awqati-8.2.10-dev20261202.1.nvda-addon'):
            archive.write(ROOT/name,name)
        archive.write(OUT/'source-changes.patch','source-changes.patch')
    evidence=OUT/'official-sound-test-evidence.zip'
    with zipfile.ZipFile(evidence,'w',zipfile.ZIP_DEFLATED) as archive:
        names=['source-tests.json','source-tests.log','packaged-tests.json','packaged-tests.log','package-verification.json','final-test-summary.json','nvda_user_state.json']
        names += [r['file'] for r in native]+[r['file'].replace('.json','.log') for r in native]
        for name in names:archive.write(OUT/name,name)
    delivery=ROOT/'delivery-local/official-sound-library-task1/files'
    delivery.mkdir(parents=True,exist_ok=True)
    paths=[package,source,evidence,report,OUT/'sound_catalog.json',OUT/'folder-mapping.tsv',OUT/'final-test-summary.json',OUT/'SHA256.txt']
    entries=[]
    for path in paths:
        shutil.copyfile(path,delivery/path.name)
        entries.append(dict(path=path.name,sha256=sha(path),bytes=path.stat().st_size))
    (delivery.parent/'manifest.json').write_text(json.dumps(dict(files=entries),ensure_ascii=False,indent=2),'utf8')
    print(json.dumps(summary))

if __name__=='__main__':main()
