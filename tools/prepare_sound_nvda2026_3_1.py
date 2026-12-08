"""Create only a project-local NVDA portable runtime on a private desktop."""
from pathlib import Path
import ctypes
from ctypes import wintypes
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from run_on_this_day_nvda_probe import private_process, personal_hashes, nvda_pids


def main():
	package = ROOT / 'development_baseline/nvda_2026.3.1.exe'
	assert hashlib.sha256(package.read_bytes()).hexdigest() == '6f80a5b0ca720a7d0d314b5be212f37388bbe81a1107ac3298c1821a1cd3f052'
	target = ROOT / 'development_baseline/nvda-2026.3.1-portable'
	assert not target.exists(), 'Refusing to overwrite an existing portable runtime'
	profile = ROOT / 'development_baseline/nvda-2026.3.1-prepare-profile'
	profile.mkdir(exist_ok=True)
	# The portable-creation command may keep NVDA running after copying.
	# Exit that isolated process normally after its core has initialized.
	scratch = profile / 'scratchpad/globalPlugins'
	scratch.mkdir(parents=True, exist_ok=True)
	(scratch / 'prepareExit.py').write_text(
		'import core, globalPluginHandler, wx\n'
		'class GlobalPlugin(globalPluginHandler.GlobalPlugin):\n'
		' def __init__(self):\n'
		'  super().__init__(); wx.CallLater(10000, core.triggerNVDAExit)\n', 'utf8')
	(profile / 'nvda.ini').write_text(
		'[general]\n showWelcomeDialogAtStartup = False\n askToExit = False\n'
		'[development]\n enableScratchpadDir = True\n[speech]\n synth = silence\n', 'utf8')
	initial, owners = personal_hashes(), nvda_pids()
	user = ctypes.WinDLL('user32', use_last_error=True)
	user.CreateDesktopW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
	user.CreateDesktopW.restype = wintypes.HANDLE
	user.CloseDesktop.argtypes = [wintypes.HANDLE]
	name = 'AwqatiTask3_Prepare2026_3_1'
	desktop = user.CreateDesktopW(name, None, None, 0, 0x1ff, None)
	if not desktop:
		raise ctypes.WinError(ctypes.get_last_error())
	try:
		code = private_process([str(package), '--minimal', '--no-sr-flag', '--create-portable-silent',
			'--portable-path', str(target), '--config-path', str(profile), '--log-file', str(profile / 'prepare.log')], 'winsta0\\' + name)
		result = dict(exitCode=code, portableExists=(target / 'nvda_noUIAccess.exe').is_file(),
			personalConfigurationUnchanged=initial == personal_hashes(), personalProcessPreserved=owners <= nvda_pids(),
			installerSha256=hashlib.sha256(package.read_bytes()).hexdigest())
		(ROOT / 'docs/official_sound_library_task1/prepare_nvda2026_3_1.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
		print(result)
		assert code == 0 and result['portableExists'] and result['personalConfigurationUnchanged'] and result['personalProcessPreserved']
	finally:
		user.CloseDesktop(desktop)


if __name__ == '__main__':
	main()
