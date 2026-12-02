"""Contract tests for user-authored data without scheduler edits."""
import hashlib
import json
from pathlib import Path

import pytest

from providers.custom import CustomProvider


def manifest(path, rows):
    path.write_text(json.dumps({'schema_version': '1.0', 'suite': 'arithmetic', 'tests': rows}))


def test_discovery_identity_is_order_independent(tmp_path):
    source = tmp_path / 'cases.json'
    rows = [{'id': 'addition', 'name': 'One plus one', 'input': {'lhs': 1, 'rhs': 1}, 'expected': 2},
            {'id': 'zero', 'input': {'lhs': 0, 'rhs': 0}, 'expected': 0}]
    manifest(source, rows)
    first = CustomProvider().discover({'root': str(tmp_path)})
    manifest(source, list(reversed(rows)))
    second = CustomProvider().discover({'root': str(tmp_path)})
    assert {x.id for x in first} == {x.id for x in second}
    assert first[0].unit == 'case'
    assert first[0].metadata['expected'] == 2
    assert first[0].source_sha256 != second[0].source_sha256
    assert second[0].source_sha256 == hashlib.sha256(source.read_bytes()).hexdigest()


def test_duplicate_across_files_rejected(tmp_path):
    for name in ['one.json', 'two.json']:
        manifest(tmp_path / name, [{'id': 'same', 'expected': 0}])
    with pytest.raises(ValueError, match='Duplicate case identity'):
        CustomProvider().discover({'root': str(tmp_path)})


@pytest.mark.parametrize('row', [
    {'id': 'bad'}, {'id': '../escape', 'expected': 0},
    {'id': 'bad', 'expected': 0, 'requirements': 'RV64'},
    {'id': 'bad', 'expected': 0, 'exec': 'unexpected'},
])
def test_invalid_data_rejected(tmp_path, row):
    manifest(tmp_path / 'cases.json', [row])
    with pytest.raises(ValueError):
        CustomProvider().discover({'root': str(tmp_path)})


def test_missing_directory_and_unknown_options_rejected(tmp_path):
    with pytest.raises(ValueError, match='Unknown'):
        CustomProvider().discover({'root': str(tmp_path), 'ignored': True})
    with pytest.raises(ValueError, match='does not exist'):
        CustomProvider().discover({'root': str(tmp_path / 'missing')})


def test_yaml_and_requirements(tmp_path):
    (tmp_path / 'cases.yaml').write_text('''schema_version: "1.0"
suite: rv32_add
tests:
  - id: wrap
    input: {lhs: 4294967295, rhs: 1}
    expected: 0
    requirements: [RV32I]
    measurement: {domain: architectural, repeats: 1}
''')
    item = CustomProvider().discover({'root': str(tmp_path)})[0]
    assert item.requirements == ('RV32I',)
    assert item.metadata['measurement']['repeats'] == 1


def test_empty_suite_not_faked_as_pass(tmp_path):
    manifest(tmp_path / 'empty.json', [])
    assert CustomProvider().discover({'root': str(tmp_path)}) == []


@pytest.mark.parametrize('filename,content', [
    ('duplicate.json', '{"schema_version":"1.0","suite":"one","suite":"two","tests":[]}'),
    ('duplicate.yaml', 'schema_version: "1.0"\nsuite: one\nsuite: two\ntests: []\n'),
])
def test_duplicate_manifest_keys_rejected(tmp_path, filename, content):
    (tmp_path / filename).write_text(content)
    with pytest.raises(ValueError, match='Duplicate mapping key'):
        CustomProvider().discover({'root': str(tmp_path)})
