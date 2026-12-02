"""Reports preserve observation identity and never pool unrelated timings."""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from reporters import generate
from reporters.statistics import measurement_statistics


def result():
    return {
        'schema_version': '1.0', 'run_id': 'run-1', 'status': 'FAIL',
        'provider': 'custom', 'target': {'id': 'simulator'},
        'counts': {'unit': 'case', 'executed': 3, 'passed': 1, 'failed': 1, 'error': 1},
        'execution_elapsed_s': 1.5,
        'cases': [
            {'case_result_id': 'a', 'case_id': 'one', 'target_id': 'simulator', 'status': 'PASS',
             'name': '</script><script>alert(1)</script>', 'expected': 2, 'actual': 2,
             'measurement': {'sample_count': 1, 'mean_cycles': 2, 'sample_sd_cycles': None}},
            {'case_id': 'two', 'status': 'FAIL', 'expected': 0, 'actual': 1},
            {'case_id': 'three', 'status': 'TIMEOUT', 'expected': 5},
        ],
        'phase_durations': {'build': 0.5, 'execution': 1.0},
        'details': {'measurement_policy': 'One observation per case'}, 'artifacts': []}


def test_exact_moments_and_single_sample():
    assert measurement_statistics(1, 2, 4)['sample_sd_cycles'] is None
    stats = measurement_statistics(100, 262, 4492)
    assert stats['mean_cycles'] == 2.62
    assert abs(stats['sample_sd_cycles'] - 6.2) < 1e-12
    assert measurement_statistics(0, 0, 0)['mean_cycles'] is None
    with pytest.raises(ValueError):
        measurement_statistics(2, 100, 1)


def test_report_formats_and_html_payload_escape(tmp_path):
    source = result()
    original = json.dumps(source, sort_keys=True)
    paths = generate(source, tmp_path)
    assert {'report.json', 'report.csv', 'junit.xml', 'report.html'} <= {x.name for x in paths}
    assert json.dumps(source, sort_keys=True) == original
    text = (tmp_path / 'report.html').read_text()
    assert '</script><script>alert(1)' not in text
    data_text = re.search(r'<script id="report-data" type="application/json">(.*?)</script>', text, re.S).group(1)
    assert json.loads(data_text)['cases'][0]['name'] == source['cases'][0]['name']
    assert 'Detail' in text and 'Previous' in text and 'Next' in text
    tree = ET.parse(tmp_path / 'junit.xml').getroot()
    assert tree.attrib['failures'] == '1'
    assert tree.attrib['errors'] == '1'
    assert len(tree.findall('testcase')) == 3
    assert 'No timing statistics are pooled across cases' in text


def test_unknown_result_schema_rejected(tmp_path):
    source = result()
    source['schema_version'] = '2.0'
    with pytest.raises(ValueError, match='schema'):
        generate(source, tmp_path)


def test_empty_run_has_zero_testcases(tmp_path):
    source = result()
    source.update(status='NO_TESTS', cases=[], counts={'unit': 'case', 'executed': 0})
    generate(source, tmp_path)
    root = ET.parse(tmp_path / 'junit.xml').getroot()
    assert root.attrib['tests'] == '0'
    assert 'NO_TESTS' in (tmp_path / 'report.html').read_text()


def test_unknown_case_status_is_error(tmp_path):
    source = result()
    source['cases'] = [{'case_id': 'unknown', 'status': 'MYSTERY'}]
    generate(source, tmp_path)
    root = ET.parse(tmp_path / 'junit.xml').getroot()
    assert root.attrib['errors'] == '1'


@pytest.mark.parametrize('run_status', ['ERROR', 'TIMEOUT', 'CANCELLED', 'INTERRUPTED', 'UNKNOWN', 'FAIL'])
def test_aggregate_failure_cannot_be_hidden_by_passing_observations(tmp_path, run_status):
    source = result()
    source.update(status=run_status, cases=[source['cases'][0]], details={'reason':'Run ended before completion'})
    generate(source, tmp_path)
    root = ET.parse(tmp_path / 'junit.xml').getroot()
    assert root.attrib['tests'] == '2'
    assert root.attrib['failures' if run_status == 'FAIL' else 'errors'] == '1'


def test_summary_pdf_stays_portrait_one_page_with_full_accounting(tmp_path):
    import shutil
    import subprocess
    if not shutil.which('pdfinfo'):
        pytest.skip('Poppler is optional for PDF layout checks')
    pytest.importorskip('reportlab')
    source = result()
    source['counts'] = {f'count_{index}':13420 for index in range(12)}
    source['phase_durations'] = {f'phase_{index}':12.345 for index in range(8)}
    source['end_to_end_elapsed_s'] = 15.25
    generate(source, tmp_path)
    info = subprocess.check_output(['pdfinfo', str(tmp_path / 'summary.pdf')], text=True)
    assert re.search(r'Pages:\s+1\b', info)
    assert re.search(r'Page size:\s+595\.\d+ x 841\.\d+', info)


def test_interactive_filter_pagination_and_detail(tmp_path):
    import os
    import shutil
    import subprocess
    from reporters.html import render_html
    from reporters import normalize_case
    node = os.environ.get('CODEX_PRIMARY_RUNTIME_NODE') or shutil.which('node')
    if not node:
        pytest.skip('Node is unavailable for the offline HTML behavior check')
    source = result()
    source['cases'] = [dict(source['cases'][0], case_id=f'case-{i}', case_result_id=f'observation-{i}',
                            name=f'Case {i}', status='FAIL' if i == 74 else 'PASS') for i in range(75)]
    cases = [normalize_case(row, i) for i, row in enumerate(source['cases'])]
    html = render_html(source, cases)
    script = re.findall(r'<script>(.*?)</script>', html, re.S)[0]
    payload = re.search(r'<script id="report-data" type="application/json">(.*?)</script>', html, re.S).group(1)
    harness = r'''
const assert=require('node:assert/strict');
class Element {
  constructor(tag){this.tag=tag;this.children=[];this.listeners={};this.value='';this.textContent='';this.open=false;}
  append(...items){this.children.push(...items)}
  replaceChildren(...items){this.children=[...items]}
  addEventListener(name,fn){this.listeners[name]=fn}
  showModal(){this.open=true}
  close(){this.open=false}
}
const elements={};
const document={createElement:tag=>new Element(tag),getElementById:id=>elements[id]||(elements[id]=new Element(id))};
document.getElementById('page-size').value='25';
document.getElementById('report-data').textContent=PAYLOAD;
'''.replace('PAYLOAD', json.dumps(payload))
    checks = r'''
assert.equal(elements.rows.children.length,25);
assert.equal(elements.previous.disabled,true);
assert.equal(elements['summary-cards'].children[3].children[0].textContent,'Execution before reports (s)');
assert.equal(elements['summary-cards'].children[3].children[1].textContent,'1.5');
elements.next.listeners.click();
assert.equal(elements.rows.children[0].children[0].textContent,'Case 25');
elements.status.value='FAIL';elements.status.listeners.change();
assert.equal(elements.rows.children.length,1);
assert.equal(elements.rows.children[0].children[0].textContent,'Case 74');
elements.rows.children[0].children[6].children[0].listeners.click();
assert.equal(elements.detail.open,true);
assert.equal(JSON.parse(elements['detail-data'].textContent).case_id,'case-74');
elements['close-detail'].listeners.click();
assert.equal(elements.detail.open,false);
elements.status.value='';elements.query.value='not-found';elements.query.listeners.input();
assert.match(elements.rows.children[0].children[0].textContent,/No matching observations/);
console.log('Offline HTML filtering, pagination, Detail and empty state passed');
'''
    test_file = tmp_path / 'report-behavior.cjs'
    test_file.write_text(harness + script + checks)
    completed = subprocess.run([node, str(test_file)], capture_output=True, text=True, timeout=10)
    assert completed.returncode == 0, completed.stderr
