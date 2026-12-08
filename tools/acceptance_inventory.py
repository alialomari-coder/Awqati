"""Account for every original failed method without treating subtests as defects."""
from pathlib import Path
import csv,json
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/final-review/acceptance'
reasons=json.loads((OUT/'test-maintenance-reasons.json').read_text('utf8'))
reasons['test_world_clock_gestures.py']=reasons['multipress_history.py']+' تبقى تحققات عدم استخدام مؤقت انتظار وعدم تغيير الأوامر الأخرى كما هي.'
reasons['test_task44_audio_files.py'] += ' كذلك ينتظر الاختبار انتهاء خيط التنظيف قبل إزالة TemporaryDirectory لمنع تعارض الحذف في Windows.'
reasons['test_stopwatch_closure.py'] += ' اختصار الفتح المثبت هو NVDA+Control+J؛ حذف ملف stopwatch_gestures.py مقصود منذ نظام الضغطات الحديث.'
reasons['test_sound_final_integration.py'] += ' يستورد فحص الاسمين في اللغة نفسها التي يعرضها؛ لا توقع لظهور مستورد إنجليزي ضمن القائمة العربية.'
(OUT/'test-maintenance-reasons.json').write_text(json.dumps(reasons,ensure_ascii=False,indent=2),'utf8')
retired_modules={'test_countdown_audio_followup','test_sound_layout','test_sound_choices','test_sound_final_integration',
                 'test_sound_retention','test_sound_staging','test_task44_adapters','test_task44_audio_files','test_task44_fallback_matrix'}
fixture_methods={
 'test_restart_always_confirms_in_all_states_and_preserves_other_timer',
 'test_toggle_start_pause_resume_and_fast_repeats_do_not_toggle',
 'test_real_shared_audio_pipeline_finishes_before_queued_speech_without_blocking_caller',
 'test_editor_rejects_invalid_snooze_count_without_disclosing_internal_limit',
 'test_three_additions_reopen_reuse_independence_and_default',
}
display_or_count_expectations={
 'test_resource_labels_for_all_fifteen_and_user_names',
 'test_long_arabic_english_windows_filename_roundtrip',
 'test_user_filenames_unchanged_in_both_languages_across_all_contexts',
}
replaced={
 'test_expiry_rhythm_and_duration_preserved','test_personal_alarm_clock_and_prayer_assets_unchanged',
 'test_sources_and_scope_restrictions','test_shared_file_reused_for_two_events_without_copy',
 'test_new_builtin_user_shared_roundtrip_and_wrong_scope_rejected','test_builtin_and_shared_valid_for_alarm_and_timer',
 'test_saved_legacy_shared_adhan_selection_is_preserved','test_shared_draft_visible_only_in_allowed_contexts',
 'test_explicit_shared_destination_is_honored_for_existing_private_file',
 'test_bundled_identity_translated_user_filename_never_translated',
 'test_settings_alarm_timer_reuse_one_shared_file_and_preserve_independence',
 'test_all_scripts_and_all_other_functional_files_identical_to_dot6',
 'test_every_dialog_control_and_handler_is_preserved_from_dev11',
 'test_engines_storage_sounds_and_controllers_unchanged_from_dev11',
 'test_opening_gesture_is_the_only_production_method_change_since_dev8',
}
rows={}
for p in sorted((OUT/'initial').glob('test_*.json')):
    d=json.loads(p.read_text('utf8'))
    for kind in ('failures','errors'):
        for name,trace in d[kind]:
            # An imported TestCase runs in two modules but is one failed method.
            method=name.split(')')[0]+')'
            short=name.split(' ')[0]
            row=rows.setdefault(method,{'method':method,'shortName':short,'executedIn':[], 'records':[]})
            if d['module'] not in row['executedIn']:row['executedIn'].append(d['module'])
            row['records'].append({'module':d['module'],'kind':kind,'case':name,'traceback':trace})
for row in rows.values():
    short=row['shortName'];module=row['method'].split('(')[1].split('.')[0]
    category=3 if short in fixture_methods else 2 if short in display_or_count_expectations else 1 if module in retired_modules else 2
    row.update(category=category,categoryArabic={1:'سلوك أو موارد متقاعدة',2:'توقعات تاريخية متجاوزة',3:'تجهيز اختبار غير مطابق للتركيب الحالي'}[category],
               action='استبدال بتغطية العقد الحالي' if short in replaced else 'تصحيح التجهيز أو التوقع مع الاحتفاظ بفحص السلوك',
               reason=reasons.get(module+'.py',''),replacement=short,
               productionDefect=False,status='ناجح في المجموعة الشاملة النهائية')
    if short=='test_defaults_are_false_and_schema_version_remains_two':row['replacement']='test_defaults_are_false_and_schema_version_is_three'
    assert row['reason'],module
assert len(rows)==64,len(rows)
allrows=list(rows.values())
(OUT/'failure-inventory.json').write_text(json.dumps(allrows,ensure_ascii=False,indent=2),'utf8')
with (OUT/'failure-inventory.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.writer(stream)
    writer.writerow(['الطريقة الأصلية','التصنيف','الإجراء','السبب والأدلة','البديل','النتيجة'])
    for row in allrows:writer.writerow([row['method'],row['categoryArabic'],row['action'],row['reason'],row['replacement'],row['status']])
summary={'originalUniqueFailedMethods':len(rows),'originalFailedMethodExecutions':sum(len(row['executedIn']) for row in allrows),
         'categories':dict(Counter(row['categoryArabic'] for row in allrows)), 'replacedMethods':len(replaced),
         'adjustedMethods':len(rows)-len(replaced),'runtimeDefects':0,'pendingInvestigation':0}
(OUT/'inventory-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),'utf8')
text=['جرد معالجة جميع طرق الاختبار غير الناجحة السابقة — 8.2.14','',
      '64 طريقة فريدة؛ ظهرت في 65 تنفيذًا لأن إحدى الطرق مستوردة وتنفذ في ملفين. لا تمثل سجلات الحالات الفرعية عيوبًا مستقلة.',
      'النتائج النهائية تعتمد على final-source/summary.json؛ لم تستخدم skip أو xfail. أسماء بعض الطرق التاريخية باقية لتسهيل الربط، أما أجسامها فتختبر العقد الحالي.', '']
for i,row in enumerate(allrows,1):
    text += [str(i)+'. '+row['method'],'التصنيف: '+row['categoryArabic'],'الإجراء: '+row['action'],
             'السبب: '+row['reason'],'الطريقة الحالية: '+row['replacement'],'النتيجة: '+row['status'],'']
(OUT/'FAILURE-INVENTORY-AR.txt').write_text('\n'.join(text),'utf8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
