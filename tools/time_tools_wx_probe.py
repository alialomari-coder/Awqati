"""Standalone real-wx integration probe; no personal NVDA settings are accessed.

Requires wxPython on PYTHONPATH. NVDA APIs are injected test boundaries;
this is not a claim of speech, braille or in-process NVDA acceptance.
"""
import ast
import gettext
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tests'), str(ROOT/'addon/globalPlugins')]
import wx
from time_tools_driver import definitions
from awqati.nvda_adapter.settings_sections import is_rtl_language
from awqati.nvda_adapter.stopwatch_formatter import numeric, MODE_LABELS, STATE_LABELS as WATCH_STATES, ACTION_LABELS
from awqati.nvda_adapter.countdown_formatter import STATE_LABELS as TIMER_STATES
from test_stopwatch import Clock, MemoryRepository, Stopwatch
from test_countdown import Memory, CountdownService, Countdown


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def run(language):
    translate = gettext.translation('nvda', ROOT/'build/awqati/locale', languages=[language], fallback=True).gettext
    direction = lambda window: window.SetLayoutDirection(wx.Layout_RightToLeft if language=='ar' else wx.Layout_LeftToRight)
    namespace = {'wx':wx, '_':translate, 'languageHandler':SimpleNamespace(getLanguage=lambda:language),
        'is_rtl_language':is_rtl_language, 'numeric':numeric, 'MODE_LABELS':MODE_LABELS,
        'STATE_LABELS':WATCH_STATES, 'ACTION_LABELS':ACTION_LABELS}
    definitions('stopwatch_dialog.py',namespace,{'StopwatchDialog'})
    namespace['STATE_LABELS']=TIMER_STATES; namespace['direction']=direction
    # Function globals must remain independent between the three original views.
    countdown_ns=namespace.copy(); definitions('countdown_dialog.py',countdown_ns,{'CountdownDialog','duration'})
    alarm_ns={'wx':wx,'_':translate, 'set_direction':direction}
    definitions('alarm_dialogs.py',alarm_ns,{'AlarmManager'})
    # The stopwatch globals use their original state label map.
    namespace['STATE_LABELS']=WATCH_STATES
    host_ns={'wx':wx,'_':translate,'AlarmManager':alarm_ns['AlarmManager'],
        'CountdownDialog':countdown_ns['CountdownDialog'],'StopwatchDialog':namespace['StopwatchDialog']}
    definitions('time_tools.py',host_ns)
    clock=Clock(); watch_repo=MemoryRepository(); watch=Stopwatch(clock,watch_repo); watch.toggle()
    timer_repo=Memory(); service=CountdownService(clock,lambda:1800000000,timer_repo)
    first,second=Countdown.create('First',90),Countdown.create('Second',120,saved=True)
    for timer in (first,second): service.put(timer); service.transition(timer.timer_id,'start')
    runtime=SimpleNamespace(alarms=SimpleNamespace(storage_error=False,alarms={}),now=SimpleNamespace(now=lambda:None),
        scheduler=SimpleNamespace(has_pending=lambda scope:False))
    actions=[]
    watch_control=SimpleNamespace(watch=watch,mode=2,dialog=None)
    for method in ('toggle','lap','reset','copy','preview','cancel_feedback'):
        setattr(watch_control,method,lambda *a,m=method:actions.append(m))
    watch_control.set_mode=lambda mode:True
    timers=SimpleNamespace(service=service,selected=first.timer_id,dialog=None,runtime=runtime)
    for method in ('toggle','change','restart','stop_alert','announce','preview'):
        setattr(timers,method,lambda *a,m=method:actions.append(m))
    frame=wx.Frame(None,title='Awqati isolated wx probe',size=(900,800)); direction(frame)
    parent=wx.Panel(frame); box=wx.BoxSizer(wx.VERTICAL); parent.SetSizer(box)
    frame_box=wx.BoxSizer(wx.VERTICAL); frame_box.Add(parent,1,wx.EXPAND); frame.SetSizer(frame_box)
    state=host_ns['TimeToolsState'](runtime,timers,watch_control)
    host=host_ns['TimeToolsHost'](parent,box,state,lambda:parent.Layout())
    frame.Show(); wx.Yield()
    expected=('المنبهات','المؤقتات','ساعة الإيقاف') if language=='ar' else ('Alarms','Timers','Stopwatch')
    require(tuple(host.choice.GetStrings())==expected,'translated choice labels')
    for tool in ('alarms','timers','stopwatch','timers','alarms','stopwatch'):
        host.select(tool); wx.Yield()
        require(wx.Window.FindFocus() is host.choice,'selector focus')
        for identity,view in host.views.items():
            require(view.IsShownOnScreen()==(identity==tool),'native visibility')
            require(view.GetLayoutDirection()==(wx.Layout_RightToLeft if language=='ar' else wx.Layout_LeftToRight),'native direction')
        # Exercise actual Windows tab navigation in both directions.
        host.choice.Navigate(wx.NavigationKeyEvent.IsForward); wx.Yield()
        focused=wx.Window.FindFocus(); view=host.views[tool]
        require(view.IsDescendant(focused),'Tab enters selected view only')
        focused.Navigate(wx.NavigationKeyEvent.IsBackward); wx.Yield()
        require(wx.Window.FindFocus() is host.choice,'Shift+Tab returns to selector')
        host.choice.SetFocus()
    timer_view=host.views['timers']; stopwatch_view=host.views['stopwatch']
    timer_view.list.Select(0); timer_view.list.Focus(0); wx.Yield()
    selected=timers.selected; native_selected=timer_view.list.GetFirstSelected()
    host.select('stopwatch'); clock.advance(5); host.select('timers'); timer_view.refresh()
    require(timers.selected==selected and timer_view.list.GetFirstSelected()==native_selected,'timer selection preserved')
    require(service.rows[first.timer_id]['state']=='running' and service.rows[second.timer_id]['state']=='running','timers running')
    require(watch.state=='running' and watch.elapsed_ns()==5*10**9,'stopwatch running')
    host.select('stopwatch'); stopwatch_view.tick(); wx.Yield()
    require(wx.Window.FindFocus() is host.choice,'silent update does not move focus')
    # Every borrowed handler remains the very same Python function.
    for panel,dialog,names in (
        (host_ns['AlarmPanel'],alarm_ns['AlarmManager'],('edit','delete','toggle','enable_all','change','refresh')),
        (host_ns['CountdownPanel'],countdown_ns['CountdownDialog'],('edit','delete','preview','refresh','selected','update_buttons')),
        (host_ns['StopwatchPanel'],namespace['StopwatchDialog'],('change_mode','tick','refresh'))):
        for name in names: require(getattr(panel,name) is getattr(dialog,name),'shared handler '+name)
    writes=(watch_repo.writes,timer_repo.writes)
    frame.Destroy(); wx.Yield()
    require(timers.dialog is None and watch_control.dialog is None,'detached UI references')
    require(watch.state=='running' and service.rows[first.timer_id]['state']=='running','running after settings destruction')
    require(writes==(watch_repo.writes,timer_repo.writes),'no storage writes from switching or closing')
    return {'language':language,'status':'passed','nativeChoiceLabels':expected,'tools':3,'twoRunningTimers':True,
        'tabAndShiftTab':True,'selectorFocus':True,'selectionPreserved':True,'sharedHandlers':True,
        'noWritesOnSwitchOrClose':True,'runningAfterDestroy':True,'nvdaSpeechAndBrailleTested':False}


if __name__=='__main__':
    app=wx.App(False)
    results=[run(language) for language in ('ar','en')]
    result_path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'docs/time_tools_native_wx_results.json'
    result_path.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps(results,ensure_ascii=True))
