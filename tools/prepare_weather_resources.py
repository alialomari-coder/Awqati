"""Compile source translations only; never builds an installable release."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / ".build-deps")]
from babel.messages.pofile import read_po, write_po
from babel.messages.mofile import write_mo
from tools.build_translations import extract_catalog

def main():
    path = ROOT / "addon/locale/ar/LC_MESSAGES/nvda.po"
    with path.open("rb") as stream: catalog = read_po(stream, locale="ar")
    messages = {
        "Weather": "الطقس",
        "Press once to announce the current weather, twice to announce today's weather forecast, or three times to announce the weather forecast for the coming days.": "بالضغط عليه مرة واحدة يعلن عن حالة الطقس الحالية، وبالضغط عليه مرتين يعلن عن توقعات الطقس لليوم، وبالضغط عليه ثلاث مرات يعلن عن توقعات الطقس للأيام القادمة.",
        "Open the last selected weather report as text.": "فتح آخر تقرير طقس تم اختياره في نافذة نصية.",
    }
    for source, target in messages.items(): catalog.add(source, target)
    missing = [m.id for m in extract_catalog() if m.id and (m.id not in catalog or not catalog[m.id].string)]
    if missing: raise ValueError(missing)
    with path.open("wb") as stream: write_po(stream, catalog, sort_output=True)
    with path.with_suffix(".mo").open("wb") as stream: write_mo(stream, catalog)
    print("Compiled source Arabic catalog; stable package untouched")

if __name__ == "__main__": main()
