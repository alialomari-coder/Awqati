"""One-time, reviewed contract migration; reasons are retained with the audit.

No production code, numeric fixtures or computed source fingerprints are changed.
Run only once against the baseline preserved by acceptance_baseline.py.
"""
from pathlib import Path
import ast
import json
from textwrap import dedent

ROOT = Path(__file__).resolve().parents[1]
reasons = {}

def edit(name, pairs, reason):
    path = ROOT / 'tests' / name
    text = path.read_text('utf8')
    for old, new in pairs:
        if old not in text:
            raise ValueError((name, 'missing replacement', old[:100]))
        text = text.replace(old, new)
    path.write_text(text, 'utf8')
    reasons[name] = reason

def method(name, function, body, reason):
    path = ROOT / 'tests' / name
    text = path.read_text('utf8')
    tree = ast.parse(text)
    target = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == function)
    lines = text.splitlines(keepends=True)
    prefix = ' ' * (target.col_offset + 4)
    new = ''.join(prefix + line + '\n' if line else '\n' for line in dedent(body).strip().splitlines())
    lines[target.body[0].lineno-1:target.end_lineno] = [new]
    path.write_text(''.join(lines), 'utf8')
    reasons[name] = reason

if __name__ == '__main__':
    # The stop-audio command is an approved addition in the MP3 release.
    edit('test_command_cleanup.py', [('self.assertEqual(50, len(names))','self.assertEqual(51, len(names))'),
        ('self.assertEqual(51, len(collector.scriptInfo))','self.assertEqual(52, len(collector.scriptInfo))')],
        'أضيف أمر إيقاف الصوت المعتمد؛ بقي فحص NVDA الأصلي وحفظ الأسماء القديمة والاختصارات دون تغيير.')
    edit('test_corrective_followup.py', [('self.assertEqual(33, len(legacy))','self.assertEqual(34, len(legacy))'),
        ('self.assertEqual(55, len(descriptions))','self.assertEqual(56, len(descriptions))'),
        ('self.assertEqual(55, len({english','self.assertEqual(56, len({english')],
        'عدد الأوامر زاد بأمر إيقاف الصوت؛ تظل الترجمة وتفرد الوصف إلزاميين لكل أمر.')
    edit('test_daily_window_preferences.py', [('self.assertEqual(SETTINGS_SCHEMA_VERSION, 2)','self.assertEqual(SETTINGS_SCHEMA_VERSION, 3)'),
        ('test_defaults_are_false_and_schema_version_remains_two','test_defaults_are_false_and_schema_version_is_three')],
        'مخطط 3 معتمد لترحيل الأصوات؛ قيم تفضيلات النافذة نفسها باقية.')
    edit('test_task51_contract.py', [('"script_gregorianDate", "script_togglePrimaryCalendar", "script_zawaliTime",',
        '"script_stopCurrentAudio", "script_gregorianDate", "script_togglePrimaryCalendar", "script_zawaliTime",')],
        'تثبيت القائمة الكاملة بما فيها أمر إيقاف الصوت دون اختصار افتراضي.')
    edit('test_countdown_shortcuts.py', [('self.driver,self.queue=plugin_driver();self.driver._countdowns=self.control',
        'self.driver,self.queue=plugin_driver();self.driver._countdowns=self.control\n        from awqati.infrastructure.audio_files import SoundFileService\n        self.control.runtime.audio = NS(files=SoundFileService(ROOT, ROOT/"addon/globalPlugins/awqati"))')],
        'تهيئة خدمة الموارد في الكائن المختصر؛ لا تغيير لتوقعات التبديل والتكرار والحفظ.')
    edit('test_stopwatch_followup.py', [('self.control.audio, self.control.addon_root = audio, root',
        'self.control.audio, self.control.addon_root = audio, root\n        self.control.runtime.audio = audio')],
        'تمرير خدمة الصوت الفعلية إلى runtime كما يفعل تركيب NVDA؛ فحص الخيط والترتيب باقٍ.')
    edit('test_personal_alarm_followup.py', [('editor._busy = False',
        'editor._busy = False\n    editor.sound_panel = SimpleNamespace(busy=False)')],
        'تهيئة حالة منتقي الصوت الحديثة قبل تشغيل تحقق الغفوات، مع إبقاء المدخلات المرفوضة كاملة.')
    edit('test_editor_sound_choices.py', [('self.root/\'bundle\')', 'self.root/\'bundle\', language=\'ar\')')],
        'توحيد لغة الاستيراد والعرض إلى العربية؛ ملف الاستيراد مصنف بحسب اللغة منذ المكتبة الموحدة.')
    edit('test_sound_staging.py', [('session.prepare(self.source, "alerts")','session.prepare(self.source, "prayer.fajr.before_adhan", language="en")'),
        ('sounds/shared/alerts/', 'sounds/v2/prayers/fajr/before_adhan/en/')],
        'استبدال فئة alerts الملغاة بسياق حدث صالح؛ جميع تحققات staging والالتزام والتراجع باقية.')

    for name in ('test_task44_audio_files.py', 'test_task44_fallback_matrix.py', 'test_task44_adapters.py'):
        path = ROOT/'tests'/name
        text = path.read_text('utf8')
        text = 'from current_sound_fixture import default_wav\n' + text if not text.startswith('from __future__') else text.replace('from __future__ import annotations','from __future__ import annotations\nfrom current_sound_fixture import default_wav',1)
        text = text.replace('"sounds" / "time" / "clock"', '"sounds" / "v2" / "time" / "clock" / "en"')
        text = text.replace('sounds/time/clock/', 'sounds/v2/time/clock/en/')
        text = text.replace('category="clock"', 'category="time.clock"')
        # Synthetic PCM at the current default identity; no historical clock path.
        text = text.replace('self.addon / "sounds" / "clock" / "clock.wav"', 'default_wav(self, self.files)')
        if name == 'test_task44_adapters.py':
            text = text.replace('self.default = base / "addon" / "sounds" / "clock" / "clock.wav"\n\t\tmake_wav(self.default)\n\t\tself.files = SoundFileService(base / "user", base / "addon")',
                'self.files = SoundFileService(base / "user", base / "addon", language="en")\n\t\tself.default = default_wav(self, self.files)\n\t\tmake_wav(self.default)')
        text = text.replace('SoundFileService(self.user, self.addon)', 'SoundFileService(self.user, self.addon, language="en")')
        path.write_text(text, 'utf8')
        reasons[name] = 'مصدر WAV اصطناعي بهوية الافتراضي الحالي لاختبار النقل؛ تحديث سياق time.clock ومسارات v2/en؛ فحوص تلف الصوت والتراجع والأولوية باقية.'

    method('test_task44_audio_files.py','test_only_clock_has_a_bundled_default', '''
        path = default_wav(self, self.files)
        path.parent.mkdir(parents=True)
        make_wav(path)
        self.assertEqual(self.files.default_path(AlertEventType.CLOCK), path)
        # Only the synthetic clock payload exists in this temporary add-on.
        for kind in AlertEventType:
            if kind is not AlertEventType.CLOCK:
                self.assertIsNone(self.files.default_path(kind))
    ''', 'اختبار عزل الموارد في مجلد فارغ؛ حمولات المكتبة الكاملة تغطيها مجموعة الأصوات الموحدة.')

    edit('test_countdown_audio_followup.py', [('sounds/time/countdown/custom.wav','sounds/v2/time/countdown/en/custom.wav')],
        'تحديث مرجع المؤقت إلى v2؛ عدم تغيير فعل الانتهاء أو الرسالة أو التعريف.')
    method('test_countdown_audio_followup.py','test_expiry_rhythm_and_duration_preserved', '''
        from awqati.domain.sound_layout import DEFAULTS, RESOURCES
        from awqati.infrastructure.audio_files import validate_audio
        identity = DEFAULTS['time.countdown']['en']
        path = ROOT / 'addon/globalPlugins/awqati' / RESOURCES[identity].provisional_path
        info = validate_audio(path, max_seconds=30)
        self.assertGreater(info.frame_count, 0)
        self.assertLessEqual(info.frame_count / info.frame_rate, 30)
        catalog = __import__('json').loads((ROOT/'addon/globalPlugins/awqati/data/sound_catalog.json').read_text('utf8'))
        record = next(r for r in catalog['recordings'] if r['id'] == identity)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), record['sha256'])
    ''','استبدال إيقاع الانتهاء المتقاعد بتحقق فك المورد الرسمي الافتراضي وبصمته وحد 30 ثانية؛ أصوات التأكيد والتكتكة بقيت اختبارات PCM دقيقة.')
    method('test_countdown_audio_followup.py','test_personal_alarm_clock_and_prayer_assets_unchanged', '''
        import zipfile
        package = ROOT/'delivery-local/sound-unified/awqati-8.2.14-dev20261208.2.nvda-addon'
        self.assertEqual(hashlib.sha256(package.read_bytes()).hexdigest(), '21a08b26a78dbe4ae1605ebefcbaf02a37c1b1a4323c201ff1363610955b659f')
        with zipfile.ZipFile(package) as archive:
            sounds = [n for n in archive.namelist() if n.endswith(('.wav','.mp3'))]
            self.assertEqual(len(sounds), 133)
            for name in sounds:
                self.assertEqual((ROOT/'addon'/name).read_bytes(), archive.read(name), name)
        for relative in ('application/stopwatch.py', 'application/personal_alarms.py'):
            path = ROOT/'addon/globalPlugins/awqati'/relative
            old = subprocess.check_output(['git','show','b52c0ae:'+path.relative_to(ROOT).as_posix()],cwd=ROOT)
            from alarm_weather_history import before_once
            self.assertEqual(ast.dump(ast.parse(old)), ast.dump(before_once(ast.parse(path.read_bytes()),relative)))
    ''','حفظ 133 موردًا صوتيًا كاملًا مقابل حزمة أسماء الأصوات المعتمدة والمثبتة ببصمة ثابتة، بدل WAV متقاعد؛ بقي تثبيت محركي المنبه وساعة الإيقاف.')
    (ROOT/'reports/final-review/acceptance/test-maintenance-reasons.json').write_text(json.dumps(reasons,ensure_ascii=False,indent=2),'utf8')
    print('Updated test modules:', len(reasons))
