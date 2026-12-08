"""Native wx/NVDA accessibility and real WavePlayer checks on synthetic profiles."""
from pathlib import Path
import importlib
import json
import time
import traceback
import core
import globalPluginHandler
import globalVars
import languageHandler
import versionInfo
import wx

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.profile=Path(globalVars.appArgs.configPath)
        if not self.profile.name.startswith('sound-layout-live-'):raise RuntimeError('Synthetic profile required')
        self.result=dict(version=versionInfo.version,language=languageHandler.getLanguage(),checks=[],passed=False,humanListening=False)
        self.services=[];self.host=None
        wx.CallLater(2200,lambda:self.guard(self.begin))

    def require(self,condition,label):
        if not condition:raise AssertionError(label)
        self.result['checks'].append(label)

    def guard(self,fn):
        try:fn()
        except Exception:self.result['error']=traceback.format_exc();self.finish()

    def begin(self):
        import systemUtils
        self.require(systemUtils._getDesktopName().startswith('AwqatiSound_'),'private desktop')
        self.plugin=next(p for p in globalPluginHandler.runningPlugins if p.__module__.endswith('awqati.nvda_adapter.plugin'))
        self.prefix=self.plugin.__module__.rsplit('.nvda_adapter.',1)[0]
        self.flow=self.scenarios();self.advance()

    def module(self,name):return importlib.import_module(self.prefix+'.'+name)

    def advance(self):
        try:delay=next(self.flow)
        except StopIteration:self.result['passed']=True;self.finish();return
        wx.CallLater(delay,lambda:self.guard(self.advance))

    def wait(self,predicate):
        deadline=time.monotonic()+10
        while not predicate():
            if time.monotonic()>deadline:raise AssertionError('Timed out')
            yield 40

    def scenarios(self):
        import shutil
        import NVDAObjects.IAccessible
        import winUser
        from datetime import datetime,timezone
        domain=self.module('domain');layout=self.module('domain.sound_layout')
        settings=self.module('nvda_adapter.settings_panel')
        picker=self.module('nvda_adapter.editor_sound_picker')
        stage_type=self.module('nvda_adapter.sound_staging').SoundStagingSession
        files=self.plugin._runtime.audio.files
        language=layout.language_code(languageHandler.getLanguage())
        self.require(files.user_data_root==self.profile/'awqati','active NVDA config root')
        stage=stage_type(files.user_data_root,files)
        self.require(len(layout.RECORDINGS)==121,'final catalog count')
        legacy=self.profile/'awqati/sounds/prayers/fajr/iqama/ar/ali_mullah.wav'
        legacy.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(files.addon_root/'sounds/timers/tick.wav',legacy)
        legacy_bytes=legacy.read_bytes()
        self.require(layout.loaded_reference(legacy.relative_to(files.user_data_root).as_posix(),'prayer.fajr.iqama') is None,'legacy reference retired without filesystem migration')
        self.host=wx.Frame(None,title='Awqati official sounds verification')
        panel=wx.Panel(self.host);box=wx.FlexGridSizer(cols=2,hgap=8,vgap=8);panel.SetSizer(box)
        audio=self.module('nvda_adapter.audio_service').AudioService(files)
        self.services.append(audio)
        stats={'bytes':0}
        original=audio._make_player
        class Proxy:
            def __init__(self,real):self.real=real
            def feed(self,data):stats['bytes']+=len(data);return self.real.feed(data)
            def idle(self):return self.real.idle()
            def stop(self):return self.real.stop()
            def close(self):return self.real.close()
        audio._make_player=lambda source:Proxy(original(source))
        self.host.Show()
        for identity,scope in layout.CONTEXTS.items():
            output=domain.AlertOutputSettings(action=domain.AlertAction.SOUND)
            editor=settings.AlertOutputEditor(panel,box,'Sound',output,(domain.AlertAction.SOUND,),identity,
                lambda:None,stage,audio,domain.AlertEventType.CLOCK,lambda *a:None,'test',context=identity)
            yield from self.wait(lambda:bool(editor._choices))
            expected={'builtin:'+r['id'] for r in layout.RECORDINGS if identity in r['contexts'] and language in r['languages']}
            actual={c.reference for c in editor._choices if c.reference and c.reference.startswith('builtin:')}
            self.require(actual==expected,'native choices '+identity)
            self.require(not any(c.reference and c.reference.startswith('sounds/prayers/') for c in editor._choices),'old personal folders excluded '+identity)
            self.require(len({c.reference for c in editor._choices})==len(editor._choices),'no duplicate references '+identity)
            self.require(all('.mp3' not in c.label for c in editor._choices if c.reference and c.reference.startswith('builtin:')),'display names '+identity)
            default_id=layout.DEFAULTS.get(identity,{}).get(language)
            if default_id:
                self.require(layout.RESOURCES[default_id].label(language) in editor._choices[0].label,'automatic default identifies actual recording '+identity)
                self.require(('الاختيار الافتراضي التلقائي' if language=='ar' else 'Automatic default') in editor._choices[0].label,'default mode translated '+identity)
            if identity in ('prayer.dhuhr.adhan','prayer.asr.adhan','prayer.maghrib.adhan','prayer.isha.adhan'):
                names=[layout.RECORDING_METADATA[c.reference[8:]]['arabic'] for c in editor._choices if c.reference and c.reference.startswith('builtin:')]
                self.require(names[:3]==['المسجد الحرام','المسجد النبوي','المسجد الأقصى'],'mosque order '+identity)
            obj=NVDAObjects.IAccessible.getNVDAObjectFromEvent(editor.sound_choice.GetHandle(),winUser.OBJID_CLIENT,0)
            self.require(identity in (obj.name or ''),'NVDA accessible name '+identity)
            editor.sound_choice.SetFocus()
            yield 50
            self.require(editor.sound_choice.HasFocus(),'keyboard focusable native choice '+identity)
            if default_id:
                editor.sound_choice.SetSelection(0);editor._on_sound_choice(wx.CommandEvent())
                self.require(output.sound is None,'automatic mode stores no fixed recording '+identity)
                before=stats['bytes'];editor._on_preview(wx.CommandEvent())
                yield from self.wait(lambda:stats['bytes']>before)
                audio.cancel();yield from self.wait(lambda:not audio.busy)
                self.require(stats['bytes']>before,'automatic default real preview '+identity)
            if expected:
                indices=[i for i,c in enumerate(editor._choices) if c.reference in expected]
                if not (identity.startswith('prayer.') and identity.endswith('.adhan')):indices=indices[:1]
                for index in indices:
                    editor.sound_choice.SetSelection(index);editor._on_sound_choice(wx.CommandEvent())
                    self.require(output.sound.value in expected,'dropdown selection '+identity)
                    if identity.startswith('prayer.') and identity.endswith('.adhan'):
                        repository=self.module('infrastructure.settings_repository').JsonSettingsRepository(self.profile/'prayer-selection-test.json')
                        saved=domain.default_settings()
                        name=domain.PrayerEventName(identity.split('.')[1])
                        saved.prayer.events[name].at_time_alert.sound=output.sound
                        repository.save(saved)
                        self.require(repository.load().prayer.events[name].at_time_alert.sound.value==output.sound.value,'prayer selection persisted '+identity+' '+output.sound.value)
                    before=stats['bytes'];editor._on_preview(wx.CommandEvent())
                    yield from self.wait(lambda:stats['bytes']>before)
                    audio.cancel();yield from self.wait(lambda:not audio.busy)
                    self.require(stats['bytes']>before,'real WavePlayer preview '+identity)
            if identity=='event.sunrise.before':
                fixture=self.profile/'personal sample.wav'
                shutil.copyfile(files.addon_root/'sounds/timers/tick.wav',fixture)
                original_dialog=wx.FileDialog;seen=[]
                class Dialog:
                    def __init__(self,*args,**kwargs):seen.append(kwargs['defaultDir'])
                    def ShowModal(self):return wx.ID_OK
                    def GetPath(self):return str(fixture)
                    def Destroy(self):pass
                wx.FileDialog=Dialog
                try:editor._on_choose(wx.CommandEvent())
                finally:wx.FileDialog=original_dialog
                yield from self.wait(lambda:not editor._busy)
                self.require(seen==[str(files.directory(identity,language))],'settings dialog functional language folder')
                self.require(output.sound.value.endswith('/before/'+language+'/personal sample.wav'),'settings copy destination')
                commit=stage.begin_commit([output.sound.value]);stage.complete(commit)
                self.require(files.path_for_reference(output.sound.value).read_bytes()==fixture.read_bytes(),'personal WAV committed')
            editor._stop_owned_preview();editor.sound_panel.Destroy()
            editor.sound_panel=None
            yield 5
        # Editor dialog uses the same localized import rule, with real wx controls.
        sound_picker=picker.EditorSoundPicker(panel,stage,'personal.alarms',None,lambda r:None,lambda:None,lambda:None)
        yield from self.wait(lambda:bool(sound_picker.choices))
        original_dialog=wx.FileDialog;seen=[]
        fixture=self.profile/'personal sample.mp3'
        shutil.copyfile(files.bundled_path(layout.CONTEXTS['personal.alarms'].resources[0],validate=False),fixture)
        class Dialog:
            def __init__(self,*args,**kwargs):seen.append(kwargs['defaultDir'])
            def __enter__(self):return self
            def __exit__(self,*args):pass
            def ShowModal(self):return wx.ID_OK
            def GetPath(self):return str(fixture)
        wx.FileDialog=Dialog
        try:sound_picker.choose()
        finally:wx.FileDialog=original_dialog
        yield from self.wait(lambda:not sound_picker.busy)
        self.require(seen==[str(files.directory('personal.alarms',language))],'editor dialog functional language folder')
        self.require(sound_picker.selected.endswith('/alarms/'+language+'/personal sample.mp3'),'editor MP3 destination')
        commit=stage.begin_commit([sound_picker.selected]);stage.complete(commit)
        # Actual AudioService event path, including a missing legacy selection.
        for kind,metadata in ((domain.AlertEventType.CLOCK,{}),(domain.AlertEventType.COUNTDOWN,{}),
            (domain.AlertEventType.PERSONAL_ALARM,{}),*[(domain.AlertEventType.PRAYER_TIME,{'event_name':name}) for name in layout.PRAYERS],
            (domain.AlertEventType.IQAMA_TIME,{'event_name':'isha'}),(domain.AlertEventType.MORNING_ADHKAR,{})):
            event=domain.AlertEvent('live',kind,datetime.now(timezone.utc),sound_ref='builtin:clock.chime',metadata=metadata)
            before=stats['bytes'];audio.play(event,lambda:None,lambda result:None)
            yield from self.wait(lambda:stats['bytes']>before)
            audio.cancel();yield from self.wait(lambda:not audio.busy)
            self.require(True,'actual alert transport and legacy fallback '+kind.value+' '+metadata.get('event_name',''))
        stage.discard()
        self.require(legacy.read_bytes()==legacy_bytes,'legacy personal file bytes preserved')
        for key,resource in layout.RESOURCES.items():
            if key.startswith('official.'):continue
            before=stats['bytes'];audio.play_path(files.bundled_path(key),lambda:None,lambda result:None)
            yield from self.wait(lambda:stats['bytes']>before)
            audio.cancel();yield from self.wait(lambda:not audio.busy)
            self.require(True,'real operational WAV playback '+key)

    def finish(self):
        if self.host:self.host.Destroy()
        for service in self.services:service.cancel()
        (self.profile/'live-result.json').write_text(json.dumps(self.result,ensure_ascii=False,indent=2),'utf8')
        wx.CallLater(400,core.triggerNVDAExit)
