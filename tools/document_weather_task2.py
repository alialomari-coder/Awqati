"""Update repository user documentation for source weather development, without a release."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from build_release_docs import main as build_guides

AR_DESCRIPTION = "بالضغط عليه مرة واحدة يعلن عن حالة الطقس الحالية، وبالضغط عليه مرتين يعلن عن توقعات الطقس لليوم، وبالضغط عليه ثلاث مرات يعلن عن توقعات الطقس للأيام القادمة."
EN_DESCRIPTION = "Press once to announce the current weather, twice to announce today's weather forecast, or three times to announce the weather forecast for the coming days."

AR = """# خدمة الطقس في مصدر التطوير

هذه الوظائف مضافة إلى المصدر بعد 7.1.0، ولم تُبنَ لها حزمة تثبيت بعد. تبقى الحزمة المستقرة 7.1.0 كما هي.

## التفعيل والخصوصية

افتح إعدادات أوقاتي باستخدام NVDA+Alt+A، ثم اختر «الطقس» من قائمة الأقسام. فعّل «تمكين خدمة الطقس»، ثم اضغط «تطبيق» أو «موافق». الخدمة معطلة افتراضيًا، وتستخدم موقع أوقاتي ومنطقته الزمنية المحفوظين؛ لا حاجة إلى موقع ثانٍ أو حساب أو مفتاح.

عند التمكين تُرسل إحداثيات الموقع والمنطقة الزمنية وعنوان IP إلى Open-Meteo عبر HTTPS؛ لا يُرسل اسمك أو إعدادات الصلاة. قد يسجل المصدر الإحداثيات وعنوان IP وفق سياسته، التي تذكر حذف سجلات الخدمة بعد 90 يومًا. الاتصال ليس مجهول الهوية. تُحفظ بيانات الطقس في الذاكرة فقط وتزول عند إنهاء NVDA. جودة الهواء طلب مستقل إلى Open-Meteo يُرسل الإحداثيات فقط عند تفعيل خيار مؤشر جودة الهواء الأمريكي، حتى إذا كان التقرير مختصرًا. لا تُرسل بيانات إلى MET Norway في هذا التنفيذ.

المعلومات الحالية والتوقعات تقديرات نماذج، وليست قياسات مباشرة من محطة محلية. تختلف دقة جودة الهواء عن دقة الطقس، ولا تقدم الإضافة نصائح طبية أو إنذارات رسمية.

## القراءة والنافذة النصية

NVDA+W: DESCRIPTION_AR

انتظر بعد آخر ضغطة مهلة الضغط المتعدد المضبوطة في NVDA، مع إضافة 50 ملي ثانية وحد أدنى 300 ملي ثانية. لا يبدأ التقرير قبل اكتمال الضغطات. مستوى التفاصيل ثابت في الإعدادات ولا يتغير بعدد الضغطات. الضغطات اللاحقة بعد الثالثة ضمن المجموعة تختار تقرير الأيام القادمة.

يقول الطلب «يُرجى الانتظار» مرة واحدة إذا احتاج جلبًا؛ لا يقولها عند وجود بيانات صالحة. عند النجاح يقرأ التقرير الأخير المطلوب فقط. التحديثات التلقائية صامتة، ولا يذكر وقت آخر تحديث في القراءة المعتادة.

من قائمة NVDA، أدوات، أوقاتي، الطقس، اختر تقريرًا أو «عرض تقرير الطقس نصيًا» أو «تحديث الآن». أمر «فتح آخر تقرير طقس تم اختياره في نافذة نصية» متاح أيضًا في إيماءات الإدخال بلا اختصار افتراضي. يبدأ باختيار الحالة الحالية. يمكنك إعادة تعيين NVDA+W من فئة أوقاتي في إيماءات الإدخال.

داخل نافذة معلومات الطقس استخدم الأسهم للقراءة، وControl+Home للبداية، وControl+End للنهاية، وControl+A للتحديد، وControl+C للنسخ. ينتقل Tab إلى «إغلاق» ثم «مصدر البيانات والترخيص»، ويعيد Shift+Tab التنقل. يغلق Escape النافذة ويعيد التركيز إلى العنصر الذي فتحها. لا يتغير النص أثناء القراءة، ولا يُستبدل محتوى نافذة صلاة أو معلومات أخرى مفتوحة. أغلق النافذة وأعد فتحها لعرض تقرير آخر؛ فتحها وهي موجودة يعيد التركيز إلى نصها المحفوظ.

## مجموعات الإعدادات الأربع

- الإعدادات العامة: التمكين؛ الموقع؛ مختصر أو مفصل؛ التحديث كل 15 أو 30 أو 60 دقيقة، والافتراضي 30؛ تحديث الآن؛ تضمين ملخص الطقس في النبذة اليومية، معطل افتراضيًا. «تحديث الآن» يستخدم الإعدادات المحفوظة؛ طبّق التغييرات أولًا.
- المعلومات المعروضة: «تخصيص معلومات الطقس» يفتح فئات الحالة الحالية واليوم والأيام القادمة. تتوسع بهذه الخيارات التقارير المفصلة فقط، وتظل النواة المختصرة ثابتة. تُحفظ اختيارات الفئات مستقلة. الرطوبة والهبات مفعّلتان للحالي؛ كمية الهطول وأقصى الرياح مفعّلتان لليوم والأيام القادمة. بقية الإضافات، بما فيها جودة الهواء وUV، معطلة افتراضيًا.
- وحدات القياس: متري افتراضي، أو إمبراطوري، أو مخصص. يتيح المخصص الحرارة بالمئوية أو الفهرنهايت أو الكلفن؛ الرياح بالكيلومتر/ساعة أو المتر/ثانية أو الميل/ساعة أو العقدة؛ الضغط بالهكتوباسكال أو المليبار أو ملليمتر الزئبق أو بوصة الزئبق؛ الرؤية بالكيلومتر أو الميل؛ الهطول بالملليمتر أو البوصة. يحتفظ بتخصيصك عند تبديل النظام، ويحوّل محليًا من القيم الأصلية دون اتصال جديد.
- التوقعات: من يومين إلى ستة أيام بدءًا من الغد، الافتراضي يومان؛ الساعات القادمة 3 أو 6 أو 12، الافتراضي 6؛ عرض الفترات الساعية في المفصل، مفعّل افتراضيًا. يجمع المتشابه ويعرض حتى ثلاث عينات ساعية مفيدة، مع التاريخ المحلي وإزاحة التوقيت لتمييز الساعة المتكررة عند التوقيت الصيفي.

عطّل الخدمة من خانة التمكين واضغط تطبيق؛ تتوقف تحديثاتها وتُهمل نتيجة أي جلب جارٍ. تبقى اختياراتك محفوظة. إلغاء الإعدادات أو حوار التخصيص لا يطبق التعديلات.

## التقارير وحدود البيانات

الحالي يقرأ الموقع والحالة والحرارة والمحسوسة والرياح، ويضيف في المفصل الحقول المختارة المتاحة. تقرير اليوم يذكر العظمى والصغرى وأعلى احتمال هطول ساعي والتغيرات المهمة؛ المفصل يضيف الحقول المختارة والعينات الساعية. تقرير الأيام القادمة يبدأ بالغد ويحترم عدد الأيام المحدد. تُحذف القيم غير المتاحة، ويُحافظ على الصفر الحقيقي. احتمال الهطول نسبة مئوية، والكمية ملليمترات أو بوصات. الهطول الحالي يخص فترة البيانات المعلنة، والضغط مصحح لمستوى البحر. UV مؤشر بلا وحدة. اتجاه الرياح هو الجهة القادمة منها؛ لا يعرض اتجاهًا مضللًا مع الهدوء.

تستخدم النبذة اليومية، إذا فعّلت ملخص الطقس، مخبأ صالحًا فقط بعد الفلك والتراث. لا تنتظر الشبكة؛ إذا غاب المخبأ تظل النبذة المعتادة ويبدأ جلب صامت للقراءة التالية.

المخبأ صالح لمدة التحديث، وجودة الهواء مستقلة لمدة ساعة. عند فشل التجديد قد تُقرأ بيانات عمرها أقل من ساعتين إذا ظل نطاقها صالحًا لنوع التقرير، مع تنبيه بأنها محفوظة وقديمة. لا تُقرأ بيانات منتهية أو لموقع سابق. التحديث اليدوي لا يتكرر خلال أقل من دقيقة، ويحترم قيود المصدر وRetry-After. فشل جودة الهواء لا يمنع تقرير الطقس. قد تُحذف إحصاءات يومية لا تطابق حدود اليوم المحلي عند انتقال التوقيت الصيفي، بدل عرض فترة خاطئة.

## المصدر والترخيص

بيانات الطقس: [Open-Meteo](https://open-meteo.com/)، بترخيص [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). جودة الهواء: [CAMS](https://atmosphere.copernicus.eu/) وOpen-Meteo. النص مترجم وملخص والوحدات محولة؛ تظهر الروابط في النص القابل للنسخ وزر المصدر. راجع [الخصوصية والشروط](https://open-meteo.com/en/terms) و[حدود الخدمة](https://open-meteo.com/en/pricing). الخادم المجاني للاستخدام غير التجاري، وله حدود مشتركة ولا ضمان لاستمراريته؛ لا تعني مجانية تنزيل برنامج أهليته تلقائيًا للاستخدام التجاري.

## الإعدادات والرجوع إلى 7.1.0

يرحّل المصدر مخطط إعدادات أوقاتي من 1 إلى 2 عند التحميل في الذاكرة، ويضيف الطقس معطلًا دون تغيير الخيارات السابقة. قبل أول حفظ بالمخطط الجديد ينشئ نسخة مطابقة لملف الإعدادات باسم settings.json.schema1.bak بجانب settings.json، ثم يحفظ ذريًا. فشل القراءة أو الترحيل أو النسخ أو الاستبدال لا يستبدل ملفك الأصلي بإعدادات افتراضية.

للرجوع: أغلق مثيل NVDA الذي يشغّل مصدر التطوير، واحتفظ بملف settings.json الجديد باسم آخر، ثم أعد نسخة settings.json.schema1.bak إلى الاسم settings.json في مجلد إعدادات NVDA، داخل مجلد awqati. بعد ذلك ثبّت حزمة 7.1.0 المعتادة. لا تجعل 7.1.0 يقرأ مخطط 2 مباشرة. إذا لم يُحفظ المصدر بالمخطط الجديد، لا يلزم استرجاع نسخة؛ يبقى ملفك القديم كما هو. لا تحذف بيانات أدوات الوقت.
""".replace("DESCRIPTION_AR", AR_DESCRIPTION)

EN = """# Weather in development source

Weather is implemented in source after 7.1.0; no new installable package has been built. The stable 7.1.0 package is unchanged.

## Enablement and privacy

Press NVDA+Alt+A, choose Weather in the existing Awqati settings section selector, enable the service, then Apply or OK. Weather is disabled by default. It reuses the saved Awqati coordinates and time zone; no separate location, account or key is required.

Enabling weather sends coordinates, time zone and IP address to Open-Meteo over HTTPS. Your name and prayer settings are not sent. The provider may log coordinates and IP addresses; its policy describes deletion of service logs after 90 days. The request is not anonymous. Weather is cached in memory only. Enabling U.S. air quality makes a separate Open-Meteo request, even in brief mode. MET Norway is not used.

Current conditions and forecasts are model estimates, not direct observations at a local station. CAMS air quality has different spatial resolution. Reports provide no medical advice or official warnings.

## Commands and text window

NVDA+W: DESCRIPTION_EN

Reports wait until the multi-press sequence settles: NVDA's configured interval plus 50 milliseconds, with a minimum total of 300 milliseconds. Only the selected report speaks. Detail level is independent of press count. Additional presses beyond three within the sequence select coming days.

“Please wait” is spoken once when retrieval is required, never for immediately available valid data. Automatic updates are silent. Ordinary reports do not announce the last update time.

Open NVDA menu, Tools, Awqati, Weather for reports, Refresh now and Show weather report as text. “Open the last selected weather report as text” is also assignable in Input Gestures without a default key. Its initial selection is current weather. Reassign the weather shortcut in the Awqati category as needed.

The independent read-only text window supports arrows, Control+Home, Control+End, Control+A and Control+C. Tab reaches Close then Data source and licence; Shift+Tab reverses navigation. Escape closes it and restores opener focus. The text is never rewritten while being read. Existing prayer or other information windows remain independent. Close and reopen the weather window for a different report; opening it while it exists focuses its preserved text.

## Four settings groups

- General: enablement, assigned location, Brief (default) or Detailed, 15/30/60 minute refresh (default 30), Refresh now, and Include weather summary in daily synopsis (default off). Refresh now uses saved settings; apply edits first.
- Displayed information: Customize weather information opens Current, Today and Coming days categories. Each keeps its own choices. Options extend detailed reports; brief core information is fixed. Humidity and gusts default on for current conditions; precipitation amount and maximum wind default on for today and future days. Other optional fields, including UV and air quality, default off.
- Measurement units: Metric (default), Imperial or Custom. Custom supports Celsius/Fahrenheit/Kelvin; km/h, m/s, mph or knots; hPa, mbar, mmHg or inHg; kilometres or miles for visibility; millimetres or inches for precipitation. Custom choices survive system changes. Conversions start from original values and do not request new data.
- Forecasts: 2–6 future days starting tomorrow (default 2), 3/6/12 upcoming hours (default 6), and hourly periods in detailed reports (default on). Similar hours are condensed into up to three useful hourly samples. Local date and UTC offset disambiguate repeated DST hours.

Disabling and applying stops automatic work and suppresses an in-flight result, while retaining preferences. Cancel in settings or a customization dialog does not apply edits.

## Reports and caching

Current: location, condition, temperature, feels-like and wind; detailed mode adds selected available fields. Today: high, low, highest hourly precipitation probability and significant changes; detailed mode adds selected daily fields and hourly samples. Future: starts tomorrow and respects selected days. Missing values are omitted, real zeros retained. Precipitation probability is a percentage; amount is mm or inches. Current precipitation describes its data interval; pressure is sea-level pressure. UV is an index without a unit. Wind direction means where wind comes from, omitted for calm wind.

The optional daily synopsis summary uses valid cache only, following astronomy and heritage. It never waits for the network. A missing cache can trigger silent background retrieval for the next reading.

Weather TTL matches refresh settings; air TTL is independently one hour. Failed refresh may use data fetched less than two hours ago only if coverage still suits the report, with an explicit cached-data warning. Expired periods and former-location data are not read. Manual refresh has a 60-second minimum and respects Retry-After. Air quality failure does not block weather. Daily source buckets with mismatched local midnight boundaries around DST are omitted rather than relabelled.

## Attribution and licence

Weather data: [Open-Meteo](https://open-meteo.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Air quality: [CAMS](https://atmosphere.copernicus.eu/) and Open-Meteo. Text translated and summarized; units converted. Copyable reports and the source button include links. See [privacy and terms](https://open-meteo.com/en/terms) and [usage limits](https://open-meteo.com/en/pricing). The free endpoint is for non-commercial use, with shared limits and no uptime guarantee; free download alone does not establish eligibility for commercial usage.

## Settings migration and rollback

Schema 1 is migrated in memory to schema 2, adding disabled weather defaults without changing existing settings. Before the first schema-2 save, settings.json.schema1.bak preserves the exact original bytes beside settings.json. Writes are atomic; read, migration, backup or replacement failure does not overwrite the original with defaults.

To return to 7.1.0, close the development NVDA instance, preserve the schema-2 settings.json under a different name, and copy settings.json.schema1.bak back as settings.json inside the NVDA configuration's awqati folder. Install the existing 7.1.0 package. Do not ask 7.1.0 to read schema 2. If no schema-2 save occurred, the old file is unchanged and no backup restore is needed. Keep time-tool data.
""".replace("DESCRIPTION_EN", EN_DESCRIPTION)


def append_once(path, heading, text):
    value = path.read_text("utf-8-sig")
    if heading in value: value = value[:value.index(heading)].rstrip()
    path.write_text(value.rstrip() + "\n\n" + text.strip() + "\n", "utf-8")


def main():
    ar_path = ROOT / "docs/دليل_أوقاتي_العربي_المعتمد.md"
    en_path = ROOT / "addon/doc/en/readme.md"
    for path, marker, block in ((ar_path, "# خدمة الطقس في مصدر التطوير", AR), (en_path, "# Weather in development source", EN)):
        append_once(path, marker, block)
        text = path.read_text("utf-8")
        heading = "## اختصارات مواقيت الصلاة" if path == ar_path else "## Prayer-time shortcuts"
        short = "## اختصار الطقس\n\n- NVDA+W: " + AR_DESCRIPTION if path == ar_path else "## Weather shortcut\n\n- NVDA+W: " + EN_DESCRIPTION
        if short not in text: text = text.replace(heading, short + "\n\n" + heading, 1)
        path.write_text(text, "utf-8")
    build_guides()
    (ROOT / "docs/WEATHER_SHORTCUTS.md").write_text("# دليل اختصار الطقس السريع\n\n- NVDA+W: " + AR_DESCRIPTION + "\n- فتح آخر تقرير طقس في نافذة نصية: أمر قابل للتخصيص بلا اختصار افتراضي.\n\n# Weather quick shortcut guide\n\n- NVDA+W: " + EN_DESCRIPTION + "\n- Open the last selected weather report as text: assignable, no default gesture.\n", "utf-8")

if __name__ == "__main__": main()
