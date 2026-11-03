"""Release help must cover live default commands in accessible HTML and Markdown."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FinalHelpTests(unittest.TestCase):
    def test_every_current_default_is_documented_once_in_each_language(self):
        tree = ast.parse((ROOT / 'addon/globalPlugins/awqati/nvda_adapter/plugin.py').read_text('utf8'))
        gestures = [n.value.value.split(':', 1)[1] for n in ast.walk(tree)
                    if isinstance(n, ast.keyword) and n.arg == 'gesture']
        for language in ('ar', 'en'):
            for extension in ('md', 'html'):
                text = (ROOT / f'addon/doc/{language}/readme.{extension}').read_text('utf8').lower()
                for gesture in gestures:
                    label = gesture.lower().replace('control', 'ctrl') + ':'
                    self.assertEqual(text.count(label), 1, (language, extension, gesture))

    def test_help_has_semantic_lists_and_no_development_acceptance_instructions(self):
        for language in ('ar', 'en'):
            text = (ROOT / f'addon/doc/{language}/readme.html').read_text('utf8')
            self.assertIn('<ul>', text)
            self.assertNotIn('| --- |', text)
            self.assertNotIn('Task 1.1', text)
            self.assertNotIn('5.0.0-dev10', text)
            self.assertIn('5.0.0', text)

    def test_new_metadata_description_is_in_both_guides(self):
        from test_release_package import EXPECTED_ENGLISH_DESCRIPTION, EXPECTED_ARABIC_DESCRIPTION
        for language, description in (('ar', EXPECTED_ARABIC_DESCRIPTION), ('en', EXPECTED_ENGLISH_DESCRIPTION)):
            self.assertIn(description, (ROOT / f'addon/doc/{language}/readme.md').read_text('utf8'))
