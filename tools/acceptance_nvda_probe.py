"""Extended real NVDA acceptance, programmatic wx/MSAA, no human claim."""
from pathlib import Path
exec(compile(Path(__file__).with_name('soundLabelBase.txt').read_text('utf8'), 'soundLabelBase.txt', 'exec'), globals())
BasePlugin = GlobalPlugin

class GlobalPlugin(BasePlugin):
    def event(self, control, event_type):
        event=wx.CommandEvent(event_type.typeId,control.GetId())
        event.SetEventObject(control)
        control.GetEventHandler().ProcessEvent(event)

    def accessible(self, control, label):
        from NVDAObjects.IAccessible import getNVDAObjectFromEvent
        obj=getNVDAObjectFromEvent(control.GetHandle(),-4,0)
        self.require(obj is not None and bool(obj.name), 'accessible name: '+label)
        self.result.setdefault('accessibility',[]).append(dict(label=label,name=obj.name,value=obj.value,role=obj.role.name))

    def scenarios(self):
        # Retain all native sound/transport/display checks from the preceding delivery.
        yield from super().scenarios()
        if self.host:
            self.host.Destroy();self.host=None
        yield 100
        self.result['interaction']='Programmatic native wx events, MSAA queries and wx navigation; no SendInput or human listening.'
        domain=self.module('domain')
        repository=self.module('infrastructure.settings_repository').JsonSettingsRepository(self.profile/'awqati/settings.json')
        marker=self.profile/'acceptance-saved.json'
        if marker.exists():
            self.require(json.loads(marker.read_text('utf8')) == json.loads((self.profile/'awqati/settings.json').read_text('utf8')), 'settings preserved across actual NVDA restart')
        sections=self.module('nvda_adapter.settings_sections')
        settings=self.module('nvda_adapter.settings_panel')
        compat=self.module('nvda_adapter.compat')
        from gui.settingsDialogs import NVDASettingsDialog
        compat.open_awqati_settings(settings.AwqatiSettingsPanel)
        yield 400
        self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
        p=self.host.currentCategory
        self.require(p._section is sections.SettingsSection.GENERAL,'General selected on opening')
        self.require(p.section_choice.GetCount()==6,'six current settings sections')
        self.accessible(p.section_choice,'section selector')
        for section in sections.SECTION_ORDER:
            p.section_choice.SetSelection(sections.SECTION_ORDER.index(section));self.event(p.section_choice,wx.EVT_CHOICE)
            yield 60
            self.require(p._section is section,'section opens: '+section.value)
            self.require(p._section_panel.IsShown(),'section visible: '+section.value)
            self.require(all(not panel.IsShown() for key,panel in p._section_panels.items() if key is not section),'other sections hidden: '+section.value)
            p.section_choice.SetFocus();yield 20
            p.section_choice.Navigate(wx.NavigationKeyEvent.IsForward);yield 30
            focus=wx.Window.FindFocus()
            self.require(focus is not None and self.host.IsDescendant(focus),'forward navigation stays within settings: '+section.value)
        p.section_choice.SetSelection(sections.SECTION_ORDER.index(sections.SettingsSection.PRAYER));self.event(p.section_choice,wx.EVT_CHOICE)
        yield 80
        for key in ('prayer.calculationMethod','prayer.customAngles','prayer.event'):
            self.accessible(p._controls[key],key)
        method=p._controls['prayer.calculationMethod']
        method.SetSelection(tuple(domain.CalculationMethod).index(domain.CalculationMethod.MWL));self.event(method,wx.EVT_CHOICE)
        self.require(p._draft.settings.prayer.calculation_method is domain.CalculationMethod.MWL,'method selection updates draft')
        # UI remains source of truth; the warning is a real native modal.
        def answer():
            dialog=next(w for w in wx.GetTopLevelWindows() if isinstance(w,wx.Dialog) and w is not self.host and w.IsModal())
            self.require(dialog.GetEscapeId()==wx.ID_CANCEL,'angle warning Escape is Cancel')
            self.require(dialog.GetDefaultItem().GetId()==wx.ID_CANCEL,'angle warning defaults to Cancel')
            dialog.EndModal(wx.ID_OK)
        if not p._custom_angles.GetValue():
            p._custom_angles.SetValue(True);wx.CallLater(100,lambda:self.guard(answer));self.event(p._custom_angles,wx.EVT_CHECKBOX)
        for key,value in (('fajrAngleOverride',19.),('ishaAngleOverride',17.)):
            control=p._controls['prayer.'+key]
            # Choices are None followed by the sorted published angle set.
            labels=list(control.GetStrings())
            selected=next(i for i,label in enumerate(labels) if str(int(value)) in label and i>0)
            control.SetSelection(selected);self.event(control,wx.EVT_CHOICE)
            self.accessible(control,'prayer.'+key)
        self.require(p._draft.settings.prayer.fajr_angle_override==19. and p._draft.settings.prayer.isha_angle_override==17.,'independent native angle selections')
        self.require(p.isValid(),'settings validation succeeds')
        p.onSave()
        saved=repository.load()
        self.require(saved.prayer.calculation_method is domain.CalculationMethod.MWL and saved.prayer.fajr_angle_override==19. and saved.prayer.isha_angle_override==17.,'method and independent angles saved')
        before=(self.profile/'awqati/settings.json').read_bytes()
        p._draft.settings.prayer.fajr_angle_override=20.
        self.host.Close();self.host=None;yield 150
        self.require((self.profile/'awqati/settings.json').read_bytes()==before,'closing settings cancels unsaved angle')
        marker.write_bytes(before)
        # A native opener makes focus-return assertions meaningful on the private desktop.
        opener=wx.Frame(None,title='Awqati acceptance opener')
        self.host=opener
        button=wx.Button(opener,label='Return focus target')
        opener.Show();button.SetFocus();yield 100
        textmod=self.module('nvda_adapter.text_dialog')
        contents=self.plugin._content
        for label,text in (('prayers',contents.daily_prayer_times(lambda s:s)),
                           ('daily',contents.daily_info_text(self.result['language'])),
                           ('astronomy',contents.scientific_info_text(self.result['language'])),
                           ('traditional',contents.arabian_detailed(self.result['language']))):
            self.require(bool(text.strip()),'report content: '+label)
            button.SetFocus()
            textmod.SelectableTextDialog.show(opener,label,text);yield 100
            dialog=textmod.SelectableTextDialog._instance
            self.require(dialog.text.GetValue()==text,'native report text exact: '+label)
            self.accessible(dialog.text,'report '+label)
            self.require(wx.Window.FindFocus()==dialog.text,'report initially focuses text: '+label)
            dialog.text.SelectAll()
            self.require(dialog.text.GetStringSelection()==text,'report selectable for copying: '+label)
            self.require(dialog.text.HasFlag(wx.TE_READONLY),'report read only: '+label)
            # Deliver the same char-hook event as Escape; it is not a physical key.
            key=wx.KeyEvent(wx.wxEVT_CHAR_HOOK);key.SetKeyCode(wx.WXK_ESCAPE)
            dialog.GetEventHandler().ProcessEvent(key);yield 100
            self.require(textmod.SelectableTextDialog._instance is None,'Escape handler closes report: '+label)
            self.require(wx.Window.FindFocus()==button,'focus restored after report: '+label)
        state=self.plugin._context.time_tools
        for identity in ('alarms','timers','stopwatch','world_clock'):
            button.SetFocus();self.plugin._openTimeTool(identity);yield 150
            dialog=state.windows[identity]
            self.require(dialog.IsShown(),'independent tool opens: '+identity)
            self.require(dialog.GetEscapeId()==wx.ID_CANCEL,'tool Escape closes: '+identity)
            self.accessible(dialog.close_button,'tool Close '+identity)
            focus=wx.Window.FindFocus()
            self.require(focus is not None and dialog.IsDescendant(focus),'initial tool focus: '+identity)
            self.event(dialog.close_button,wx.EVT_BUTTON);yield 100
            self.require(identity not in state.windows,'tool closes cleanly: '+identity)
            self.require(wx.Window.FindFocus()==button,'tool restores focus: '+identity)
        self.require((self.profile/'awqati/settings.json').read_bytes()==before,'reports/tools preserve persisted settings')
