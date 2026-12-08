"""Classify every previous failure using frozen .2/.3 and final trial results."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/weather_menu_visible'


def read(name):
    return json.loads((OUT / (name + '.json')).read_text('utf8'))


def records(result):
    return {(kind, name): trace for kind in ('failures', 'errors') for name, trace in result[kind]}


def category(name, trace):
    if 'test_current_source_resources' in name:
        return 'wrong_artifact_or_text_line_endings'
    if 'test_ui_translation' in name or 'test_source_integration_catalogs' in name:
        return 'wrong_artifact_catalogs'
    if "ModuleNotFoundError: No module named 'awqati'" in trace:
        return 'python_subprocess_environment'
    if any(token in name for token in ('test_command_cleanup', 'test_task51_contract', 'test_corrective_followup')):
        return 'prior_command_count_invariants'
    if 'test_final_help' in name:
        return 'prior_help_reference_mismatch'
    if 'test_lunar_' in name:
        return 'prior_settings_panel_preservation_pin'
    return 'needs_review'


def main():
    old = read('previous-full')
    two, three = read('comparison-2'), read('comparison-3')
    normalized = read('comparison-normal-3')
    final = read('full')
    O, A, B, N, F = map(records, (old, two, three, normalized, final))
    assert set(O) == set(B), 'Frozen .3 must reproduce every original failure/error identifier'
    assert set(A) <= set(B)
    assert set(F) <= set(A), 'No final failure may be new relative to .2'
    assert not final['errors'] and not final['skipped']
    rows = []
    for (kind, name), trace in O.items():
        rows.append(dict(kind=kind, test=name, category=category(name, trace),
            reproducedInTrial2=(kind, name) in A,
            reproducedInTrial3=(kind, name) in B,
            reproducedAfterPythonEnvironmentFix=(kind, name) in N,
            remainsInFinalFullRun=(kind, name) in F,
            status='prior_issue_remaining' if (kind, name) in F else 'resolved_in_test_infrastructure',
            recentDelta=(kind, name) not in A))
    assert not any(row['category'] == 'needs_review' for row in rows)
    summary = dict(originalTests=old['tests'], comparisonMethods=two['tests'],
        trial2=dict(failureRecords=len(two['failures']), errors=len(two['errors'])),
        trial3=dict(failureRecords=len(three['failures']), errors=len(three['errors'])),
        recentAdditionalRecords=len(set(B) - set(A)),
        resolvedByPythonEnvironment=len(set(B) - set(N)),
        finalFull=dict(tests=final['tests'], failureRecords=len(final['failures']), errors=len(final['errors']), skipped=len(final['skipped'])),
        allRemainingFailuresReproducedInTrial2=True, newFinalFailureRecords=0,
        resolvedOriginalFailureRecords=len(old['failures']) - len(final['failures']),
        resolvedOriginalErrors=len(old['errors']) - len(final['errors']), records=rows)
    (OUT / 'failure-assessment.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps({key: value for key, value in summary.items() if key != 'records'}, indent=2))


if __name__ == '__main__':
    main()
