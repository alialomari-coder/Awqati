"""Native accessible choices with a local horizontal-arrow guard."""
import wx
import ctypes
from ctypes import wintypes


class _ComboInfo(ctypes.Structure):
	_fields_ = [("size", wintypes.DWORD), ("itemRect", wintypes.RECT),
		("buttonRect", wintypes.RECT), ("buttonState", wintypes.DWORD),
		("combo", wintypes.HWND), ("item", wintypes.HWND), ("list", wintypes.HWND)]


class PrayerAngleChoice(wx.Choice):
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
		self.Bind(wx.EVT_KEY_DOWN, self._on_key)
		# The expanded native ComboLBox has its own window procedure and can
		# bypass wx key events. Guard only this choice and its own popup list.
		user = ctypes.WinDLL("user32", use_last_error=True)
		user.GetComboBoxInfo.argtypes = (wintypes.HWND, ctypes.POINTER(_ComboInfo))
		info = _ComboInfo(); info.size = ctypes.sizeof(info)
		if not user.GetComboBoxInfo(self.GetHandle(), ctypes.byref(info)):
			raise ctypes.WinError(ctypes.get_last_error())
		common = ctypes.WinDLL("comctl32", use_last_error=True)
		callback_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND,
			wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t, ctypes.c_size_t, ctypes.c_size_t)
		common.SetWindowSubclass.argtypes = (wintypes.HWND, callback_type, ctypes.c_size_t, ctypes.c_size_t)
		common.RemoveWindowSubclass.argtypes = (wintypes.HWND, callback_type, ctypes.c_size_t)
		common.DefSubclassProc.argtypes = (wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t)
		common.DefSubclassProc.restype = ctypes.c_ssize_t
		def guard(hwnd, message, key, data, identity, reference):
			if message in (0x100, 0x101) and key in (0x25, 0x27):
				return 0
			return common.DefSubclassProc(hwnd, message, key, data)
		self._native_guard = callback_type(guard)
		handles = (self.GetHandle(), info.list)
		for handle in handles:
			if not common.SetWindowSubclass(handle, self._native_guard, 1, 0):
				for attached in handles:
					common.RemoveWindowSubclass(attached, self._native_guard, 1)
				raise RuntimeError("Unable to protect prayer angle arrow navigation")
		def clear(event):
			if event.GetEventObject() is self:
				for handle in handles:
					common.RemoveWindowSubclass(handle, self._native_guard, 1)
			event.Skip()
		self.Bind(wx.EVT_WINDOW_DESTROY, clear)


	def _on_key(self, event):
		if event.GetKeyCode() in (wx.WXK_LEFT, wx.WXK_RIGHT, wx.WXK_NUMPAD_LEFT, wx.WXK_NUMPAD_RIGHT):
			return
		event.Skip()
