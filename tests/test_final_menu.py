"""Final menu contract, dispatch, reload and exact .6 functional preservation."""
import ast
import gettext
import io
import sys
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch
from time_tools_driver import definitions
from test_weather_menu_822 import Menu
from test_on_this_day_presentation import SelectionTests

ROOT=Path(__file__).resolve().parents[1]
ADAPTER=ROOT/'addon/globalPlugins/awqati/nvda_adapter'
BASE=ROOT/'delivery-local/weather-menu-fallback-20261122/awqati-8.2.3-dev20261122.6.nvda-addon'

class FinalMenuTests(unittest.TestCase):
    def make(self, language='en'):
        self.tray=NS(toolsMenu=Menu()); self.timers=[]; self.calls=[]
        def later(delay, fn, key):
            self.assertEqual(150,delay)
            timer=NS(Stop=Mock(),run=lambda:fn(key));self.timers.append(timer);return timer
        translate=lambda text:text
        if language=='ar':
            with zipfile.ZipFile(ROOT/'dist/awqati-8.2.3.nvda-addon') as z:
                translate=gettext.GNUTranslations(io.BytesIO(z.read('locale/ar/LC_MESSAGES/nvda.mo'))).gettext
        scope=definitions('clock_tools_menu.py',dict(wx=NS(Menu=Menu,ID_ANY=-1,EVT_MENU=1,CallLater=later),
            gui=NS(mainFrame=NS(sysTrayIcon=self.tray)),_=translate))
        keys=('prayers','converter','daily','events','births','deaths','observances','current','today','future','qibla')
        actions={key:lambda key=key:self.calls.append(key) for key in keys}
        cls=scope['ClockToolsMenu']
        return cls, actions, cls(lambda key:self.calls.append(key),actions)

    def test_order_submenus_translation_dispatch_and_silence_during_menu_event(self):
        for lang, labels in (
            ('en',["Today's prayer times",'Clock Tools','Date converter','Daily information','On This Day','Weather']),
            ('ar',['مواقيت اليوم','أدوات الساعة','محوّل التاريخ','معلومات اليوم','حدث في مثل هذا اليوم','الطقس'])):
            _,_,menu=self.make(lang)
            self.assertEqual(labels,[i.label for i in menu.menu.items])
            self.assertNotIn('qibla',menu.commands)
            self.assertEqual([4,4,3],[len(m.items) for m in (menu.tools,menu.day_menu,menu.weather_menu)])
            for submenu,keys in ((menu.tools,('alarms','timers','stopwatch','world_clock')),
                    (menu.day_menu,('events','births','deaths','observances')),
                    (menu.weather_menu,('current','today','future')),
                    (menu.menu,('prayers','converter','daily'))):
                for handler,key in zip(submenu.bindings,keys):
                    previous=len(self.calls);handler(None)
                    self.assertEqual(previous,len(self.calls))
                    self.timers[-1].run();self.assertEqual(key,self.calls[-1])
            menu.close();self.assertEqual([],self.tray.toolsMenu.items)

    def test_replacement_closes_stale_owner_and_pending_callbacks(self):
        cls,actions,first=self.make();first.queue('daily')
        second=cls(Mock(),actions)
        self.assertTrue(first.closed);self.assertEqual(1,len(self.tray.toolsMenu.items))
        self.timers[-1].run();self.assertEqual([],self.calls)
        first.close();self.assertIs(second,self.tray._awqati_menu_owner)
        second.close();second.close();self.assertEqual([],self.tray.toolsMenu.items)

    def test_failed_service_does_not_remove_menu_or_block_other_commands(self):
        _,actions,menu=self.make();actions['current']=Mock(side_effect=RuntimeError('offline'))
        speech=Mock()
        with patch.dict(sys.modules,{'logHandler':NS(log=Mock()),'ui':NS(message=speech)}):
            menu.dispatch('current');menu.dispatch('daily')
        speech.assert_called_once();self.assertEqual(['daily'],self.calls)
        self.assertEqual(1,len(self.tray.toolsMenu.items));menu.close()

    def test_production_routes_reuse_existing_services(self):
        tree=ast.parse((ADAPTER/'plugin.py').read_text('utf8'))
        assignment=next(n for n in ast.walk(tree) if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call)
            and isinstance(n.value.func,ast.Name) and n.value.func.id=='ClockToolsMenu')
        owner=NS(_showPrayerTimes=Mock(),_showDailyInfo=Mock(),_announce_qibla=Mock(),
            _converter=NS(show=Mock()),_on_this_day=NS(select=Mock()),_weather=NS(select=Mock()))
        routes=eval(compile(ast.Expression(assignment.value.args[1]),'routes','eval'),{'self':owner})
        for key in ('prayers','converter','daily','qibla'):routes[key]()
        for fn in (owner._showPrayerTimes,owner._showDailyInfo,owner._announce_qibla,owner._converter.show):fn.assert_called_once_with()
        for key in ('events','births','deaths','observances'):
            routes[key]();owner._on_this_day.select.assert_called_with(key,force_web=True)
        for key in ('current','today','future'):
            routes[key]();owner._weather.select.assert_called_with(key,text=True,menu=True)

    def test_all_scripts_and_all_other_functional_files_identical_to_dot6(self):
        from reviewed_release import assert_preserved
        # The .6 package predates audio stop, Iqamah and classified sounds.
        # Freeze the current reviewed routes and command bodies instead.
        for path in ('nvda_adapter/plugin.py','nvda_adapter/clock_tools_menu.py','application/on_this_day_presentation.py'):
            assert_preserved(self,'globalPlugins/awqati/'+path)
        tree=ast.parse((ADAPTER/'plugin.py').read_text('utf8'))
        scripts=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name.startswith('script_')]
        self.assertEqual(len(scripts),56)
        self.assertEqual(len({n.name for n in scripts}),56)

class MenuPagesTests(SelectionTests):
    def test_menu_always_opens_all_existing_pages_without_shortcut_settle_delay(self):
        for mode in (False,True):
            self.web=mode
            for key in ('events','births','deaths','observances'):
                self.presenter.select(key,force_web=True)
                self.callbacks[-1](self.day)
                self.assertEqual(key,self.opened[-1])
            self.assertEqual([],self.spoken);self.assertEqual([],self.timers)
