"""Build and verify a documentation-only revision of the reviewed 8.2.3 candidate."""
from pathlib import Path
import hashlib
import copy
import json
import shutil
import sys
import zipfile
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.build_release_docs import main as build_docs, markdown_to_html

BASE = ROOT / 'delivery-local/8.2.3-updated-candidate/awqati-8.2.3.nvda-addon'
EXPECTED_BASE = '13da8fa56b60e04293838a6e43d45a2e2b48b09a82b89d579006c57342bb25d5'
OUT = ROOT / 'delivery-local/8.2.3-help-menu-candidate'
AR = '''### الوصول إلى خدمات أوقاتي من القائمة

تتوفر قائمة «أوقاتي» ضمن قائمة «أدوات» في قارئ الشاشة NVDA، وتتيح الوصول المباشر إلى عدد من خدمات الإضافة دون الحاجة إلى فتح الإعدادات أو استخدام اختصارات لوحة المفاتيح. وتشمل هذه الخدمات: مواقيت اليوم، وأدوات الساعة، ومحوّل التاريخ، ومعلومات اليوم، وحدث في مثل هذا اليوم، وتقارير الطقس.

للوصول إليها، افتح قائمة NVDA بالضغط على NVDA+N، ثم اختر «أدوات»، ومنها «أوقاتي». ويمكنك التنقل بين عناصر القائمة باستخدام مفاتيح الأسهم، والضغط على Enter لتشغيل الخدمة المطلوبة.

'''
EN = '''### Accessing Awqati services from the menu

The Awqati menu is available under the Tools menu in the NVDA screen reader. It provides direct access to several add-on services without having to open the settings or use keyboard shortcuts. These services include today's prayer times, Clock Tools, the date converter, daily information, On This Day, and weather reports.

To access these services, open the NVDA menu by pressing NVDA+N, choose Tools, and then Awqati. Use the arrow keys to navigate the menu items and press Enter to launch the service you want.

'''
SPECS = (
    ('ar', 'دليل_أوقاتي_العربي_المعتمد.md', '## **حفظ الإعدادات وتطبيق التغييرات**', AR, 'rtl', 'دليل استخدام أوقاتي 8.2.3'),
    ('en', 'awqati_user_guide_en.md', '## Saving settings and applying changes', EN, 'ltr', 'Awqati 8.2.3 user guide'),
)


class Blocks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items, self.current, self.parts = [], None, []
    def handle_starttag(self, tag, attrs):
        if tag in ('h1', 'h2', 'h3', 'p', 'li'):
            assert self.current is None
            self.current, self.parts = tag, []
    def handle_data(self, data):
        if self.current:
            self.parts.append(data)
    def handle_endtag(self, tag):
        if tag == self.current:
            self.items.append((tag, ''.join(self.parts)))
            self.current = None


def main():
    assert hashlib.sha256(BASE.read_bytes()).hexdigest() == EXPECTED_BASE
    OUT.mkdir(parents=True, exist_ok=True)
    protected = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in (ROOT / 'addon').rglob('*') if p.is_file() and 'doc' not in p.relative_to(ROOT / 'addon').parts}
    changed = {f'doc/{lang}/readme.{ext}' for lang in ('ar', 'en') for ext in ('md', 'html')}
    with zipfile.ZipFile(BASE) as base:
        menu = base.read('globalPlugins/awqati/nvda_adapter/clock_tools_menu.py').decode('utf8')
        assert 'self.append(self.menu, "qibla"' not in menu
        for lang, filename, anchor, insertion, direction, title in SPECS:
            source = ROOT / 'docs' / filename
            before = source.read_text('utf-8-sig')
            if insertion in before:
                assert before.count(insertion) == 1
                before = before.replace(insertion, '', 1)
            assert before.encode('utf8') == base.read(f'doc/{lang}/readme.md')
            assert before.count(anchor) == 1 and insertion.splitlines()[0] not in before
            (OUT / ('before-' + lang + '.md')).write_text(before, 'utf8', newline='\n')
            source.write_text(before.replace(anchor, insertion + anchor, 1), 'utf8', newline='\n')
        assert build_docs() == 0
        for lang, filename, anchor, insertion, direction, title in SPECS:
            md = (ROOT / 'docs' / filename).read_text('utf8')
            assert md == (ROOT / f'addon/doc/{lang}/readme.md').read_text('utf8')
            assert md.count(insertion) == 1
            assert md.replace(insertion, '', 1).encode('utf8') == base.read(f'doc/{lang}/readme.md')
            html = (ROOT / f'addon/doc/{lang}/readme.html').read_text('utf8')
            assert html == markdown_to_html(md, lang=lang, direction=direction, title=title)
            old, new, added = Blocks(), Blocks(), Blocks()
            old.feed(base.read(f'doc/{lang}/readme.html').decode('utf8'))
            new.feed(html)
            added.feed(markdown_to_html(insertion, lang=lang, direction=direction, title=title))
            assert len(added.items) == 3 and added.items[0][0] == 'h3'
            i = new.items.index(added.items[0])
            assert new.items[i:i+3] == added.items
            assert new.items[:i] + new.items[i+3:] == old.items
            assert new.items[i-2][0] == 'h2' and new.items[i-1][0] == 'p'
            assert new.items[i+3][0] == 'h2'
            for block in added.items:
                assert new.items.count(block) == 1
        package = OUT / BASE.name
        with zipfile.ZipFile(package, 'w') as archive:
            for entry in base.infolist():
                archive.writestr(copy.copy(entry), (ROOT / 'addon' / entry.filename).read_bytes() if entry.filename in changed else base.read(entry))
        with zipfile.ZipFile(package) as archive:
            assert archive.testzip() is None
            assert archive.namelist() == base.namelist()
            actual = [n for n in archive.namelist() if archive.read(n) != base.read(n)]
            assert set(actual) == changed
            for n in archive.namelist():
                assert not n.startswith('/') and '..' not in Path(n).parts
                if n.endswith('.py'):
                    compile(archive.read(n), n, 'exec')
            assert archive.read('manifest.ini') == base.read('manifest.ini')
            assert 'version = 8.2.3' in archive.read('manifest.ini').decode('utf8')
    assert all(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() == digest for p, digest in protected.items())
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    (OUT / (package.name + '.sha256')).write_text(digest + '  ' + package.name + '\n', 'utf8')
    result = dict(passed=True, baseline=str(BASE), baselineSHA256=EXPECTED_BASE,
                  package=str(package), sha256=digest, bytes=package.stat().st_size,
                  entries=len(archive.namelist()), changedEntries=actual, unchangedEntries=len(archive.namelist())-4,
                  exactInsertion=True, bilingualSourcesMatch=True, htmlBlocksPreserved=True,
                  noDuplicateInsertion=True, zipCRC=True, runtimeByteIdentical=True,
                  protectedSourceFiles=len(protected), installed=False, published=False,
                  liveNVDAHelpTestPerformed=False)
    (OUT / 'verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    report = f'''أوقاتي 8.2.3 — تحديث توثيقي محدود، 22 نوفمبر 2026 بتوقيت الرياض
الحالة: حزمة مرشحة تنتظر الاعتماد النهائي. لم تُثبّت ولم تُنشر.
الأساس: آخر مرشح محدث بعد الاختبار البشري، المحذوف منه عنصر عرض اتجاه القبلة.
بصمة الأساس: {EXPECTED_BASE}
بصمة SHA-256 الجديدة: {digest}
الحجم: {package.stat().st_size} بايت.

التعديل: إضافة النص العربي المقدم حرفيًا مع عنوان من المستوى الثالث، وترجمته المهنية إلى الإنجليزية، بعد فقرة الأوامر متعددة الضغطات وقبل حفظ الإعدادات وتطبيق التغييرات مباشرة.
ملفات المصدر المعدلة: docs/دليل_أوقاتي_العربي_المعتمد.md وdocs/awqati_user_guide_en.md.
ملفات الحزمة المعدلة فقط: doc/ar/readme.md وdoc/ar/readme.html وdoc/en/readme.md وdoc/en/readme.html.
نجح فحص تطابق المصدر وMarkdown وHTML، والموضع الصحيح، وورود النص مرة واحدة في كل دليل، وحفظ جميع كتل المساعدة السابقة وترتيبها.
نجح فحص CRC للأرشيف، وتطابق أسماء الملفات وعددها ({result['entries']})، وتجميع ملفات Python الموجودة داخله دون تشغيلها.
بقيت الملفات الأخرى وعددها {result['unchangedEntries']} مطابقة بايتًا للأساس، بما فيها الشيفرة والاختصارات والإعدادات والبيانات والترجمة وmanifest.ini. بقي الإصدار 8.2.3.
حُفظ المرشح السابق محليًا؛ الحزمة الجديدة موجودة في مجلد تسليم مستقل.
حدود الاختبار: تحقق آلي لبنية HTML ومحتواه، دون اختبار قراءة فعلي داخل NVDA أو تثبيت الإضافة.
للمراجعة دون تثبيت: افتح addon/doc/ar/readme.html أو addon/doc/en/readme.html في المتصفح، واستخدم H للوصول إلى العنوان الجديد؛ تليه فقرتان ثم عنوان حفظ الإعدادات وتطبيق التغييرات.
لإعادة الفحص من مجلد المشروع: development_baseline\\python-test-runner\\python.exe tools/verify_help_menu_candidate.py
'''
    (OUT / 'AWQATI_8.2.3_HELP_MENU_REPORT_AR.txt').write_text(report, 'utf8')
    shutil.copyfile(package, ROOT / 'dist' / package.name)
    shutil.copyfile(OUT / (package.name + '.sha256'), ROOT / 'dist' / (package.name + '.sha256'))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
