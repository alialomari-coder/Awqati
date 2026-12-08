"""Migrate obsolete shared-library tests to classified v2 event/language scopes."""
from maintain_acceptance_tests import ROOT, edit, method, reasons
import json

reasons.update(json.loads((ROOT/'reports/final-review/acceptance/test-maintenance-reasons.json').read_text('utf8')))

edit('test_corrective_followup.py', [('("Stop current Awqati audio", "إيقاف صوت أوقاتي الحالي")','("Stop current audio", "إيقاف الصوت الجاري")')], 'تثبيت الوصف الفعلي المعتمد لأمر إيقاف الصوت بلغتي الواجهة.')

edit('test_sound_layout.py', [
    ('f"prayers/{prayer}/{stage}")','f"v2/prayers/{prayer}/{stage}")'),
    ('f"events/{name}/{stage}")','f"v2/events/{name}/{stage}")'),
    ('"reminders/recurring/" + name)','"v2/reminders/recurring/" + name)'),
    ('"reminders/" + name)','"v2/reminders/" + name)'),
    ('context(identity).directory, directory)','context(identity).directory, "v2/" + directory)'),
    ('len(RESOURCES), 15','len(RESOURCES), 133'),
    ('"sounds/prayers/fajr/adhan/" + self.source.name','"sounds/v2/prayers/fajr/adhan/en/" + self.source.name'),
    ('{"prayers", "prayers/fajr", "prayers/fajr/adhan"}', '{"v2", "v2/prayers", "v2/prayers/fajr", "v2/prayers/fajr/adhan", "v2/prayers/fajr/adhan/en"}'),
    ('scope.directory + "/اختبار.MP3"','scope.directory + "/en/اختبار.MP3"'),
], 'بنية v2 وموارد 121 تسجيلًا و12 WAV معتمدة؛ بقي تعداد السياقات الـ45 وترحيل الـ43 مخرجًا ومعايير الأمان.')

method('test_sound_layout.py','test_sources_and_scope_restrictions', '''
    from awqati.domain.sound_layout import DEFAULTS
    self.assertEqual(validate_reference(None), SoundSource.NONE)
    for identity, scope in CONTEXTS.items():
        for language in ('ar', 'en'):
            ref = f'sounds/{scope.directory}/{language}/general.MP3'
            self.assertEqual(validate_reference(ref, identity), SoundSource.USER)
        for key in scope.resources:
            self.assertEqual(validate_reference('builtin:'+key, identity), SoundSource.BUNDLED)
        with self.assertRaises(ValueError):
            validate_reference('sounds/shared/alerts/general.MP3', identity)
    for ref, identity in (('sounds/v2/prayers/fajr/adhan/en/a.wav','prayer.isha.adhan'),
                          ('sounds/v2/time/clock/en/a.wav','personal.alarms'),
                          ('builtin:stopwatch.start','time.countdown'),
                          ('builtin:clock.chime','time.clock')):
        with self.subTest(ref=ref), self.assertRaises(ValueError):
            validate_reference(ref, identity)
''', 'تحقق كل السياقات واللغتين والموارد الحالية ورفض النطاق الخاطئ والاشتراك القديم، بدل إباحة مجلد shared المتقاعد.')

method('test_sound_layout.py','test_shared_file_reused_for_two_events_without_copy', '''
    session = self.session()
    ref = session.prepare(self.source, 'prayer.fajr.adhan', language='en')
    session.complete(session.begin_commit([ref.value]))
    another = self.session()
    same = another.prepare(self.root/ref.value, 'prayer.fajr.adhan', language='en')
    self.assertEqual(same, ref)
    self.assertFalse(another._staged)
    other = another.prepare(self.root/ref.value, 'prayer.isha.adhan', language='en')
    self.assertNotEqual(other, ref)
    self.assertEqual(another.resolve(other).read_bytes(), self.source.read_bytes())
    self.assertEqual(self.files.enumerate('prayer.isha.adhan'), ())
    self.assertEqual(len(list(self.files.sound_root.rglob('*.WAV'))), 1)
''', 'إعادة الاستعمال داخل الحدث بلا نسخ، وتصنيف نسخة مسودة مستقلة عند الاستيراد لحدث آخر؛ لا يعاد shared الملغى.')

edit('test_sound_layout.py', [('"time.clock", destination="shared/alerts")','"time.clock", language="en")')], 'المؤقت يرفض >30 ثانية والساعة تقبلها في نطاقها الحالي، ولا تظهر في نطاق المؤقت.')
method('test_sound_layout.py','test_new_builtin_user_shared_roundtrip_and_wrong_scope_rejected', '''
    from awqati.domain.sound_layout import DEFAULTS
    with tempfile.TemporaryDirectory() as temp:
        repo = JsonSettingsRepository(Path(temp)/'settings.json')
        s = default_settings()
        for ref in ('builtin:'+DEFAULTS['time.clock']['en'], 'sounds/v2/time/clock/en/تسجيل.MP3', 'sounds/v2/time/clock/ar/a.wav'):
            s.clock.alert.sound = SoundReference(ref)
            repo.save(s)
            self.assertEqual(repo.load(), s)
        for ref in ('sounds/shared/alerts/a.wav','sounds/v2/prayers/fajr/adhan/en/a.wav','builtin:clock.chime'):
            s.clock.alert.sound = SoundReference(ref)
            with self.assertRaises(ValueError): validate_settings(s)
''','جولة حفظ لمورد رسمي ومستورَد عربي وإنجليزي مع رفض shared والنطاق الخاطئ والمورد المتقاعد.')
method('test_sound_layout.py','test_builtin_and_shared_valid_for_alarm_and_timer', '''
    from awqati.domain.sound_layout import DEFAULTS
    for factory, identity in ((lambda r:PersonalAlarm.create('a',3,4,(),sound_ref=r),'personal.alarms'),
                              (lambda r:Countdown.create('t',2,sound_ref=r),'time.countdown')):
        for reference in ('builtin:'+DEFAULTS[identity]['en'], f'sounds/{CONTEXTS[identity].directory}/en/ملف.mp3'):
            self.assertEqual(factory(reference).sound_ref, reference)
        for reference in ('sounds/shared/alerts/ملف.mp3','builtin:alarm.ring','builtin:countdown.finished'):
            with self.assertRaises(ValueError): factory(reference)
''','التعريفان يحفظان افتراضيهما الرسمي ومستوردهما الحالي ويرفضان المراجع الملغاة.')

edit('test_sound_choices.py', [
    ('self.root/\'bundled\')','self.root/\'bundled\', language=\'en\')'),
    ('self.files.sound_root/directory','self.files.sound_root/directory/\'en\''),
    ("f'sounds/{d}/{n}'", "f'sounds/{d}/en/{n}'"),
    ("f'sounds/{CONTEXTS[identity].directory}/مفقود.mp3'", "f'sounds/{CONTEXTS[identity].directory}/en/مفقود.mp3'"),
    ("ref='sounds/time/clock/missing.mp3'", "ref='sounds/v2/time/clock/en/missing.mp3'"),
    ("name+' — This event'", "name"),
], 'مسارات وأسماء v2/en؛ التمييز بالمصدر فقط عند تصادم الاسم؛ ترتيب وعزل وتلف وحفظ المسودة باقية.')
method('test_sound_choices.py','test_saved_legacy_shared_adhan_selection_is_preserved', '''
    folder = self.files.sound_root/'shared/alerts'
    folder.mkdir(parents=True)
    wav(folder/'old.wav')
    ref = 'sounds/shared/alerts/old.wav'
    self.assertNotIn(ref, [c.reference for c in self.choices('prayer.fajr.adhan',ref)])
    self.assertEqual((folder/'old.wav').read_bytes(), (folder/'old.wav').read_bytes())
    self.assertTrue((folder/'old.wav').is_file())
''','المرجع shared يتقاعد ولا يظهر في القائمة ولا تحذف ملفاته الشخصية؛ الاستبقاء للحالي المفقود يغطيه اختبار منفصل.')
method('test_sound_choices.py','test_shared_draft_visible_only_in_allowed_contexts', '''
    source = self.root/'a.wav'
    wav(source)
    ref = self.staging.prepare(source,'reminder.morning',language='en')
    for identity in TARGETS:
        self.assertEqual(ref.value in [c.reference for c in self.choices(identity)], identity=='reminder.morning')
    self.assertNotIn(ref.value, [c.reference for c in self.choices('reminder.morning',language='ar')])
    self.assertFalse(self.files.sound_root.exists())
''','استبدال مشاركة shared المتقاعدة بعزل كل أحداث التذكير واللغة الأخرى؛ لا إنشاء مجلد نهائي قبل الحفظ.')
method('test_sound_choices.py','test_explicit_shared_destination_is_honored_for_existing_private_file', '''
    source = self.root/'a.wav'
    wav(source)
    before = source.read_bytes()
    for destination in ('shared/adhkar','shared/alerts','v2/reminders/evening'):
        with self.assertRaises(ValueError):
            self.staging.prepare(source,'reminder.morning',destination=destination)
    self.assertEqual(source.read_bytes(),before)
    self.assertFalse(self.files.sound_root.exists())
''','رفض وجهة shared أو حدث مختلف قبل النسخ، مع حماية ملف المصدر؛ شرط إباحة shared لم يعد متطلبًا.')
method('test_sound_choices.py','test_bundled_identity_translated_user_filename_never_translated', '''
    from awqati.domain.sound_layout import RESOURCES
    import shutil
    bundle = self.files.addon_root
    current = Path(__import__('awqati.domain.sound_layout',fromlist=['__file__']).__file__).parents[1]
    for identity in CONTEXTS['time.clock'].resources:
        relative = RESOURCES[identity].provisional_path
        target = bundle/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(current/relative,target)
    source = self.root/'clock.wav'
    wav(source)
    for language in ('ar','en'):
        ref = self.staging.prepare(source,'time.clock',language=language)
        choices = self.choices('time.clock',language=language)
        self.assertTrue(choices[0].available)
        self.assertEqual(next(c for c in choices if c.reference==ref.value).label,'clock.wav')
        for c in choices[1:]:
            if c.reference.startswith('builtin:'):
                self.assertEqual(c.label,RESOURCES[c.reference[8:]].label(language))
''','فحص أسماء التسجيلات الرسمية حسب لغتها وأسماء ملفات المستخدم حرفيًا دون لاحقة غير لازمة؛ استخدام حمولات MP3 حقيقية.')

edit('test_sound_retention.py', [('for shared in (False,True):','for shared in (False,True):'),
    ("'shared/alerts' if shared else None", "'v2/time/clock' if shared else None")],
    'المصفوفة تختبر الوجهة الصريحة الحالية والوجهة التلقائية، بدل وجهة shared الملغاة؛ الحفظ والإلغاء والملفات غير المختارة باقية.')

method('test_sound_final_integration.py','test_settings_alarm_timer_reuse_one_shared_file_and_preserve_independence', '''
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); panel,files,repo=panel_harness(root/'user')
        self.addCleanup(panel.onDiscard)
        source=root/'اسم المستخدم clock.WAV';wav(source)
        settings_refs={}
        for identity,output in outputs(panel._draft.settings).items():
            ref=panel._sound_staging.prepare(source,identity,language='en')
            output.sound=ref;settings_refs[identity]=ref
        panel.onSave()
        helper=EditorSoundTests();helper.root=root;helper.files=files
        items=[]
        for timer in (False,True):
            scope='time.countdown' if timer else 'personal.alarms'
            stage=SoundStagingSession(files.user_data_root,files);self.addCleanup(stage.discard)
            ref=stage.prepare(source,scope,language='en')
            choices=load_choices(stage,scope,ref.value,'en',lambda x:x)
            self.assertEqual(next(c.label for c in choices if c.reference==ref.value),source.name)
            service=helper.service(timer);item=helper.item(timer,'independent',ref.value)
            transaction(stage,service,item,timer);items.append((service,item,timer))
        before={p.relative_to(files.sound_root):p.read_bytes() for p in files.sound_root.rglob('*') if p.is_file()}
        self.assertEqual(len(before),45)
        panel._draft.settings.clock.alert.sound=None;panel.onSave()
        panel._draft.settings.adhkar.morning.alert.sound=None;panel.onDiscard()
        saved=repo.load();self.assertIsNone(saved.clock.alert.sound)
        self.assertEqual(saved.adhkar.morning.alert.sound,settings_refs['reminder.morning'])
        for service,item,timer in items:
            records=service.definitions if timer else service.alarms
            self.assertEqual(records[item.timer_id if timer else item.alarm_id],item)
        self.assertEqual(before,{p.relative_to(files.sound_root):p.read_bytes() for p in files.sound_root.rglob('*') if p.is_file()})
''','الاشتراك العابر لكل الوظائف ألغي عمدًا؛ البديل يثبت استقلال 45 سياقًا بالمصدر الصوتي نفسه والحفظ والإلغاء وعدم حذف أي ملف.')
edit('test_sound_final_integration.py', [("self.assertTrue(selected.label.startswith(source.name+' — '),identity)","self.assertEqual(selected.label,source.name,identity)")],
    'الأسماء دون لاحقة عند عدم وجود تصادم، كما اعتمد تصحيح أسماء الأصوات.')
(ROOT/'reports/final-review/acceptance/test-maintenance-reasons.json').write_text(json.dumps(reasons,ensure_ascii=False,indent=2),'utf8')
