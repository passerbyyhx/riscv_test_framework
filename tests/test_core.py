"""Public planning and event-store regression scenarios."""
import json
from pathlib import Path
import pytest
from common.models import TargetProfile, TestItem
from common.services.planning import create_plan, verify_plan
from common.services.events import EventStore
from common.registry import register

class Provider:
    def discover(self, options):
        source = Path(options['source'])
        import hashlib
        return [TestItem('fixture:add:1', 'fixture', 'ADD', str(source), 'case', hashlib.sha256(source.read_bytes()).hexdigest())]

def test_plan_is_read_only_and_detects_source_drift(tmp_path):
    source = tmp_path / 'case.txt'
    source.write_text('first')
    register('provider', 'fixture', Provider)
    plan = create_plan('fixture', TargetProfile('fake', 'simulator'), {'source': str(source)})
    assert len(plan.items) == 1
    assert list(tmp_path.iterdir()) == [source]
    verify_plan(plan)
    source.write_text('second')
    with pytest.raises(ValueError, match='changed'):
        verify_plan(plan)

def test_mutating_options_rejected(tmp_path):
    source = tmp_path / 'case.txt'
    source.write_text('first')
    register('provider', 'fixture', Provider)
    plan = create_plan('fixture', TargetProfile('fake', 'simulator'), {'source': str(source)}, options={'seed': 1})
    plan.options['seed'] = 2
    with pytest.raises(ValueError, match='digest'):
        verify_plan(plan)

def test_events_replay_sequence_without_publishing_unpersisted(tmp_path):
    events = EventStore(tmp_path / 'events.jsonl', 'run1', 'attempt1')
    events.emit('started', phase='build')
    events.emit('progress', phase='build', current=1, total=3, unit='task')
    rows = [json.loads(line) for line in (tmp_path / 'events.jsonl').read_text().splitlines()]
    assert [r['sequence'] for r in rows] == [1, 2]
    assert list(events.replay(after=1)) == [rows[1]]


def test_custom_requirements_are_visible_exclusions(tmp_path):
    manifest = tmp_path / 'cases.json'
    manifest.write_text(json.dumps({'schema_version':'1.0','suite':'example','tests':[{'id':'vector','expected':1,'requirements':['V']}]}))
    target = TargetProfile('scalar-only','simulator', capabilities={'requirements':['RV32I']})
    plan = create_plan('custom', target, {'root':str(tmp_path)})
    assert not plan.items
    assert plan.decisions[0]['decision'] == 'UNSUPPORTED_REQUIREMENT'
    with pytest.raises(ValueError, match='Strict plan'):
        create_plan('custom', target, {'root':str(tmp_path)}, strict=True)
