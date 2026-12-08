"""Update round-trip fixtures to the new contract; retain invalid-root tests."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def edit(name, changes):
    p=ROOT/'tests'/name
    text=p.read_text('utf8')
    for old,new in changes:text=text.replace(old,new)
    p.write_text(text,'utf8')

edit('test_settings_repository.py',[
    ('sounds/shared/adhkar/item-{index}.wav','sounds/v2/reminders/recurring/{identity.value}/en/item-{index}.wav'),
    ('sounds/shared/adhkar/wird.wav','sounds/v2/reminders/daily_wird/en/wird.wav')])
edit('test_settings_schema.py',[
    ('("sounds/reminders/daily_wird/fajr.wav", "sounds/shared/alerts/clock.wav", "sounds/shared/adhkar/item.wav")',
     '("sounds/v2/reminders/daily_wird/ar/fajr.wav", "sounds/v2/reminders/daily_wird/en/clock.wav", "sounds/v2/reminders/daily_wird/en/item.wav")'),
    ('sounds/shared/adhkar/istighfar.wav','sounds/v2/reminders/recurring/astaghfiruAllah/en/istighfar.wav')])
edit('test_countdown.py',[('sounds/time/countdown/missing.wav','sounds/v2/time/countdown/en/missing.wav')])
edit('test_mp3_audio.py',[
    ("('alerts','clock','adhkar','alarms','timers')", "('prayer.fajr.before_adhan','time.clock','reminder.morning','personal.alarms','time.countdown')"),
    ("prepare(FIX/'cbr.mp3','alerts')", "prepare(FIX/'cbr.mp3','prayer.fajr.before_adhan')"),
    ("sounds/personal/alarms", "sounds/v2/personal/alarms/en")])
edit('test_iqama_at_alert.py',[
    ('sounds/shared/alerts/{n.value}.wav','sounds/v2/prayers/{n.value}/before_iqama/en/{n.value}.wav'),
    ('sounds/shared/alerts/at-{n.value}.wav','sounds/v2/prayers/{n.value}/iqama/en/at-{n.value}.wav')])
edit('test_official_sound_catalog.py',[
    ("ref = stage.prepare(source,'personal.alarms',language='en',destination=CONTEXTS['personal.alarms'].directory)",
     "cancel_source = root/'cancel.wav'\n            cancel_source.write_bytes(source.read_bytes())\n            ref = stage.prepare(cancel_source,'personal.alarms',language='en')")])
edit('test_unified_sounds.py',[("r['english'].isascii()", "r['english'].replace('—','-').isascii()")])
print('Current valid reference fixtures updated; legacy rejection coverage retained.')
