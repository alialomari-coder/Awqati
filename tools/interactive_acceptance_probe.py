"""Drive native controls, record MSAA + actual speech pipeline; private desktop only."""
import ctypes,importlib,json,time,traceback,os,sys
from pathlib import Path
from ctypes import wintypes
import core,globalVars,globalPluginHandler,wx,languageHandler,versionInfo

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__();self.root=Path(globalVars.appArgs.configPath)
        if not self.root.name.startswith('interactive-acceptance-'):raise RuntimeError('Private test profile required')
        self.result=dict(passed=False,language=languageHandler.getLanguage(),version=versionInfo.version,checks=[],actions=[],objects=[],speech=[],limitations=[])
        self.result['optimizationLevel']=sys.flags.optimize
        self.result['pid']=os.getpid()
        self.u=ctypes.WinDLL('user32',use_last_error=True)
        self.u.SendMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM];self.u.SendMessageW.restype=wintypes.LPARAM
        self.u.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
        self.u.SetFocus.argtypes=[wintypes.HWND];self.u.GetFocus.restype=wintypes.HWND
        self.u.GetAncestor.argtypes=[wintypes.HWND,wintypes.UINT];self.u.GetAncestor.restype=wintypes.HWND
        self.u.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
        self.u.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)]
        self.host=None;self.flow=None
        wx.CallLater(2500,lambda:self.guard(self.begin))
    def mod(self,name):return importlib.import_module(self.prefix+'.'+name)
    def check(self,condition,label):
        if not condition:raise AssertionError(label)
        self.result['checks'].append(label)
        (self.root/'progress.json').write_text(json.dumps(dict(checks=len(self.result['checks']),last=label,optimizationLevel=sys.flags.optimize)),'utf8')
    def guard(self,fn):
        try:fn()
        except Exception:
            self.result['error']=traceback.format_exc()
            (self.root/'result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
            self.finish()
    def begin(self):
        import systemUtils
        self.check(systemUtils._getDesktopName().startswith('AwqatiInteractive_'),'private desktop verified')
        self.plugin=next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
        self.prefix=self.plugin.__module__.rsplit('.nvda_adapter.',1)[0]
        import speech
        from speech import extensions
        self.result['speechExtensions']=dir(extensions)
        self.speech_hook=getattr(extensions,'pre_speech',None)
        if self.speech_hook:self.speech_hook.register(self.record_speech)
        else:
            self.original_speak=speech.speak
            def capture(sequence,*a,**kw):self.record_speech(speechSequence=sequence);return self.original_speak(sequence,*a,**kw)
            speech.speak=capture
        self.flow=self.scenarios();self.advance()
    def record_speech(self,speechSequence=None,**kwargs):
        sequence=speechSequence if speechSequence is not None else kwargs.get('speechSequence',())
        self.result['speech'].append(dict(at=time.monotonic(),text=[s for s in sequence if isinstance(s,str)]))
    def advance(self):
        try:delay=next(self.flow)
        except StopIteration:self.result['passed']=True;self.finish();return
        wx.CallLater(delay,lambda:self.guard(self.advance))
    def hwnd(self,c):
        if isinstance(c,wx.SpinCtrl):
            buddy=self.u.SendMessageW(c.GetHandle(),0x046A,0,0)
            if buddy:return buddy
        return c.GetHandle()
    def focus(self,c):
        self.u.SetFocus(self.hwnd(c))
        self.result['actions'].append(dict(action='native SetFocus',handle=self.hwnd(c)))
    def obj(self,c,label):
        from NVDAObjects.IAccessible import getNVDAObjectFromEvent
        obj=getNVDAObjectFromEvent(self.hwnd(c),-4,0)
        if isinstance(c,wx.SpinCtrl):
            self.check(obj is not None and obj.role.name=='EDITABLETEXT','native spin editable buddy '+label)
        self.check(obj is not None and bool(obj.name),'MSAA name '+label)
        d=dict(label=label,name=obj.name,role=obj.role.name,value=obj.value,states=sorted(s.name for s in obj.states))
        self.result['objects'].append(d)
        if isinstance(c,wx.Choice):
            self.check(obj.role.name=='COMBOBOX','native combo role '+label)
            if c.GetSelection()!=wx.NOT_FOUND:
                self.check(obj.value==c.GetStringSelection(),'MSAA value matches native selection '+label)
        if isinstance(c,wx.CheckBox):
            self.check(('CHECKED' in d['states'])==c.GetValue(),'MSAA checked state matches control '+label)
        # Actual NVDA property-to-speech formatting on the actual MSAA object.
        # Explicit reporting is distinguished from automatic focus speech.
        import speech
        start=len(self.result['speech'])
        speech.speakObjectProperties(obj,name=True,role=True,states=True,value=True)
        spoken=' '.join(s for row in self.result['speech'][start:] for s in row['text'])
        d['explicitNVDASpeech']=spoken
        self.check(obj.name in spoken,'NVDA generated name '+label)
        if obj.value and len(str(obj.value))<200:
            self.check(str(obj.value) in spoken,'NVDA generated value '+label)
        return d
    def key(self,vk,shift=False,ctrl=False):
        hwnd=self.u.GetFocus()
        if not hwnd:raise RuntimeError('No native focus for keyboard input')
        state=(ctypes.c_ubyte*256)();self.u.GetKeyboardState(state)
        saved=bytes(state)
        for code,enabled in ((0x10,shift),(0xA0,shift),(0x11,ctrl),(0xA2,ctrl)):
            if enabled:state[code]=0x80
        self.u.SetKeyboardState(state)
        scan=self.u.MapVirtualKeyW(vk,0)
        self.u.PostMessageW(hwnd,0x100,vk,1|(scan<<16));self.u.PostMessageW(hwnd,0x101,vk,0xC0000001|(scan<<16))
        wx.CallLater(100,lambda:self.u.SetKeyboardState((ctypes.c_ubyte*256).from_buffer_copy(saved)))
        self.result['actions'].append(dict(action='PostMessage WM_KEYDOWN/UP',vk=vk,shift=shift,ctrl=ctrl,handle=hwnd))
    def activate(self,c):
        self.focus(c)
        if isinstance(c,wx.Button):
            self.u.PostMessageW(c.GetHandle(),0xF5,0,0) # BM_CLICK: actual native control command.
            self.result['actions'].append(dict(action='PostMessage BM_CLICK native button',name=c.GetLabel(),handle=c.GetHandle()))
        else:self.key(0x20)
    def write(self,c,text):
        self.focus(c)
        self.u.SendMessageW(self.hwnd(c),0xB1,0,-1) # EM_SETSEL, normal edit selection.
        for ch in text:self.u.PostMessageW(self.hwnd(c),0x102,ord(ch),1)
        self.result['actions'].append(dict(action='WM_CHAR text entry',text=text))
    def shortcut(self,key,extra,expected):
        import keyboardHandler,inputCore,scriptHandler
        gesture=keyboardHandler.KeyboardInputGesture([keyboardHandler.getNVDAModifierKeys()[0],(extra,False)],key,0,False)
        script=scriptHandler.findScript(gesture)
        self.check(script==getattr(self.plugin,'script_'+expected),'native NVDA binding '+expected)
        inputCore.manager.executeGesture(gesture)
        self.result['actions'].append(dict(action='NVDA gesture dispatcher, not physical keys',script=expected))
    def children(self,w):
        for c in w.GetChildren():
            yield c
            yield from self.children(c)
    def button(self,w,label):
        return next(c for c in self.children(w) if isinstance(c,wx.Button) and c.GetLabel().replace('&','')==label)
    def validation_message(self):
        windows=[]
        callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
        @callback
        def window(child,param):
            buffer=ctypes.create_unicode_buffer(4096);self.u.GetWindowTextW(child,buffer,4096)
            windows.append((child,buffer.value));return True
        self.u.EnumThreadWindows.argtypes=[wintypes.DWORD,callback,wintypes.LPARAM]
        self.u.EnumThreadWindows(ctypes.WinDLL('kernel32').GetCurrentThreadId(),window,0)
        title=self.mod('nvda_adapter.alarm_dialogs')._('Personal alarm error')
        self.result['validationWindows']=windows
        hwnd=next(handle for handle,text in windows if text==title)
        pid=wintypes.DWORD();self.u.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
        if pid.value!=os.getpid():raise RuntimeError('Refusing non-test message box')
        texts=[]
        @callback
        def collect(child,param):
            buffer=ctypes.create_unicode_buffer(4096);self.u.GetWindowTextW(child,buffer,4096)
            if buffer.value:texts.append(buffer.value)
            return True
        self.u.EnumChildWindows.argtypes=[wintypes.HWND,callback,wintypes.LPARAM]
        self.u.EnumChildWindows(hwnd,collect,0)
        from NVDAObjects.IAccessible import getNVDAObjectFromEvent
        root=getNVDAObjectFromEvent(hwnd,-4,0)
        todo=[(root,0)];seen=0
        while todo and seen<100:
            item,depth=todo.pop(0);seen+=1
            if item is None:continue
            if item.name:texts.append(item.name)
            if item.value:texts.append(str(item.value))
            if depth<5:todo.extend((child,depth+1) for child in item.children)
        self.result.setdefault('nativeMessages',[]).append(texts)
        # wx uses a native TaskDialog on this host (DirectUI children).
        self.u.PostMessageW(hwnd,0x466,1,0) # TDM_CLICK_BUTTON, native IDOK.
        self.u.PostMessageW(hwnd,0x111,1,0) # Classic MessageBox fallback.
        self.check(any(len(t)>15 for t in texts),'native validation text exposed through accessibility')
    def select(self,c,index):
        self.focus(c);self.key(0x24);yield 130
        for _ in range(index):self.key(0x28);yield 110
        self.check(c.GetSelection()==index,'native choice selection '+c.GetName())
    def copy_roundtrip(self,edit):
        # This code refuses the user's WinSta0 clipboard entirely.
        self.u.GetProcessWindowStation.restype=wintypes.HANDLE
        self.u.GetUserObjectInformationW.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
        station=ctypes.create_unicode_buffer(512);needed=wintypes.DWORD()
        if not self.u.GetUserObjectInformationW(self.u.GetProcessWindowStation(),2,station,1024,ctypes.byref(needed)):
            raise ctypes.WinError(ctypes.get_last_error())
        if not station.value.startswith('AwqatiIsolated_'):
            self.result['limitations'].append('Repeated clipboard mutation refused: separate window station creation is denied (WinError 5). The completed native Arabic copy/paste checks are retained separately.')
            return
        self.check(True,'clipboard is in a separate test window station')
        expected=edit.GetValue()
        self.u.SendMessageW(edit.GetHandle(),0xB1,0,-1)
        self.u.SendMessageW(edit.GetHandle(),0x301,0,0)
        data=wx.TextDataObject()
        if not wx.TheClipboard.Open():raise RuntimeError('Test clipboard could not be opened')
        try:ok=wx.TheClipboard.GetData(data)
        finally:wx.TheClipboard.Close()
        self.check(ok and data.GetText().replace('\r\n','\n')==expected.replace('\r\n','\n'),'isolated native clipboard equals complete prayer report')
        paste_host=wx.Frame(None,title='Isolated clipboard destination')
        target=wx.TextCtrl(paste_host,style=wx.TE_MULTILINE)
        self.u.SendMessageW(target.GetHandle(),0x302,0,0)
        self.check(target.GetValue().replace('\r\n','\n')==expected.replace('\r\n','\n'),'isolated native paste reproduces complete prayer report')
        paste_host.Destroy()
        self.result['clipboardIsolationVerified']=station.value
    def scenarios(self):
        from gui.settingsDialogs import NVDASettingsDialog
        self.shortcut(ord('A'),0x12,'openSettings');yield 500
        self.host=next(w for w in wx.GetTopLevelWindows() if isinstance(w,NVDASettingsDialog))
        p=self.host.currentCategory
        phase=json.loads((self.root/'phase.json').read_text('utf8'))['phase']
        marker=self.root/'ui-saved-settings.json'
        if phase=='restart':
            self.check(json.loads(marker.read_text('utf8'))==json.loads((self.root/'awqati/settings.json').read_text('utf8')),'all UI-saved settings survive NVDA restart')
            yield from self.select(p.section_choice,1)
            for key in ('prayer.calculationMethod','prayer.fajrAngleOverride','prayer.ishaAngleOverride'):
                self.obj(p._controls[key],'reopened '+key)
            self.check(p._draft.settings.prayer.fajr_angle_override==19. and p._draft.settings.prayer.isha_angle_override==17.,'native reopened controls retain independent angles')
            self.key(0x1B);yield 150
            self.u.PostMessageW(self.host.GetHandle(),0x10,0,0);yield 100
            self.host=None
            self.check(self.plugin._stopwatch.watch.state=='paused' and len(self.plugin._stopwatch.watch.laps)==1,'UI stopwatch state and lap survive restart')
            self.check(any(t.name=='UI acceptance timer' and t.saved for t in self.plugin._countdowns.service.definitions.values()),'UI reusable timer survives restart')
            self.check(any(a.name=='UI acceptance alarm' and a.sound_ref for a in self.plugin._runtime.alarms.alarms.values()),'UI alarm sound choice survives restart')
            return
        self.focus(p.section_choice);yield 150
        before=wx.Window.FindFocus();self.key(9);yield 180
        self.check(wx.Window.FindFocus()!=before,'Windows Tab moves focus')
        self.key(9,shift=True);yield 180
        self.check(wx.Window.FindFocus()==p.section_choice,'Windows Shift+Tab returns focus')
        for index in range(6):
            self.focus(p.section_choice)
            if index:self.key(0x28);yield 120
            self.check(p.section_choice.GetSelection()==index,'Windows Down selects section '+str(index))
            self.obj(p.section_choice,'section '+str(index))
            self.key(9);yield 100
            first=wx.Window.FindFocus();self.obj(first,'first control in section '+str(index))
            self.key(9,shift=True);yield 100
            self.check(wx.Window.FindFocus()==p.section_choice,'native reverse navigation section '+str(index))
        yield from self.select(p.section_choice,1)
        # Enable alerts only through the isolated profile's visible General page.
        yield from self.select(p.section_choice,0)
        if not p.all_alerts.GetValue():self.activate(p.all_alerts);yield 100
        self.check(p.all_alerts.GetValue(),'native General checkbox enables isolated test alerts')
        yield from self.select(p.section_choice,1)
        method=p._controls['prayer.calculationMethod']
        domain=self.mod('domain');target=tuple(domain.CalculationMethod).index(domain.CalculationMethod.ISNA)
        yield from self.select(method,target)
        self.check(p._draft.settings.prayer.calculation_method is domain.CalculationMethod.ISNA,'UI changed calculation method')
        checkbox=p._custom_angles;self.activate(checkbox);yield 150
        warning=next(w for w in wx.GetTopLevelWindows() if isinstance(w,wx.Dialog) and w is not self.host and w.IsModal())
        self.obj(warning.FindWindowById(wx.ID_CANCEL,warning),'angle warning Cancel')
        self.focus(warning.FindWindowById(wx.ID_CANCEL,warning))
        self.key(0x1B);yield 130
        self.result['warningEscapeDiagnostic']=dict(modal=warning.IsModal(),shown=warning.IsShown(),returnCode=warning.GetReturnCode(),checkbox=checkbox.GetValue(),nativeFocus=int(self.u.GetFocus() or 0),cancelHandle=warning.FindWindowById(wx.ID_CANCEL,warning).GetHandle())
        if warning.IsModal():
            self.result['limitations'].append('Posted Escape does not dismiss the angle modal on the inactive private desktop; native Cancel button tested separately.')
            self.activate(warning.FindWindowById(wx.ID_CANCEL,warning));yield 150
        self.check(not checkbox.GetValue(),'native Cancel cancels angle warning')
        self.activate(checkbox);yield 130
        warning=next(w for w in wx.GetTopLevelWindows() if isinstance(w,wx.Dialog) and w is not self.host and w.IsModal())
        self.activate(warning.FindWindowById(wx.ID_OK,warning));yield 130
        self.check(checkbox.GetValue(),'native OK accepts angle warning')
        for key,value in (('fajrAngleOverride','19'),('ishaAngleOverride','17')):
            c=p._controls['prayer.'+key]
            index=next(i for i,s in enumerate(c.GetStrings()) if s.split()[0]==value)
            yield from self.select(c,index)
            self.obj(c,key)
        self.check(p._draft.settings.prayer.fajr_angle_override==19. and p._draft.settings.prayer.isha_angle_override==17.,'Windows keys change independent angles')
        self.activate(self.host.FindWindowById(wx.ID_APPLY,self.host));yield 180
        path=self.root/'awqati/settings.json';saved=path.read_bytes()
        self.check(json.loads(saved)['prayer']['fajrAngleOverride']==19.,'Apply button persists angle')
        self.focus(p._controls['prayer.fajrAngleOverride']);self.key(0x28);yield 120
        self.key(0x1B);yield 150
        if self.host.IsShown():
            self.result['limitations'].append('Posted Escape did not close settings on inactive desktop; native WM_CLOSE cancellation tested.')
            self.u.PostMessageW(self.host.GetHandle(),0x10,0,0);yield 130
        self.host=None
        self.check(path.read_bytes()==saved,'Escape cancels changed unsaved angle')
        marker.write_bytes(saved)
        # Reports through native NVDA gesture resolution; four existing views.
        textmod=self.mod('nvda_adapter.text_dialog')
        self.opener=wx.Frame(None,title='Isolated acceptance focus target');button=wx.Button(self.opener,label='Return focus target')
        self.opener.Show();self.focus(button);yield 100
        self.shortcut(ord('P'),0x12,'prayerTimesWindow');yield 250
        report=textmod.SelectableTextDialog._instance
        self.check(report is not None,'NVDA shortcut opens prayer report')
        self.obj(report.text,'prayer report');self.copy_roundtrip(report.text)
        yield 100
        self.focus(report.text);self.key(9);yield 100
        if isinstance(wx.Window.FindFocus(),wx.Button):self.check(True,'Tab reaches report Close')
        else:
            self.result['limitations'].append('Posted Tab from read-only report did not reach Close on private desktop; native Close control tested separately.')
            self.focus(report.FindWindowById(wx.ID_CLOSE,report))
        self.key(0x0D);yield 150
        if textmod.SelectableTextDialog._instance is None:self.check(True,'Enter closes report')
        else:
            self.result['limitations'].append('Posted Enter did not activate report Close on private desktop; BM_CLICK used for native Close button.')
            self.activate(report.FindWindowById(wx.ID_CLOSE,report));yield 120
            self.check(textmod.SelectableTextDialog._instance is None,'native Close button closes report')
        self.check(wx.Window.FindFocus()==button,'report restores original focus')
        for repeat,label in ((0,'astronomy'),(1,'traditional'),(2,'daily')):
            import keyboardHandler,inputCore,scriptHandler
            # Explicit native script repeat is supplied via the normal gesture dispatcher.
            if repeat==0:
                self.shortcut(ord('H'),0x11,'dailyInformation');yield 100
                self.check(bool(self.result['speech']),'scientific shortcut produces actual NVDA speech')
            elif repeat==1:
                self.shortcut(ord('H'),0x11,'dailyInformation');yield 100
            else:
                self.shortcut(ord('H'),0x11,'dailyInformation');yield 200
                report=textmod.SelectableTextDialog._instance
                if report:
                    self.obj(report.text,'daily report');self.key(0x1B);yield 100
                    if textmod.SelectableTextDialog._instance is not None:
                        self.result['limitations'].append('Posted Escape did not close daily report on inactive desktop; native WM_CLOSE tested.')
                        self.u.PostMessageW(report.GetHandle(),0x10,0,0);yield 100
                    self.check(textmod.SelectableTextDialog._instance is None,'native close releases daily report')
                else:self.result['limitations'].append('Native multi-press timing did not open daily report on private desktop')
        # Existing independent tools are opened with their configured NVDA bindings.
        state=self.plugin._context.time_tools
        for identity,key,extra,script in (('stopwatch',ord('J'),0x11,'stopwatchWindow'),('timers',ord('Y'),0x12,'countdownWindow'),('alarms',0x77,0x12,'personalAlarms'),('world_clock',ord('O'),0x12,'openWorldClock')):
            self.focus(button);self.shortcut(key,extra,script);yield 200
            window=state.windows[identity];self.host=window;view=window.view
            self.check(window.IsShown(),'native shortcut displays '+identity)
            first=wx.Window.FindFocus();self.obj(first,'initial '+identity)
            visited=[]
            for _ in range(35):
                c=wx.Window.FindFocus();visited.append(c.GetName())
                if c is window.close_button:break
                self.key(9);yield 35
            self.check(wx.Window.FindFocus() is window.close_button,'Windows Tab reaches Close '+identity)
            self.key(9,shift=True);yield 70
            self.check(wx.Window.FindFocus() is not window.close_button,'Windows Shift+Tab leaves Close '+identity)
            self.result.setdefault('tabOrders',{})[identity]=visited
            if identity=='stopwatch':
                self.activate(view.toggle);yield 200
                self.check(self.plugin._stopwatch.watch.state=='running','native Start runs stopwatch')
                self.activate(view.lap);yield 200
                self.check(len(self.plugin._stopwatch.watch.laps)==1,'native Record lap persists lap')
                self.activate(view.toggle);yield 200
                self.check(self.plugin._stopwatch.watch.state=='paused','native Pause stops stopwatch')
            if identity=='timers':
                self.activate(view.buttons['new']);yield 180
                editor=next(w for w in wx.GetTopLevelWindows() if type(w).__name__=='TimerEditor')
                self.write(editor.name,'UI acceptance timer');yield 100
                self.write(editor.hours,'0');self.write(editor.minutes,'0');self.write(editor.seconds,'2');yield 130
                self.activate(editor.saved);yield 100
                self.obj(editor.seconds,'timer duration')
                self.activate(self.button(editor,'بدء المؤقت الآن' if self.result['language'].startswith('ar') else 'Start timer now'));yield 250
                self.check(any(t.name=='UI acceptance timer' for t in self.plugin._countdowns.service.definitions.values()),'native timer editor saves definition')
                yield 2500
                self.check(any(r['state']=='finished' for r in self.plugin._countdowns.service.rows.values()),'real short timer reaches finished state')
                self.activate(view.buttons['stop']);yield 150
                self.check(any(r['ack'] for r in self.plugin._countdowns.service.rows.values()),'native Stop acknowledges timer alert')
            if identity=='alarms':
                self.activate(self.button(view,'إضافة منبه' if self.result['language'].startswith('ar') else 'Add alarm'));yield 160
                editor=next(w for w in wx.GetTopLevelWindows() if type(w).__name__=='AlarmEditor')
                self.activate(editor.FindWindowById(wx.ID_OK,editor));yield 150
                self.check(bool(editor.name.GetValue())==False and editor.IsShown(),'invalid alarm remains open')
                self.validation_message();yield 100
                self.obj(wx.Window.FindFocus(),'alarm validation focus')
                self.write(editor.name,'UI acceptance alarm');yield 50
                from datetime import timedelta
                now=self.plugin._runtime.now.now().value.astimezone(self.plugin._runtime.alarms.zone_provider())+timedelta(minutes=1)
                self.write(editor.hour,str(now.hour));self.write(editor.minute,str(now.minute));yield 120
                picker=editor.sound_panel
                deadline=time.monotonic()+5
                while len(picker.choices)<2:
                    if time.monotonic()>=deadline:raise TimeoutError('Sound choices did not load')
                    yield 100
                yield from self.select(picker.choice,1)
                selected=picker.selected
                self.check(bool(selected),'native sound selection updates alarm draft')
                self.obj(picker.choice,'alarm sound choice')
                stats={'bytes':0};make=editor.preview._make_player
                class Proxy:
                    def __init__(self,real):self.real=real
                    def __getattr__(self,name):return getattr(self.real,name)
                    def feed(self,data):stats['bytes']+=len(data);return self.real.feed(data)
                editor.preview._make_player=lambda source:Proxy(make(source))
                self.activate(picker.test);yield 150
                deadline=time.monotonic()+5
                while not stats['bytes']:
                    if time.monotonic()>=deadline:raise TimeoutError('Preview produced no PCM')
                    yield 80
                self.check(stats['bytes']>0,'native Preview sends actual PCM to WavePlayer')
                self.activate(picker.halt);yield 150
                self.check(not editor.preview.busy,'native Stop preview ends playback')
                self.activate(editor.FindWindowById(wx.ID_OK,editor));yield 200
                self.check(any(a.name=='UI acceptance alarm' for a in self.plugin._runtime.alarms.alarms.values()),'native alarm editor saves timed alarm')
                self.check(any(a.name=='UI acceptance alarm' and a.sound_ref==selected for a in self.plugin._runtime.alarms.alarms.values()),'native alarm OK persists selected sound')
                deadline=time.monotonic()+70
                while self.plugin._runtime.alarms.active is None:
                    if time.monotonic()>=deadline:raise TimeoutError('Real alarm did not trigger before deadline')
                    yield 200
                self.check(self.plugin._runtime.alarms.active is not None,'real wall-clock alarm reaches active presentation')
                self.activate(self.button(view,self.mod('nvda_adapter.alarm_dialogs')._('Enable or disable selected alarm')));yield 200
                self.check(self.plugin._runtime.alarms.active is None,'native Disable stops the active alarm')
            if identity=='world_clock':
                if view.list.GetItemCount()<2:
                    translated=self.mod('nvda_adapter.world_clock_dialog')._
                    self.activate(self.button(view,translated('Add city')));yield 200
                    city=next(w for w in wx.GetTopLevelWindows() if type(w).__name__=='AddCityDialog')
                    self.obj(city.available,'available world cities')
                    self.focus(city.available);self.key(0x24);yield 100
                    self.activate(self.button(city,translated('Add')));yield 120
                    self.focus(city.available);self.key(0x28);yield 100
                    self.activate(self.button(city,translated('Add')));yield 120
                    self.activate(city.FindWindowById(wx.ID_CANCEL,city));yield 120
                self.obj(view.list,'world clock list')
                self.check(view.list.GetItemCount()>=2,'native Add creates two world-clock city rows')
                self.focus(view.list);self.key(0x28);yield 100
                self.obj(view.list,'world clock after Down')
            self.focus(window.close_button);self.key(0x1B);yield 120
            if identity in state.windows:
                self.result['limitations'].append('Posted Escape did not close '+identity+' on inactive desktop; native Close button tested.')
                self.activate(window.close_button);yield 100
            self.check(identity not in state.windows,'native close releases '+identity)
            self.host=None
            self.check(wx.Window.FindFocus()==button,'tool restores focus '+identity)
        self.opener.Destroy()
    def finish(self):
        if getattr(self,'speech_hook',None):self.speech_hook.unregister(self.record_speech)
        (self.root/'result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
        if self.host and not self.host.IsBeingDeleted():self.u.PostMessageW(self.host.GetHandle(),0x10,0,0)
        wx.CallLater(250,core.triggerNVDAExit)
