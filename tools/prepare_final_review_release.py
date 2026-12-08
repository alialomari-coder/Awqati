"""Prepare local review metadata and current bilingual help; never publish."""
from pathlib import Path
import json, re, sys
ROOT=Path(__file__).resolve().parents[1]
EN='Version 8.2.14\n\n- Unified the bundled sound library and sound choices, including prayer and Iqamah announcements.\n- Preserved independent Fajr and Isha angle settings and verified solar crossings against NASA JPL.\n- Fixed minute rounding at daylight-saving transitions.\n- Updated Arabic and English sound instructions.\n\nThis is a local review candidate; publication readiness is recorded in the final audit report.'
AR='الإصدار 8.2.14\n\n- توحيد المكتبة الصوتية وقوائم الأصوات، بما فيها إعلانات دخول الصلاة والإقامة.\n- الحفاظ على استقلال زاويتي الفجر والعشاء والتحقق من عبور الشمس بمرجع فلكي مستقل.\n- تصحيح تقريب الدقائق عند الانتقال بين التوقيت الصيفي والتوقيت العادي.\n- تحديث تعليمات الأصوات بالعربية والإنجليزية.\n\nهذه حزمة مرشحة للمراجعة محليًا؛ يحدد تقرير التدقيق النهائي مدى جاهزيتها للنشر.'

def main():
    path=ROOT/'buildVars.py';text=path.read_text('utf8')
    text=re.sub(r'"addon_version": ".*?"','"addon_version": "8.2.14"',text)
    text=re.sub(r'(?m)^\s*"addon_changelog": .*$',lambda m:'\t"addon_changelog": '+repr(EN)+',',text)
    path.write_text(text,'utf8')
    po=ROOT/'addon/locale/ar/LC_MESSAGES/nvda.po';text=po.read_text('utf8')
    if json.dumps(EN,ensure_ascii=False) not in text:
        text+='\nmsgid '+json.dumps(EN,ensure_ascii=False)+'\nmsgstr '+json.dumps(AR,ensure_ascii=False)+'\n'
        po.write_text(text,'utf8')
    ar='''## الأصوات في الإصدار 8.2.14

تضم المكتبة المرفقة 121 تسجيلًا بصيغة MP3 و12 صوتًا تشغيليًا بصيغة WAV. قوائم الأذان العام وأذان الفجر منفصلة؛ وتتاح تسجيلات الإقامة نفسها للصلوات الخمس دون تكرار الملفات. تظهر الأسماء بلغة NVDA، ويضاف وصف للتمييز عند تطابق اسمين داخل القائمة فقط.

في إعدادات التنبيه أو محرر المنبه أو المؤقت، انتقل بمفتاح Tab إلى قائمة الصوت. اختر بالأسهم؛ لا يبدأ التشغيل بمجرد الاختيار. أول العناصر هو «الاختيار الافتراضي التلقائي — حاليًا: ...» الذي يتبع التسجيل الافتراضي، بينما اختيار تسجيل بعينه يحفظه صراحة. يظهر المرجع غير المتاح مع وصف واضح ويبقى محفوظًا حتى تغيّره.

ترتيب عناصر الصوت: القائمة، ثم «إضافة ملف صوتي»، ثم زر التجربة، ثم زر إيقافها. لا يعمل زر الإيقاف إلا أثناء التجربة. تستطيع أيضًا تخصيص اختصار لأمر «إيقاف الصوت الجاري» من إيماءات الإدخال في NVDA؛ لا يوجد له اختصار افتراضي.

لإضافة صوت شخصي، اختر WAV أو MP3 من نافذة الملفات المعتادة. يحفظ الاستيراد الجديد ضمن مجلدات sounds/v2 بحسب الحدث واللغة. لا تظهر المكتبات الشخصية القديمة تلقائيًا؛ يمكنك استيراد ملفاتها يدويًا، وتبقى الأصول محفوظة. لا يوجد تنزيل خارجي للمكتبة المرفقة. أصوات المؤقت لا تتجاوز 30 ثانية؛ تطبق مدة تشغيل المنبه على صوت المنبه الشخصي.

يحفظ «تطبيق» و«موافق» جميع الملفات المضافة بنجاح مع اختيار التنبيه الحالي. في محرر المنبه يحفظ زر «موافق»، وفي محرر المؤقت يحفظ زر الحفظ أو البدء. يهمل «إلغاء» التغييرات غير المحفوظة فقط، ولا يمحو الملفات التي سبق حفظها. اختيار الصوت الافتراضي لا يحذف ملفاتك. إذا تعذر الحفظ، تعالج الإضافة الإخفاق وتحافظ على الملفات السابقة.

## دقة الحساب والتقريب

تستخدم زاويتا الفجر والعشاء قيم الطريقة المختارة ما لم تفعّل التخصيص. تخصيص زاوية العشاء يستبدل المدة الثابتة للطريقة. أم القرى تستخدم 18.5 درجة للفجر و90 دقيقة بعد المغرب للعشاء، و120 دقيقة في رمضان عند عدم تخصيص العشاء. لا يعني اختيار أم القرى التطابق مع كل تعديل إداري في تقويم مطبوع.

تقرب المواقيت إلى أقرب دقيقة، وتنتقل الثانية 30 وما بعدها إلى الدقيقة التالية، بعد تطبيق التعديلات اليدوية. يجري التقريب على التوقيت العالمي قبل العودة إلى الوقت المحلي لحماية انتقالات التوقيت الصيفي. هذه سياسة عرض حسابية؛ يمكن أن يختلف عرض الدقيقة بين مصدرين متقاربين بثوانٍ عند حد التقريب.

هذه النسخة مرشحة للمراجعة محليًا ولم تُنشر ضمن مهمة التدقيق. راجع تقرير الاعتماد لمعرفة الاختبارات المنفذة والقيود المتبقية.
'''
    en='''## Sounds in version 8.2.14

The bundled library contains 121 MP3 recordings and 12 operational WAV sounds. General Adhan and Fajr Adhan have separate lists. The same Iqamah recordings are available to all five prayers without duplicate files. Names follow the NVDA language; a distinguishing description is added only when names collide in a list.

In alert settings or an alarm or timer editor, Tab to Sound and select with the arrow keys. Selection does not play audio. Automatic default — currently: ... follows the default recording; choosing a named recording stores that explicit choice. Unavailable saved references are identified and retained until changed.

The control order is Sound, Add sound file, Preview, Stop preview. Stop is enabled during a preview. Stop current audio is also available through NVDA Input Gestures, with no default shortcut.

Import personal WAV or MP3 files using the standard file dialog. New imports use sounds/v2 folders by event and language. Old personal sound folders are not listed automatically; their original files remain available for manual import. The bundled library has no external downloader. Countdown recordings are limited to 30 seconds; personal alarms use their configured playback duration.

Apply and OK save all successfully added files and the selected alert reference. Alarm OK and timer Save or Start confirm their editor changes. Cancel discards only unsaved changes. Choosing the default does not delete recordings. Save failures preserve previously installed files.

## Calculation accuracy and rounding

Fajr and Isha use the selected method unless angle customization is enabled. A custom Isha angle replaces the method's fixed interval. Umm al-Qura uses 18.5 degrees for Fajr and 90 minutes after Maghrib for Isha, or 120 minutes in Ramadan, without an Isha override. This does not guarantee agreement with administrative adjustments in a printed calendar.

Times round to the nearest minute, with 30 seconds rounding upward, after manual corrections. Rounding uses UTC before conversion back to local time to preserve daylight-saving transitions. Two sources differing by seconds can display adjacent minutes at the rounding threshold.

This is a local review candidate. No publication was performed during the audit. The final audit report records completed checks and remaining limitations.
'''
    for relative,marker,addition in [('docs/دليل_أوقاتي_العربي_المعتمد.md','## اختيار الأصوات — النسخة التجريبية 8.2.9',ar),('docs/awqati_user_guide_en.md','## Sound choices — trial 8.2.9',en)]:
        path=ROOT/relative;text=path.read_text('utf-8-sig')
        if marker not in text:
            current='## Sounds in version 8.2.14' if 'en.md' in relative else '## الأصوات في الإصدار 8.2.14'
            if current in text:marker=current
            # Accept the exact existing English heading spelling.
            elif 'en.md' in relative:
                match=re.search(r'^## .*8\.2\.9.*$',text,re.M);assert match
                marker=match.group()
            else:raise ValueError(marker)
        text=text.split(marker)[0].rstrip()+'\n\n'+addition
        path.write_text(text,'utf8')
    path=ROOT/'tools/build_release_docs.py';text=path.read_text('utf8')
    text=text.replace('دليل استخدام أوقاتي 8.2.3','دليل استخدام أوقاتي 8.2.14').replace('Awqati 8.2.3 user guide','Awqati 8.2.14 user guide')
    path.write_text(text,'utf8')
    path=ROOT/'README.md';text=path.read_text('utf8')
    text=re.sub(r'## Review candidate 8\.2\.3\n\n.*?(?=\n## Features)',
        '## Local review candidate 8.2.14\n\nPrepared from `8.2.14-dev20261208.2`, with a daylight-saving rounding correction and updated help. Not published. See `reports/final-review/FINAL-REPORT-AR.txt` for the readiness decision and limitations. Existing public download links refer to earlier releases.\n',text,flags=re.S)
    path.write_text(text,'utf8')
    path=ROOT/'changelog.md';text=path.read_text('utf8')
    if not text.startswith('# 8.2.14 — مرشح محلي للمراجعة النهائية'):
        path.write_text('# 8.2.14 — مرشح محلي للمراجعة النهائية\n\n'+AR.split('\n\n',1)[1]+'\n\n'+text,'utf8')
    path=ROOT/'DATA_SOURCES.md';text=path.read_text('utf8')
    if '## Bundled sound library (8.2.14 review candidate)' not in text:
        text+='\n\n## Bundled sound library (8.2.14 review candidate)\n\nThe project owner supplied the 121 MP3 recordings. Their source archive and exact recording hashes are recorded in `globalPlugins/awqati/data/sound_catalog.json`. The 12 operational WAV files retain their original bytes. No audio was re-encoded during the final audit. A catalog hash proves integrity, not redistribution permission. A recording-by-recording distribution permission or license record has not been located during this audit; public release requires this provenance to be resolved.\n'
    path.write_text(text,'utf8')
    sys.path.insert(0,str(ROOT))
    from tools.build_release_docs import main as build_help
    build_help()

if __name__=='__main__':main()
