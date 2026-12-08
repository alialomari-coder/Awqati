"""Native editor view of the existing sound catalog and staging transaction."""
from pathlib import Path
import threading

import addonHandler
import languageHandler
import ui
import wx

from .sound_choices import load_choices
from .sound_staging import SoundNameConflict

addonHandler.initTranslation()


class EditorSoundPicker(wx.Panel):
    def __init__(self, parent, staging, identity, selected, changed, preview, stop):
        super().__init__(parent)
        self.staging, self.identity, self.selected = staging, identity, selected
        self.changed, self.play, self.stop = changed, preview, stop
        self.alive, self.busy, self.generation = True, False, 0
        self.choices = ()
        box = wx.BoxSizer(wx.VERTICAL)
        label = _("Sound")
        box.Add(wx.StaticText(self, label=label))
        self.choice = wx.Choice(self, choices=[_("Loading sounds…")], name=label)
        box.Add(self.choice, flag=wx.EXPAND)
        self.choice.Bind(wx.EVT_CHOICE, self.select)
        self.add = wx.Button(self, label=_("Add sound file"))
        self.test = wx.Button(self, label=_("Preview selected sound"))
        self.halt = wx.Button(self, label=_("Stop preview"))
        for button, handler in ((self.add, self.choose), (self.test, self.preview), (self.halt, lambda event: self.stop())):
            box.Add(button, flag=wx.EXPAND)
            button.Bind(wx.EVT_BUTTON, handler)
        self.SetSizer(box)
        self.Bind(wx.EVT_WINDOW_DESTROY, self.destroyed)
        self.refresh()

    def destroyed(self, event):
        if event.GetEventObject() is self:
            self.alive = False
            self.generation += 1
        event.Skip()

    def refresh(self, restore_focus=False):
        self.generation += 1
        generation, selected, language = self.generation, self.selected, languageHandler.getLanguage()
        def worker():
            failed = False
            try:
                choices = load_choices(self.staging, self.identity, selected, language, _)
            except Exception:
                failed = True
                choices = load_choices(self.staging, self.identity, selected, language, _, scan=False)
            wx.CallAfter(finish, choices, failed)
        def finish(choices, failed):
            if not self.alive or generation != self.generation:
                return
            self.choices = choices
            self.choice.SetItems([c.label for c in choices])
            self.choice.SetSelection(next((i for i,c in enumerate(choices) if c.reference == self.selected), 0))
            self.update()
            if failed:
                ui.message(_("The sound list could not be loaded. You can still add a sound file."))
            if restore_focus:
                self.choice.SetFocus()
        threading.Thread(target=worker, name="AwqatiEditorSoundCatalog", daemon=True).start()

    def update(self):
        self.choice.Enable(bool(self.choices) and not self.busy)
        self.test.Enable(not self.busy and any(c.reference == self.selected and c.available for c in self.choices))
        # Keep the import button focusable while the worker runs.

    def select(self, event):
        index = self.choice.GetSelection()
        if 0 <= index < len(self.choices):
            self.stop()
            self.selected = self.choices[index].reference
            self.changed(self.selected)
            self.update()
        event.Skip()

    def preview(self, event):
        if not self.busy and any(c.reference == self.selected and c.available for c in self.choices):
            self.play()

    def choose(self, event=None):
        if self.busy:
            ui.message(_("Please wait until the sound file is ready."))
            return
        language = languageHandler.getLanguage()
        try:
            target = self.staging.files.directory(self.identity, language, create=True)
        except (OSError, ValueError):
            wx.MessageBox(_("The sound file could not be loaded. Choose a valid WAV or MP3 file."), _("Sound"), wx.OK | wx.ICON_ERROR, self)
            return
        with wx.FileDialog(self, _("Choose WAV or MP3 file"), defaultDir=str(target), wildcard="Audio files (*.wav;*.mp3)|*.wav;*.mp3", style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                self.add.SetFocus()
                return
            source = Path(dialog.GetPath())
        self.add.SetFocus()
        if not self.staging.begin_preparation():
            return
        self.busy = True
        self.update()
        def worker():
            reference, error = None, None
            try:
                reference = self.staging.prepare(source, self.identity, language=language).value
            except Exception as caught:
                error = caught
            finally:
                self.staging.finish_preparation()
            wx.CallAfter(finish, reference, error)
        def finish(reference, error):
            if not self.alive:
                return
            self.busy = False
            if error:
                message = (_("A different sound already has this filename. The existing file was preserved.") if isinstance(error, SoundNameConflict)
                    else _("Choose a valid readable WAV or MP3 file of at most 30 seconds.") if self.identity == "time.countdown"
                    else _("The sound file could not be loaded. Choose a valid WAV or MP3 file."))
                wx.MessageBox(message, _("Sound"), wx.OK | wx.ICON_ERROR, self)
                self.update()
                self.add.SetFocus()
            else:
                self.stop()
                self.selected = reference
                self.changed(reference)
                ui.message(_("Sound file added: {name}").format(name=source.name))
                self.refresh(restore_focus=True)
        threading.Thread(target=worker, name="AwqatiEditorSoundImport", daemon=True).start()
