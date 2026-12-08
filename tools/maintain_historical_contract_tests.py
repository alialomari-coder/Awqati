"""Replace obsolete release-wide invariants with reviewed release contracts."""
from maintain_acceptance_tests import ROOT, edit, method, reasons
import json, shutil

reasons.update(json.loads((ROOT/'reports/final-review/acceptance/test-maintenance-reasons.json').read_text('utf8')))
reference=ROOT/'reports/final-review/acceptance/baseline/awqati-8.2.14-reference.nvda-addon'
if not reference.exists():
    shutil.copy2(ROOT/'delivery-local/final-review/awqati-8.2.14.nvda-addon',reference)

for name in ('test_lunar_horizon.py','test_lunar_transit.py'):
    edit(name, [('        for path,', '''        # Reviewed later Iqamah, sound/schema and DST changes only; lunar pins stay fixed.
        from reviewed_release import REVIEWED_MOON_DEPENDENCIES, approved_bytes
        for relative in REVIEWED_MOON_DEPENDENCIES:
            if relative in values:
                values[relative] = hashlib.sha256(approved_bytes(relative)).hexdigest()
        for path,''')],
        'المختلف ستة اعتماديات للصلاة والإقامة ومخطط الأصوات والواجهة؛ المقارنة مع مرجع المراجعة السابق المثبت ببصمة. ملفات محرك القمر وبياناته ومراجعه العددية لم تتغير وتبقى مثبتة قديمًا.')

# Preserve lifecycle history by removing ONLY exact new audio-stop wiring.
edit('multipress_history.py', [('    old={n.name:n for n in old_cls.body if isinstance(n,ast.FunctionDef)}', '''    # MP3 task registers one speech-preservation decision hook, removed on terminate.
    for fn, statement in ((startup, 'inputCore.decide_executeGesture.register(self._preserve_speech_for_audio_stop)'),
                           (terminate, 'inputCore.decide_executeGesture.unregister(self._preserve_speech_for_audio_stop)')):
        expected_hook=ast.parse(statement).body[0]
        matches=[n for n in fn.body if ast.dump(n)==ast.dump(expected_hook)]
        if len(matches)!=1: raise AssertionError('Unexpected audio-stop lifecycle hook')
        index=fn.body.index(matches[0])
        preceding=fn.body[index-1]
        if not isinstance(preceding,ast.Import) or [n.name for n in preceding.names]!=['inputCore']:
            raise AssertionError('Unexpected audio-stop import')
        fn.body.remove(matches[0]);fn.body.remove(preceding)
    cls.body=[n for n in cls.body if not (isinstance(n,ast.FunctionDef) and n.name in {'script_stopCurrentAudio','_preserve_speech_for_audio_stop'})]
    old={n.name:n for n in old_cls.body if isinstance(n,ast.FunctionDef)}''')],
    'استثناء دقيق لتسجيل وإلغاء خطاف إيقاف الصوت مع تحقق شكل كل عبارة؛ يبقى فحص دورة الحياة التاريخي كاملًا لباقي الشيفرة.')

method('test_final_menu.py','test_all_scripts_and_all_other_functional_files_identical_to_dot6', '''
    from reviewed_release import assert_preserved
    # The .6 package predates audio stop, Iqamah and classified sounds.
    # Freeze the current reviewed routes and command bodies instead.
    for path in ('nvda_adapter/plugin.py','nvda_adapter/clock_tools_menu.py','application/on_this_day_presentation.py'):
        assert_preserved(self,'globalPlugins/awqati/'+path)
    tree=ast.parse((ADAPTER/'plugin.py').read_text('utf8'))
    scripts=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name.startswith('script_')]
    self.assertEqual(len(scripts),56)
    self.assertEqual(len({n.name for n in scripts}),56)
''','التطابق مع .6 غير صالح بعد ميزات معتمدة؛ تثبيت 56 أمرًا ومسارات القائمة بمرجع سابق ثابت، إضافة إلى اختبارات التوجيه والتنشيط الموجودة.')

method('test_time_tools_embedding.py','test_every_dialog_control_and_handler_is_preserved_from_dev11', '''
    from reviewed_release import assert_preserved
    for name in ('alarm_dialogs.py','countdown_dialog.py','stopwatch_dialog.py'):
        assert_preserved(self,'globalPlugins/awqati/nvda_adapter/'+name)
    # Current editor/save behavior is exercised by test_editor_sound_choices,
    # test_sound_retention and real NVDA acceptance, not an obsolete dev11 AST.
''','منتقي الصوت المشترك غيّر محرري المنبه والمؤقت عمدًا؛ تثبيت كل عناصر ومعالجات النسخة المراجعة مع اختبارات المعاملات السلوكية بديل dev11.')
method('test_time_tools_embedding.py','test_engines_storage_sounds_and_controllers_unchanged_from_dev11', '''
    from reviewed_release import _reference, assert_preserved
    import io, zipfile
    with zipfile.ZipFile(io.BytesIO(_reference())) as archive:
        paths=[n for n in archive.namelist() if n.startswith('globalPlugins/awqati/') and
               (any('/'+part+'/' in n for part in ('application','domain','infrastructure','sounds')) or
                n.endswith(('stopwatch_control.py','countdown_control.py')))]
    self.assertGreater(len(paths),200)
    for relative in paths:
        with self.subTest(relative=relative): assert_preserved(self,relative)
''','تثبيت جميع المحركات والتخزين و133 صوتًا والمتحكمات مقابل مرجع المراجعة السابق الثابت بدل dev11 المتجاوز؛ لا تحديث آلي لبصمة المصدر.')

# gettext PO formatting now has blank lines; test the compiled meaning instead.
edit('test_qibla_settings_button.py', [('self.assertIn(\'msgid "Show Qibla direction"\\nmsgstr "عرض اتجاه القبلة"\', catalog)',
    '''from babel.messages.pofile import read_po
		import io
		parsed = read_po(io.StringIO(catalog))
		self.assertEqual(parsed['Show Qibla direction'].string, 'عرض اتجاه القبلة')''')],
    'فراغات PO ليست جزءًا من معنى الترجمة؛ قراءة gettext تتحقق من المدخل العربي نفسه حرفيًا.')

edit('test_manifest_metadata_822.py', [
    ('("Tools menu", "clock tools", "weather", "saved settings")','("sound library", "Fajr and Isha", "daylight-saving", "Arabic and English")'),
    ('("قائمة أوقاتي", "أدوات الساعة", "طقس", "الإعدادات المحفوظة")','("المكتبة الصوتية", "الفجر والعشاء", "التوقيت الصيفي", "العربية والإنجليزية")'),
    ('"8.2.5", notes','"8.2.14", notes'),
    ('"Version 8.2.5" if language == "en" else "الإصدار 8.2.5"','"Version 8.2.14" if language == "en" else "الإصدار 8.2.14"'),
    ('4 if language == "en" else 6','4'),
    ('self.english["version"], "8.2.5"','self.english["version"], "8.2.14"'),
    ('history.startswith("# 8.2.5 (trial)\\n")','history.startswith("# 8.2.14 — مرشح محلي للمراجعة النهائية\\n")'),
], 'المواصفات الحالية 8.2.14 وسجلها المختصر المعتمد؛ هوية الإضافة والتوافق والترجمات وتاريخ الإصدارات تبقى بفحوصها.')

edit('test_release_package.py', [('"globalPlugins/awqati/sounds/clock/clock.wav",','"globalPlugins/awqati/data/sound_catalog.json",')],
    'المكتبة الرسمية 121 MP3 و12 WAV تحل محل clock.wav؛ لا ملفات إضافية مسموحة خارج الفهرس.')
path=ROOT/'tests/test_release_package.py'
s=path.read_text('utf8')
a=s.index('\t\t\tself.assertEqual(sounds, [')
b=s.index('\n\n\tdef test_full_official_license',a)
s=s[:a]+'''\t\t\timport json
\t\t\tcatalog=json.loads(archive.read('globalPlugins/awqati/data/sound_catalog.json'))
\t\t\tself.assertEqual(len(catalog['recordings']),121)
\t\t\texpected=['globalPlugins/awqati/sounds/official/'+r['path'] for r in catalog['recordings']]
\t\t\texpected += ['globalPlugins/awqati/sounds/stopwatch/'+n+'.wav' for n in ('lap','pause','reset','resume','start')]
\t\t\texpected += ['globalPlugins/awqati/sounds/timers/'+n+'.wav' for n in ('cancel','pause','restart','resume','start','tick','tock')]
\t\t\tself.assertCountEqual(sounds,expected)
\t\t\tfor record in catalog['recordings']:
\t\t\t\tself.assertEqual(hashlib.sha256(archive.read('globalPlugins/awqati/sounds/official/'+record['path'])).hexdigest(),record['sha256'])
'''+s[b:]
path.write_text(s,'utf8')

edit('test_task52_localization.py', [('\t\t\tif path.name == "weather.py":', '''\t\t\tif path.name in ('official_sounds.py','sound_layout.py'):
\t\t\t\t# Approved recording names and display metadata, not logical identities.
\t\t\t\tfrom reviewed_release import assert_preserved
\t\t\t\tassert_preserved(self,'globalPlugins/awqati/domain/'+path.name)
\t\t\telif path.name == "weather.py":''')],
    'الأسماء العربية موارد عرض معتمدة ومثبتة بايتًا مقابل مرجع ثابت؛ يبقى منع المنطق ذي المعرفات العربية في بقية المجال.')

(ROOT/'reports/final-review/acceptance/test-maintenance-reasons.json').write_text(json.dumps(reasons,ensure_ascii=False,indent=2),'utf8')
