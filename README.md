# Awqati

Development review build **5.0.0-dev19**, based on the owner-approved dev18 behavior and shortcuts. Version 4.0.0 remains the published stable release. This build updates bilingual help and metadata and asks for an explicit prayer calculation method when a custom location has no country. Default shortcuts are unchanged. See docs/final_5_review_ar.md for current verification results and limitations.

Awqati provides prayer times, along with sunrise, midnight and the start of the last third of the night; a clock with Zawali and Ghurubi time; and five calendars: Gregorian, Lunar Hijri and three Solar Hijri calendars. It also provides daily astronomical information and information from the traditional Arabian calendar, including Talaa periods, seasons and the Suhail year.

The add-on offers reminders for daily Wird and adhkar, information about the Qibla direction, quiet hours, and control over prayer-time alerts and alerts before and after those times.

It includes four time management tools: alarms, a stopwatch, countdown timers and a world clock, with dedicated keyboard shortcuts for controlling them and checking their status.

The add-on supports Arabic and English.

## Requirements

- NVDA 2026.1.0 or later, on Windows supported by NVDA.
- Arabic and English interfaces and help; full keyboard navigation.
- Core calculations and bundled data work offline. Online prayer verification and general data updates run on request. World clock has a separate signed data channel with weekly automatic checks enabled by default and an option to disable them.

## Documentation

- Arabic user guide: `addon/doc/ar/readme.md`
- English user guide: `addon/doc/en/readme.md`
- Data sources and attribution: `DATA_SOURCES.md`
- Developer guide: `DEVELOPMENT_GUIDE.md`

## Building and testing

Use Python 3.10 or later. Install the pinned build-only dependencies into `.build-deps`, then run the unified project gate:

```powershell
python -m pip install --requirement requirements-build.txt --target .build-deps
python tools/build_release_docs.py
python tools/run_checks.py
```

The package is written to `dist/`. Build dependencies and generated `build/` and `dist/` files are not bundled as source.

## Project links

- Source and project home: https://github.com/alialomari-coder/Awqati
- Manual data-update repository: https://github.com/alialomari-coder/awqati-data

The data repository is used only for optional manual data updates; it is not the add-on's source repository or homepage.

## License

Awqati is licensed under GNU GPL-2.0-or-later. See COPYING.txt and DATA_SOURCES.md for licensing and attribution.
