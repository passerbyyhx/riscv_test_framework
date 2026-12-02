"""Contract tests for full-corpus discovery and upstream evidence handling."""
import hashlib
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path, PurePosixPath

from providers.upstream import Provider, extract_snapshot, parse_metadata
from backends.upstream import operation_command, classify_summary, expand_command


class UpstreamTests(unittest.TestCase):
    def test_full_catalog_is_read_only_and_preserves_norun(self):
        items = Provider().discover({})
        self.assertEqual(len(items), 2174)
        self.assertEqual(sum('NORUN' in x.requirements for x in items), 8)
        self.assertEqual(len({x.id for x in items}), 2174)
        self.assertTrue(all(x.unit == 'program' for x in items))
        self.assertTrue(all(x.metadata['member_sha256'] for x in items))

    def test_c_metadata_alternatives_and_unknown_keys(self):
        text = '''/* START_TEST_CONFIG
 * REQUIRED_EXTENSIONS: [I, [M, Zmmul]]
 * MARCH: rv32i
 * MIN_HARTS: 2
 * params: {MXLEN: 32}
 * END_TEST_CONFIG */'''
        self.assertEqual(parse_metadata(text)['MIN_HARTS'], 2)
        self.assertEqual(parse_metadata(text)['REQUIRED_EXTENSIONS'][1], ['M', 'Zmmul'])
        with self.assertRaises(ValueError):
            parse_metadata(text.replace('MIN_HARTS', 'MISSPELLED'))
        with self.assertRaises(ValueError):
            parse_metadata(text.replace(' * MIN_HARTS: 2', ' * MARCH: rv64i'))

    def test_new_program_is_discovered_without_core_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); folder = root / 'tests/rv32i/I'; folder.mkdir(parents=True)
            (folder / 'custom.c').write_text('// START_TEST_CONFIG\n// REQUIRED_EXTENSIONS: [I]\n// MARCH: rv32i\n// END_TEST_CONFIG\nint main(void) {return 0;}')
            items = Provider().discover({'root': str(root)})
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0].metadata['relative_path'], 'rv32i/I/custom.c')

    def test_safe_links_are_materialized_and_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); archive = root / 'in.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('repo/header.h', 'real header')
                info = zipfile.ZipInfo('repo/sub/link.h')
                info.create_system = 3; info.external_attr = (stat.S_IFLNK | 0o777) << 16
                z.writestr(info, '../header.h')
            extracted = extract_snapshot(archive, root / 'out')
            self.assertEqual((extracted / 'sub/link.h').read_text(), 'real header')
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr('repo/../../escape', 'bad')
            with self.assertRaises(ValueError):
                extract_snapshot(archive, root / 'unsafe')
            self.assertFalse((root / 'escape').exists())

    def test_link_cycle_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'in.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                for name, target in [('a','b'), ('b','a')]:
                    info = zipfile.ZipInfo('repo/' + name)
                    info.create_system = 3; info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    z.writestr(info, target)
            with self.assertRaises(ValueError):
                extract_snapshot(archive, Path(tmp) / 'out')

    def test_native_cli_arguments_remain_exact(self):
        command = operation_command('act', ['--jobs', '3', '--dry-run'], Path('/tmp/root'), 'python-custom')
        self.assertEqual(command, ['python-custom', '-m', 'act.act', '--jobs', '3', '--dry-run'])
        self.assertEqual(operation_command('make', ['coverage', 'JOBS=3'], Path('/tmp/root')), ['make', 'coverage', 'JOBS=3'])
        with self.assertRaises(ValueError):
            operation_command('unknown', [], Path('/tmp/root'))

    def test_verdict_never_trusts_exit_zero_alone(self):
        good = 'RVCP-SUMMARY: TEST PASSED - Test File "demo"'
        bad = 'RVCP-SUMMARY: TEST FAILED - Test File "demo"'
        self.assertEqual(classify_summary(good, 0)['status'], 'PASS')
        self.assertEqual(classify_summary(good + '\n' + bad, 0)['status'], 'FAIL')
        self.assertEqual(classify_summary('', 0)['status'], 'ERROR')
        self.assertEqual(classify_summary(good, 9)['status'], 'ERROR')
        self.assertEqual(classify_summary('RVCP-SUMMARY: TEST SIGRUN - Test File "demo"', 0)['status'], 'ERROR')
        self.assertEqual(classify_summary(good, 0, timed_out=True)['status'], 'TIMEOUT')

    def test_command_expansion_preserves_paths_and_environment(self):
        args, env = expand_command('MODE=check sim {debug:--trace __TRACEFILE__} --uart=__SUMMARYFILE__', PurePosixPath('/a dir/a.elf'), PurePosixPath('/b dir/trace'), PurePosixPath('/c dir/summary'), debug=True)
        self.assertEqual(env, {'MODE': 'check'})
        self.assertEqual(args, ['sim', '--trace', '/b dir/trace', '--uart=/c dir/summary', '/a dir/a.elf'])

if __name__ == '__main__':
    unittest.main()

class UpstreamBackendIntegration(unittest.TestCase):
    def test_real_process_pass_fail_and_missing_artifact(self):
        import sys
        from common.models import RunPlan, TargetProfile, RunContext, TestItem
        from backends.upstream import Backend
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); elfs = root / 'elfs'; elfs.mkdir(); run = root / 'run'; run.mkdir()
            dut = root / 'dut.py'
            dut.write_text('import sys\nfrom pathlib import Path\nprint(\'RVCP-SUMMARY: TEST \'+Path(sys.argv[1]).read_text()+\' - Test File "demo"\')\n')
            items=[]
            for name,content in [('good','PASSED'),('bad','FAILED')]:
                (elfs / (name+'.elf')).write_text(content)
                items.append(TestItem('upstream:'+name,'upstream',name,'unused',metadata={'relative_path':name+'.S'}))
            items.append(TestItem('upstream:missing','upstream','missing','unused',metadata={'relative_path':'missing.S'}))
            import shlex
            target=TargetProfile('fake','upstream',{'command':shlex.join([sys.executable,str(dut)]),'elf_dir':str(elfs),'jobs':2})
            plan=RunPlan('plan','upstream',target,tuple(items),{}, Backend().planning_inputs(target, tuple(items), {}),())
            events=[]
            context=RunContext('run','attempt',run,lambda kind,**payload:events.append((kind,payload)),run/'cancel')
            result=Backend().execute(plan,context)
            self.assertEqual(result.status,'ERROR')
            self.assertEqual(result.counts['passed'],1)
            self.assertEqual(result.counts['fail'],1)
            self.assertEqual(result.counts['error'],1)
            self.assertEqual(result.counts['executed'],2)
            self.assertEqual(len(result.artifacts),2)
            (elfs / 'good.elf').write_text('changed')
            drift=Backend().execute(plan,context)
            drift_row=next(row for row in drift.cases if row['case_id']=='upstream:good')
            self.assertEqual(drift_row['status'],'ERROR')
            self.assertFalse(drift_row.get('executed',False))
            self.assertEqual(len([x for x in events if x[0]=='program_completed']),3)

    def test_empty_selection_is_not_a_pass(self):
        from common.models import RunPlan, TargetProfile, RunContext
        from backends.upstream import Backend
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            target=TargetProfile('empty','upstream',{'command':'echo ignored','elf_dir':str(root)})
            result=Backend().execute(RunPlan('plan','upstream',target,(),{}, {},()),RunContext('run','attempt',root,lambda *a,**k:None,root/'cancel'))
            self.assertEqual(result.status,'NO_TESTS')
            self.assertEqual(result.counts['passed'],0)
