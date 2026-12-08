"""One-time, local documentation and metadata preparation for 8.5.0."""
from pathlib import Path
import ast
import json
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / '.build-deps'), str(ROOT / 'tests')]
OUT = ROOT / 'reports/release-8.5.0'
OUT.mkdir(parents=True, exist_ok=True)

AR_LIBRARY = '''تتضمن «أوقاتي» مكتبة صوتية مدمجة تضم مجموعة متنوعة من تسجيلات الأذان والإقامة بأصوات عدد من المؤذنين، بالإضافة إلى تنبيهات ومؤثرات صوتية خاصة بالأحداث والأذكار.

يمكن للمستخدم اختيار الصوت المناسب لكل تنبيه من الأصوات المتاحة، والاستماع إليه قبل اعتماده، أو الإبقاء على الاختيار الافتراضي التلقائي. كما تتيح الإضافة استيراد ملفات صوتية شخصية واستخدامها إلى جانب الأصوات المضمنة، سواء للأذان والإقامة أو للتنبيهات المختلفة.

تُضبط الأصوات من إعدادات الوظيفة المعنية، وتُحفظ الاختيارات بصورة مستقلة.'''
EN_LIBRARY = '''Awqati includes a built-in sound library with a variety of Adhan and Iqama recordings by several muezzins, as well as notification sounds and sound effects for events and Dhikr.

You can choose a suitable sound for each alert, preview it before saving your choice, or keep the Automatic default selection. You can also import personal audio files and use them alongside the bundled sounds for Adhan, Iqama, and other alerts.

Sounds are configured in the settings for the relevant feature, and sound choices are saved independently.'''
AR_NOTES = '''الإصدار 8.5.0

- تطوير المكتبة الصوتية واختيار الأصوات وتجربتها واستيراد الملفات الشخصية، وإضافة أمر «إيقاف الصوت الجاري» دون اختصار افتراضي؛ يمكن تعيينه من إيماءات الإدخال.
- إضافة تنبيهات مستقلة اختيارية عند الإقامة وتخصيص زاويتي الفجر والعشاء.
- تصحيح تقريب المواقيت عند انتقالات التوقيت الصيفي وتسمية قائمة المنبهات لقارئ الشاشة.
- تحديث الدليلين بالعربية والإنجليزية والتحقق من تكامل الأصوات والحزمة.'''
EN_NOTES = '''Version 8.5.0

- Expanded the sound library with sound selection, preview and personal imports. Stop current audio has no default shortcut; assign one in Input Gestures.
- Added independent optional at-Iqama alerts and Fajr and Isha angle customization.
- Fixed prayer-time rounding at daylight-saving transitions and the screen-reader name of the saved alarms list.
- Updated Arabic and English guides and verified sound and package integration.'''
AR_CHANGE = '''## الإصدار 8.5.0 — ديسمبر 2026

### تطوير النظام الصوتي

- إضافة مكتبة صوتية مدمجة بتسجيلات متنوعة للأذان والإقامة بأصوات مؤذنين متعددين، وأصوات للتنبيهات والأذكار والمؤثرات الصوتية.
- إتاحة اختيار الأصوات وتجربتها، والاختيار الافتراضي التلقائي، واستيراد ملفات WAV وMP3 الشخصية إلى جانب الأصوات المضمنة.
- توحيد إدارة الأصوات وعرض أسمائها بالعربية والإنجليزية، مع حفظ جميع الملفات المضافة بنجاح واستقلال الاختيارات والتراجع عند فشل الحفظ.
- تكامل قوائم الأصوات مع الصلاة والإقامة والساعة والأذكار والمنبهات والمؤقتات، مع بقاء حد صوت المؤقت 30 ثانية.
- إضافة أمر «إيقاف الصوت الجاري» دون اختصار افتراضي، ويمكن تعيينه من «إيماءات الإدخال». يوقف أصوات أوقاتي الجارية، ومنها الأذان والمعاينات وتكتكة المؤقت؛ ولا يوقف نطق NVDA أو يغيّر الإعدادات والتنبيهات القادمة.
- إضافة تنبيه مستقل اختياري عند الإقامة للصلوات الخمس؛ الإعداد الافتراضي «كتم» ويظل تنبيه ما قبل الإقامة مستقلًا.

### حساب مواقيت الصلاة

- إضافة تخصيص اختياري مستقل لزاويتي الفجر والعشاء، مع تحذير قبل تفعيله والحفاظ على قيم طريقة الحساب عند تعطيله.
- إصلاح تقريب الدقائق المحلية عند انتقالات التوقيت الصيفي باستخدام التقريب في التوقيت العالمي قبل التحويل إلى التوقيت المحلي.

### إصلاحات إمكانية الوصول

- تصحيح الاسم الذي يصل إلى قارئ الشاشة لقائمة المنبهات الشخصية المحفوظة.

### التحقق والتوثيق

- توسيع اختبارات الانحدار والتكامل والخدمات والأصوات، والتحقق من حسابات الفجر والعشاء بمراجع فلكية مستقلة ضمن المراجعات السابقة؛ هذه نتائج تحقق وليست تغييرًا جديدًا في المعادلات.
- التحقق من الواجهات وعناصر التحكم بالعربية والإنجليزية في NVDA، مع إبقاء حدود القبول التفاعلي والسمعي موثقة في تقارير المراجعة.
- تحديث دليل المستخدم العربي والإنجليزي لشرح المكتبة الصوتية وتخصيص الأصوات وأمر الإيقاف، وتحديث بيانات الإصدار وسجل التغييرات.
'''
EN_CHANGE = '''## Version 8.5.0 — December 2026

### Sound system

- Added a built-in library with varied Adhan and Iqama recordings by several muezzins, notification sounds, Dhikr sounds and sound effects.
- Added sound selection and previews, Automatic default, and personal WAV and MP3 imports alongside bundled sounds.
- Unified sound management and Arabic and English names, retaining all successfully added files, independent selections and rollback on save failure.
- Integrated sound lists with prayer, Iqama, clock, Dhikr, alarms and timers, retaining the 30-second timer sound limit.
- Added Stop current audio with no default shortcut; assign one in Input Gestures. It stops current Awqati audio, including Adhan, previews and timer ticking, without stopping NVDA speech or changing settings or future alerts.
- Added independent optional at-Iqama alerts for all five prayers. Silent remains the default, and pre-Iqama alerts remain independent.

### Prayer-time calculations

- Added independent optional Fajr and Isha angle customization, with a warning before enabling it and the original calculation method values retained when disabled.
- Fixed local minute rounding at daylight-saving transitions by rounding in UTC before converting to local time.

### Accessibility fixes

- Corrected the screen-reader name of the saved personal alarms list.

### Verification and documentation

- Expanded regression, integration, service and sound tests, and checked Fajr and Isha calculations against independent astronomical references in earlier reviews. These are verification results rather than new changes to the equations.
- Checked interfaces and controls in Arabic and English with NVDA; interactive and listening acceptance limits remain recorded in the review reports.
- Updated both user guides for the sound library, sound customization and stop command, together with release metadata and change history.
'''

def write(path, text):
    path = ROOT / path
    backup = OUT / 'before' / path.relative_to(ROOT)
    if path.exists() and not backup.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf8', newline='\n')

def main():
    if '"addon_version": "8.5.0"' in (ROOT/'buildVars.py').read_text('utf8'):
        raise SystemExit('8.5.0 preparation already applied; do not replay historical edits.')
    from test_final_help import parse_guide
    before = {lang: parse_guide(lang).blocks for lang in ('ar', 'en')}
    for lang, source, library in (
        ('ar', 'docs/دليل_أوقاتي_العربي_المعتمد.md', AR_LIBRARY),
        ('en', 'docs/awqati_user_guide_en.md', EN_LIBRARY),
    ):
        text = (ROOT/source).read_text('utf-8-sig')
        section = '# **التنبيهات وساعات الهدوء**' if lang=='ar' else '# Alerts and Quiet Hours'
        # Only the matching subsection inside Alerts and Quiet Hours is replaced.
        if lang=='en':
            section = next(line for line in text.splitlines() if line.startswith('# ') and 'quiet hours' in line.lower())
        start = text.index(section)
        old = '## **الأصوات الافتراضية والمخصصة**' if lang=='ar' else '## Default and custom sounds'
        a = text.index(old, start); b = text.index('\n## ', a+len(old))
        heading = '## **مكتبة الأصوات والتنبيهات**' if lang=='ar' else '## Sound and Notification Library'
        text = text[:a]+heading+'\n\n'+library+'\n'+text[b:]
        if lang=='ar':
            text=text.replace('عند اختيار إجراء صوتي تظهر عناصر اختيار ملف WAV وتجربته وإزالته.', 'عند اختيار إجراء صوتي تظهر قائمة الأصوات وأزرار إضافة ملف WAV أو MP3 وتجربته وإيقاف التجربة.')
            text=text.replace('تظهر خيارات تحديد الملف وتجربته وإزالته.', 'تظهر خيارات اختيار الصوت وإضافة ملف وتجربته وإيقاف التجربة.')
            text=text.replace('يمكن استبداله بملف مخصص، مع إمكانية تجربة الملف أو إزالته.', 'يمكن اختيار صوت آخر أو إضافة ملف مخصص، مع إمكانية تجربته وإيقاف التجربة.')
            text=text.replace('بصيغة WAV.', 'بصيغة WAV أو MP3.').replace('ملف WAV مخصص', 'صوت مضمن أو ملف WAV أو MP3 مخصص')
            marker='هذه الوظائف متاحة' # locate insertion by next main section instead
            a=text.index('## **الأوامر التي لا تمتلك اختصارات افتراضية**'); b=text.index('\n# ',a)
            section_text=text[a:b]
            lines=section_text.splitlines(); last=max(i for i,l in enumerate(lines) if l.startswith('- '))
            lines.insert(last+1,'- **إيقاف الصوت الجاري:** لإيقاف الأذان وغيره من أصوات أوقاتي؛ تفاصيله أدناه.')
            section_text='\n'.join(lines).rstrip()+'''\n\n### إسكات صوت الأذان — إيقاف الصوت الجاري

تتيح «أوقاتي» أمرًا لإيقاف صوت الأذان الجاري تشغيله. ولا يمتلك هذا الأمر اختصارًا افتراضيًا، لكن يمكن للمستخدم تعيين اختصار مناسب له من خلال «إيماءات الإدخال» في NVDA.

افتح قائمة NVDA، ثم «تفضيلات»، ثم «إيماءات الإدخال»، وابحث ضمن فئة «أوقاتي» عن «إيقاف الصوت الجاري». حدده، ثم اختر «إضافة»، واضغط الاختصار الذي تريد تخصيصه وأكّد الاختيار، ثم احفظ بموافق. يمكن إزالة التعيين من النافذة نفسها.

يشمل الأمر أيضًا أصوات أوقاتي الأخرى الجارية والمعاينات وتكتكة المؤقت، ولا يوقف نطق NVDA أو أصوات البرامج الأخرى، ولا يغيّر الإعدادات المحفوظة أو يعطّل التنبيهات القادمة. عند عدم وجود صوت لا يحدث شيء.
'''
            text=text[:a]+section_text+text[b:]
            text=text.replace('# **سجل التغييرات**\n', '# **سجل التغييرات**\n\n## الإصدار 8.5.0 — ديسمبر 2026\n\n- مكتبة أصوات مدمجة واختيار وتجربة واستيراد WAV وMP3، مع أمر «إيقاف الصوت الجاري» القابل لتعيين اختصار.\n- تنبيه اختياري مستقل عند الإقامة وتخصيص مستقل لزاويتي الفجر والعشاء.\n- إصلاح تقريب المواقيت عند انتقالات التوقيت الصيفي وتسمية قائمة المنبهات لقارئ الشاشة، وتحديث الدليلين.\n')
            text=re.sub(r'^لإيقاف ملف أوقاتي الجاري،.*\n\n','',text,flags=re.M)
            text=text.replace(' تستطيع أيضًا تخصيص اختصار لأمر «إيقاف الصوت الجاري» من إيماءات الإدخال في NVDA؛ لا يوجد له اختصار افتراضي.', '')
            text=text.replace('## الأصوات في الإصدار 8.2.14','## استخدام قوائم الأصوات وحفظ الاختيارات')
            text=re.sub(r'^# WAV.*$', '# دعم الملفات الصوتية الشخصية', text, flags=re.M)
            text=text.replace('هذه النسخة مرشحة للمراجعة محليًا ولم تُنشر ضمن مهمة التدقيق. راجع تقرير الاعتماد لمعرفة الاختبارات المنفذة والقيود المتبقية.','')
        else:
            text=text.replace('Sound actions show the existing choose, preview and remove controls for WAV files.', 'Sound actions show the sound list and controls to add a WAV or MP3 file, preview it and stop the preview.')
            text=text.replace('options appear for selecting, previewing, and removing the file.', 'options appear for choosing a sound, adding a file, previewing it, and stopping the preview.')
            text=text.replace('a custom WAV audio file', 'a bundled sound or personal WAV or MP3 audio file').replace('a custom WAV file','a bundled sound or personal WAV or MP3 file')
            text=text.replace('use, preview, or remove custom audio files', 'choose sounds, add personal files, preview them, or stop a preview')
            text=text.replace('## Commands without default shortcuts\n', '## Commands without default shortcuts\n')
            a=text.index('## Commands without default shortcuts');b=text.index('\n# ',a)
            lines=text[a:b].splitlines();last=max(i for i,l in enumerate(lines) if l.startswith('- '))
            lines.insert(last+1,'- **Stop current audio:** Stop Adhan and other Awqati audio; see the details below.')
            section_text='\n'.join(lines).rstrip()+'''\n\n### Stop current audio — Stop Adhan Playback

Awqati provides a command to stop the Adhan audio currently playing. This command has no default keyboard shortcut, but users can assign one through NVDA's Input Gestures dialog.

Open the NVDA menu, Preferences, Input Gestures, and find Stop current audio under Awqati. Select it, choose Add, press and confirm the desired shortcut, then save with OK. You can remove the assignment in the same dialog.

The command also stops other current Awqati audio, previews and timer ticking. It does not stop NVDA speech or other applications' audio, change saved settings, or disable future alerts. It does nothing when idle.
'''
            text=text[:a]+section_text+text[b:]
            text=text.replace('# Change Log\n', '# Change Log\n\n## Version 8.5.0 — December 2026\n\n- Built-in sound library, selection, previews and WAV/MP3 imports, with an assignable Stop current audio command.\n- Independent optional at-Iqama alerts and independent Fajr and Isha angle customization.\n- Fixed daylight-saving prayer-time rounding and the screen-reader name of the saved alarms list; updated both guides.\n')
            text=re.sub(r'^Open NVDA menu, Preferences, Input gestures\..*\n\n','',text,flags=re.M)
            text=text.replace(' Stop current audio is also available through NVDA Input Gestures, with no default shortcut.', '')
            text=text.replace('## Sounds in version 8.2.14','## Using sound lists and saving choices')
            text=text.replace('# WAV, MP3 and stopping current audio — 8.2.7 trial','# Personal audio file support')
            text=text.replace('This is a local review candidate. No publication was performed during the audit. The final audit report records completed checks and remaining limitations.','')
        write(source,text.rstrip()+'\n')
    # Store the history without editing older entries.
    history=(ROOT/'changelog.md').read_text('utf8')
    write('changelog.md',AR_CHANGE+'\n'+EN_CHANGE+'\n'+history)
    text=(ROOT/'buildVars.py').read_text('utf8')
    old=ast.literal_eval(next(n.value for n in ast.parse(text).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='addon_info' for t in n.targets)))
    text=text.replace('"addon_version": "8.2.14"','"addon_version": "8.5.0"')
    text=text.replace(repr(old['addon_changelog']),repr(EN_NOTES))
    write('buildVars.py',text)
    # Replace just the manifest changelog translation entry, preserving all other PO bytes.
    po=ROOT/'addon/locale/ar/LC_MESSAGES/nvda.po';raw=po.read_text('utf8')
    needle='msgid '+json.dumps(old['addon_changelog'],ensure_ascii=False)
    start=raw.index(needle);end=raw.index('\n',raw.index('msgstr ',start))
    raw=raw[:start]+'msgid '+json.dumps(EN_NOTES,ensure_ascii=False)+'\nmsgstr '+json.dumps(AR_NOTES,ensure_ascii=False)+raw[end:]
    write(po,raw)
    write('tools/build_release_docs.py',(ROOT/'tools/build_release_docs.py').read_text('utf8').replace('8.2.14','8.5.0'))
    from tools.build_release_docs import main as build_docs
    build_docs()
    # Record exactly which historical paragraphs this release deliberately supersedes.
    after={lang:parse_guide(lang).blocks for lang in ('ar','en')}
    contract={lang:{'removed':[t for _,t in before[lang] if t not in {t for _,t in after[lang]}],
                    'added':[t for _,t in after[lang] if t not in {t for _,t in before[lang]}]} for lang in before}
    write('tests/release850_help_changes.json',json.dumps(contract,ensure_ascii=False,indent=2)+'\n')
    write('docs/release/8.5.0-store-submission.md', '''# بيانات أوقاتي 8.5.0 المعدة للنشر لاحقًا

لم تُنشر الحزمة ولم يُرسل طلب إلى المتجر. الروابط التالية مقترحة ولن تعمل قبل النشر.

- الإصدار: 8.5.0
- القناة: stable
- اسم الحزمة: awqati-8.5.0.nvda-addon
- Download URL: https://github.com/alialomari-coder/Awqati/releases/download/v8.5.0/awqati-8.5.0.nvda-addon
- Source URL: https://github.com/alialomari-coder/Awqati/tree/v8.5.0
- Publisher: ali alomari
- License: GPL-2.0-or-later
- Minimum NVDA: 2026.1.0
- Last tested NVDA: 2026.3.1

تُقرأ النبذة والوصف والمستجدات من البيانين المولدين من buildVars.py والكتالوج العربي. راجع تقرير تسليم 8.5.0 للقبول المتبقي والبصمة قبل النشر.
''')
    readme=(ROOT/'README.md').read_text('utf8')
    readme=re.sub(r'## Local review candidate 8\.2\.14\n.*?(?=\n## Features)', '## Release 8.5.0 prepared locally\n\nDocumentation and release metadata updated; not published. See `reports/release-8.5.0/DELIVERY-AR.txt` for checks and remaining acceptance. Existing download links refer to earlier published releases.\n',readme,flags=re.S)
    write('README.md',readme)
    write('STATUS.md','# الإصدار الجاري: 8.5.0\n\nإعداد محلي دون نشر؛ تقرير التسليم والقبول في reports/release-8.5.0/DELIVERY-AR.txt. السجل السابق أدناه محفوظ.\n\n'+(ROOT/'STATUS.md').read_text('utf8'))

if __name__=='__main__':main()
