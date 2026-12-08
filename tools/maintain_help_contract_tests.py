"""Keep Word fidelity except four documented settings-reorganization paragraphs."""
from maintain_acceptance_tests import ROOT, edit, method, reasons
import json

reasons.update(json.loads((ROOT/'reports/final-review/acceptance/test-maintenance-reasons.json').read_text('utf8')))
edit('test_final_help.py', [
    ('self.assertEqual(len(parser.blocks), 756)', 'self.assertEqual(len(parser.blocks), 781)'),
    ('parser.levels.count(1), 23','parser.levels.count(1), 24'),
    ('parser.levels.count(2), 185','parser.levels.count(2), 190'),
    ('sum(parser.list_sizes), 152','sum(parser.list_sizes), 156'),
    ('دليل استخدام أوقاتي 8.2.3','دليل استخدام أوقاتي 8.2.14'),
    ('Awqati 8.2.3 user guide','Awqati 8.2.14 user guide'),
    ("['addon_version'], '8.2.5'","['addon_version'], '8.2.14'"),
    ("expected = EVIDENCE['languages'][language]['paragraph_records']", "expected = EVIDENCE['languages'][language]['paragraph_records']\n                from help_reorganization_contract import OLD_PARAGRAPHS, NEW_PARAGRAPHS\n                excluded = {hashlib.sha256(t.encode()).hexdigest() for t in OLD_PARAGRAPHS[language]}\n                self.assertEqual(len(excluded),4)\n                self.assertTrue(excluded <= {r['sha256'] for r in expected})\n                expected = [r for r in expected if r['sha256'] not in excluded]\n                texts = [text for tag,text in parser.blocks]\n                for replacement in NEW_PARAGRAPHS[language]: self.assertEqual(texts.count(replacement),1)"),
], 'إعادة تنظيم عام إلى قسم سادس استبدلت أربع فقرات فقط؛ بقية فقرات Word تحتفظ بنصها وترتيبها وبصماتها. 25 كتلة و6 عناوين و4 عناصر قائمة إضافية موثقة من الإصدارات التالية، مع بقاء تطابق المصدر وHTML واللغتين.')

method('test_stopwatch_closure.py','test_opening_gesture_is_the_only_production_method_change_since_dev8', '''
    from reviewed_release import assert_preserved
    core=ROOT/'addon/globalPlugins/awqati'
    for relative in ('nvda_adapter/plugin.py','application/stopwatch.py','infrastructure/stopwatch.py',
                     'nvda_adapter/stopwatch_control.py','nvda_adapter/stopwatch_dialog.py',
                     'nvda_adapter/stopwatch_formatter.py','nvda_adapter/stopwatch_gestures.py','nvda_adapter/audio_service.py'):
        assert_preserved(self,'globalPlugins/awqati/'+relative)
    from sound_history import assert_updated_stopwatch_sound
    for path in (core/'sounds/stopwatch').glob('*.wav'):
        original=subprocess.check_output(['git','show','10d4548:'+path.relative_to(ROOT).as_posix()],cwd=ROOT)
        assert_updated_stopwatch_sound(self,original,path)
    tree=ast.parse(PLUGIN.read_text('utf8'))
    opening=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='script_stopwatchWindow')
    gestures=[k.value.value for d in opening.decorator_list for k in d.keywords if k.arg=='gesture']
    self.assertEqual(gestures,['kb:NVDA+alt+j'])
''','فرض أن اختصار الفتح هو التغيير الوحيد منذ dev8 تقادم مع دعم MP3 والموارد. البديل يثبت المحرك والواجهة والنقل والاختصار الحالي ويحتفظ بمقارنة WAV التاريخية الدقيقة.')
(ROOT/'reports/final-review/acceptance/test-maintenance-reasons.json').write_text(json.dumps(reasons,ensure_ascii=False,indent=2),'utf8')
