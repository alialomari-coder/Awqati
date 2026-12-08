"""Import the final approved archive byte-for-byte, preserving the first 101 IDs."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'addon/globalPlugins/awqati'
OUT = ROOT / 'delivery-local/sound-unified'
ARCHIVE = ROOT / 'data_sources/Sound-Library-final.zip'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    previous = json.loads((ROOT/'docs/official_sound_library_task1/sound_catalog.json').read_text('utf8'))
    old = {r['path']: r for r in previous['recordings']}
    translations = {
        'أذان مختار': 'Selected Adhan', 'المسجد الحرام': 'Al-Masjid al-Haram',
        'المسجد النبوي': 'Al-Masjid an-Nabawi', 'المسجد الأقصى': 'Al-Masjid al-Aqsa',
        'عبد الباسط عبد الصمد': 'Abd al-Basit Abd as-Samad',
        'عبد العزيز بن ماجد': 'Abd al-Aziz bin Majid', 'علي ملا': 'Ali Mulla',
        'محمد خليل القارئ': 'Muhammad Khalil al-Qari',
        'محمد صديق المنشاوي': 'Muhammad Siddiq al-Minshawi',
        'ناصر القطامي': 'Nasir al-Qatami', 'هاشم السقاف': 'Hashim as-Saqqaf',
        'فاروق حضراوي': 'Faruq Hadrawi', 'مسجد الحصري': 'Al-Husary Mosque',
        'ياسر الدوسري': 'Yasir ad-Dawsari', 'صياح الديك': 'Rooster crow',
        'اقتراب الغروب': 'Sunset approaching', 'سقسقة العصافير': 'Birdsong',
    }
    prayers = ('fajr','dhuhr','asr','maghrib','isha')
    recordings = []
    added = []
    defaults = {}
    for r in previous['recordings']:
        for context in r['contexts']:
            for lang in r['languages']:
                defaults.setdefault(context, {}).setdefault(lang, r['id'])
    with zipfile.ZipFile(ARCHIVE) as archive:
        assert archive.testzip() is None
        files = [n for n in archive.namelist() if not n.endswith('/')]
        assert len(files) == 121 and len(set(files)) == 121
        for name in sorted(files):
            p = PurePosixPath(name)
            assert not p.is_absolute() and '..' not in p.parts and p.parts[0] == 'Sound-Library'
            relative = p.relative_to('Sound-Library').as_posix()
            assert p.suffix.lower() == '.mp3'
            data = archive.read(name)
            digest = hashlib.sha256(data).hexdigest()
            if relative in old:
                row = dict(old[relative])
                assert digest == row['sha256'], ('Changed original', relative)
                assert (BASE/'sounds/official'/relative).read_bytes() == data
                row['category'] = ('prayer_time_alert' if any(c.endswith('.adhan') for c in row['contexts'])
                    else 'iqama_time_alert' if any(c.endswith('.iqama') for c in row['contexts']) else 'event_alert')
                row['order'] = 1000 + int(row['id'].split('.')[1])
            else:
                folder = str(PurePosixPath(relative).parent)
                ar = p.stem.strip().replace('عبدالعزيز', 'عبد العزيز')
                en = translations[ar]
                if folder == 'Shared Prayer Sounds/At Prayer Time':
                    category = 'adhan'
                    contexts = [f'prayer.{prayer}.adhan' for prayer in prayers if prayer != 'fajr']
                    group = ['المسجد الحرام','المسجد النبوي','المسجد الأقصى']
                    order = group.index(ar) if ar in group else 10 + sorted(translations).index(ar)
                elif folder == 'Prayers/Fajr/Fajr Adhan':
                    category, contexts, order = 'fajr_adhan', ['prayer.fajr.adhan'], 10 + sorted(translations).index(ar)
                elif folder == 'Shared Prayer Sounds/At Iqamah':
                    category, contexts, order = 'iqama', [f'prayer.{prayer}.iqama' for prayer in prayers], 10 + sorted(translations).index(ar)
                else:
                    category = 'effect'
                    contexts = [{
                        'Prayers/Fajr/Before Adhan':'prayer.fajr.before_adhan',
                        'Prayers/Maghrib/Before Adhan':'prayer.maghrib.before_adhan',
                        'Time Events/Sunrise/At Sunrise':'event.sunrise.at_time',
                    }[folder]]
                    order = 20
                row = dict(id=f'official.{102+len(added):03d}', path=relative, contexts=contexts,
                    languages=['ar','en'], arabic=ar, english=en, format='mp3', sha256=digest,
                    category=category, order=order)
                added.append(row)
            recordings.append(row)
            target = BASE/'sounds/official'/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(data)
            assert target.read_bytes() == data
    assert len(added) == 20 and set(old) <= {r['path'] for r in recordings}
    folders = previous['folders']
    for folder in folders:
        folder['empty'] = not any(r['path'].startswith(folder['path']+'/') for r in recordings)
    catalog = dict(schemaVersion=2, archiveSHA256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
        folders=folders, defaults=defaults, recordings=recordings)
    (BASE/'data/sound_catalog.json').write_text(json.dumps(catalog, ensure_ascii=False, indent=2)+'\n','utf8')
    (BASE/'domain/official_sounds.py').write_text(
        '"""Generated from the final verified sound catalog; see tools/unify_sound_library.py."""\n'
        +'DEFAULTS = '+repr(defaults)+'\nRECORDINGS = '+repr(tuple(recordings))+'\n', 'utf8')
    inventory = [dict(path=p.relative_to(BASE).as_posix(), sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        for p in (BASE/'sounds').rglob('*') if p.is_file()]
    (OUT/'import-audit.json').write_text(json.dumps(dict(originalUnchanged=101, added=added,
        archiveSHA256=catalog['archiveSHA256'], inventory=inventory), ensure_ascii=False, indent=2),'utf8')
    print('Verified: 121 original MP3 files, 101 unchanged stable IDs, 20 additions; no re-encoding.')

if __name__ == '__main__':
    main()
