"""Approved weather release supersedes only the listed historical contracts.

The immutable 8.2.1 artifact is verified before using it as historical evidence.
No current-source hashes are learned at test time.
"""
import ast
from copy import deepcopy
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
APPROVED_SETTINGS_SHA256 = {
    'addon/globalPlugins/awqati/domain/settings.py': '423e7c5b0d5a1f9908e4a41e927a6a257b978829a4515f4b603c01276e5aa6cd',
    'addon/globalPlugins/awqati/infrastructure/settings_repository.py': 'ac3e72a6d119e2f58cf6d7861b0ac0cb44949e7cc7c6248a1f85d7c579392345',
    # .6 approved independent clock-tool windows supersede the old embedded UI.
    'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py': 'f90d69e348571dc436e91386e287db9f90d07a9732e266c21b09bf1e4d6516db',
    'addon/globalPlugins/awqati/nvda_adapter/settings_sections.py': '4bcc5c9521a6e6528a1245c1e8e28c834afe63ceb8c0a616792dc79c7caf6ade',
}


def approved_bytes(name):
    package = ROOT / 'dist/awqati-8.2.1.nvda-addon'
    assert hashlib.sha256(package.read_bytes()).hexdigest() == 'ad925257005d160315bf30069fd5f51da44b103d36b5ef86f430838075db2851'
    with zipfile.ZipFile(package) as archive:
        return archive.read(name)


def strip_weather_wiring(tree):
    """Remove only the verified weather additions before older AST checks."""
    baseline = ast.parse(approved_bytes('globalPlugins/awqati/nvda_adapter/plugin.py'))
    approved = {ast.dump(n) for n in ast.walk(baseline)}
    class Strip(ast.NodeTransformer):
        def visit(self, node):
            if isinstance(node, ast.FunctionDef) and node.name == 'script_weatherRefresh':
                expected = ast.parse('''@scriptHandler.script(description=_("Refresh weather information now"), category=CATEGORY)
def script_weatherRefresh(self, gesture):
    if self._weather and not self._terminated:
        self._weather.refresh_now()
''').body[0]
                assert ast.dump(node) == ast.dump(expected), 'Unexpected refresh command wiring'
                return None
            remove = (
                isinstance(node, ast.FunctionDef) and node.name in
                {'script_weather', 'script_weatherReport', 'script_weatherSettings'}
                or isinstance(node, ast.Assign) and any(isinstance(t, ast.Attribute) and t.attr == '_weather' for t in node.targets)
                or isinstance(node, ast.If) and isinstance(node.test, ast.Attribute) and node.test.attr == '_weather'
                or isinstance(node, ast.Try) and any(isinstance(n, ast.ImportFrom) and n.module == 'weather_control' for n in ast.walk(node))
            )
            if remove:
                assert ast.dump(node) in approved, 'Unapproved weather wiring change'
                return None
            return super().visit(node)
    return Strip().visit(deepcopy(tree))
