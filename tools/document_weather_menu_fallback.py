"""Document the requested removal without claiming a verified popup speech fix."""
from pathlib import Path
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery-local/weather-menu-fallback-20261122'
DOCS = ROOT / 'docs/weather_menu_fallback'


def main():
    package = json.loads((OUT / 'verification.json').read_text('utf8'))
    tests = json.loads((DOCS / 'focused.json').read_text('utf8'))
    live = json.loads((DOCS / 'connection.json').read_text('utf8'))
    assert tests['passed'] and live['realHTTPSFetchSucceeded']
    assert live['controlledNetworkFailure']['noOldDataReturned']
    access = dict(actualSystemPopupVerified=False,
        observation='Accessibility is limited because the target window has higher Windows integrity than the Computer Use helper.',
        app='nvda.exe', windowTitle='Error', attemptedPersonalInstallation=False,
        outcome='No UI input issued; owner NVDA was not restarted or reconfigured')
    (DOCS / 'computer-use-access.json').write_text(json.dumps(access, ensure_ascii=False, indent=2), 'utf8')
    report = f'''# أوقاتي {package['version']}: حذف تحديث الطقس من القائمة فقط

الأساس: 8.2.3-dev20261122.5. التاريخ: 22 نوفمبر 2026 بتوقيت الرياض.

## النتيجة

طُبّق البديل الذي طلبه المالك: حُذف «تحديث معلومات الطقس الآن» من قائمة أوقاتي فقط. أصبحت قائمة الطقس بثلاثة تقارير نصية: الحالة الجوية الحالية، توقعات اليوم، توقعات الأيام القادمة.

لم يُغيّر زر «تحديث الآن» في الإعدادات، ولا أمر التحديث القابل لتخصيص اختصار weatherRefresh، ولا NVDA+W وضغطاته الثلاث. لم تُعدّل المنبهات أو أدوات الساعة أو خدمات أخرى، ولم تُثبّت الحزمة تلقائيًا.

## السبب وما ثبت وما بقي غير محسوم

أثبت الاختبار البشري الذي أجراه المالك نجاح التقارير الثلاثة وزر الإعدادات وفشل أمر القائمة. لذلك لا يصح الاستناد إلى اشتراك الأمرين في refresh_now لإعلان نجاحهما.

في شيفرة .5، يستدعي زر الإعدادات refresh_now مباشرة من حدث الزر، بينما يمر أمر القائمة عبر _queue_menu الذي يؤجل الاستدعاء 150 مللي ثانية بعد حدث القائمة. دورة إغلاق قائمة النظام واستعادة التركيز وأحداث نطق NVDA تقع خارج الاختبارات السابقة التي حقنت wx.CommandEvent. هذا التأجيل يفسر إمكانية أن يسبق نطقُ العنصر المستعاد رسالةَ الانتظار، لكنه لا يثبت وحده السبب الكامل لفشل التحديث أو مقاطعة النطق في جلسة المالك. كما أن الخدمة تفرض مهلة 60 ثانية بين الطلبات؛ وجودها لا يثبت أنها سبب الفشل المبلغ عنه.

فُحصت واجهة NVDA الفعلية باستخدام أداة التحكم بالحاسوب. أعادت الأداة نصًا صريحًا بأن NVDA يعمل بمستوى صلاحيات Windows أعلى منها، ولم تعرض وصولًا كافيًا إلى عناصره. لم تُغيّر صلاحيات Windows ولم يُعد تشغيل NVDA الشخصي ولم تُثبّت إضافة اختبار للوصول إليه.

**لم يُحسم السبب الكامل للفشل، ولم يُختبر تسلسل اختيار التحديث من قائمة النظام الفعلية، ولم يُثبت إصلاح ترتيب نطقه.** لهذا حُذف الأمر وفق التفويض الصريح، بدل إبقاء إصلاح غير متحقق منه أو تغيير إدارة التركيز والنطق. لا توجد الآن رسالة انتظار من أمر تحديث في قائمة الطقس، لأن الأمر نفسه أُزيل؛ آليات التقارير الثلاثة وزر الإعدادات والاختصارات بقيت كما كانت.

## الاختبارات المنفذة وحدودها

- نجح {tests['tests']} اختبارًا دون إخفاق أو أخطاء أو اختبارات متجاوزة: خدمة الطقس، التقارير والتنسيق، الاختصارات، الترجمة، سلامة الحزمة، تسجيل التقارير الثلاثة وتوجيهها المستقل بالعربية والإنجليزية.
- اختبارات تسجيل القائمة وتوجيه أحداثها هي فحوص انحدار برمجية فقط؛ لا تُقدّم على أنها اختبار اختيار من قائمة النظام الحقيقية.
- نجح جلب HTTPS حقيقي من Open-Meteo بإحداثيات عامة لمدينة الرياض، دون قراءة موقع المالك. وقت رصد البيانات: {live['observationTime']}. أُنتجت التقارير الثلاثة بالعربية والإنجليزية من الاستجابة الحقيقية، وحُفظت في ملف الأدلة.
- نُفّذ فشل اتصال مضبوط عبر عميل النقل في خدمة مستقلة تحمل البيانات المجلوبة السابقة: أُعلن الانتظار ثم خطأ network دون إعادة البيانات السابقة كتحديث ناجح. هذا فشل نقل مضبوط، وليس فصلًا لشبكة المالك ولا اختبار قائمة نظام.
- لا أدّعي اختبار سماع بشري أو نجاح إصلاح أمر القائمة. المقارنة بالبايت وAST تثبت أن إزالة تسجيل الأمر هي التغيير الإنتاجي الوحيد.

## الملفات والحزمة

تغيّر ملفان داخل الحزمة فقط:

1. globalPlugins/awqati/nvda_adapter/weather_control.py: حذف العنصر الرابع من قائمة تسجيل أوامر الطقس. جميع الدوال وآليات التأجيل والنطق والتحديث والتقارير بقيت مطابقة للأساس.
2. manifest.ini: رقم الإصدار {package['version']}.

بقي {package['unchangedEntries']} عنصرًا مطابقًا لـ.5 بالبايت، بما فيها المنبهات وبياناتها وأدوات الساعة والأصوات والإعدادات والترجمات ومولدات تقارير الطقس. أُضيفت أدوات بناء وفحص وتقرير مستقلة في المشروع؛ لم تدخل شيفرة الاختبار إلى الإضافة. نجح فحص ZIP وتجميع جميع ملفات Python في الحزمة.

الحزمة: awqati-{package['version']}.nvda-addon، الحجم {package['bytes']} بايت.

SHA-256:

{package['sha256']}

## طريقة الاستخدام والتحقق بعد تثبيتك اليدوي

نزّل الحزمة وافتحها باستخدام NVDA ووافق على تثبيتها عندما تختار بدء التجربة، ثم أعد تشغيله. لم تُنفذ هذه الخطوات تلقائيًا.

1. افتح قائمة NVDA بـNVDA+N، ثم أدوات، أوقاتي، الطقس. تنقل بالأسهم: يجب أن توجد التقارير الثلاثة فقط، وألا يوجد أمر تحديث الطقس. اختر كل تقرير بـEnter، وأغلق نافذته بـEscape ثم افتح التقرير التالي.
2. افتح إعدادات الطقس بـNVDA+Alt+W، واستخدم زر «تحديث الآن» الذي أثبت اختبارك البشري نجاحه. انتظر مهلة المصدر بين الطلبات. بقي اختصار التحديث المخصص الحالي كما هو، وكذلك NVDA+W بضغطاته الثلاث.
3. تحقق بالعربية والإنجليزية. لتعطيل النسخة أو حذفها استخدم مدير إضافات NVDA ثم أعد تشغيله؛ لا حاجة إلى حذف بيانات أوقاتي.

لإعادة الفحوص من مجلد المشروع:

```powershell
& '.\\development_baseline\\python-test-runner\\python.exe' tools/run_weather_menu_fallback_checks.py
& '.\\development_baseline\\python-test-runner\\python.exe' tools/check_weather_menu_fallback_connection.py
```

الأمر الثاني يتصل بمصدر الطقس بإحداثيات اختبار عامة. سجلات النتائج والتقارير الحقيقية وفحص نطاق التغيير مرفقة في ملف الأدلة.
'''
    (OUT / ('AWQATI_WEATHER_MENU_FALLBACK_REPORT_' + package['version'] + '.md')).write_text(report, 'utf8')
    with zipfile.ZipFile(OUT / ('awqati-' + package['version'] + '-test-evidence.zip'), 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(DOCS.iterdir()):
            if path.is_file(): archive.write(path, 'results/' + path.name)
        archive.write(OUT / 'verification.json', 'verification.json')
        for name in ('tools/package_weather_menu_fallback.py', 'tools/check_weather_menu_fallback_connection.py',
                'tools/run_weather_menu_fallback_checks.py', 'tools/document_weather_menu_fallback.py',
                'tests/test_weather_menu_fallback.py'):
            archive.write(ROOT / name, name)
    print('Report and evidence ready')


if __name__ == '__main__': main()
