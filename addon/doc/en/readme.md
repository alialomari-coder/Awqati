# Overview

The Awqati add-on for the NVDA screen reader provides a range of services related to time, date, prayer times, and Qibla direction, together with reminders for daily devotional readings and adhkar throughout the day, with multiple options for controlling alerts and quiet hours.

The add-on includes a complete system for managing the five daily prayer times, as well as Sunrise, Midnight, and the Last Third.

It also includes two clocks, Zawali and Ghurubi, and five calendars: Gregorian, Lunar Hijri, Saudi Solar Hijri, Afghan Solar Hijri, and Persian Solar Hijri.

The add-on also provides Qibla direction, daily astronomical information, and other information derived from the traditional Arabian calendar, in addition to alerts for morning adhkar, evening adhkar, the Friday Hour, the daily Wird, and recurring adhkar, according to the user's preferences.

## How to use the add-on

The Awqati settings page contains a fixed section that is always displayed and another section whose options change according to the selected settings category.

The fixed section contains location settings, the master switch for enabling all automatic alerts, quiet-hours settings, and buttons for general functions such as copying diagnostic information and checking for data updates.

The changing section contains four main categories: Prayer times, Clock, Date, and Dhikr alerts. When one of these categories is selected, its options appear and the options for the other categories leave the navigation order.

### Setting the location

Some add-on functions, such as prayer times, the Ghurubi clock, Qibla direction, and astronomical information, depend on the assigned location.

When the add-on runs for the first time, a window for setting the location appears. You may cancel it and choose the location later from the add-on settings.

You can set the location in one of the following ways:

1. Choose from the list: select the country and then the city. You can type and search in both the country and city lists.
2. Detect the location automatically: when the user selects this function, the add-on asks Windows to detect the location, then presents the result so that the user can accept or reject it.
3. Enter a custom location: type the location name, its coordinates, and its time zone. This lets the add-on be used in places that are not included in the city database.

### Showing the Qibla direction

The Qibla direction is shown using the location assigned in the add-on. It states the general direction, the amount of deviation, and the precise bearing calculated from true north.

Because a computer cannot know the direction in which the user or device is facing, practical use of this information requires knowing which way north lies at the user's location. We therefore generally recommend confirming the direction of north and treating this service as guidance.

### Enabling all automatic alerts

This is the master switch that controls every automatic alert issued by the add-on, including prayer-time, clock, and dhikr alerts.

When it is disabled, all automatic alerts stop without their settings being deleted. When it is enabled again, alerts enabled in their own sections resume working.

### Enabling quiet hours

This option lets the user stop alerts during a specified period, such as sleeping or rest time, while preserving all settings. Alerts resume after the quiet period ends.

Additional settings control how quiet hours apply to prayer-time alerts.

### Copying diagnostic information

This button copies a technical report about the add-on's status, settings, and environment to the clipboard for use when reporting a problem or requesting support. Sensitive information that does not need to be shared is excluded.

### Checking for data updates

This button checks whether newer versions of the add-on data are available, including location, time-zone, calculation-method, and Arabian-calendar data.

Data updates are never checked automatically; the check runs only at the user's request.

## Add-on settings sections

In addition to the fixed section, the Awqati settings contain four main categories: Prayer times, Clock, Date, and Dhikr alerts.

Prayer times is selected by default when the settings open. When another category is selected, the current category's options disappear and the selected category's options appear in their place.

### Prayer times

This section contains settings for prayer times and related times, as well as the alert settings for each time.

#### Enabling prayer-time alerts

This option enables or disables alerts associated with prayer times and the other times, including alerts before the time begins, alerts when it begins, Iqama alerts, and after-time alerts.

When it is disabled, these alerts stop while their settings are preserved. They resume when it is enabled again.

#### Opening the Today's prayer times window

This button opens a window that presents all of today's prayer times in a form that can be read, reviewed, and copied.

#### Verifying today's prayer times online

This button compares the prayer times calculated within the add-on with the times from an external online provider. It shows the differences without automatically changing the internal prayer times.

#### Prayer-time calculation method

This setting chooses the method used to calculate prayer times. The user may select the method that is appropriate or leave the setting on Automatically by country.

#### Asr calculation

This setting chooses the juristic method used to calculate the beginning of Asr. The Majority option follows the method known among the Shafi'i, Maliki, and Hanbali schools, while the Hanafi option follows the Hanafi method for calculating the beginning of Asr.

#### High-latitude handling

This setting controls how the add-on handles places where twilight lasts a long time or where Fajr and Isha are difficult to calculate in the usual way. The Automatic option lets the add-on apply the appropriate policy for the situation.

#### Duration for which the current prayer remains current after Iqama, in minutes

This setting determines how long a prayer remains classified as the current prayer after its calculated Iqama time. The default is 20 minutes.

#### Time to configure

This option selects the time whose individual settings you want to change.

The list contains the following eight times: Fajr, Sunrise, Dhuhr, Asr, Maghrib, Isha, Midnight, and the Last Third of the night.

#### Settings for the selected time

When one of the times is selected from the Time to configure list, the settings for that time appear.

Some options differ according to the selected time. The five prayers have Iqama-related settings, while Sunrise, Midnight, and the Last Third have independent after-time alerts.

#### Time correction in minutes

This setting lets the calculated time be moved earlier or later by a number of minutes when needed.

The default is zero, and changing it is not recommended unless necessary.

#### Alert before the time begins

This option sets how many minutes before the time begins the advance alert is issued.

The default is ten minutes, and the user can change it as needed.

#### Action for the alert before the time begins

This setting chooses how the advance alert is presented. The available options are:

- Mute.
- Speech only.
- Sound file only.
- Sound file and speech.

When an action that includes a sound file is selected, options to choose, preview, and remove the file appear.

#### Action for the alert when the time begins

This setting chooses how the alert is presented when the time begins. The available choices are mute, speech, a sound file, or a sound file with speech.

#### Iqama settings for the five prayers

When one of the five prayers is selected, additional Iqama settings appear.

#### Time between Adhan and Iqama

This value sets the period between the beginning of the prayer time and the calculated Iqama time.

The defaults are:

- Fajr: 25 minutes.
- Dhuhr: 20 minutes.
- Asr: 20 minutes.
- Maghrib: 10 minutes.
- Isha: 20 minutes.

These values can be changed to suit the mosque, country, or user's preferences.

#### Alert before Iqama

This setting determines how many minutes before Iqama the alert is issued. The default is five minutes.

#### Action for the alert before Iqama

This setting chooses how the alert before Iqama is presented. The available choices are mute, speech, a sound file, or a sound file with speech.

#### After-time alerts for the other times

When Sunrise, Midnight, or the Last Third is selected, an independent after-time alert setting appears.

This setting chooses the delay after which the alert is issued and the action used to present it.

### Clock

This section contains settings for the Zawali and Ghurubi clocks and settings for automatic clock alerts.

#### Choose clock settings

This option selects the type of clock whose settings you want to customize, either the Zawali clock or the Ghurubi clock. The settings for the selected type then appear.

The Zawali clock is ordinary civil time. The Ghurubi clock starts at sunset: nighttime hours begin at sunset and are followed by daytime hours until the next sunset. It is an Arabic time system that was used historically.

#### Announcement format

This setting chooses the level of detail used when announcing the time. The user can select among the available formats according to the amount of information they prefer to hear.

#### Hour system

This setting chooses whether the time is displayed and announced using the 12-hour or 24-hour system.

#### Announcement representation

This setting chooses whether the time is read in words or digits.

#### Announce seconds

This option includes seconds in the time announcement or limits it to hours and minutes.

#### Announce “zero minutes”

This setting chooses whether the add-on says “zero minutes” when the minute is zero or announces only the hour.

#### Preview announcement

This button lets the user hear the time according to the current clock settings before saving changes.

#### Enabling automatic clock alerts

This option starts or stops alerts for parts of the hour while preserving their settings when disabled.

Alerts can be selected for one or more of the following times:

- Quarter past the hour.
- Half past the hour.
- Three quarters past the hour.
- On the hour.

#### Clock-alert action

This setting chooses how the clock alert is presented. The available options are:

- Speech only.
- Sound file only.
- Sound file and speech.

The add-on includes a default sound file for clock alerts. The user can also choose, preview, or remove a custom sound file.

### Date

This section contains settings for calendars, date-display formats, and daily information.

#### Primary calendar

This setting chooses the calendar that the add-on uses as the primary date when presenting date information. The choices are the Lunar Hijri calendar and the Gregorian calendar.

The Lunar Hijri calendar is the default primary calendar.

#### Include Arabian-calendar information in daily information

This option adds traditional Arabian-calendar information to the astronomical daily information when enabled.

#### Opening the Daily information window

This button opens a window that presents daily information in a form that can be read, reviewed, and copied.

#### Choose the calendar to configure

This setting chooses the calendar whose options you want to customize. Its options appear without affecting the settings of the other calendars.

The add-on includes five calendars:

- Lunar Hijri calendar.
- Gregorian calendar.
- Saudi Solar Hijri calendar.
- Afghan Solar Hijri calendar.
- Persian Solar Hijri calendar.

Only the Lunar Hijri and Gregorian calendars can be selected as the primary calendar. The three solar calendars remain independent additional calendars.

#### Date format

This setting chooses how the selected calendar's date is displayed and announced. Available formats include Double, Full, Moderate, and Short.

#### Lunar Hijri date correction

This option moves the Lunar Hijri date forward or backward by a number of days when needed to match the locally adopted date.

The default is zero, meaning that no correction is applied.

#### Preview announcement

This button lets the user hear a sample date according to the current calendar and settings before saving changes.

The add-on also provides Daily information, which brings together the day's astronomical information and can include traditional Arabian-calendar information when its option is enabled.

### Dhikr alerts

This section controls alerts related to adhkar and the daily Wird, including their times and presentation methods.

#### Enabling dhikr alerts

This is the master switch for dhikr alerts. When it is disabled, every alert in this section stops while its settings are preserved. When it is enabled again, the enabled functions within the section resume working.

Dhikr alerts contain five independent functions: morning adhkar, evening adhkar, the Friday Hour, the daily Wird, and recurring dhikr reminders.

All five functions are disabled by default, and each can be enabled independently.

#### Morning adhkar

The morning-adhkar alert can be scheduled after Fajr, before Sunrise, or after Sunrise, with a number of minutes relative to the chosen time.

The default is fifteen minutes before Sunrise.

#### Evening adhkar

The evening-adhkar alert can be scheduled after Asr, before Maghrib, or after Maghrib, with a number of minutes relative to the chosen time.

The default is fifteen minutes before Maghrib.

#### Friday Hour

This reminder runs on Friday. It can be scheduled after Asr or before Maghrib, with a number of minutes relative to the chosen time.

The default is sixty minutes before Maghrib.

#### Daily Wird

This option sets a fixed time each day for the Wird reminder. The default is 10:00 PM, and the reminder time and text can be changed.

#### Alert action

For morning adhkar, evening adhkar, the Friday Hour, and the daily Wird, one of the following actions can be selected:

- Speech only.
- Sound file only.
- Sound file and speech.

When an action that includes a sound file is selected, options to choose, preview, and remove the file appear.

#### Enabling recurring adhkar

This option starts a recurring reminder that cycles through a number of adhkar. The default interval between reminders is sixty minutes and can be changed according to the user's preference.

Each dhikr within the cycle can be enabled or disabled independently, and each can have its own action.

Two alert methods are available for recurring reminders:

- Speech only.
- Sound file only.

The first reminder begins after the configured interval has fully elapsed. The cycle then moves only among enabled adhkar.

## Shortcut map

The add-on provides several shortcuts that can be changed through NVDA's Input Gestures dialog. They are:

- NVDA+Alt+A: open Awqati settings.
- NVDA+F11: press once to announce details of the current time, twice to announce the previous time, and three times to announce today's prayer times.
- NVDA+Shift+F11: toggle recurring adhkar on or off.
- NVDA+Ctrl+Shift+F11: toggle all automatic alerts on or off.
- NVDA+F12: press once to announce the time, twice to announce the date, and three times to announce daily information.
- NVDA+Shift+F12: repeat the last spoken alert.
- NVDA+Alt+F12: announce alert status.
- NVDA+Shift+P verifies today’s prayer times online after required consent. Rapid repeats do not start another request. NVDA+Alt+P opens today’s prayer times without starting online verification.
- NVDA+G: press once to announce the Ghurubi time, twice to announce the Qibla direction, and three times to announce the assigned location.
- NVDA+H: press once to announce the Lunar Hijri date, twice to announce the Saudi Solar Hijri date, and three times to announce today's Arabian-calendar summary.
- NVDA+Shift+H: press once to announce the Afghan Solar Hijri date, and twice to announce the Persian Solar Hijri date.
- NVDA+Ctrl+H: press once to announce scientific astronomical daily information, twice to announce Arabian-calendar daily information, and three times to open the Daily information window.

Other commands have no default shortcuts. Shortcuts can be assigned to them through NVDA's Input Gestures dialog.

## Sending feedback

We welcome your comments and suggestions. If you have any comments or suggestions, please contact us by email:

alialomary@gmail.com

## Change log

### Version 4.0.0

This version is a complete rebuild of the add-on formerly known as Prayer Times. Its name has changed to Awqati to reflect its wider range of functions.

- Rebuilt the add-on from scratch with a new architecture.
- Added a global location database, custom-location support, and automatic location detection.
- Enhanced the prayer-time engine and added Midnight, the start of the Last Third, and the Iqama system.
- Enhanced the Zawali and Ghurubi clocks, announcement formats, and related alerts.
- Added support for five calendars: Gregorian, Lunar Hijri, Saudi Solar Hijri, Afghan Solar Hijri, and Persian Solar Hijri.
- Added Qibla direction, daily astronomical information, and the traditional Arabian calendar.
- Rebuilt the alert, adhkar, daily-Wird, and quiet-hours systems.
- Enhanced sound-file and speech support and management of overlapping alerts.
- Added optional online verification of today's prayer times, add-on data updates, and diagnostics.
- Added Arabic and English support.
- Improved keyboard accessibility and integration with the NVDA screen reader.

### Version 3.2

- Changed automatic dhikr reminders from random selection to an ordered cycle.
- Added an interval that can be set in minutes.
- Simplified automatic reminder actions to Speech only or Sound file only.
- Refined interface terminology and standardized announcement formats and shortcuts.

### Version 3.1

- Added automatic dhikr reminders to the Dhikr alerts page.
- Added support for default and custom sound files for each dhikr.
- Improved sound playback and excluded disabled adhkar from reminders.

### Version 3.0

- Added the Dhikr alerts page.
- Added morning and evening adhkar, the Friday Hour reminder, and the daily Wird alert.
- Added custom sounds for dhikr alerts.

### Version 2.1

- Added the Clock page.
- Added Zawali and Ghurubi time.
- Added automatic clock alerts.
- Added multi-press shortcuts for time and date.
- Improved saving of clock and automatic-alert settings.

### Version 1.3

- Improved date formats.
- Fixed Lunar Hijri date correction.
- Added the Syriac month to the full Gregorian format.


## Personal alarms in 5.0 development

Open Personal Alarms with NVDA+Alt+F8 or select Clock, Time tools, Alarms in Awqati settings.

- Add an alarm, name it, enter an hour (0–23) and minute (0–59), and select at least one weekday. New time fields are empty; 00:00 is valid.
- The native Repeat every multiple-selection list starts with Sunday. Use arrows to move and Space to toggle a day; Tab and Shift+Tab leave the list. All seven days means daily recurrence. There is no once-only mode.
- Each alarm independently stores speech/sound, PCM WAV selection, maximum duration, snooze interval and count, and whether to obey quiet hours. The default bypasses quiet hours; the global automatic-alert switch always applies.
- Speech precedes repeated sound. Stop and Snooze are separate commands under Awqati in NVDA Input Gestures; Snooze defaults to NVDA+Shift+F8 and standalone Stop remains unbound. NVDA+F8 announces the next alarm; press twice for the enabled count.
- Stopping ends only the current cycle. Snooze preserves its count and origin; deleting, disabling or editing cancels it. A new weekly occurrence supersedes snoozes from the previous cycle. Duration expiry never creates a snooze.
- Prayer alerts interrupt personal ringing and record the outcome. Simultaneous personal alarms wait in the same central queue; waits beyond ten minutes expire with a recorded result shown in the manager.
- Saving an alarm is independent of the settings page's Apply/Cancel draft. Closing the manager leaves scheduling active.
- Alarms follow the computer's local clock and Windows time zone, independently of the prayer location. Missing DST times advance to the first valid minute; repeated hours run once. Late events and persisted snoozes have a ten-minute grace window. A ringing cycle is not replayed after restarting NVDA.
- No alert is guaranteed with the computer off or NVDA stopped. No Windows service is installed.
- Install development packages through NVDA Add-on Store/Manage add-ons and restart. Disable or remove Awqati through the same manager. Alarm data is saved separately in awqati/personal_alarms.json within the NVDA configuration directory; upgrading does not change the 4.0 settings schema.

This is a local development build. Task 1.1 is closed following owner acceptance; unperformed live test cases remain documented in the task report. The owner approved the derived eleven-second alarm sound after listening.


### Corrective update: personal alarm commands

Press NVDA+F8 once to announce the next alarm, twice for the enabled count, and three times to stop the ringing alarm without snoozing it. Extra presses do nothing. NVDA+Shift+F8 snoozes independently and announces the actual saved duration. Stop and Snooze remain customizable. NVDA+Alt+F8 opens alarm management.

Snooze success states the actual saved and scheduled duration. Missing alarms, unavailable snooze, read errors and write failures have distinct messages. The native multiple-selection weekday list is retained; selected-state wording is controlled by NVDA. No additional speech is injected. The internal snooze-count limit remains 1000000; values beyond it are rejected without displaying this implementation limit in validation messages.

## Stopwatch in 5.0 development (task 2.1)

Open with NVDA+Ctrl+J or Clock, Time tools, Stopwatch in Awqati settings. Closing the window keeps the measurement running. States are Not started, Running and Paused.

- NVDA+J starts, pauses or resumes immediately. Rapid extra presses in the same native sequence do not repeat the action.
- NVDA+Shift+J records a new lap immediately. NVDA+Ctrl+Shift+J resets a paused stopwatch after confirmation, default No. Running measurements cannot be reset.
- Starting with dev9, NVDA+Ctrl+J opens the window after checking official NVDA 2026.1, 2026.2 and 2026.3 default bindings. Awqati no longer assigns NVDA+Alt+J, leaving the original braille command available. Personal gesture overrides are preserved.
- Press NVDA+Windows+J once for elapsed time, or twice for status and lap count. Press NVDA+Windows+Shift+J once for the current lap duration, or twice for the last recorded lap. Queries run immediately without recording laps or changing state. No extra multi-press wait is used.
- The native lap list shows number, duration and total. Copy results copies elapsed time and laps as text. Display updates are silent.
- Confirmation modes are Tones only, Speech only, Tones and speech (default for new preferences), and No confirmation sounds. Existing saved choices are preserved. The operation runs first, then the tone, then the short success message; a newer command cancels pending old speech. Explicit queries always speak. Select any of the five preview tones and play/stop it without changing the measurement. Starting plays 440/550/660 Hz tones for a total of 2.2 seconds. The owner approved the dev7 tones; dev8 uses the identical files.
- Windows QueryInterruptTimePrecise counts sleep and is independent of wall time. After restarting NVDA, a running measurement is restored paused at its last saved value with an explanatory message; time while NVDA was absent is never guessed. Clean shutdown saves a checkpoint; a crash can lose time since the last state change or lap.
- Preferences and state/laps live in separate stopwatch_preferences.json and stopwatch_state.json files under the NVDA configuration's awqati folder. Alarm data and existing settings are independent. Update, disable or remove the add-on in NVDA's Add-on Store/manager and restart; data files are retained. Pause the stopwatch to stop measuring.

Task 1.1 is closed following owner acceptance. Task 2.1 is closed following the owner's final practical acceptance of dev8. Unperformed independent live tests remain documented; no retroactive test success is claimed. Countdown timers are outside this task.


### Stopwatch corrections in dev8

Success messages are: Stopwatch started; Stopwatch paused; Stopwatch resumed; Stopwatch reset. Recording announces the completed lap number and duration, such as “A new lap has been created. Lap 3 completed in 1 minute, 15 seconds.”, without its cumulative total. Saved totals remain in the lap list and copied results.

Press NVDA+Windows+Shift+J once for the current unfinished lap: elapsed time minus the last saved lap total, or all elapsed time before the first lap. Paused time is excluded. Press twice for the last recorded lap. Queries never change saved results. Before starting or after resetting, the current-lap query reports that the stopwatch has not started. The separate last-lap command remains assignable.

The owner accepted dev7 tone quality and shortcut responsiveness. The owner subsequently accepted all dev8 functions, sounds, messages and lap behavior, closing task 2.1. Dev9 changes only the opening shortcut and its command description; automated tests do not imply independent live keyboard, braille or sleep tests.


## Multiple countdown timers — development build 5.0.0-dev10

Open Awqati settings, choose Clock, then Time tools, then Timers. Choose New countdown timer, enter an optional name and hours/minutes/seconds, then Start timer now. Repeat to run several timers together. The maximum duration is 999:59:59; zero is rejected. Select Save as a reusable timer for a saved preset; quick timers also remain in the current list until deleted.

Select a timer before using Start or resume, Pause, Restart, Cancel timer, Edit, Delete, Stop timer alert, or Test sound. Restarting a running or paused timer and deleting a timer require confirmation. Cancel a cycle before editing it. Escape closes the window while counting continues. Selection uses stable identities when the nearest running timer changes.

Defaults are sound and speech, once. Choose a custom PCM WAV up to 30 seconds, or use 1–100 total alerts (default three) at intervals of 5, 10, 15, 30, 60, 120, or 300 seconds (default 30). Repetition controls leave the Tab order when Once is selected. Stop timer alert cancels sound and pending repetitions while retaining Finished state. The new three-note sound is a draft awaiting owner listening approval.

Counting includes sleep and ignores Windows clock and timezone changes during the session. Timers are atomically saved in awqati/countdown_timers.json on transitions rather than every second. Running timers include time while NVDA was closed using a UTC reference; changing the civil clock while NVDA is closed can affect restoration. Late expiry or a late repeat has a ten-minute grace period, without a catch-up burst. Previously reserved attempts and their remaining repetitions do not replay on restart.

The global automatic-alert switch suppresses expiry output without stopping countdowns. Timers bypass quiet hours by default, with an independent opt-in per timer. Shared presentation prioritizes prayer alerts and personal alarms before timers, and timers before clock alerts. A higher-priority interruption defers the timer name as speech in the central queue.

Seven customizable commands have no default gestures: open timers, announce selected timer, start/pause/resume selected timer, restart selected timer, stop selected timer alert, announce active count, and announce nearest completion. Existing alarm and stopwatch gestures are unchanged. This development build still requires live NVDA installation, keyboard, speech and braille checks, and owner approval of behavior and sound.


## Countdown audio follow-up — 5.0.0-dev11

Default stopwatch and countdown sine tones are louder and higher, with all approved rhythms, note durations and gaps retained. Personal alarm/prayer sounds and Windows/NVDA volume preferences are unchanged. Countdown start, pause, resume, restart and cancel now play short non-blocking confirmations followed by named speech. Expiry action and custom WAV choices remain independent.

The per-timer Play clock ticking checkbox is off by default, including for older definitions. Only the selected running timer with this option enabled alternates tick/tock once a second. Pausing, expiry, cancellation, deletion or selecting an ineligible timer stops it. Higher-priority alerts and previews silence ticking; it resumes afterward when the selected timer remains eligible. Other timers continue independently without overlapping ticks. There is no per-click thread, disk write, focus change or periodic speech. One persistent worker caches the two small sounds, and delayed slots are skipped without a catch-up burst.

Closing the manager retains selection and ticking during the session. After NVDA restarts, preferences are restored; select a running timer to hear ticking. Cancel an active cycle before editing its options, following the existing editing policy. Final listening and live keyboard/braille acceptance still require owner testing.


## Time tools in Clock settings — 5.0.0-dev12

In dev13, Tab announces the native timer list as “Timers list”. Navigate its
items with Up/Down as before. The owner accepted the dev12 organization.
World clock is the fourth option, following Alarms, Timers and Stopwatch.

The Time tools selector follows all existing Clock controls. Its options are Alarms, Timers, Stopwatch and World clock. The chosen tool appears immediately beneath the selector; focus stays on the selector. Tab enters its controls and Shift+Tab returns. Hidden tools leave keyboard navigation. Views keep their selections and input while switching tools or settings sections. The last tool is remembered for this NVDA session without a new stored setting.

## World clock — 5.0.0-dev13

In dev14, the city context menu includes Edit name. Select a city and press the Applications key or Shift+F10. Choose Edit name. The dialog contains City name, Country name, Save, Cancel, and Restore original names, in that order. Both fields start with the current display values; either can be changed independently. Names must contain 1–160 characters after trimming outer spaces, without control or format characters. Invalid input stays in the open dialog for correction. Restore original names previews the reference names for the current interface language; Save applies them, while Cancel or Escape discards unsaved edits.

Custom names appear in selected rows, time queries and messages about that city. Arabic and English overrides are independent and survive closing settings, restarting NVDA, updating the add-on or city data, and reordering. The reference catalog, stable geographical identity, timezone, DST rules and time calculations are unchanged. Deleting a selected city removes its user display overrides only. Dev14 also corrects the key-handler exception that prevented normal arrow navigation, including in an empty list; row text is cached outside accessibility callbacks. The owner accepted dev14 navigation and custom names; acceptance of dev15 update behavior remains open.

Open Awqati settings with NVDA+Alt+A, choose Clock, then World clock in Time tools.
Selected cities is a single-selection list. Up/Down reads each city's current
time, weekday and difference from the computer's Windows local time, including
half-hour and 45-minute differences. The prayer location is independent.
The list updates without periodic speech or focus changes.

Choose Add city. Search for a city in Arabic or English, or browse Available
cities immediately in alphabetical order. Search accepts partial names and
common Arabic hamza/spacing differences. Choose Add; the dialog stays open for
more additions. Duplicate cities are rejected. Escape or Close closes it.

In Selected cities, Ctrl+Up/Ctrl+Down moves the selected city, and Delete asks
for confirmation. Shift+F10, the Applications key or right-click opens Move up,
Move down and Delete city. Ordering is saved immediately and survives restarting
NVDA and upgrading. Cancel in settings does not undo city operations.

Press NVDA+Ctrl+F12 once to announce the first city's time, twice for the second city's time, and three times for the third city's time. Further presses repeat the third city's information. Queries are immediate; NVDA handles speech interruption without an extra cancellation from Awqati or an add-on timer.
Empty or shorter lists have explicit messages.
The query never changes selection or saves settings, and requires no network.

Times use bundled IANA 2026f rules, including daylight-saving changes, and your
existing civil clock display preferences. A few inhabited islands or regions
represent their distinct rules. Urumqi is explicitly labeled Xinjiang local time;
Beijing represents China's national time. No IANA technical IDs appear in city lists.

Update data manually checks the signed data channel. Downloads, validation and
activation run in the background. A failed connection or invalid update preserves
local data, selected order and both-language custom names. The published channel
is the independent world-clock-data branch in the official Awqati repository,
accessed through GitHub's public HTTPS contents API with the installed trust key.
It updates actual IANA rules and replaces the world timezone provider and its
cache as one version; no NVDA restart is needed. Diagnostics include catalog,
IANA and CLDR versions.

Since dev15, Update data automatically is checked by default beside the manual
button. One persisted weekly deadline is scheduled at least one minute after
startup; a recent successful check prevents an early request. There is no
continuously polling timer. Disabling the checkbox stops automatic checks while
manual Update data remains available regardless of the schedule. Failures stay
silent, preserve local data and focus, record diagnostics, and retry after one
hour, six hours, one day, then one week. No-change checks are silent. A real
installed update is announced after important Awqati alerts using queued speech.
Last successful check and last actual data update are stored separately. Manual
checks distinguish current data, successful update, network failure, invalid
data, and an incompatible minimum Awqati version. Only one worker can run.

The separate Alarms and Timers section and launch buttons have been removed. NVDA+Alt+F8 opens the embedded alarms, NVDA+Ctrl+J opens the embedded stopwatch, and the existing customizable countdown opening command opens embedded timers. All other commands and gestures remain unchanged. Alarm and timer editors retain every existing option in their normal dialogs.

Switching or closing settings does not stop operations or change ticking selection. Tool actions and editor saves remain immediate and independent of Apply/Cancel in NVDA settings. Other Clock settings retain normal Apply/OK/Cancel behavior. The main settings buttons replace the separate manager Close button. Owner acceptance of earlier behavior and dev14 world-clock navigation/naming is recorded. The new dev15 update behavior awaits owner acceptance.

## Current shortcut map — 5.0.0-dev18

All commands remain available in NVDA Input gestures under Awqati. Existing personal bindings follow NVDA’s usual precedence and are not overwritten. NVDA+F12 still overlaps NVDA’s native time/date command by the owner’s decision. Windows means the Windows logo key. The seven timer defaults are enabled in dev18.

| Default gesture | Function |
| --- | --- |
| NVDA+alt+a | Open Awqati settings. |
| NVDA+f11 | Press once to announce current time details, twice to announce the previous time, or three times to announce today's prayer times. |
| NVDA+Ctrl+shift+f11 | Toggle all automatic alerts. |
| NVDA+f12 | Press once to announce the time, twice to announce the date, or three times to announce daily information. |
| NVDA+shift+f12 | Repeat the last spoken alert. |
| NVDA+alt+f12 | Announce alert status. |
| NVDA+g | Press once to announce Ghurubi time, twice to announce the Qibla direction, or three times to announce the assigned location. |
| NVDA+h | Press once to announce the Lunar Hijri date, twice to announce the Saudi Solar Hijri date, or three times to announce the Arabian calendar summary. |
| NVDA+shift+h | Press once to announce the Afghan Solar Hijri date or twice to announce the Persian Solar Hijri date. |
| NVDA+Ctrl+h | Press once to announce astronomical daily information, twice to announce Arabian calendar daily information, or three times to open the daily information window. |
| NVDA+shift+p | Verify today's prayer times online. |
| NVDA+alt+p | Open today's prayer times window. |
| NVDA+shift+f11 | Toggle recurring dhikr. |
| NVDA+j | Start, pause or resume the stopwatch according to its current state. |
| NVDA+shift+j | Record a new stopwatch lap. |
| NVDA+Windows+shift+j | Press once to announce the current lap duration, or twice to announce the last recorded lap. |
| NVDA+Ctrl+j | Open the stopwatch window. |
| NVDA+Ctrl+shift+j | Reset stopwatch with confirmation. |
| NVDA+Windows+j | Press once to announce stopwatch elapsed time, or twice to announce its status and lap count. |
| NVDA+alt+f8 | Open personal alarms. |
| NVDA+f8 | Press once to announce the next personal alarm, twice for the enabled alarm count, or three times to stop the current alarm. |
| NVDA+shift+f8 | Snooze the current personal alarm. |
| NVDA+Ctrl+f12 | Press once to announce the first city's time, twice for the second city's time, and three times for the third city's time. |
| NVDA+Y | Press once to announce the selected timer's name and remaining time, twice to announce its state and the number of timers. |
| NVDA+Shift+Y | Start, pause or resume the selected timer. |
| NVDA+Alt+Y | Open timers. |
| NVDA+Ctrl+Y | Silence one currently ringing timer and announce its name, regardless of selection. |
| NVDA+Ctrl+Shift+Y | Restart the selected timer from its original duration after confirmation. |
| NVDA+Windows+Y | Select the next timer and announce its name and remaining time. |
| NVDA+Windows+Shift+Y | Select the previous timer and announce its name and remaining time. |

Available without a default binding:

- Announce the Gregorian date. (`gregorianDate`).
- Toggle the primary calendar between Lunar Hijri and Gregorian. (`togglePrimaryCalendar`).
- Announce Zawali time. (`zawaliTime`).
- Toggle dhikr alerts. (`toggleDhikrAlerts`).
- Toggle prayer-time alerts. (`togglePrayerAlerts`).
- Toggle the automatic clock alert. (`toggleClockAlert`).
- Toggle quiet hours. (`toggleQuietHours`).
- Announce number of active countdown timers. (`countdownCount`).
- Announce countdown timer nearest to completion. (`countdownNearest`).
- Copy stopwatch results. (`stopwatchCopy`).
- Announce stopwatch status. (`stopwatchStatus`).
- Announce stopwatch lap count. (`stopwatchCount`).
- Record stopwatch lap. (`stopwatchLap`).
- Start, pause or resume stopwatch. (`stopwatchToggle`).
- Announce last stopwatch lap. (`stopwatchLastLap`).
- Stop the current personal alarm. (`stopPersonalAlarm`).
- Copy diagnostic information. (`diagnostics`).
- Check for data updates. (`dataUpdates`).

Closing the window retains selection for the NVDA session. Navigation wraps in current list order without changing timer states. The second press reports all timers, including saved and finished timers. Every restart requires confirmation, defaulting to No. With no timer ringing, the command reports this. Count and nearest commands remain assignable. Existing personal gesture overrides retain NVDA precedence.
