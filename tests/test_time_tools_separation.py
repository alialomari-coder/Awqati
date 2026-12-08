"""Independent windows, modal teardown and delayed menu lifecycle."""
from types import SimpleNamespace as NS
import ast
import unittest
from test_time_tools_embedding import host_driver
from time_tools_driver import ADAPTER, definitions

class SeparationTests(unittest.TestCase):
    def driver(self, fail=False):
        _,state,ns=host_driver(); calls=[]; top=[]; queued=[]
        class Dialog:
            def __init__(self,parent,owner,identity,focus):
                self.identity,self.return_focus=identity,focus
                self.parent,self.modal=parent,False
                calls.append(('create',identity));top.append(self)
            def Show(self):
                if fail: raise RuntimeError('show failed')
                calls.append('show')
            def focus_initial(self): calls.append('initial')
            def SetFocus(self): calls.append('focus')
            def Raise(self): calls.append('raise')
            def dispose(self): calls.append('detach')
            def Destroy(self): calls.append(('destroy',self.identity));top.remove(self)
            def IsModal(self): return self.modal
            def GetParent(self): return self.parent
            def EndModal(self,code): self.modal=False;calls.append(self.identity)
        ns.update(ToolDialog=Dialog,gui=NS(mainFrame=NS(prePopup=lambda:calls.append('pre'),postPopup=lambda:calls.append('post'))))
        ns['wx']=NS(Dialog=Dialog,GetTopLevelWindows=lambda:top,ID_CANCEL=0,Window=NS(FindFocus=lambda:NS(SetFocus=lambda:calls.append('return'),IsBeingDeleted=lambda:False)),CallLater=lambda delay,callback:queued.append(callback),CallAfter=lambda callback:callback())
        return state,calls,top,queued,Dialog

    def test_four_distinct_windows_and_reuse(self):
        state,calls,*_=self.driver()
        for key in ('alarms','timers','stopwatch','world_clock'):
            state.request(key);state.request(key)
        self.assertEqual(4,len({id(w) for w in state.windows.values()}))
        self.assertEqual(4,len([c for c in calls if isinstance(c,tuple) and c[0]=='create']))
        self.assertEqual(8,calls.count('raise'))
        self.assertEqual(calls.count('pre'),calls.count('post'))

    def test_close_preserves_other_window_and_controller(self):
        state,calls,*_=self.driver();state.request('timers');state.request('stopwatch')
        controller=state.stopwatch;state.close_window('timers')
        self.assertEqual(['stopwatch'],list(state.windows));self.assertIs(controller,state.stopwatch)
        self.assertIn('return',calls)

    def test_failed_show_cleans_ownership(self):
        state,calls,*_=self.driver(True)
        with self.assertRaises(RuntimeError):state.request('timers')
        self.assertEqual({},state.windows)
        self.assertEqual(['detach',('destroy','timers'),'post'],calls[-3:])

    def test_nested_modal_blocks_switch_and_unwinds_before_destroy(self):
        state,calls,top,queued,Dialog=self.driver();state.request('timers')
        editor=Dialog(state.windows['timers'],state,'editor',None);editor.modal=True
        child=Dialog(editor,state,'confirmation',None);child.modal=True
        state.request('world_clock');self.assertEqual(['timers'],list(state.windows));self.assertEqual('raise',calls[-1])
        state.close();self.assertEqual('confirmation',calls[-1])
        queued.pop(0)();self.assertEqual('editor',calls[-1])
        queued.pop(0)();self.assertEqual({},state.windows)
        state.request('alarms');self.assertEqual({},state.windows)

    def test_preferences_only_in_tools_and_no_selector(self):
        text=(ADAPTER/'time_tools.py').read_text('utf8')
        self.assertNotIn('wx.Choice',text);self.assertNotIn('TimeToolsHost',text)
        self.assertIn('preferences=True',text)
        tree=ast.parse((ADAPTER/'settings_panel.py').read_text('utf8'))
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_build_clock')
        self.assertNotIn('TimeToolPreferences',ast.unparse(method))
        self.assertIn('self.automatic',(ADAPTER/'world_clock_dialog.py').read_text('utf8'))

    def test_menu_deferred_and_cancelled_on_close(self):
        calls=[];timers=[]
        class Menu:
            def Append(self,*args):return object()
            def AppendSubMenu(self,*args):return object()
            def Bind(self,*args):pass
            def DestroyItem(self,item):calls.append('destroy')
        def later(delay,callback,key):
            self.assertGreaterEqual(delay,100)
            timer=NS(Stop=lambda:calls.append('stop'),run=lambda:callback(key));timers.append(timer);return timer
        ns=definitions('clock_tools_menu.py',{'wx':NS(Menu=Menu,ID_ANY=-1,EVT_MENU=1,CallLater=later),'gui':NS(mainFrame=NS(sysTrayIcon=NS(toolsMenu=Menu()))),'_':lambda text:text})
        menu=ns['ClockToolsMenu'](lambda key:calls.append(key))
        self.assertEqual(['alarms','timers','stopwatch','world_clock'],list(menu.items))
        menu.queue('timers');self.assertEqual([],calls)
        timers[-1].run();self.assertEqual(['timers'],calls)
        menu.queue('alarms');menu.close();menu.close();timers[-1].run()
        self.assertEqual(['timers','stop','destroy'],calls)

    def test_open_does_not_apply_settings_and_new_gesture_unique(self):
        tree=ast.parse((ADAPTER/'plugin.py').read_text('utf8'))
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='_openTimeTool')
        text=ast.unparse(method)
        self.assertNotIn('open_awqati_settings',text);self.assertNotIn('apply',text)
        self.assertIn('time_tools.request(identity)',text)
        matches=[n for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.lower()=='kb:nvda+alt+o']
        self.assertEqual(1,len(matches))
