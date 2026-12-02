"""In-process cache checks; no listener, browser cache deletion or service worker."""
from pathlib import Path
from contextlib import closing
import re
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from web_console.app import create_app


class ConsoleAssetCacheTests(unittest.TestCase):
    def test_document_and_assets_are_not_stored_in_browser_cache(self):
        with tempfile.TemporaryDirectory() as temporary:
            app = create_app(state_dir=Path(temporary))
            with closing(TestClient(app, base_url='http://127.0.0.1')) as client:
                for path in ('/', '/static/index.html', '/static/app.js',
                             '/static/app.css', '/static/tokens.css'):
                    with self.subTest(path=path):
                        response = client.get(path)
                        self.assertEqual(response.status_code, 200)
                        self.assertIn('no-store', response.headers.get('cache-control', ''))

    def test_each_restarted_revision_has_distinct_script_and_style_urls(self):
        with tempfile.TemporaryDirectory() as temporary:
            pages = []
            for revision in ('a' * 64, 'b' * 64):
                with patch('web_console.app.source_revision', return_value=revision):
                    app = create_app(state_dir=Path(temporary))
                with closing(TestClient(app, base_url='http://127.0.0.1')) as client:
                    page = client.get('/').text
                    urls = re.findall(r'(?:src|href)="(/static/[^\"]+)"', page)
                    direct_urls = re.findall(r'(?:src|href)="(/static/[^\"]+)"',
                                             client.get('/static/index.html').text)
                    self.assertEqual(direct_urls, urls,
                                     'direct index entry must use the same revisioned assets')
                    self.assertEqual(len(urls), 3)
                    self.assertTrue(all(f'?rev={revision}' in url for url in urls))
                    for url in urls:
                        response = client.get(url)
                        self.assertEqual(response.status_code, 200)
                        self.assertIn('no-store', response.headers.get('cache-control', ''))
                    pages.append(urls)
            self.assertTrue(set(pages[0]).isdisjoint(pages[1]))
