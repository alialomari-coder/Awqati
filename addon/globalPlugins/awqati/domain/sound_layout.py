"""Language-neutral sound identities and scopes. No filesystem or NVDA I/O.

Extend CONTEXTS to introduce a future stage; no new alert is implied by a path.
Only these current contexts may be persisted. Legacy references are read only
by the repository transition, never by the resolver or directory enumerator.
"""
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
import re

LAYOUT_VERSION = 2
EXTENSIONS = frozenset({".wav", ".mp3"})
PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")
STAGES = ("before_adhan", "adhan", "before_iqama", "iqama")
EVENTS = ("sunrise", "midnight", "last_third")
DHIKR = ("subhanAllah", "alhamduLillah", "laIlahaIllaAllah", "allahuAkbar",
         "laHawlaWaLaQuwwata", "astaghfiruAllah", "salatAlaAlNabi", "udhkurAllah", "laTansaDhikrAllah")


class SoundSource(Enum):
    NONE = "none"
    USER = "user"
    BUNDLED = "bundled"


@dataclass(frozen=True)
class SoundContext:
    identity: str
    directory: str
    shared: tuple[str, ...] = ("shared/alerts",)
    resources: tuple[str, ...] = ()
    max_seconds: int | None = None

    @property
    def directories(self):
        return (self.directory, *self.shared)


_contexts = {}
def _add(identity, directory, **options):
    # A fresh namespace prevents automatic discovery of any earlier personal
    # library. Imports are deliberately classified for this event only.
    options['shared'] = ()
    _contexts[identity] = SoundContext(identity, 'v2/' + directory, **options)

for prayer in PRAYERS:
    for stage in STAGES:
        _add(f"prayer.{prayer}.{stage}", f"prayers/{prayer}/{stage}",
             shared=("shared/adhan", "shared/alerts") if stage == "adhan" else ("shared/alerts",))
for event in EVENTS:
    for stage in ("before", "at_time", "after"):
        _add(f"event.{event}.{stage}", f"events/{event}/{stage}")
_add("time.clock", "time/clock", resources=("clock.chime",))
_add("time.countdown", "time/countdown", resources=("countdown.finished",), max_seconds=30)
_add("personal.alarms", "personal/alarms", resources=("alarm.ring",))
for name in ("morning", "evening", "friday_hour", "daily_wird"):
    _add(f"reminder.{name}", f"reminders/{name}", shared=("shared/adhkar", "shared/alerts"))
for name in DHIKR:
    _add(f"reminder.recurring.{name}", f"reminders/recurring/{name}", shared=("shared/adhkar", "shared/alerts"))
CONTEXTS = MappingProxyType(_contexts)
DIRECTORIES = frozenset(d for c in CONTEXTS.values() for d in c.directories)


@dataclass(frozen=True)
class BundledResource:
    identity: str
    provisional_path: str | None
    english: str
    arabic: str
    languages: tuple[str, ...] = ("ar", "en")

    def label(self, language="en"):
        return self.arabic if language.replace("-", "_").split("_")[0].lower() == "ar" else self.english


_resources = []
for service, folder, actions in (
    ("stopwatch", "stopwatch", (("start", "Stopwatch start", "بدء ساعة الإيقاف"), ("pause", "Stopwatch pause", "إيقاف ساعة الإيقاف مؤقتًا"),
     ("resume", "Stopwatch resume", "استئناف ساعة الإيقاف"), ("lap", "Record lap", "تسجيل لفة"), ("reset", "Reset stopwatch", "تصفير ساعة الإيقاف"))),
    ("countdown", "timers", (("start", "Countdown start", "بدء العد التنازلي"), ("pause", "Countdown pause", "إيقاف العد التنازلي مؤقتًا"),
     ("resume", "Countdown resume", "استئناف العد التنازلي"), ("restart", "Countdown restart", "إعادة بدء العد التنازلي"),
     ("cancel", "Countdown cancel", "إلغاء العد التنازلي"), ("tick", "Clock tick", "دقة الساعة الأولى"), ("tock", "Clock tock", "دقة الساعة الثانية"))),
):
    for action, english, arabic in actions:
        _resources.append(BundledResource(f"{service}.{action}", f"sounds/{folder}/{action}.wav", english, arabic))
from .official_sounds import RECORDINGS, DEFAULTS
RECORDING_METADATA = MappingProxyType({r['id']: r for r in RECORDINGS})
for recording in RECORDINGS:
    _resources.append(BundledResource(recording['id'], 'sounds/official/' + recording['path'],
        recording['english'], recording['arabic'], tuple(recording['languages'])))
RESOURCES = MappingProxyType({r.identity: r for r in _resources})
for identity, scope in tuple(_contexts.items()):
    from dataclasses import replace
    _contexts[identity] = replace(scope, resources=tuple(r['id'] for r in RECORDINGS if identity in r['contexts']))


def language_code(language):
    return 'ar' if (language or 'en').replace('-', '_').split('_')[0].lower() == 'ar' else 'en'


def user_directories(scope, language=None):
    """Only localized, event-specific imports made through the new interface."""
    scope = context(scope)
    languages = (language_code(language),) if language else ('ar', 'en')
    return tuple(d + '/' + lang for d in scope.directories for lang in languages)


def context(identity):
    if isinstance(identity, SoundContext):
        identity = identity.identity
    try:
        return CONTEXTS[identity]
    except (KeyError, TypeError) as error:
        raise ValueError("unknown sound context") from error


def valid_filename(name):
    if not isinstance(name, str) or not name or name.endswith((" ", ".")):
        return False
    if any(ord(c) < 32 or c in '<>:"/\\|?*' for c in name):
        return False
    return not re.match(r"^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)", name, re.I)


def validate_reference(value, identity=None):
    """Return the source kind, rejecting unknown contexts, roots and resources."""
    scope = context(identity) if identity is not None else None
    if value is None:
        return SoundSource.NONE
    if not isinstance(value, str):
        raise ValueError("invalid sound reference")
    if value.startswith("builtin:"):
        key = value[len("builtin:"):]
        if key not in RESOURCES or (scope is not None and key not in scope.resources):
            raise ValueError("resource outside sound context")
        return SoundSource.BUNDLED
    parts = value.split("/")  # Do not normalize away empty or '.' components.
    if len(parts) < 3 or parts[0] != "sounds" or not all(valid_filename(p) and p not in (".", "..") for p in parts):
        raise ValueError("unsafe sound reference")
    directory = "/".join(parts[1:-1])
    allowed = user_directories(scope) if scope else {d+'/'+lang for d in DIRECTORIES for lang in ('ar','en')}
    if directory not in allowed or ("." + parts[-1].rsplit(".", 1)[-1]).lower() not in EXTENSIONS:
        raise ValueError("sound outside allowed scope or unsupported format")
    return SoundSource.USER


def loaded_reference(value, identity=None):
    """Retire only an invalid/old audio selection; never read, copy or delete it."""
    try:
        validate_reference(value, identity)
    except ValueError:
        return None
    return value


def settings_context(path):
    parts = path.split(".")
    if parts[:2] == ["prayer", "events"] and len(parts) >= 4:
        name = {"lastThird": "last_third"}.get(parts[2], parts[2])
        stage = ".".join(parts[3:]).removesuffix(".sound")
        if name in PRAYERS:
            stage = {"preAlert": "before_adhan", "atTimeAlert": "adhan", "iqama.alert": "before_iqama", "iqama.atTimeAlert": "iqama"}.get(stage)
            return f"prayer.{name}.{stage}"
        stage = {"preAlert": "before", "atTimeAlert": "at_time", "postAlert": "after"}.get(stage)
        return f"event.{name}.{stage}"
    if parts[0] == "clock":
        return "time.clock"
    if parts[0] == "adhkar":
        if parts[1] == "recurring":
            return "reminder.recurring." + parts[3]
        return "reminder." + {"fridayHour": "friday_hour", "dailyWird": "daily_wird"}.get(parts[1], parts[1])
    raise ValueError("unknown settings sound output")


def event_context(event):
    kind = event.event_type.value
    if kind in ("clock", "countdown", "personalAlarm"):
        return {"clock": "time.clock", "countdown": "time.countdown", "personalAlarm": "personal.alarms"}[kind]
    if kind in ("morningAdhkar", "eveningAdhkar", "fridayHour", "dailyWird"):
        return "reminder." + {"morningAdhkar": "morning", "eveningAdhkar": "evening", "fridayHour": "friday_hour", "dailyWird": "daily_wird"}[kind]
    if kind == "recurringDhikr":
        return "reminder.recurring." + event.metadata.get("dhikr_id", "")
    name = event.metadata.get("event_name", kind)
    name = {"lastThird": "last_third"}.get(name, name)
    if name in PRAYERS:
        return f"prayer.{name}." + {"prayerPreAlert": "before_adhan", "prayerTime": "adhan", "iqamaPreAlert": "before_iqama", "iqamaTime": "iqama"}.get(kind, "invalid")
    return f"event.{name}." + {"prayerPreAlert": "before", "prayerPostAlert": "after"}.get(kind, "at_time")
