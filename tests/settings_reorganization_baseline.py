"""Task 1 intentionally replaces only the previous two UI preservation pins.

The selector/general contract is exercised in test_settings_reorganization.py
and the actual NVDA 2026.1 evidence is in docs/settings_reorganization.
These are fixed fingerprints, never learned from current source during tests.
Domain, storage and astronomy preservation pins remain unchanged.
"""
SETTINGS_UI_SHA256 = {
    'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py': 'd512fa742ff0e723d325e6354472c7dcf479d7816a2582f0fd1da34e2a17c31d',
    'addon/globalPlugins/awqati/nvda_adapter/settings_sections.py': 'd03f74ffa581e6c902feed8d415a92d1d126d7fcd6516b074a428c7814b31bff',
}
