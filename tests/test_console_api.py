import tempfile
import unittest
import json
from pathlib import Path
from fastapi.testclient import TestClient
from web_console.app import create_app

class ConsoleAPITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(state_dir=Path(self.temp.name))
        self.client = TestClient(self.app, base_url="http://127.0.0.1")
    def tearDown(self):
        self.client.close()
        self.temp.cleanup()
    def test_health_and_local_host_boundary(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["access_scope"], "local")
        self.assertEqual(self.client.get("/api/health", headers={"host": "evil.example"}).status_code, 400)
    def test_mutation_requires_same_origin_console_token(self):
        self.assertEqual(self.client.post("/api/runs", json={"mode":"demo"}).status_code, 403)
        token = self.client.get("/api/session").json()["token"]
        response = self.client.post("/api/runs", json={"mode":"demo"}, headers={"X-Console-Token":token,"Origin":"https://evil.example"})
        self.assertEqual(response.status_code, 403)
    def test_catalog_group_snapshot(self):
        response = self.client.get("/api/groups")
        self.assertEqual(response.status_code,200)
        groups = response.json()["groups"]
        self.assertTrue(groups)
        self.assertEqual([g["index"] for g in groups], list(range(1,len(groups)+1)))
        self.assertTrue(response.json()["catalog_id"])
    def test_finished_worker_is_ingested_without_polling_its_job(self):
        manager = self.app.state.service("jobs")
        manager.launch_workers = False
        job = manager.submit_run({"mode":"demo"})
        directory = Path(self.temp.name) / "jobs" / job["id"]
        state = json.loads((directory / "state.json").read_text())
        state["status"] = "PASS"
        (directory / "state.json").write_text(json.dumps(state))
        report = {"run_id":"offline-fixture-report", "status":"PASS", "cases":[],
                  "verification_scope":"offline_fixture", "hardware_verified":False}
        (directory / "report.json").write_text(json.dumps(report))
        response = self.client.get("/api/reports")
        self.assertEqual(response.status_code,200)
        self.assertEqual([r["run_id"] for r in response.json()["reports"]], [report["run_id"]])
    def test_separate_script_and_data_files_form_one_upload(self):
        token = self.client.get("/api/session").json()["token"]
        script = b'def run_tests(data, context):\n    return []\n'
        data = json.dumps({"cases":[{"id":"one", "input":{"a":1}, "expected":1}]}).encode()
        upload = self.client.post("/api/assets/upload", files=[("files",("test.py",script,"text/plain")),("files",("data.json",data,"application/json"))], headers={"X-Console-Token":token})
        self.assertEqual(upload.status_code,200,upload.text)
        self.assertEqual(set(upload.json()["files"]), {"test.py","data.json"})
    def test_malformed_group_selection_is_a_validation_error(self):
        token = self.client.get('/api/session').json()['token']
        for groups in (3, [['ADD']], 'ADD', [True]):
            with self.subTest(groups=groups):
                result = self.client.post('/api/runs', json={'mode':'native','groups':groups}, headers={'X-Console-Token':token})
                self.assertEqual(result.status_code,422,result.text)
    def test_report_query_endpoint_preserves_slashes_in_run_ids(self):
        self.app.state.service('history').save({'run_id':'experiment/board1','status':'PASS','cases':[]})
        result = self.client.get('/api/report',params={'report_id':'experiment/board1'})
        self.assertEqual(result.status_code,200,result.text)
        self.assertEqual(result.json()['run_id'],'experiment/board1')
        export = self.client.get('/api/report/export',params={'report_id':'experiment/board1','format':'csv'})
        self.assertEqual(export.status_code,200,export.text)

    def test_local_and_database_history_expose_every_page(self):
        store = self.app.state.service('history')
        for number in range(203):
            store.save({'run_id': f'run-{number:03}', 'status': 'PASS', 'cases': []})
        manager = self.app.state.service('database')
        connection = manager.connect({'type':'sqlite', 'file_path':str(Path(self.temp.name)/'external.sqlite')})
        manager.sync(limit=1000)
        for endpoint in ('/api/reports', '/api/database/history'):
            with self.subTest(endpoint=endpoint):
                first = self.client.get(endpoint).json()
                self.assertEqual(len(first['reports']), 200)
                self.assertTrue(first['has_more'])
                self.assertEqual(first['next_offset'], 200)
                second = self.client.get(endpoint, params={'offset':first['next_offset']}).json()
                self.assertEqual(len(second['reports']), 3)
                self.assertFalse(second['has_more'])
                self.assertIsNone(second['next_offset'])
                identities = [r['run_id'] for r in first['reports'] + second['reports']]
                self.assertEqual(len(set(identities)), 203)
                oldest = second['reports'][-1]['run_id']
                if endpoint.endswith('/history'):
                    self.assertEqual(manager.fetch_report(oldest,connection['id'])['run_id'],oldest)
                else:
                    self.assertEqual(self.client.get('/api/report',params={'report_id':oldest}).json()['run_id'],oldest)
        self.assertEqual(self.client.get('/api/reports?offset=-1').status_code, 422)
        self.assertEqual(self.client.get('/api/database/history?limit=1001').status_code, 422)

if __name__ == "__main__": unittest.main()
