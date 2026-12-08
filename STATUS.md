# الإصدار الجاري: 8.5.0

نشر GitHub بإذن المالك في 9 ديسمبر 2026، دون إعادة بناء الحزمة المعتمدة أو تعديل وظائفها. الإصدار: https://github.com/alialomari-coder/Awqati/releases/tag/v8.5.0 . تقرير الإعداد وحدود اختباراته محفوظ في reports/release-8.5.0/DELIVERY-AR.txt؛ اعتماد المالك ورد في تكليف النشر. تعليمات تقديم المتجر في docs/release/8.5.0-store-submission.md؛ يتولى المالك الإرسال بنفسه ولم يُرسل طلب ضمن مهمة النشر. السجل السابق أدناه تاريخي ومحفوظ.

## استكمال القبول التفاعلي — 8 ديسمبر 2026

صحح اسم قائمة المنبهات الأصلي عبر MSAA في alarm_dialogs.py. نجحت 8 جلسات NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية وإعادة التشغيل: 782 تحققًا تفصيليًا، و81 تنفيذ سيناريو وظيفي. نجح 76 اختبارًا مرتبطًا و21 فحص حزمة و39 اختبار أصوات؛ لم تعد الحسابات أو المجموعة الشاملة. تقرير القبول الحالي: reports/final-review/FINAL-REPORT-AR.txt وأدلة interactive-acceptance.

الحزمة الحالية 62776378 بايت؛ SHA-256: `6ba7dd2ff1cbc2a23af4fbec7dba5e7f0efd659b480bcf134379c55e5d7c65db`. المصدر الحسابي والصوتيات لم تتغير؛ الحزمة السابقة محفوظة. بقي فقط حكم سمعي على عينتين مدتهما نحو 14 ثانية، ومرور قصير لإدخال Escape والنطق التلقائي على سطح اختبار نشط آمن. عُطلت ملفات التشغيل القديمة التي كانت تستعمل --replace.

فحوص الإعدادات والعمليات الشخصية ناجحة. حدثت حادثة حافظة في مشغل تمهيدي بسبب assert المحذوفة في NVDA؛ لا يمكن استرجاع المحتوى الأقدم، وأوقف أي تكرار لكتابة الحافظة. التفصيل الصريح في التقرير. القرار: جاهز للنشر بعد التحقق المحدد؛ لا ادعاء بقبول بشري مكتمل، ولا نشر أو تنظيف.

## معالجة الاختبارات واعتماد 8.2.14 — 8 ديسمبر 2026

اكتملت معالجة الطرق الـ64: 33 لسلوك/موارد متقاعدة، و26 لتوقعات قديمة، و5 لتجهيزات اختبار. استبدلت تغطية 15 طريقة بالعقد الحالي وصححت توقعات/تجهيزات 49، دون skip أو xfail. نجح 1885 تنفيذًا في 147 ملفًا، مع اختباري انحدار لمشغل المجموعة. نجحت مجموعات الفلك 265 والتكامل 551 والأصوات 39 والخدمات 237، لكل من المصدر والحزمة، دون جمع أعدادها المتداخلة.

لم تتغير شيفرة المنتج أو موارده أو حسابات الفجر والعشاء. نجح انحدار DST والمراجع الفلكية. نجحت 8 جلسات NVDA عربية/إنجليزية بالإصدارين 2026.1 و2026.3.1 (8040 تحققًا)، و4 جلسات رسائل مفاتيح Windows (76 تحققًا)، و40 مرحلة تثبيت وترقية وإزالة من المرجع التجريبي و8.2.3. هذه اختبارات برمجية داخل NVDA حقيقي، وليست قبولًا بشريًا.

الحزمة: `delivery-local/final-review/awqati-8.2.14.nvda-addon`؛ 62776354 بايت؛ SHA-256: `e581a38eba819fe3b1089a2a5f101b094b5cbf99e9b47cb7767708afd9ace01c`. المرجع السابق محفوظ في المجلد نفسه. اختلاف الحمولة الوحيد تاريخ رأس calendar_converter.mo مع ثبات مدخلاته؛ توجد أيضًا فروق تواريخ ZIP.

القرار الحالي: **جاهز للنشر بعد استكمال اختبار قبول محدد**. تعذر وصول Computer Use إلى سطح الاختبار الخاص؛ بقي تحقق لوحة المفاتيح والنطق البشري بالعربية والإنجليزية وفق `delivery-local/final-review/اختبار-القبول-المتبقي.txt`. لا عيوب تقنية مانعة مثبتة. التقرير: `reports/final-review/FINAL-REPORT-AR.txt`، والجرد والأدلة: `reports/final-review/acceptance`. يحل هذا القرار محل نتيجة الإخفاقات السابقة؛ لا يدعي اكتمال القبول البشري. لم تُمس إعدادات المستخدم، ولم تنشر الحزمة أو يبدأ تنظيف المشروع.

## المراجعة النهائية الشاملة — 8 ديسمبر 2026

أُنتج مرشح محلي 8.2.14 دون نشر. القرار: **غير جاهز للنشر**؛ حقوق إعادة توزيع الأصوات غير موثقة بعد، والمجموعة التاريخية لا تزال غير ناجحة، والقبول البشري الشامل غير منفذ. نجاح الحساب لا يزيل هذه القيود.

567 عبورًا شمسيًا مقارنًا بـNASA JPL (أكبر فرق 3.311 ثانية)، و81 مقارنة لعشاء المدة، و168 مقارنة خام مع ما قبل الزوايا بلا اختلاف، و486 حالة حساسية ناجحة. صُحح تقريب DST في domain/prayer.py مع انحدار مثبت؛ لا تغيير للزوايا الافتراضية أو سياسة أقرب دقيقة.

الحزمة: `delivery-local/final-review/awqati-8.2.14.nvda-addon`؛ التقرير: `reports/final-review/FINAL-REPORT-AR.txt`؛ تقرير الفجر والعشاء: `reports/final-review/FAJR-ISHA-VERIFICATION-AR.txt`. نتائج الاختبارات منفصلة في التقرير ولا تجمع أرقامها المتداخلة. النسخة التجريبية السابقة وملفات المستخدم محفوظة. لا نشر أو مزامنة أو تثبيت شخصي.

## تصحيح أسماء الأصوات — تسليم 8.2.14-dev20261208.2

تاريخ التسليم: 8 ديسمبر 2026، بتوقيت الرياض. تصحيح عرض محدود في sound_choices.py: أسماء التسجيلات وحدها، والتمييز بالمصدر عند تكرار الاسم فقط؛ وصف الاختيار الافتراضي التلقائي باقٍ ومتسق. جميع الصوتيات والفهرس والمعرفات والتصنيفات والافتراضيات والترتيب والإعدادات وشيفرة التشغيل الأخرى مطابقة لـ8.2.14.1. أفاد المالك في تكليف التصحيح بنجاح الاختبارات اليدوية للنسخة السابقة؛ لا يُفترض إجراء اختبار يدوي جديد للنسخة التصحيحية.

الحزمة: `delivery-local/sound-unified/awqati-8.2.14-dev20261208.2.nvda-addon`؛ SHA-256: `21a08b26a78dbe4ae1605ebefcbaf02a37c1b1a4323c201ff1363610955b659f`. نجح 373 اختبار مصدر و373 اختبار حزمة، و8 جلسات NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية تشمل إعادة التشغيل، بإجمالي 7276 تحققًا ناجحًا. التقرير: `delivery-local/sound-unified/تصحيح-أسماء-الأصوات.txt`.

الحزمة والأدلة السابقة محفوظة ببصماتها. التسليم في المجلد نفسه، دون نشر أو تثبيت شخصي أو بدء مراجعة نهائية للنشر. اكتمل التصحيح المطلوب؛ لا يُسجل اعتماد نهائي للنسخة الجديدة نيابة عن المالك.

## توحيد المكتبة الصوتية — تسليم تجريبي في 8 ديسمبر 2026

نُفذت المكتبة الرسمية النهائية: 121 MP3 و12 WAV تشغيليًا، مع ثبات معرفات وبصمات التسجيلات الـ101 السابقة. أوقفت قراءة المكتبات الشخصية القديمة تلقائيًا دون المساس بملفاتها، وأصبح الاستيراد مصنفًا حسب الحدث واللغة تحت sounds/v2. الأذان العام والفجر منفصلان، والإقامة مشتركة بين الصلوات دون نسخ مكررة، والمؤثرات في أحداثها المحددة. الاختيار الافتراضي التلقائي يعلن التسجيل الحالي ويحفظ معنى مختلفًا عن الاختيار الصريح.

الحزمة: `delivery-local/sound-unified/awqati-8.2.14-dev20261208.1.nvda-addon`، 62,775,881 بايت؛ SHA-256: `3835f23b3ce6566f351b52095b2168a6277e895277f75f0d8dd9d88740ecbf89`.
النتائج: 365 اختبار مصدر و365 اختبار حزمة، ثم 5 اختبارات مركزة لكل منهما (366 حالة مختلفة لكل بيئة)، و8 جلسات NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية، 5740 تحققًا ناجحًا. بقي الاستماع البشري والتجربة اليدوية لقارئ الشاشة وبرايل وARM64 غير منفذة؛ راجع `delivery-local/sound-unified/تقرير-التسليم.txt` والنتائج المفصلة.

التسليم محلي؛ لا تثبيت شخصي أو نشر أو مزامنة سحابية. حزمة 8.2.13 والنسخ المعتمدة السابقة محفوظة. اكتمل التنفيذ والتسليم التجريبي؛ لم يصدر اعتماد نهائي جديد من المالك ولم تبدأ مهمة أخرى.

# Awqati release status

## العودة إلى نهاية المهمة الأولى وإلغاء المكتبة الخارجية — مكتملة ومغلقة

تاريخ توثيق الإغلاق: 7 ديسمبر 2026، بتوقيت الرياض.

أكد مالك المشروع في هذه المحادثة حذف مستودع `alialomari-coder/Awqati-Sound-Library` نهائيًا وحذف رمز الوصول `Awqati-Sound-Gateway`، وظهور رسالة نجاح لكل منهما. يعتمد توثيق هذين الحذفين على تأكيد المالك؛ لم ينفذ المساعد فحصًا شبكيًا جديدًا. حذف Worker `awqati-sound-gateway-test` وأسراره تحقق سابقًا من API وعودة عنوانه برمز 404. بذلك اكتمل التنظيف المحلي وإزالة الموارد الخارجية المستهدفة وأغلقت المهمة؛ تعثر محاولة CLI السابقة سجل تاريخي تجاوزه الحذف اليدوي المؤكد.

الحزمة المحلية باقية دون تغيير: `awqati-8.2.13-dev20261207.1.nvda-addon`، 18,452,836 بايت؛ SHA-256: `89334fd0c42b688d4bdb2d7d8d4c6c89869c595b0b78a2c83704890e2c1a2e87`. احتفظت بالمكتبة الأساسية الـ101 وإدارة الأصوات الشخصية ووظائف المرجع `8.2.11-dev20261206.1`، مع إصلاح تشغيل الصوت المستقل المحفوظ.

نتائج التسليم السابقة محفوظة: 361 اختبار مصدر و361 اختبار حزمة ناجحة، وثماني جلسات NVDA بالعربية والإنجليزية بإجمالي 1644 تحققًا. تبقى نتيجة المجموعة التاريخية الكاملة (1849 اختبارًا، 58 إخفاقًا و58 خطأ، ونفس النتائج في المقارنة بالمرجع) وقيود الاختبار والتدقيق موثقة؛ لم تتحول هذه النتائج إلى نجاح ولم تعد الاختبارات لتسجيل الإغلاق.

اقتصر توثيق الإغلاق على التقرير وسجلات الحالة المحلية. لا تغييرات برمجية أو إعادة بناء أو فتح لنظام التنزيل أو مزامنة إلى Google Drive أو نشر. مستودع أوقاتي الأساسي وملفات المستخدم والأرشيف المحمي محفوظة.

## تأسيس نظام المجلدات والمراجع الصوتية — اعتماد المهمة الأولى وإغلاقها

تاريخ توثيق القرار: 1 ديسمبر 2026، بتوقيت الرياض.
سند القرار: تصريح مالك المشروع في هذه المحادثة بعد التسليم: «تم اعتماد هذه المهمة سجل هذا القرار ووثقه».

- الحالة الحالية: المهمة الأولى مكتملة ومعتمدة ومغلقة، ولم تعد تنتظر مراجعة المالك أو اعتماده.
- النطاق المعتمد: تأسيس طبقة المسارات والمراجع الصوتية الجديدة، والإنشاء عند الحفظ، والمشاركة المقيدة، وحماية أسماء الملفات ومعالجة مراجع الصوت القديمة، ضمن التجربة `8.2.8-dev20261201.1`.
- الحزمة المعتمدة: `awqati-8.2.8-dev20261201.1.nvda-addon`، بحجم 14,647,920 بايت؛ SHA-256: `26554b5fbe2f3eb45b44e934b8d9b00b50f8582479bb50c00efff743560344f5`.
- نتائج التسليم السابقة محفوظة: 510 اختبارات مصدر و510 اختبارات حزمة ناجحة، وست جلسات NVDA معزولة بإجمالي 438 تحققًا. لم تُعد الاختبارات لتسجيل القرار، ولا يُفترض من الاعتماد إجراء اختبارات بشرية إضافية.
- هذا القرار يحل محل عبارات انتظار المراجعة والاعتماد في سجلات التسليم والتقرير السابق؛ تبقى تلك الملفات أدلة تاريخية دون إعادة كتابتها أو تغيير بصماتها أو ملفات Drive.
- التسجيلات الخمسة عشر الحالية تبقى موارد مؤقتة للتطوير، ولا يعني اعتماد المهمة اعتمادها للنشر النهائي أو تحويل التجربة إلى إصدار مستقر.
- اقتصر هذا الإجراء على توثيق الاعتماد في STATUS.md وdocs/TASK_LOG.md، مع فحص بصمات ملفات التسليم الأربعة فقط. لم تُعدل الشفرة أو الإعدادات، ولم يُعد البناء أو الاختبارات، ولم تثبت الحزمة أو تنشر.
- المهمة الثانية الخاصة بالقوائم المنسدلة لم تبدأ، ولا يبدأ عمل لاحق دون تكليف مستقل من المالك.

الأدلة: docs/sound_layout_task1/sound-layout-task1-report-ar.txt، وfinal-test-summary.json، وdrive-verification.json داخل مجلد المهمة نفسه.

## MP3 and Stop current audio — owner-approved and closed, 2026-12-01

Trial **8.2.7-dev20261201.1** is delivered to the existing Awqati Google Drive project folder. All four delivery files were downloaded again and their SHA-256 values matched the local originals. Package SHA-256: `5f4709cc7e3aa0446bf2aa48de24ad463717e7a5cba1ae25c5eb0302661fc25b` (14,642,206 bytes). See [technical report](docs/mp3_audio_trial/mp3-trial-technical-report-ar.md), [test summary](docs/mp3_audio_trial/final-test-summary.json), and [Drive verification](docs/mp3_audio_trial/drive-verification.json).

Previously completed validation: 475 source tests, 475 packaged-runtime tests, and four isolated NVDA 2026.1/2026.3.1 Arabic/English sessions with 208 checks passed. Human listening, physical braille and ARM64 were not tested. The owner explicitly approved this task in this chat: «تم اعتماد المهمة سجل هذا ووثقه». The task is complete and closed; it is no longer awaiting owner acceptance. This approves the task within the development trial and does not designate a stable release. Approval does not assert additional human testing beyond the recorded evidence. The approved 8.2.6 Iqama implementation and previous packages remain preserved. Delivery resumption changed no code, rebuilt nothing and reran no tests. No personal installation, publication, or sound-folder reorganization was performed.

Approval recorded on 2026-12-01 (Riyadh) in `STATUS.md` and `docs/TASK_LOG.md` only. The delivered package, reports, test evidence and Drive files remain unchanged. No code edits, rebuilds, test reruns, installation, publication or further development were performed to record approval. Delivery-time statements about pending acceptance are superseded by this closure record.

## Iqama-at-time alert task — owner-approved and closed, 2026-12-01

The owner explicitly approved the Iqama-at-time alert implementation in trial **8.2.6** in this chat. The task is complete and closed. The owner reported successful practical testing of the settings interface, action choices, sound-file selection and playback.

Verification limitation, not a defect: the owner had no opportunity to observe the alert firing at the actual Iqama time. The previously delivered automated scheduling checks passed. This approval does not claim that actual-time delivery was manually verified and does not leave the task pending acceptance.

Approved trial artifact: `awqati-8.2.6-dev20261201.1.nvda-addon`, **14,636,799 bytes**; SHA-256: `5d8b1f544e3cfa22c4be91b6921349fcec9438704b690ca76d5ed2c942c380b2`. See the [task log](docs/TASK_LOG.md), [original technical report](docs/iqama_alert_trial/iqama-trial-technical-report-ar.md) and [delivery verification](docs/iqama_alert_trial/drive-verification.json). Their pending-approval statements record delivery-time status and are superseded by this closure record; the delivered artifacts and evidence remain unchanged.

This is task approval within the trial, not a stable-release or publication action. Stable 8.2.5 remains preserved. Recording closure changed only `STATUS.md` and `docs/TASK_LOG.md`; no code or package changes, test reruns, rebuilds or publication were performed. No further development was started.

## Current owner approval — recorded 2026-12-01

The owner has finally approved **task two (independent Fajr and Isha angle customization, including its protective interface)** and **version 8.2.5**, explicitly confirmed in this chat. Task two is complete and closed; it is no longer awaiting owner acceptance.

Approved package: `dist/awqati-8.2.5.nvda-addon`, **14,633,355 bytes**. SHA-256: `1bc7f83bfff321e24d6a8ca81d9752599e1f3bc89adbaef6ed50bdfe65b870c1`.

The approved bytes and existing evidence remain frozen. See the [task log](docs/TASK_LOG.md), [implementation report](docs/prayer_angles_guard/awqati-8.2.5-report.md), and [Drive delivery folder](https://drive.google.com/drive/folders/1YP59uivjbIrPCm6eKHUerUA3xYTb7qoT). Statements about pending acceptance in the original review reports describe their delivery-time status; this approval record supersedes them without rewriting those historical artifacts.

Approval does not authorize publication. Version 8.2.5 has not been published to the NVDA Add-on Store by this work. No code changes, test reruns, rebuilds, or publication were performed to record approval.

**Task three — finally owner-approved, complete and closed (2026-12-01):** The owner explicitly confirmed reviewing the task-three reports, logs and diffs and finally approved its results in this chat. One full discovery run covered 1758 tests; three stale test expectations were corrected, and all 56 affected tests passed on the focused rerun. Final coverage: 1756 distinct passing tests and two owner-excluded CSV recalculations. Twelve isolated NVDA runs on 2026.1/2026.3.1 in Arabic/English passed 362 checks. These are the previously delivered results; no tests or builds were rerun to record closure. Version 8.2.5, production source, engines, defaults, package bytes and personal configuration remain unchanged. See [the task-three report](docs/task3_final_integration/awqati-8.2.5-task3-report.txt). Its delivery-time pending-review statements are superseded by this explicit approval without rewriting the historical report or evidence. No publication was performed. Task four has not started and requires a separate owner assignment.

## Previous publication record — retained for reference

The previously recorded owner-approved stable version was **8.2.1**. Package: `awqati-8.2.1.nvda-addon`. Minimum NVDA: **2026.1**. Last tested NVDA declared in that manifest: **2026.3.1**. Languages: **Arabic and English**.

SHA-256: `ad925257005d160315bf30069fd5f51da44b103d36b5ef86f430838075db2851`.

The package is frozen: publication uses the existing approved bytes, with no rebuild or functional changes. See [README.md](README.md), [the change history](changelog.md), and [release notes](docs/release/8.2.1.md). Historical development milestones remain in the change history and Git history; local administrative evidence stays outside the publication snapshot.

GitHub release availability and Add-on Store acceptance are separate states. Consult the [GitHub release](https://github.com/alialomari-coder/Awqati/releases/tag/v8.2.1) for downloads and the [datastore submissions](https://github.com/nvaccess/addon-datastore/issues?q=awqati) for store validation status.

## Sound layout foundation, task 1 — implemented, awaiting owner review (2026-12-01)

Separate trial **8.2.8-dev20261201.1**, based on approved 8.2.7, establishes 45 scoped sound contexts, lazy final directories, original filenames, exclusive conflict-safe staging, bundled resource identities and bilingual labels, and sound-only read transitions (settings schema 3; alarm/countdown stores 2). Existing file pickers remain; dropdown task two has not started. 510 source tests and 510 packaged-runtime tests passed. Six isolated NVDA sessions passed 438 checks on 2026.1/2026.3.1 Arabic/English, including two 2026.3.1 sessions excluding all bundled audio. One initial 2026.3.1 Arabic MP3-stop timeout is retained; the same unchanged package passed the rerun. No personal profile was opened, no old sounds were searched/restored, no approved package was overwritten, and no installation/publication occurred. Existing 15 recordings are provisional trial resources only, not approved final publication assets. Human listening, physical braille and ARM64 were not tested.

Package SHA-256: `26554b5fbe2f3eb45b44e934b8d9b00b50f8582479bb50c00efff743560344f5`, 14,647,920 bytes. See `docs/sound_layout_task1/architecture.md`, Arabic implementation report, final-test-summary.json and delivery verification in the same folder. Task awaits explicit owner acceptance after delivery.

Delivery verified on 2026-12-01: four final files were read back from Google Drive and matched local SHA-256 and byte counts. Folder: https://drive.google.com/drive/folders/1xYHh4gJ8kAdRXf875CYU2oa--7vAVCGY . See docs/sound_layout_task1/drive-verification.json. Automatic approval review rejected the broader evidence ZIP because it included extra source/tooling; it was not uploaded. The uploaded replacement sound-layout-task1-test-results.zip contains only authorized test results/logs. Source, patch and tools remain local. No approval is pending for that rejected broader upload; the safer requested delivery is complete. Task one awaits owner review; no subsequent task was started.


## القوائم المنسدلة للأصوات وتصحيح الاحتفاظ بالملفات — اعتماد المهمة الثانية وإغلاقها

تاريخ توثيق القرار: 1 ديسمبر 2026، بتوقيت الرياض.
سند القرار: تصريح مالك المشروع بعد تسليم الحزمة التصحيحية: «تم نجاح المهمة وإغلاقها قم بتوثيق ذلك».

- الحالة الحالية: المهمة الثانية لنظام الأصوات مكتملة ومعتمدة نهائيًا ومغلقة، بما يشمل القوائم المنسدلة وتصحيح الاحتفاظ بجميع الملفات المضافة عند تطبيق أو موافق. أكد المالك نجاح المهمة؛ لا يوجد عمل تنفيذي باقٍ ضمن نطاقها ولا انتظار لاعتماد إضافي.
- الحزمة المعتمدة: `awqati-8.2.9-dev20261201.2.nvda-addon`، بحجم 14,655,157 بايت؛ SHA-256: `03899424d2d332ad402591a01f41fa93365175e7926810ac2fb4c401d8da01d5`.
- [المسار المحلي للحزمة](docs/sound_choices_retention_fix/awqati-8.2.9-dev20261201.2.nvda-addon)، و[نسختها على Google Drive](https://drive.google.com/file/d/1XkXuXJDfzDu5eSH7k_cv8PXpFC6JGdlr/view).
- نتائج التسليم السابقة: 531 اختبار مصدر و531 اختبار حزمة ناجحة، وأربع جلسات NVDA 2026.1 و2026.3.1 بالعربية والإنجليزية بإجمالي 620 تحققًا. شملت مصفوفة المواضع الثلاثة والأربعين 258 إضافة WAV وMP3. هذه نتائج التسليم المحفوظة، ولم تُعد الاختبارات لتوثيق الإغلاق.
- [التقرير الفني](docs/sound_choices_retention_fix/sound-retention-fix-report-ar.txt)، و[ملخص النتائج](docs/sound_choices_retention_fix/final-test-summary.json)، و[إيصال تنزيل ملفات Drive ومطابقة SHA-256 وعدم التكرار](docs/sound_choices_retention_fix/drive-verification.json) محفوظة دون تغيير.
- يحل هذا القرار محل عبارات انتظار المراجعة والتجربة والاعتماد في تقرير التسليم السابق، كما يتجاوز الوصف التاريخي بأن المهمة الثانية لم تبدأ. لا يُستنتج من تأكيد المالك إجراء اختبارات تفصيلية لم يذكرها، مثل برايل المادي أو ARM64؛ حدود التحقق المسجلة لا تُبقي المهمة مفتوحة بعد اعتمادها.
- بقيت حزمة 8.2.9-dev20261201.1 والحزم السابقة محفوظة. اقتصر توثيق القرار على STATUS.md وdocs/TASK_LOG.md، مع التحقق من بصمات ملفات التسليم المحلية الأربعة؛ لم تتغير الشفرة أو الحزم أو التقارير والأدلة المرفوعة، ولم يُعد البناء أو الاختبارات ولم تثبت الحزمة شخصيًا.
- الاعتماد خاص بالمهمة الثانية ضمن الإصدار التجريبي، ولا يحوله إلى إصدار مستقر أو يمنح إذنًا بالنشر. لم تُنشر الإضافة ولم تبدأ المهمة الثالثة؛ يلزم تكليف مستقل لأي عمل لاحق.
