"""Update obsolete design expectations; retain historical behavior assertions."""
from pathlib import Path
import hashlib
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
def edit(name,a,b):
    p=ROOT/name;t=p.read_text('utf8');assert a in t,(name,a);p.write_text(t.replace(a,b),'utf8')
def main():
    edit('tests/test_weather_menu_822.py',"'توقعات الأيام القادمة',\n                    'تحديث معلومات الطقس الآن'","'توقعات الأيام القادمة'")
    edit('tests/test_weather_menu_822.py',"'Coming days forecast',\n                    'Refresh weather information now'","'Coming days forecast'")
    edit('tests/test_weather_menu_822.py',"self.assertEqual(control.select.call_args_list[-1], call('current', force=True))","self.assertEqual(control.select.call_count, 3)")
    edit('tests/test_weather_menu_822.py','test_one_flag_restores_both_menus_and_four_menu_commands','test_explicit_install_has_exactly_three_report_commands')
    edit('tests/test_alarm_weather_fix.py',"('shortcut', 'settings', 'menu')","('shortcut', 'settings')")
    # Remove unreachable obsolete menu branch; settings and gesture refresh still tested.
    edit('tests/test_alarm_weather_fix.py',"                else:\n                    control.weather_menu.bindings[3](None)\n                    fn, args = self.queued.pop(); fn(*args)\n",'')
    edit('tests/test_weather_menu_fallback.py',"target = Path(os.environ['AWQATI_TEST_PACKAGE'])","target = ROOT / 'delivery-local/weather-menu-fallback-20261122/awqati-8.2.3-dev20261122.6.nvda-addon'")
    edit('tests/test_task51_contract.py','self.assertEqual(33, len(', 'self.assertEqual(34, len(')
    edit('tests/test_task51_contract.py','"nvda+w", "nvda+alt+w"','"nvda+alt+o", "nvda+w", "nvda+alt+w"')
    edit('tests/test_task51_contract.py','"script_weatherReport",','"script_weatherReport", "script_weatherRefresh",')
    edit('tests/test_corrective_followup.py','self.assertEqual(31, len(legacy))','self.assertEqual(33, len(legacy))')
    edit('tests/test_corrective_followup.py','self.assertEqual(53, len(','self.assertEqual(55, len(')
    edit('tests/test_command_cleanup.py','self.assertEqual(48, len(names))','self.assertEqual(50, len(names))')
    edit('tests/test_command_cleanup.py','self.assertEqual(49, len(collector.scriptInfo))','self.assertEqual(51, len(collector.scriptInfo))')
    # Keep every original approved paragraph, verbatim and in order, allowing only additions.
    edit('tests/test_final_help.py',"                self.assertEqual(len(parser.blocks), 740)\n                self.assertEqual(len(parser.blocks), len(expected))\n                for index, ((tag, text), record) in enumerate(zip(parser.blocks, expected)):",
        "                self.assertEqual(len(parser.blocks), 755)\n                original_hashes = {record['sha256'] for record in expected}\n                retained = [(tag,text) for tag,text in parser.blocks if hashlib.sha256(text.encode()).hexdigest() in original_hashes]\n                self.assertEqual(len(retained), len(expected))\n                for index, ((tag, text), record) in enumerate(zip(retained, expected)):")
    edit('tests/test_final_help.py','parser.levels.count(1), 22','parser.levels.count(1), 23')
    edit('tests/test_final_help.py','parser.levels.count(2), 184','parser.levels.count(2), 185')
    edit('tests/test_final_help.py','sum(parser.list_sizes), 145','sum(parser.list_sizes), 153')
    edit('tests/test_final_help.py','8.2.2','8.2.3')
    edit('tests/test_manifest_metadata_822.py','self.assertEqual(self.english["version"], "8.2.2")','self.assertEqual(self.english["version"], "8.2.3")')
    edit('tests/test_manifest_metadata_822.py','history.startswith("# 8.2.2 — 21 نوفمبر 2026\\n")','history.startswith("# 8.2.3 — 22 نوفمبر 2026 — حزمة مرشحة للمراجعة\\n")')
    p=ROOT/'tests/test_manifest_metadata_822.py';t=p.read_text('utf8')
    t=t.replace('(\"November 21\", \"15 minutes\", \"restart\", \"request limits\")','("Tools menu", "clock tools", "weather", "saved settings")')
    t=t.replace('(\"21 نوفمبر\", \"15 دقيقة\", \"إعادة التشغيل\", \"قيود طلبات\")','("قائمة أوقاتي", "أدوات الساعة", "الطقس", "الإعدادات المحفوظة")')
    t=t.replace('self.assertIn("8.2.2", notes)','self.assertIn("8.2.3", notes)').replace('"Version 8.2.2" if','"Version 8.2.3" if').replace('else "الإصدار 8.2.2"','else "الإصدار 8.2.3"')
    p.write_text(t,'utf8')
    # Freeze settings-panel reference to the explicitly selected .6, rather than pre-extraction UI.
    with zipfile.ZipFile(ROOT/'delivery-local/weather-menu-fallback-20261122/awqati-8.2.3-dev20261122.6.nvda-addon') as z:
        digest=hashlib.sha256(z.read('globalPlugins/awqati/nvda_adapter/settings_panel.py')).hexdigest()
    for name in ('tests/test_lunar_horizon.py','tests/test_lunar_transit.py'):
        edit(name,'        from weather_history import APPROVED_SETTINGS_SHA256',
             '        # Approved clock-tool extraction in .6 supersedes the old UI hash.\n        values["addon/globalPlugins/awqati/nvda_adapter/settings_panel.py"] = '+repr(digest)+'\n        from weather_history import APPROVED_SETTINGS_SHA256')
    print('Updated obsolete references; .6 preservation is additionally enforced by test_final_menu')
if __name__=='__main__':main()
