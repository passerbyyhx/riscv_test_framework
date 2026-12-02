from pathlib import Path
from html.parser import HTMLParser
import shutil
import subprocess
import unittest


NODE = shutil.which('node')
if NODE is None:
    windows_node = Path('C:/Program Files/nodejs/node.exe')
    if windows_node.is_file():
        NODE = str(windows_node)


class FormControls(HTMLParser):
    """Inspect real HTML label associations without a browser or service."""
    def __init__(self):
        super().__init__()
        self.controls = {}
        self.labels = []
        self.active_labels = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if attributes.get('id'):
            self.controls[attributes['id']] = (tag, attributes)
        if tag == 'label':
            label = {'attributes': attributes, 'text': ''}
            self.labels.append(label)
            self.active_labels.append(label)

    def handle_endtag(self, tag):
        if tag == 'label' and self.active_labels:
            self.active_labels.pop()

    def handle_data(self, data):
        for label in self.active_labels:
            label['text'] += data


class ConsoleMarkupTests(unittest.TestCase):
    def test_report_import_has_visible_label_associated_with_file_input(self):
        parser = FormControls()
        parser.feed((Path(__file__).parent.parent / 'web_console/static/index.html').read_text(encoding='utf-8'))
        tag, control = parser.controls['report-import']
        self.assertEqual(tag, 'input')
        self.assertEqual(control.get('type'), 'file')
        labels = [label for label in parser.labels if label['attributes'].get('for') == 'report-import']
        self.assertEqual(len(labels), 1, 'Reports needs an accessible visible action associated with the CSV input')
        label = labels[0]
        self.assertEqual(label['text'].strip(), 'Import CSV')
        self.assertNotIn('hidden', label['attributes'])
        self.assertNotIn('visually-hidden', label['attributes'].get('class', '').split())
        self.assertIn('button', label['attributes'].get('class', '').split())


@unittest.skipUnless(NODE, 'Node is required for offline UI regressions')
class ConsoleFrontendTests(unittest.TestCase):
    def test_report_filters_export_names_and_execution_evidence(self):
        self.run_regressions('console_reports_followup.cjs')

    def test_cached_selection_report_ordering_and_older_history_pages(self):
        self.run_regressions('console_ui_regressions.cjs')

    def test_console_022_titles_help_activities_and_dependency_evidence(self):
        self.run_regressions('console_ui_022_regressions.cjs')

    def test_progress_states_history_and_log_following(self):
        self.run_regressions('console_progress_followup.cjs')

    def test_device_scan_summary_and_model_rule_copy(self):
        self.run_regressions('console_devices_followup.cjs')

    def test_activity_jobs_filters_and_confirmed_browser_visibility(self):
        self.run_regressions('console_jobs_followup.cjs')

    def test_dependency_check_summaries_and_evidence_contrast(self):
        self.run_regressions('console_dependency_checks.cjs')

    def test_dependency_clear_requires_current_explicit_confirmation(self):
        self.run_regressions('console_dependency_clear.cjs')

    def test_all_dependency_profiles_keep_individual_evidence_and_permissions(self):
        self.run_regressions('console_dependency_all.cjs')

    def test_shared_timestamp_labels_use_numeric_local_dates(self):
        self.run_regressions('console_dates_followup.cjs')

    def test_sidebar_collapse_preference_and_accessible_icons(self):
        self.run_regressions('console_sidebar_followup.cjs')

    def run_regressions(self, filename):
        script = Path(__file__).with_name(filename)
        result = subprocess.run([NODE, str(script)], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('regressions passed', result.stdout)
