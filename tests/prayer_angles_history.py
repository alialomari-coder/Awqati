"""Fixed task-two source pins. Historical numeric fixtures are unchanged.

Authorized changes are covered by 4000 pre-edit results plus override tests.
The approved 8.2.5 protective UI supersedes the 8.2.4 settings-panel pin.
All engine and numerical pins remain unchanged.
Only exact request keywords are stripped for older plugin AST comparisons.
"""
import ast

PRAYER_ANGLES_SHA256 = {'addon/globalPlugins/awqati/application/alert_scheduler.py': 'dde123469adfc9a7155fb14d9c5ac7317c47be33dd3198c05a9824ab8779dd3b',
 'addon/globalPlugins/awqati/application/prayer_clock_rebuild_source.py': 'ab8c71088b701fa9045bd96a979ef7a008ad4cf8fd2b95d2a825879db57c3759',
 'addon/globalPlugins/awqati/application/prayer_service.py': '34c07b5c876a694a59e0f1842a46299029e6155d5b156319262286b87539413e',
 'addon/globalPlugins/awqati/domain/prayer.py': '0c13db9509a4cd74f972defc6851402acb2fafc099154d77356c865807706736',
 'addon/globalPlugins/awqati/domain/settings.py': '87d2c1b39f61048d9c3288dc2870bdf2189c2816ae26237d246ae56ce3a9539a',
 'addon/globalPlugins/awqati/infrastructure/settings_repository.py': 'b6541bd4c6019e6328091d1107984efe80c289885e2a7371f7345f779c01f555',
 'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py': '8493b7b48a11cf454413c9414e0eaf47d77a56b59a7aba44c8a0b5f0c99c05b3',
 'addon/globalPlugins/awqati/nvda_adapter/settings_sections.py': '157867f3e0059f30c0046a5e73c5df8cb14be81d463811becaf941307811eab8'}


def strip_angle_request_keywords(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'PrayerCalculationRequest':
            node.keywords = [k for k in node.keywords if k.arg not in ('fajr_angle_override','isha_angle_override')]
    return tree
