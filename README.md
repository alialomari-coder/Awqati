# Awqati

The development build **5.0.0-dev17** separates stopwatch actions from immediate
multi-press queries, moves alarm snooze to NVDA+Shift+F8, and opens local prayer
times with NVDA+Alt+P while NVDA+Shift+P only verifies online after consent.
World-clock speech relies on NVDA's normal interruption. Existing sounds and
stored data are preserved. See `docs/multi_press_implementation_followup_ar.md`
and `docs/shortcut_map_dev17_ar.md` for the complete map, verification and limits.
Owner acceptance of the new gestures and audible response remains open.

Build **5.0.0-dev15** activates the signed World clock data
channel on the independent `world-clock-data` branch of the official Awqati
repository. Updates include actual IANA rules, verified and atomically activated
without restarting NVDA. Automatic weekly checks default to enabled; manual
checks remain available. See `docs/world_clock_update.md` for results and channel
maintenance. Owner accepted dev14 navigation and custom names; update acceptance
remains open.

Build **5.0.0-dev14** fixes World clock keyboard navigation and
adds language-specific city/country display names through the Edit name context
command. It replaces the missing wx.WXK_APPS constant proven in the owner's NVDA
log, and serves cached row text to Windows accessibility. The owner accepted
navigation and custom names; see `docs/world_clock_followup.md` for that correction.

The World clock is the fourth
Clock time tool, with bilingual city search, persistent ordering and the native
NVDA+Ctrl+F12 three-press query. It fixes the native Timers list name.
The reviewed catalog contains 1211 cities and geographical representatives,
248 country/territory codes and 303 timezone keys, using IANA 2026f.
Signed manual and automatic data updates use the published data-only channel.
Live owner acceptance of the new update behavior remains pending.
Version 4.0.0 is still the published stable release. See
`docs/world_clock_source_review.md` for sources, limitations and test steps.

Awqati is an accessible add-on for the NVDA screen reader. It provides offline prayer times, Zawali and Ghurubi clocks, five calendars, Qibla direction, daily astronomical and Arabian-calendar information, and configurable alerts for prayer times, the clock, adhkar, and the daily Wird.

The supported user-interface and documentation languages for version 4.0.0 are Arabic and English. The interface is designed for full keyboard use with NVDA, including right-to-left Arabic and left-to-right English layouts.

## Requirements

- NVDA 2026.1.0 or later.
- Latest stable version tested: NVDA 2026.2.0.
- Windows supported by the corresponding NVDA release.

Core calculations and bundled data work without an Internet connection. Online prayer-time verification and data-update checks are optional and run only after an explicit user action.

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

The local 5.0.0-dev9 build adds an independent stopwatch with laps, copying,
native accessible controls and confirmation previews. See
`docs/stopwatch_closure.md` for the accepted stopwatch and its new NVDA+Ctrl+J opening gesture. Task 2.1 is closed by owner acceptance; unperformed independent live tests remain documented.
Personal alarm task 1.1 is closed following owner acceptance. No countdown timers
or official 5.0 release are included in this task.

## License

Awqati is licensed under GNU GPL-2.0-or-later. See `COPYING.txt` for the complete GNU GPL version 2 text and `DATA_SOURCES.md` for third-party data notices.
