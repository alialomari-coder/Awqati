"""Exercise production panel methods with wx doubles and real JSON persistence."""
import ast
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock
from test_settings_reorganization import Window, Sizer
from awqati.domain import (default_settings, CalculationMethod, AsrMethod, HighLatitudeRule, Instant)
from awqati.domain.prayer import PRAYER_ANGLE_CHOICES
from awqati.application import SettingsService
from awqati.infrastructure import JsonSettingsRepository, BundledCalculationMethodRepository

ROOT = Path(__file__).resolve().parents[1]

class Control(Window):
    def Wrap(self, width): pass
    def IsDescendant(self, child):
        while child is not None:
            if child is self: return True
            child = child.parent
        return False
    @staticmethod
    def FindFocus(): return Window.focused

class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.repo = JsonSettingsRepository(Path(self.tmp.name)/'settings.json')
        self.repo.save(default_settings())
        self.clock = SimpleNamespace(now=lambda:Instant(datetime(2026,11,30,tzinfo=timezone.utc)))
        self.service = SettingsService(self.repo,self.clock)
        self.dialogs=[]; self.answer=2
        owner=self
        class Dialog(Control):
            def __init__(self,*args,**kwargs):
                super().__init__(*args,**kwargs)
                owner.dialogs.append((args,kwargs))
            def CreateStdDialogButtonSizer(self,flags): return Sizer()
            def SetSizerAndFit(self,sizer): pass
            def SetEscapeId(self,identity): owner.escape_id=identity
            def FindWindowById(self,identity,parent):
                return SimpleNamespace(SetDefault=lambda:setattr(owner,'default_id',identity),SetFocus=lambda:None)
            def ShowModal(self):
                owner.assertEqual(owner.default_id,2);owner.assertEqual(owner.escape_id,2)
                return owner.answer
            def Destroy(self): pass
        self.wx=SimpleNamespace(**{n:1<<i for i,n in enumerate(('VERTICAL','BOTTOM','TOP','EXPAND','ALIGN_CENTER_VERTICAL','OK','CANCEL','ALL','ALIGN_RIGHT'))},
            Panel=Control,CheckBox=Control,Button=Control,StaticText=Control,Choice=Control,Window=Control,
            BoxSizer=Sizer,FlexGridSizer=Sizer,EVT_CHECKBOX='check',EVT_CHOICE='choice',EVT_BUTTON='button',EVT_SPINCTRL='spin',ID_OK=1,ID_CANCEL=2,Dialog=Dialog)
        tree=ast.parse((ROOT/'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py').read_text('utf-8'))
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='AwqatiSettingsPanel')
        names=('_build_prayer','_register','_sync_custom_angles','_confirm_custom_angles','_on_custom_angles','onSave','onDiscard')
        methods=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in names]
        def choice(parent,grid,label,values,labels,selected):
            c=Control(parent); c.SetSelection(values.index(selected)); return c
        ns=dict(wx=self.wx,_=lambda s:s,N_=lambda s:s,PrayerAngleChoice=Control,
            CalculationMethod=CalculationMethod,AsrMethod=AsrMethod,HighLatitudeRule=HighLatitudeRule,
            BundledCalculationMethodRepository=BundledCalculationMethodRepository,PRAYER_ANGLE_CHOICES=PRAYER_ANGLE_CHOICES,
            _context_or_raise=lambda:SimpleNamespace(),_choice=choice,_spin=lambda *a:Control(a[0]),
            PRAYER_EVENT_ORDER=(),PRAYER_LABELS={},_translated=lambda *a:[],deepcopy=deepcopy,
            choose_custom_calculation_method=lambda *a:True,collect_sound_reference_values=lambda *a:())
        exec(compile(ast.fix_missing_locations(ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0),*methods],type_ignores=[])),'panel','exec'),ns)
        self.methods={n:ns[n] for n in names}; self.open()

    def open(self):
        p=self.panel=Control()
        for n,m in self.methods.items(): setattr(p,n,m.__get__(p))
        p._controls={};p._draft=self.service.open_draft();p._settings=self.service
        p._update_effective_method=lambda *a:None;p._render_prayer_event=lambda *a:None
        p._on_prayer_event=lambda *a:None
        p._layout=Mock();p._audio=Mock();p._sound_staging=Mock();p._validated_candidate=None
        p._candidate_from_controls=lambda:deepcopy(p._draft.settings)
        p._build_prayer()
        return p

    def toggle(self,value,answer=1):
        self.answer=answer;self.panel._custom_angles.SetValue(value)
        self.panel._on_custom_angles(SimpleNamespace(Skip=lambda:None))

    def select(self,key,index):
        c=self.panel._controls['prayer.'+key];c.SetSelection(index)
        c.bindings['choice'](SimpleNamespace(Skip=lambda:None));return c

    def test_default_cancel_accept_focus_and_warning_default(self):
        p=self.panel;before=deepcopy(p._draft.settings)
        self.assertTrue(p._custom_angles.shown);self.assertFalse(p._angle_panel.shown)
        self.toggle(True,2)
        self.assertFalse(p._custom_angles.GetValue());self.assertFalse(p._angle_panel.shown)
        self.assertIs(Window.focused,p._custom_angles);self.assertEqual(p._draft.settings,before)
        self.assertEqual(self.default_id,self.wx.ID_CANCEL)
        self.toggle(True);self.assertTrue(p._angle_panel.shown)
        self.assertIs(Window.focused,p._custom_angles)
        self.assertEqual(self.repo.load(),before)

    def test_independent_save_reopen_and_upgrade_824_without_warning(self):
        for fajr,isha in ((18.123456789,None),(None,17.75),(18.25,17.5)):
            settings=default_settings();settings.prayer.fajr_angle_override=fajr;settings.prayer.isha_angle_override=isha
            # 8.2.4 uses precisely the same schema, without an enabling flag.
            self.repo.save(settings);original=self.repo.path.read_bytes() if hasattr(self.repo,'path') else (Path(self.tmp.name)/'settings.json').read_bytes()
            self.service=SettingsService(self.repo,self.clock);p=self.open()
            self.assertTrue(p._custom_angles.GetValue());self.assertTrue(p._angle_panel.shown)
            self.assertEqual(p._draft.settings,settings);self.assertEqual(self.dialogs,[])
            p.onDiscard();self.assertEqual((Path(self.tmp.name)/'settings.json').read_bytes(),original)
            p=self.open();p.onSave();self.assertEqual(self.repo.load(),settings)

    def test_uncheck_is_draft_only_cancel_then_apply(self):
        self.toggle(True);self.select('fajrAngleOverride',1);self.select('ishaAngleOverride',2)
        self.panel.onSave();saved=self.repo.load();self.toggle(False)
        self.assertFalse(self.panel._angle_panel.shown);self.assertEqual(self.repo.load(),saved)
        self.panel.onDiscard();self.open();self.assertEqual(self.panel._draft.settings,saved)
        self.toggle(False);self.panel.onSave();self.open()
        self.assertFalse(self.panel._custom_angles.GetValue());self.assertFalse(self.panel._angle_panel.shown)
        self.assertTrue(self.panel._custom_angles.shown)

    def test_last_default_does_not_save_or_hide_until_apply_and_refocus(self):
        self.toggle(True);self.select('fajrAngleOverride',1);self.panel.onSave()
        c=self.select('fajrAngleOverride',0);c.SetFocus()
        self.assertTrue(self.panel._angle_panel.shown);self.assertTrue(self.panel._custom_angles.GetValue())
        self.assertIsNotNone(self.repo.load().prayer.fajr_angle_override)
        self.panel.onSave()
        self.assertFalse(self.panel._custom_angles.GetValue());self.assertFalse(self.panel._angle_panel.shown)
        self.assertIs(Window.focused,self.panel._custom_angles)
        self.toggle(True);self.assertEqual(len(self.dialogs),2)

    def test_one_or_both_angles_and_enabling_without_selection(self):
        for keys in ((),('fajrAngleOverride',),('ishaAngleOverride',),('fajrAngleOverride','ishaAngleOverride')):
            self.repo.save(default_settings());self.service=SettingsService(self.repo,self.clock);self.open()
            self.toggle(True)
            for key in keys:self.select(key,1)
            self.panel.onSave();self.open()
            self.assertEqual(self.panel._custom_angles.GetValue(),bool(keys))
            self.assertEqual(self.panel._angle_panel.shown,bool(keys))
            self.assertEqual(self.panel._draft.settings.prayer.fajr_angle_override is not None,'fajrAngleOverride' in keys)
            self.assertEqual(self.panel._draft.settings.prayer.isha_angle_override is not None,'ishaAngleOverride' in keys)

if __name__=='__main__':unittest.main()
