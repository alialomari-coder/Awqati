"""Actual HTTPS check at public test coordinates, plus a controlled network failure.

This verifies the retained weather service; it is not a real popup-menu test.
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import sys
from urllib.error import URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'addon/globalPlugins'))
from awqati.domain import Location
from awqati.domain.weather import WeatherSettings
from awqati.application.weather_service import WeatherService
from awqati.application.weather_formatters import WeatherFormatter
from awqati.infrastructure.weather_provider import OpenMeteoProvider
from awqati.infrastructure.timezone_provider import BundledTimezoneProvider


def main():
    out = ROOT / 'docs/weather_menu_fallback'
    out.mkdir(exist_ok=True)
    zones = BundledTimezoneProvider()
    provider = OpenMeteoProvider(zones)
    events = []
    service = WeatherService(provider, lambda fn, *args: fn(*args), launch=lambda work: work())
    location = Location('public-test', 'Riyadh public test', 24.7136, 46.6753, 'Asia/Riyadh')
    service.configure(WeatherSettings(enabled=True), location)
    result = dict(time=datetime.now(timezone.utc).isoformat(), location='Public Riyadh coordinates; no personal settings read',
        realHTTPSAttempted=True, actualSystemPopupTested=False, uiBlocker='Higher Windows integrity than Computer Use helper')
    service.request('current', lambda *args: events.append(args), lambda: events.append('wait'), True)
    response = events[-1]
    result.update(realHTTPSFetchSucceeded=response[0] is not None and response[1] is None,
        responseError=response[1], waitBeforeResult=events[0] == 'wait')
    if response[0] is not None:
        data = response[0]
        result['observationTime'] = data.current.time.isoformat() if data.current else None
        for language in ('ar', 'en'):
            formatter = WeatherFormatter(service.settings, language, zones.get_timezone(location.timezone_id), datetime.now(timezone.utc))
            reports = [formatter.format(data, kind, location.name, copyable=True) for kind in ('current', 'today', 'future')]
            (out / ('live-reports-' + language + '.txt')).write_text('\n\n'.join(reports), 'utf8')
    # Fresh independent service, preserving the real-fetch cache when available.
    def offline(*args, **kwargs): raise URLError('Controlled connection failure')
    failed = WeatherService(OpenMeteoProvider(zones, offline), lambda fn, *args: fn(*args), launch=lambda work: work())
    failed.configure(service.settings, location)
    failed.cache = service.cache
    errors = []
    failed.request('current', lambda *args: errors.append(args), lambda: errors.append('wait'), True)
    result['controlledNetworkFailure'] = dict(waitBeforeResult=errors[0] == 'wait',
        error=errors[-1][1], noOldDataReturned=errors[-1][0] is None)
    assert errors[0] == 'wait' and errors[-1] == (None, 'network', False)
    (out / 'connection.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), 'utf8')
    print(json.dumps(result, ensure_ascii=True))


if __name__ == '__main__': main()
