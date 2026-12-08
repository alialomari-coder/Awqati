"""Prepare a concise Arabic delivery report and reproducible test evidence."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery-local/alarm-weather-fix-20261122'
EVIDENCE = ROOT / 'docs/alarm_weather_fix'
VERSION = '8.2.3-dev20261122.5'


def main():
    verification = json.loads((OUT / 'verification.json').read_text('utf8'))
    focused = json.loads((EVIDENCE / 'focused.json').read_text('utf8'))
    assert focused['passed'] and not focused['failures'] and not focused['errors']
    assert focused['packageSHA256'] == verification['sha256']
    for runtime in ('2026.1', 'installed'):
        for language in ('ar', 'en'):
            result = json.loads((EVIDENCE / (runtime + '-' + language + '.json')).read_text('utf8'))
            assert result['passed'] and result['processRestart']['passed']
            assert not result['errorsInLog'] and not result['restartErrorsInLog']
    preservation = json.loads((EVIDENCE / 'preservation.json').read_text('utf8'))
    assert all(preservation.values())
    report = f'''# تقرير الحزمة التجريبية {VERSION}

التاريخ: 22 نوفمبر 2026. الأساس المباشر: 8.2.3-dev20261122.4.
الحزمة: awqati-{VERSION}.nvda-addon. الحجم: {verification['bytes']} بايت.
لم تُثبّت الحزمة في NVDA الشخصي، ولم تتغير إعداداته أو اختصاراته أو عملياته.

## المنبهات

- مربع «تكرار التنبيه» غير محدد عند إنشاء منبه جديد. تظهر قائمة «التكرار كل» عند تفعيله، ويجب تحديد يوم واحد على الأقل.
- إلغاء التكرار يخفي القائمة ويجعل المنبه لمرة واحدة؛ تبقى الأيام المختارة محفوظة، حتى بعد حفظ المنبه وإعادة تشغيل NVDA.
- عند تعديل المنبه، تعود حالة التكرار والاختيارات السابقة. تُقرأ المنبهات القديمة دون تغيير معناها: الأيام الموجودة تفعّل التكرار، والقائمة الفارغة تعني مرة واحدة.
- أسماء أيام التكرار: أحد، اثنين، ثلاثاء، أربعاء، خميس، جمعة، سبت. لم تتغير أسماء الأيام في بقية الخدمات.
- بقي محرك جدولة المنبهات والغفوة والتعطيل بعد تنفيذ المنبه لمرة واحدة دون تعديل.

## الطقس

يوجّه زر «تحديث الآن»، وأمر قائمة أوقاتي، وأمر الاختصار المخصص إلى المسار نفسه: «يُرجى الانتظار»، ثم تقرير الحالة الحالية بعد جلب ناجح فعليًا، أو رسالة خطأ عند الفشل. لا تُقدّم البيانات المحفوظة على أنها تحديث ناجح، بما يشمل منع الطلب بسبب مهلة المصدر. يظل الرجوع إلى البيانات المحفوظة في التقارير العادية قائمًا وفق السلوك السابق.

لم يحتوي الأساس .4 على أمر مستقل لتخصيص اختصار التحديث. أُضيف الأمر «تحديث معلومات الطقس الآن» في فئة أوقاتي ضمن تخصيص اختصارات NVDA، باسمه البرمجي weatherRefresh، دون اختصار افتراضي جديد. لم يتغير NVDA+W أو تقاريره الثلاثة أو زر الإعدادات.

## الاختبارات

- نجح {focused['tests']} اختبارًا آليًا، دون فشل أو أخطاء أو اختبارات متجاوزة؛ شملت المنبهات والطقس وأدوات الوقت والجدولة والترجمة وسلامة الحزمة.
- نجح فحص مستقل إضافي يؤكد تطابق جميع الأوامر والاختصارات القديمة وملفات الحزمة خارج النطاق.
- نجحت أربعة تشغيلات حقيقية معزولة: NVDA 2026.1 وNVDA 2026.3.1، بالعربية والإنجليزية. في كل تشغيل: 83 تحققًا، ثم إعادة تشغيل العملية و6 تحققات إضافية.
- شملت التحققات: الإنشاء والتعديل وإظهار الأيام وإخفاءها والتحقق من الاختيار وحفظه واستعادته بعد إعادة تشغيل NVDA، والغفوة والتنفيذ لمرة واحدة، ونجاح تحديث الطقس وفشله من المواضع الثلاثة، والتقارير الثلاثة وإمكانية قراءة نصوصها بواسطة NVDA.
- نُفّذ نجاح وفشل النقل بمزوّد اختبار مضبوط داخل خدمة الطقس الحقيقية. لا تمثل هذه الاختبارات ضمانًا لتوفر Open-Meteo وقت استخدامك. جرى التحقق من النص المرسل للنطق؛ القبول السمعي البشري واختبارك اليومي بانتظارك.
- استُخرجت الحزمة في ملفات إعدادات اختبار مستقلة على سطح مكتب خاص؛ لم يُستخدم مُثبّت الإضافة، ولم يُبدّل سطح مكتبك.

## الملفات والتغيير المحصور

تغيّرت 9 عناصر داخل الحزمة فقط، وبقي {verification['unchangedEntries']} عنصرًا مطابقًا للأساس بالبايت:

1. domain/personal_alarms.py: حقل saved_weekdays والتحقق من ضرورة اختيار الأيام عند التكرار.
2. infrastructure/alarm_repository.py: قراءة الاختيارات المحفوظة والتوافق مع السجلات القديمة.
3. nvda_adapter/alarm_dialogs.py: مربع التكرار والإظهار والإخفاء وأسماء الأيام والحفظ.
4. application/weather_service.py: منع اعتبار الذاكرة المؤقتة نتيجة ناجحة للتحديث الإجباري.
5. nvda_adapter/weather_control.py: انتظار واحد وتحديث تقرير الحالة الحالية.
6. nvda_adapter/plugin.py: أمر التحديث القابل لتخصيص اختصار، دون تغيير أي أمر سابق.
7. locale/ar/LC_MESSAGES/nvda.po وnvda.mo: ترجمة التسميتين الجديدتين.
8. manifest.ini: رقم الإصدار التجريبي الجديد.

ملفات المصدر المعدلة موجودة تحت addon/globalPlugins/awqati. أُضيفت اختبارات وأدوات بناء وتوثيق خاصة بالتصحيح؛ لم تتغير بيانات الخدمات الأخرى أو أصواتها أو تقاريرها.

## طريقة التثبيت والاختبار بيدك

1. نزّل الحزمة وافتحها باستخدام NVDA، ثم وافق على التثبيت وأعد تشغيله عندما تختار بدء الاختبار. لم تُنفّذ هذه الخطوة تلقائيًا.
2. افتح المنبهات بالاختصار NVDA+Alt+F8. اختر إضافة منبه، واكتب الاسم والوقت. تنقل بـTab: «تكرار التنبيه» يجب أن يكون غير محدد، وألا تصل إلى قائمة الأيام.
3. اضغط Space على مربع التكرار، ثم Tab إلى «التكرار كل». تنقّل بالأسهم، واضغط Space لتحديد اليوم أو إلغاء تحديده. جرّب الحفظ دون أيام للتأكد من رسالة الخطأ، ثم حدد يومين.
4. ألغِ التكرار واحفظ. افتح تعديل المنبه ثم فعّله: يجب أن يعود اليومان. ألغِه واحفظ مجددًا، وأعد تشغيل NVDA، ثم كرر التحقق. جرّب أيضًا حفظ التكرار مفعّلًا وإنشاء منبه متكرر جديد.
5. اختبر منبهًا لمرة واحدة في وقت قريب؛ تحقق من الغفوة ومن بقائه في القائمة معطلًا بعد إتمامه، دون تشغيل في يوم تالٍ.
6. افتح إعدادات الطقس بـNVDA+Alt+W، وتحقق من الموقع وتمكين الخدمة. من قائمة NVDA: تفضيلات، تخصيص اختصارات NVDA، فئة أوقاتي، خصص اختصارًا تختاره لأمر «تحديث معلومات الطقس الآن» عند الحاجة.
7. اطلب أولًا تقرير الأيام القادمة، ثم جرّب التحديث من الاختصار المخصص، وزر الإعدادات، وقائمة أوقاتي. يجب سماع الانتظار ثم الحالة الحالية. اترك دقيقة على الأقل بين الطلبات بسبب مهلة المصدر؛ منع طلب جديد يجب أن ينتج خطأ لا نجاحًا قديمًا.
8. أوقف اتصال الشبكة مؤقتًا وكرر التحديث من المواضع الثلاثة: يجب سماع رسالة خطأ. أعد الاتصال وانتظر انتهاء مهلة إعادة المحاولة، ثم أعد الاختبار. افحص NVDA+W بضغطة وضغطتين وثلاث للتأكد من التقارير المعتادة.
9. كرر الخطوات بالعربية والإنجليزية بعد تغيير لغة NVDA وإعادة تشغيله. لتعطيل الحزمة أو حذفها استخدم مدير الإضافات ثم أعد تشغيل NVDA؛ لا تحذف بيانات المنبهات يدويًا. هذه نسخة تجريبية بانتظار اعتمادك.

## إعادة تشغيل الفحوص من مجلد المشروع

```powershell
& '.\\development_baseline\\python-test-runner\\python.exe' tools/run_alarm_weather_fix_checks.py
& '.\\development_baseline\\python-test-runner\\python.exe' tools/run_alarm_weather_fix_nvda.py
```

الفحص الثاني يحتاج صلاحية إنشاء سطح مكتب اختبار خاص. السجلات والنتائج في docs/alarm_weather_fix، وفحص الحزمة في verification.json المرفق بالأدلة.

SHA-256 للحزمة:

{verification['sha256']}

SHA-256 للأساس .4:

{verification['baselineSHA256']}
'''
    (OUT / ('AWQATI_ALARM_WEATHER_FIX_REPORT_' + VERSION + '.md')).write_text(report, 'utf8')
    evidence = OUT / ('awqati-' + VERSION + '-test-evidence.zip')
    with zipfile.ZipFile(evidence, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(EVIDENCE.glob('*')):
            if path.is_file(): archive.write(path, 'results/' + path.name)
        archive.write(OUT / 'verification.json', 'verification.json')
        paths = ['tests/test_alarm_weather_fix.py', 'tests/test_weather.py', 'tests/test_weather_menu_822.py',
            'tests/test_personal_alarm_followup.py', 'tests/alarm_weather_history.py', 'tests/weather_history.py',
            'tools/run_alarm_weather_fix_checks.py', 'tools/run_alarm_weather_fix_nvda.py',
            'tools/alarm_weather_fix_nvda_scenarios.py', 'tools/package_alarm_weather_fix.py',
            'tools/document_alarm_weather_fix.py', 'tools/time_tools_correction_nvda_probe.py',
            'tools/weather_menu_visible_scenarios.py']
        for name in paths: archive.write(ROOT / name, name)
    print('Report and evidence ready. SHA-256:', verification['sha256'])


if __name__ == '__main__': main()
