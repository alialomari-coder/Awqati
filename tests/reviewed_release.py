"""Immutable reference from the preceding final review, NOT the newly built zip.

This supersedes historical whole-file guards only where later approved work
changed the contract: Iqamah-at-time, schema 3, classified sounds and audio-stop.
The astronomical rounding delta is reviewed in reviewed-engine-differences.diff
and verified separately by test_final_prayer_rounding and raw JPL regressions.
Never regenerate the reference from the working tree.
"""
from functools import lru_cache
import hashlib
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]

@lru_cache(maxsize=1)
def _reference():
    path = ROOT/'reports/final-review/acceptance/baseline/awqati-8.2.14-reference.nvda-addon'
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != '22eb9f8159773cb4b717beef81f8c912d84f03538e3390934392c70227b8da78':
        raise AssertionError('Previous review reference checksum mismatch')
    return data

def approved_bytes(relative):
    import io
    relative = relative.removeprefix('addon/')
    with zipfile.ZipFile(io.BytesIO(_reference())) as archive:
        return archive.read(relative)

def assert_preserved(case, relative):
    if relative.removeprefix('addon/')=='globalPlugins/awqati/nvda_adapter/alarm_dialogs.py':
        # Interactive acceptance exposed the unnamed native Saved alarms list.
        # Allow ONLY the explicit MSAA naming import/call; all other AST stays pinned.
        import ast
        current=ast.parse((ROOT/'addon'/relative.removeprefix('addon/')).read_text('utf8'))
        imports=[n for n in current.body if isinstance(n,ast.ImportFrom) and n.module=='native_accessibility' and [a.name for a in n.names]==['set_list_name']]
        case.assertEqual(len(imports),1)
        current.body.remove(imports[0])
        expected=ast.parse('set_list_name(self.list, _("Saved personal alarms"))').body[0]
        matches=[]
        for node in ast.walk(current):
            if isinstance(node,ast.FunctionDef):
                for statement in node.body:
                    if ast.dump(statement)==ast.dump(expected):matches.append((node,statement))
        case.assertEqual(len(matches),1)
        matches[0][0].body.remove(matches[0][1])
        case.assertEqual(ast.dump(current),ast.dump(ast.parse(approved_bytes(relative))),relative)
        return
    case.assertEqual((ROOT/'addon'/relative.removeprefix('addon/')).read_bytes().replace(b'\r\n',b'\n'),
                     approved_bytes(relative).replace(b'\r\n',b'\n'), relative)

# Explicit exceptions only. Moon engines/data retain their earlier pins.
REVIEWED_MOON_DEPENDENCIES = (
    'addon/globalPlugins/awqati/application/prayer_alert_producer.py',
    'addon/globalPlugins/awqati/domain/prayer.py',
    'addon/globalPlugins/awqati/domain/settings.py',
    'addon/globalPlugins/awqati/infrastructure/settings_repository.py',
    'addon/globalPlugins/awqati/nvda_adapter/settings_panel.py',
    'addon/globalPlugins/awqati/nvda_adapter/settings_sections.py',
)
