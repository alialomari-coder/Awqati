"""Add bilingual menu instructions without rewriting approved guide paragraphs."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def main():
    additions = {
      'en': '''
# Awqati menu in NVDA Tools

Open the NVDA menu with NVDA+N, choose Tools, then Awqati. Use Up and Down Arrow to select an item, Right Arrow to enter a submenu, Enter to open it, and Escape to return. The menu contains these seven entries in order:

- Today's prayer times: opens the existing prayer times window.
- Clock Tools: Alarms, Timers, Stopwatch, and World clock, each in its independent window with its existing preferences.
- Date converter: opens the basic converter; advanced conversion remains available from it.
- Daily information: opens the unified report, respecting the selected astronomy and traditional calendar inclusion options.
- On This Day: Events, Births, Deaths, and Holidays and observances. Each menu command opens its existing HTML page directly. The date settings display option affects the existing shortcut only.
- Weather: Current weather, Today's forecast, and Coming days forecast. Each opens a text report with information on separate lines that can be selected and copied. Refresh remains in Weather settings and as a command that can receive a custom gesture.
- Show Qibla direction: announces the existing Qibla information.

Use Tab and Shift+Tab to move through window controls. Escape or Close closes a report or clock window. Use Alt+Left Arrow to return from a web page, or Ctrl+W to close its browser tab. Existing shortcuts and multiple-press behavior are unchanged. The date converter, weather refresh and diagnostic/maintenance commands remain available through settings or Input Gestures as documented above.

## Version 8.2.3

Completes the seven-entry Tools menu; keeps the four independent clock windows and their preferences; retains improved one-time alarms, saved repeat days and restart behavior; and provides the three line-oriented weather reports. Settings, stored data, calculations and default shortcuts are preserved. This package is a review candidate pending the owner's practical acceptance.
''',
      'ar': '''
# قائمة أوقاتي في أدوات NVDA

افتح قائمة NVDA بالاختصار NVDA+N، ثم اختر أدوات ثم أوقاتي. استخدم السهمين الأعلى والأسفل للاختيار، والسهم الأيمن لدخول قائمة فرعية، وEnter للفتح، وEscape للعودة. تضم القائمة العناصر السبعة التالية بالترتيب:

- مواقيت اليوم: يفتح نافذة المواقيت الحالية.
- أدوات الساعة: المنبهات، والمؤقتات، وساعة الإيقاف، والساعة العالمية؛ لكل أداة نافذتها المستقلة وخياراتها الحالية.
- محوّل التاريخ: يفتح المحوّل الأساسي، ومنه يظل التحويل المتقدم متاحًا.
- معلومات اليوم: يفتح التقرير الموحد، وفق خيارات تضمين المعلومات الفلكية والتراثية التي ضبطتها.
- حدث في مثل هذا اليوم: الأحداث، والمواليد، والوفيات، والأعياد والمناسبات. يفتح كل عنصر صفحة HTML الحالية مباشرة. يؤثر خيار طريقة العرض في إعدادات التاريخ على الاختصار الحالي فقط.
- الطقس: الحالة الجوية الحالية، وتوقعات اليوم، وتوقعات الأيام القادمة. يفتح كل عنصر تقريرًا نصيًا في أسطر مستقلة يمكن تحديدها ونسخها. يبقى التحديث في إعدادات الطقس، وكأمر يمكن تخصيص اختصار له.
- عرض اتجاه القبلة: ينطق معلومات القبلة الحالية.

تنقّل بين عناصر النافذة باستخدام Tab وShift+Tab. أغلق نافذة التقرير أو أداة الساعة باستخدام Escape أو إغلاق. للعودة من صفحة ويب استخدم Alt+السهم الأيسر، أو Ctrl+W لإغلاق علامة تبويب المتصفح. تبقى جميع الاختصارات وسلوك الضغطات المتعددة كما هي. تظل أوامر محوّل التاريخ وتحديث الطقس والتشخيص والصيانة متاحة من الإعدادات أو تخصيص اختصارات NVDA كما يوضح الدليل.

## الإصدار 8.2.3

استكمال عناصر قائمة أدوات السبعة، مع الحفاظ على نوافذ أدوات الساعة الأربع المستقلة وإعداداتها، وتحسينات منبه المرة الواحدة وحفظ أيام التكرار والسلوك بعد إعادة التشغيل، وتقارير الطقس الثلاثة ذات الأسطر المستقلة. تبقى الإعدادات والبيانات المحفوظة والحسابات والاختصارات الافتراضية كما هي. هذه حزمة مرشحة للمراجعة، تنتظر القبول العملي من مالك المشروع.
'''}
    for language, filename in (('en','awqati_user_guide_en.md'),('ar','دليل_أوقاتي_العربي_المعتمد.md')):
        path = ROOT/'docs'/filename
        text = path.read_text('utf8')
        marker = '- NVDA+Ctrl+F12:'
        start = text.index(marker)
        end = text.index('\n',start)
        line = ('- NVDA+Alt+O: Open the independent world clock window.' if language=='en' else
                '- NVDA+Alt+O: فتح نافذة الساعة العالمية المستقلة.')
        text = text[:end]+'\n'+line+text[end:]
        path.write_text(text.rstrip()+'\n'+additions[language], 'utf8')
    path = ROOT/'tools/build_release_docs.py'
    text=path.read_text('utf8').replace('دليل استخدام أوقاتي 8.2.2','دليل استخدام أوقاتي 8.2.3').replace('Awqati 8.2.2 user guide','Awqati 8.2.3 user guide')
    path.write_text(text,'utf8')
    path=ROOT/'changelog.md'
    path.write_text('# 8.2.3 — 22 نوفمبر 2026 — حزمة مرشحة للمراجعة\n\n- استكمال قائمة أوقاتي بسبعة عناصر وفق التنظيم المعتمد، مع إعادة استخدام النوافذ والخدمات الحالية.\n- الحفاظ على فصل المنبهات والمؤقتات وساعة الإيقاف والساعة العالمية في نوافذ مستقلة، وتحسينات المنبهات ذات المرة الواحدة وأيام التكرار المحفوظة.\n- فتح أقسام حدث في مثل هذا اليوم كصفحات HTML مباشرة من القائمة، دون تغيير اختصارها أو خيار عرضها.\n- إبقاء تقارير الطقس الثلاثة المنسقة في أسطر قابلة للتصفح والنسخ؛ التحديث في الإعدادات وأمر قابل لتخصيص اختصار.\n- ملكية مركزية للقائمة وإلغاء الأوامر المؤجلة عند الإنهاء ومنع التكرار، مع عزل أخطاء الخدمات.\n- تحديث المساعدة والترجمة العربية والإنجليزية؛ دون تغيير الحسابات أو الإعدادات والبيانات المحفوظة.\n- لا نشر ولا تثبيت تلقائي؛ القبول العملي مطلوب قبل النشر.\n\n'+path.read_text('utf8'),'utf8')
    path=ROOT/'README.md'
    text=path.read_text('utf8')
    text=text.replace('## Features','## Review candidate 8.2.3\n\nPrepared from `8.2.3-dev20261122.6` for owner acceptance; not yet published. The complete Awqati Tools menu is documented in both bundled guides. Existing public download links below refer to the previous published release.\n\n## Features',1)
    path.write_text(text,'utf8')

if __name__=='__main__': main()
