"""Apply the bounded 8.0.1 weather presentation correction (one-time tool)."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/weather_801'
OUT.mkdir(exist_ok=True)
baseline = OUT / 'before.json'
if not baseline.exists():
    baseline.write_text(json.dumps({p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ('addon', 'dist', 'backups') for p in (ROOT / folder).rglob('*')
        if p.is_file() and '__pycache__' not in p.parts}, indent=2), 'utf-8')

def edit(name, old, new):
    p = ROOT / name
    s = p.read_text('utf-8')
    assert old in s, (name, old[:80])
    p.write_text(s.replace(old, new), 'utf-8')

D = 'addon/globalPlugins/awqati/'
edit(D+'domain/weather.py', '"apparent_temperature", "wind_speed_10m", "wind_direction_10m"}', '"is_day", "wind_speed_10m", "wind_direction_10m"}')
edit(D+'domain/weather.py', 'BASE_HOURLY = {', 'BASE_HOURLY = {"is_day", ')
edit(D+'domain/weather.py', 'CURRENT_OPTIONS = {', 'CURRENT_OPTIONS = {\n    "apparent_temperature": True,')
edit(D+'domain/weather.py', 'def description(code, arabic=False):\n', '''def description(code, arabic=False, is_day=None):
    # Missing daylight metadata and daily aggregates retain neutral descriptions.
    if is_day == 1 and code in (0, 1):
        return (("مشمس", "sunny") if code == 0 else ("مشمس غالبًا", "mainly sunny"))[0 if arabic else 1]
''')
edit(D+'infrastructure/weather_provider.py', 'if key in ("weather_code",)', 'if key == "is_day" and value not in (0, 1): return None\n    if key in ("weather_code",)')
edit(D+'infrastructure/weather_provider.py', 'def _unit(key):\n', 'def _unit(key):\n    if key == "is_day": return ("",)\n')
edit(D+'infrastructure/settings_repository.py', '\tweather = WeatherSettings(**', '''\t# 8.0.0 schema-2 files lack only this new optional choice. Do not rewrite on read.
\tweather_data = dict(weather_data)
\tif isinstance(weather_data.get("current"), dict):
\t\tweather_data["current"] = dict(weather_data["current"])
\t\tweather_data["current"].setdefault("apparent_temperature", True)
\tweather = WeatherSettings(**''')
edit(D+'nvda_adapter/weather_settings.py', 'LABELS = {', 'LABELS = {\n    "apparent_temperature": ("درجة الحرارة المحسوسة", "Feels-like temperature"),')
edit(D+'nvda_adapter/weather_settings.py', 'تضمين ملخص الطقس في النبذة اليومية', 'تضمين أحوال الطقس في معلومات اليوم')
edit(D+'nvda_adapter/weather_settings.py', 'Include weather summary in daily synopsis', 'Include weather conditions in daily information')
edit(D+'nvda_adapter/settings_sections.py', '\tSettingsSection.ADHKAR,\n\tSettingsSection.WEATHER,', '\tSettingsSection.WEATHER,\n\tSettingsSection.ADHKAR,')
