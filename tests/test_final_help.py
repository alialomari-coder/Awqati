"""Release help must cover live default commands in accessible HTML and Markdown."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FinalHelpTests(unittest.TestCase):
    def test_time_tools_are_inside_clock_in_matching_order(self):
        for language, labels in (
            ('ar', ('الساعة', 'أدوات الوقت الأربع', 'المنبهات', 'المؤقتات', 'ساعة الإيقاف', 'الساعة العالمية', 'التاريخ')),
            ('en', ('Clock', 'The four time tools', 'Alarms', 'Timers', 'Stopwatch', 'World clock', 'Date')),
        ):
            text = (ROOT / f'addon/doc/{language}/readme.md').read_text('utf8')
            headings = [('### ' if i in (0, 6) else '#### ' if i == 1 else '##### ') + label
                        for i, label in enumerate(labels)]
            positions = [text.index('\n' + heading + '\n') for heading in headings]
            self.assertEqual(sorted(positions), positions)
            shortcut_section = text[text.index('## اختصارات لوحة المفاتيح المعتمدة' if language == 'ar' else '## Approved keyboard shortcuts'):]
            positions = [shortcut_section.index('### ' + label + '\n') for label in labels[2:6]]
            self.assertEqual(sorted(positions), positions)

    def test_no_unassigned_section_or_internal_command_names_and_generated_docs_match(self):
        from tools.build_release_docs import build_arabic_markdown, markdown_to_html
        tree = ast.parse((ROOT / 'addon/globalPlugins/awqati/nvda_adapter/plugin.py').read_text('utf8'))
        names = [n.name[7:] for n in ast.walk(tree)
                 if isinstance(n, ast.FunctionDef) and n.name.startswith('script_')]
        self.assertEqual(
            build_arabic_markdown((ROOT / 'docs/دليل_أوقاتي_العربي_المعتمد.md').read_text('utf8')),
            (ROOT / 'addon/doc/ar/readme.md').read_text('utf8'),
        )
        for language, direction, title in (
            ('ar', 'rtl', 'دليل استخدام أوقاتي 5.0.0'),
            ('en', 'ltr', 'Awqati 5.0.0 user guide'),
        ):
            markdown = (ROOT / f'addon/doc/{language}/readme.md').read_text('utf8')
            html = (ROOT / f'addon/doc/{language}/readme.html').read_text('utf8')
            self.assertEqual(markdown_to_html(markdown, lang=language, direction=direction, title=title), html)
            for text in (markdown, html):
                self.assertNotIn('أوامر دون اختصار افتراضي', text)
                self.assertNotIn('Commands without a default shortcut', text)
                for name in names:
                    self.assertNotIn('`' + name + '`', text)
                    self.assertNotIn('<code>' + name + '</code>', text)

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
