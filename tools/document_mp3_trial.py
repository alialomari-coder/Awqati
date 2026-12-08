from pathlib import Path
import io,sys
R=Path.cwd();O=R/'docs/mp3_audio_trial';sys.path.insert(0,str(R/'.build-deps'))
from babel.messages.pofile import read_po,write_po
from babel.messages.mofile import write_mo
p=R/'addon/locale/ar/LC_MESSAGES/nvda.po'
(O/'before/nvda.po').write_bytes(p.read_bytes())
c=read_po(p.open('rb'),locale='ar')
messages={
'Stop current audio':'إيقاف الصوت الجاري',
'Choose a WAV or MP3 sound file':'اختر ملف صوت WAV أو MP3',
'Audio files (*.wav;*.mp3)|*.wav;*.mp3':'ملفات الصوت (*.wav;*.mp3)|*.wav;*.mp3',
'Only WAV and MP3 sound files are supported.':'تُدعم ملفات WAV وMP3 فقط.',
'The sound file could not be selected. Check that it is an accessible WAV or MP3 file.':'تعذر اختيار الملف الصوتي. تأكد أنه ملف WAV أو MP3 صالح ويمكن قراءته.',
'The sound file could not be loaded. Choose a valid WAV or MP3 file.':'تعذر تحميل الملف الصوتي. اختر ملف WAV أو MP3 صالحًا.',
'Custom audio file':'ملف صوتي مخصص',
'Choose WAV or MP3 file':'اختيار ملف WAV أو MP3',
'Choose a valid readable WAV or MP3 file of at most 30 seconds.':'اختر ملف WAV أو MP3 صالحًا وقابلًا للقراءة، لا تتجاوز مدته 30 ثانية.',
'Please wait until the sound file is ready.':'يرجى الانتظار حتى يجهز الملف الصوتي.'}
for msg,translation in messages.items():c.add(msg,translation)
with p.open('wb') as f:write_po(f,c,width=100)
with p.with_suffix('.mo').open('wb') as f:write_mo(f,c)
ar='''\n# دعم WAV وMP3 وإيقاف الصوت الجاري — تجربة 8.2.7\n\nتقبل مواضع اختيار الملفات الصوتية ملفات WAV وMP3 للصلاة والإقامة والساعة والأذكار والمنبهات والمؤقتات. اختر الملف من نافذة Windows المعتادة، ثم استخدم زر تجربة الصوت واحفظ الإعدادات. يظل حد صوت المؤقت 30 ثانية. لا يتطلب MP3 مشغلاً خارجياً أو اتصالاً بالإنترنت، ولا يُحوَّل إلى ملف WAV محفوظ.\n\nلإيقاف ملف أوقاتي الجاري، افتح قائمة NVDA ثم «تفضيلات»، ثم «إيماءات الإدخال»، وابحث في فئة «أوقاتي» عن «إيقاف الصوت الجاري». عيّن له إيماءة لوحة مفاتيح أو برايل؛ لا يوجد اختصار افتراضي. يعمل أيضًا مع التجارب داخل الإعدادات. لا يغيّر الإعدادات أو التنبيهات القادمة ولا يوقف نطق NVDA. عند عدم وجود صوت ينتهي بهدوء.\n\nيستخدم MP3 مكوّن Media Foundation المدمج في Windows ثم مشغّل NVDA وجهاز إخراجه الصوتي. إذا كان مكوّن الوسائط غير متاح أو تعذر فك الملف، تطبق الإضافة معالجة التعذر والنطق البديل القائمة.\n'''
en='''\n# WAV, MP3 and stopping current audio — 8.2.7 trial\n\nAll existing custom sound selectors accept WAV and MP3 for prayer, Iqama, clock, Dhikr, alarms and timers. Choose a file using the standard Windows dialog, test it, then save. Timer sounds retain their 30-second limit. MP3 plays internally without an external player, Internet connection or saved WAV conversion.\n\nOpen NVDA menu, Preferences, Input gestures. Under Awqati, assign a keyboard or braille gesture to **Stop current audio**. No gesture is assigned by default. This stops Awqati files, including settings previews, without stopping NVDA speech or changing settings or future alerts. It does nothing when idle.\n\nMP3 uses Windows Media Foundation and the existing NVDA WavePlayer and output device. If Windows media components are unavailable or decoding fails, the existing fallback behavior applies.\n'''
for n,addition in [('docs/دليل_أوقاتي_العربي_المعتمد.md',ar),('docs/awqati_user_guide_en.md',en)]:
 p=R/n;q=O/'before'/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes());p.write_text(p.read_text('utf8')+addition,'utf8')
p=R/'changelog.md';(O/'before/changelog.md').write_bytes(p.read_bytes());p.write_text('''# 8.2.7-dev20261201.1 (trial / تجريبي)\n\n- Added streaming MP3 decoding through Windows Media Foundation, retaining NVDA WavePlayer and WAV support in all existing custom sound selectors.\n- Added “Stop current audio” under Awqati input gestures, without a default gesture; stops only current Awqati audio and previews.\n- دعم MP3 عبر مكوّن Windows المدمج، مع استمرار WAV واختيار النوعين وتجربتهما في الخدمات الحالية.\n- إضافة أمر «إيقاف الصوت الجاري» ضمن إيماءات أوقاتي دون اختصار افتراضي، مع الحفاظ على تنبيه الإقامة المعتمد في 8.2.6.\n\n'''+p.read_text('utf8'),'utf8')
print('Arabic catalog and both guide sources updated')
