"""Shared spacing contracts. These checks do not assert rendered pixel geometry."""
import importlib.util
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('spacing_style_parser', Path(__file__).with_name('test_console_typography.py'))
style_parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(style_parser)


class ComponentSpacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (ROOT / 'web_console/static/app.css').read_text(encoding='utf-8')
        cls.tokens = (ROOT / 'web_console/static/tokens.css').read_text(encoding='utf-8')
        cls.rules = list(style_parser.rules(cls.css))

    def property(self, selector, name, width=1539):
        values = [declarations[name] for selectors, declarations, conditions in self.rules
                  if selector in selectors.split(',') and name in declarations
                  and style_parser.active(conditions, width)]
        self.assertTrue(values, f'{selector} defines {name}')
        return values[-1]

    def role(self, value, name):
        self.assertIn(f'var(--{name},var(--space-', value, f'{name} keeps a legacy primitive fallback')

    def test_spacing_roles_follow_the_four_pixel_rhythm(self):
        expected = {'layout-gap': 24, 'card-padding': 24, 'heading-content-gap': 16,
                    'subheading-gap': 20, 'label-control-gap': 8, 'field-gap': 20,
                    'list-row-gap': 12, 'row-block-padding': 12, 'row-inline-padding': 16,
                    'action-gap': 8, 'detail-padding': 16, 'metadata-gap': 8,
                    'table-block-padding': 12, 'table-inline-padding': 16}
        contract = style_parser.ConsoleTypographyTests()
        contract.token_rules = list(style_parser.rules(self.tokens))
        for role, size in expected.items():
            values = contract.values(1920)
            self.assertIn('--' + role, values)
            self.assertEqual(contract.pixels(values['--' + role], 1920), size)
        self.assertEqual(contract.pixels(contract.values(390)['--card-padding'], 390), 20)

    def test_cards_forms_and_actions_consume_shared_roles_with_safe_fallbacks(self):
        targets = {('.card', 'padding'): 'card-padding', ('.card-heading', 'margin-bottom'): 'heading-content-gap',
                   ('.field', 'margin-bottom'): 'field-gap', ('.field label', 'margin-bottom'): 'label-control-gap',
                   ('.label-with-help', 'margin-bottom'): 'label-control-gap', ('.button-row', 'gap'): 'action-gap',
                   ('.validation-list', 'gap'): 'list-row-gap', ('.stage-list', 'padding'): 'detail-padding'}
        for width in (320, 700, 1150, 1539, 1920):
            for (selector, name), role in targets.items():
                self.role(self.property(selector, name, width), role)
            for selector in ('.workspace-grid', '.stack', '.split-layout', '.device-grid'):
                self.role(self.property(selector, 'gap', width), 'layout-gap')

    def test_candidate_headings_disclosures_and_status_rows_have_consistent_insets(self):
        heading = self.property('.detail-subheading', 'margin')
        self.role(heading, 'subheading-gap')
        self.role(heading, 'heading-content-gap')
        self.assertEqual(self.property('.detail-subheading+.validation-list', 'margin-top'), '0')
        self.role(self.property('.raw-details>summary+*', 'margin-top'), 'heading-content-gap')
        self.role(self.property('.validation-row p', 'margin-top'), 'metadata-gap')
        candidate = self.property('.validation-row', 'padding')
        readiness = self.property('.dependency-fact', 'padding')
        self.assertEqual(candidate, readiness, 'Pass and Yes badges share the same row right inset')
        self.role(candidate, 'row-block-padding')
        self.role(candidate, 'row-inline-padding')

    def test_table_headers_and_body_share_semantic_padding_and_legacy_fallback(self):
        header, body = (self.property(selector, 'padding') for selector in ('.results-table th', '.results-table td'))
        self.assertEqual(header, body)
        self.assertEqual(header, 'var(--table-cell-padding,var(--space-12px) var(--space-16px))')
        self.assertIn('--table-cell-padding:var(--table-block-padding) var(--table-inline-padding)', self.tokens)

    def test_component_inventory_documents_real_selectors_states_and_validation_scope(self):
        inventory = ROOT / 'docs/UI_COMPONENTS.md'
        self.assertTrue(inventory.is_file())
        text = inventory.read_text(encoding='utf-8')
        for selector in ('.card', '.field', '.switch-row', '.group-choice', '.button', '.pill',
                         '.validation-row', '.results-table', '.stage-list', '.raw-details',
                         '.tooltip-content', '.confirmation-dialog', '.pagination', '.empty-state'):
            self.assertIn(selector, text)
        self.assertIn('disabled', text)
        self.assertIn('pixel geometry', text)
