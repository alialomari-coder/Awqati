"""Release metadata for the Awqati NVDA add-on."""

addon_info = {
	"addon_name": "awqati",
	"addon_summary": "Awqati",
	"addon_description": 'Awqati provides prayer times, along with sunrise, midnight and the start of the last third of the night; a clock with Zawali and Ghurubi time; and five calendars: Gregorian, Lunar Hijri and three Solar Hijri calendars. It also provides daily astronomical information and information from the traditional Arabian calendar, including Talaa periods, seasons and the Suhail year.\n\nThe add-on offers reminders for daily Wird and adhkar, information about the Qibla direction, quiet hours, and control over prayer-time alerts and alerts before and after those times.\n\nIt includes four time management tools: alarms, a stopwatch, countdown timers and a world clock, with dedicated keyboard shortcuts for controlling them and checking their status.\n\nThe add-on supports Arabic and English.',
	"addon_version": "5.0.0-dev21",
	"addon_changelog": "Complete rebuild of the add-on formerly known as Prayer Times, with offline prayer times, two clocks, five calendars, Qibla, astronomy, the Arabian calendar, alerts, adhkar, diagnostics, and optional manual network services.",
	"addon_author": "ali alomari <alialomary@gmail.com>",
	"addon_url": "https://github.com/alialomari-coder/Awqati",
	"addon_sourceURL": "https://github.com/alialomari-coder/Awqati",
	"addon_docFileName": "readme.html",
	"addon_minimumNVDAVersion": "2026.1.0",
	"addon_lastTestedNVDAVersion": "2026.2.0",
	"addon_updateChannel": "dev",
	"addon_license": "GPL-2.0-or-later",
	"addon_licenseURL": "https://www.gnu.org/licenses/old-licenses/gpl-2.0.html",
}

pythonSources = ["addon/globalPlugins/awqati/**/*.py"]
i18nSources = pythonSources + ["buildVars.py"]
excludedFiles = ["**/__pycache__/**", "**/*.pyc", "**/*.pyo"]
baseLanguage = "en"
markdownExtensions = []
brailleTables = {}
symbolDictionaries = {}
speechDictionaries = {}
