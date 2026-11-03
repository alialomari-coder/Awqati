"""NVDA lifecycle, native repeat dispatch boundary and background manual updates."""
from datetime import datetime, timezone
from pathlib import Path
from threading import Thread, Event
from zipfile import BadZipFile
import json
import addonHandler
import languageHandler
import ui
import wx
from ..application.world_clock import WorldClockService, describe_city
from ..domain import ClockType
from ..infrastructure.stopwatch import StopwatchRepository
from ..infrastructure.windows_local_time import WindowsLocalTimezone
from ..infrastructure.world_clock import load_data, active_root, WorldClockUpdater, WorldDataError

addonHandler.initTranslation()


class WorldClockControl:
    def __init__(self, root, runtime, addon_root):
        self.runtime,self.dialog,self.service=runtime,None,None
        self.bundled=Path(addon_root)/'data/world_clock'
        self.user=Path(root)/'world_clock'
        self.repository=StopwatchRepository(Path(root)/'world_clock_cities.json')
        self.closed=Event();self.updating=False;self.selected_id=None
        try:
            self.reload()
        except (OSError,ValueError,KeyError,TypeError):
            self.repository.read_only=True
            wx.CallAfter(ui.message, _('World clock data could not be read. Existing files were preserved.'))

    def reload(self, prepared=None):
        if prepared is None:
            root=active_root(self.bundled,self.user)
            catalog,zones,metadata=load_data(root)
            mapping=json.loads((root/'timezones/windows_zones.json').read_text('utf8'))
        else:catalog,zones,metadata,mapping=prepared
        local=WindowsLocalTimezone()
        updater=getattr(self,'updater',None) or WorldClockUpdater(self.bundled,self.user)
        if self.service is None:
            service=WorldClockService(catalog,self.repository)
        else:
            service=self.service
            # Unknown IDs retain their last valid localized record.
            rows=tuple(catalog.cities.get(c.city_id,c) for c in service.rows)
            service.catalog,service.rows=catalog,rows
        self.service,self.zones,self.local,self.metadata=service,zones,local,metadata
        self.updater=updater

    @staticmethod
    def language():
        return 'ar' if languageHandler.getLanguage().replace('_','-').split('-')[0]=='ar' else 'en'

    def text(self, city):
        presentation=self.runtime.settings.runtime_settings.clock.presentations[ClockType.ZAWALI]
        instant=datetime.now(timezone.utc)
        return describe_city(city,instant,self.zones,self.local(instant),self.language(),presentation,self.service.display(city,self.language()))

    def city_name(self,city):
        return self.service.display(city,self.language())[0]

    def announce(self,index):
        if self.closed.is_set():return
        if self.service is None:
            ui.message(_('World clock data could not be read. Existing files were preserved.'));return
        if not self.service.rows:ui.message(_('No city has been added yet.'));return
        city=self.service.first(index)
        if city is None:
            ui.message(_('There is no second city.') if index==1 else _('There is no third city.'));return
        try:ui.message(self.text(city))
        except (OSError,ValueError,KeyError):ui.message(_('The city time is unavailable. Existing data were preserved.'))

    def refresh(self, city_id=None):
        if city_id is not None:self.selected_id=city_id
        if self.dialog:self.dialog.refresh()

    def save_error(self):
        ui.message(_('The city list could not be saved. The previous list was preserved.'))

    def add(self,city):
        try:
            added=self.service.add(city)
        except (OSError,ValueError):self.save_error();return
        self.refresh(city.city_id if added else None)
        ui.message((_('Added {city}.') if added else _('{city} is already in your list.')).format(city=self.city_name(city)))

    def update(self):
        if self.updating or self.closed.is_set() or self.service is None:return
        self.updating=True
        ui.message(_('Checking world clock data updates.'))
        def worker():
            old=None;activated=False;prepared=None
            try:
                target=self.updater.check(self.service.catalog.version,self.closed.is_set)
                outcome='unchanged' if target is None else 'ready'
                if target is not None:
                    catalog,zones,metadata=load_data(target)
                    mapping=json.loads((target/'timezones/windows_zones.json').read_text('utf8'))
                    prepared=(catalog,zones,metadata,mapping)
                    if self.closed.is_set():return
                    try:old=self.updater.activate(target);activated=True
                    except OSError as error:raise WorldDataError('Update activation failed') from error
            except (WorldDataError,ValueError,KeyError,TypeError,BadZipFile):outcome='invalid';target=None
            except (OSError,InterruptedError):outcome='network';target=None
            except Exception:outcome='invalid';target=None
            def finish():
                if self.closed.is_set():return
                self.updating=False
                if outcome=='ready':
                    try:
                        self.reload(prepared);self.refresh()
                    except Exception:
                        if activated:
                            try:self.updater.rollback(old)
                            except OSError:pass
                        ui.message(_('The update could not be verified. The previous data were retained.'));return
                    ui.message(_('World clock data updated.'))
                else:
                    ui.message({'unchanged':_('World clock data are up to date.'),
                        'network':_('Could not connect to the update service. No data were changed.'),
                        'invalid':_('The update could not be verified. The previous data were retained.')}[outcome])
            if self.closed.is_set():return
            try:wx.CallAfter(finish)
            except RuntimeError:
                # The wx application can disappear while NVDA is shutting down.
                self.updating=False
        Thread(target=worker,name='AwqatiWorldClockUpdate',daemon=True).start()

    def close(self):
        self.closed.set();self.dialog=None
