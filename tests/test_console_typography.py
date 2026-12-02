"""Static readability contracts; these checks do not measure rendered pixels."""
from pathlib import Path
from html.parser import HTMLParser
import re
import unittest


STATIC = Path(__file__).resolve().parents[1] / 'web_console' / 'static'


class MarkupTree(HTMLParser):
    def __init__(self):
        super().__init__()
        self.root = {'tag': 'root', 'attrs': {}, 'children': []}
        self.stack = [self.root]
        self.ids = {}

    def handle_starttag(self, tag, attrs):
        node = {'tag': tag, 'attrs': dict(attrs), 'children': [], 'parent': self.stack[-1]}
        self.stack[-1]['children'].append(node)
        if node['attrs'].get('id'):
            self.ids[node['attrs']['id']] = node
        if tag not in {'input', 'link', 'meta', 'br', 'hr', 'img'}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index]['tag'] == tag:
                del self.stack[index:]
                break


def rules(source, conditions=()):
    source = re.sub(r'/\*.*?\*/', '', source, flags=re.S)
    cursor = 0
    while cursor < len(source):
        opening = source.find('{', cursor)
        if opening < 0:
            return
        selector = source[cursor:opening].strip()
        depth, closing = 1, opening + 1
        while depth:
            depth += (source[closing] == '{') - (source[closing] == '}')
            closing += 1
        body = source[opening + 1:closing - 1]
        if selector.startswith('@media'):
            yield from rules(body, conditions + (selector,))
        elif not selector.startswith('@'):
            yield selector, dict(part.split(':', 1) for part in body.split(';') if ':' in part), conditions
        cursor = closing


def active(conditions, width):
    return all(all(width <= float(value) if kind == 'max' else width >= float(value)
                   for kind, value in re.findall(r'(max|min)-width\s*:\s*([\d.]+)px', condition))
               for condition in conditions)


class ConsoleTypographyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = (STATIC / 'app.css').read_text(encoding='utf-8')
        cls.tokens = (STATIC / 'tokens.css').read_text(encoding='utf-8')
        cls.component_rules = list(rules(cls.css))
        cls.token_rules = list(rules(cls.tokens))

    def values(self, width):
        values = {}
        for selector, declarations, conditions in self.token_rules:
            if selector == ':root' and active(conditions, width):
                values.update({key.strip(): value.strip() for key, value in declarations.items()})
        return values

    def pixels(self, value, width):
        values = self.values(width)
        seen = set()
        while 'var(' in value:
            self.assertNotIn(value, seen, 'a cyclic CSS variable must fail instead of hanging the test runner')
            seen.add(value)
            resolved = re.sub(r'var\((--[\w-]+)(?:,\s*([^()]+))?\)',
                              lambda match: values.get(match[1], match[2]), value)
            self.assertNotEqual(resolved, value, 'unsupported CSS variable syntax must fail fast')
            value = resolved
        if value.startswith('clamp('):
            low, preferred, high = [self.pixels(part.strip(), width) for part in value[6:-1].split(',')]
            return max(low, min(preferred, high))
        number, unit = re.fullmatch(r'([\d.]+)(px|rem|vw)?', value).groups()
        return float(number) * (16 if unit == 'rem' else width / 100 if unit == 'vw' else 1)

    def font(self, selector, width):
        result = None
        for selectors, declarations, conditions in self.component_rules:
            if selector in selectors.split(',') and active(conditions, width) and 'font-size' in declarations:
                result = declarations['font-size'].strip()
        self.assertIsNotNone(result, f'{selector} explicitly consumes a shared typography role')
        return self.pixels(result, width)

    def test_major_components_keep_readable_semantic_sizes_at_every_breakpoint(self):
        components = {
            'body': 18, '.results-table': 18, '.results-table th': 16,
            '.results-table td.numeric': 18, '.field label': 18, '.button': 18,
            '.button.small': 16, '.nav-link': 18, '.group-choice .group-name': 18,
            '.group-choice .group-caption': 16, '.help': 16, '.log-output': 16,
            '.job-meta': 16, '.progress-label': 16, '.stage-title': 18,
            '.report-name-button': 18, '.report-library-id': 16,
            '.dependency-fact': 18, '.tooltip-content': 16, '.pill': 14, 'h2': 22,
        }
        for width in (320, 370, 390, 700, 930, 1150, 1600, 2560):
            for selector, minimum in components.items():
                with self.subTest(width=width, selector=selector):
                    self.assertGreaterEqual(self.font(selector, width), minimum)
        for selectors, declarations, conditions in self.component_rules:
            if 'font-size' not in declarations:
                continue
            value = declarations['font-size'].strip()
            self.assertRegex(value, r'^var\(--(?!text-size-)')
            for width in (320, 700, 1150, 1920):
                if active(conditions, width):
                    self.assertGreaterEqual(self.pixels(value, width), 13, selectors)

    def test_primitive_names_stay_honest_and_roles_define_reading_scale(self):
        for size, value in re.findall(r'--text-size-(\d+)px\s*:\s*([^;]+);', self.tokens):
            self.assertEqual(value.strip(), f'{size}px')
        values = self.values(1440)
        for role, expected in {'body-font-size': 18, 'control-font-size': 18,
                               'help-font-size': 16, 'code-font-size': 16,
                               'metadata-font-size': 16, 'badge-font-size': 14,
                               'table-font-size': 18, 'table-header-font-size': 16,
                               'section-title-font-size': 22, 'control-height': 48}.items():
            self.assertIn('--' + role, values)
            self.assertEqual(self.pixels(values['--' + role], 1440), expected)
        self.assertEqual(values['--muted'], '#4b5d72')

    def test_layout_guards_wrap_growing_text_without_expanding_the_page(self):
        values = self.values(1920)
        # Functional workspaces use the available screen, unlike a reading column.
        self.assertEqual(values['--content-max-width'], 'none')
        self.assertGreaterEqual(self.pixels(values['--sidebar-width'], 1920), 272)
        self.assertRegex(self.css, r'\.group-grid\{[^}]*repeat\(auto-fit,minmax\(var\(--group-card-min-width\),1fr\)\)')
        self.assertRegex(self.css, r'\.progress-label[^{}]*\{[^}]*flex-wrap:wrap')
        self.assertRegex(self.css, r'\.report-library-list\{[^}]*overflow-x:auto')
        self.assertRegex(self.css, r'\.table-wrap\{[^}]*overflow-x:auto')
        self.assertRegex(self.css, r'\.tooltip-content\{[^}]*max-height:calc\(100vh[^}]*overflow:auto')
        self.assertRegex(self.css, r'\.field input::placeholder\{[^}]*opacity:1')
        self.assertIn('--tooltip-max-width', values)
        # The existing safe tooltip positioning caps its width at 300px too.
        self.assertEqual(self.pixels(values['--tooltip-max-width'], 390), 300)

    def test_sidebar_width_roles_allow_icon_only_collapse_without_hiding_mobile_navigation(self):
        values = self.values(1920)
        self.assertGreaterEqual(self.pixels(values['--sidebar-expanded-width'], 1920), 272)
        collapsed = self.pixels(values['--sidebar-collapsed-width'], 1920)
        self.assertGreaterEqual(collapsed, 64)
        self.assertLessEqual(collapsed, 96)
        self.assertEqual(self.pixels(self.values(390)['--sidebar-width'], 390), 0)
        collapse_rules = [(declarations, conditions) for selector, declarations, conditions
                          in self.component_rules if selector.startswith('body.sidebar-collapsed')]
        self.assertTrue(collapse_rules, 'an expanded sidebar must have an actual collapsed layout')
        for _, conditions in collapse_rules:
            self.assertTrue(active(conditions, 1920))
            self.assertFalse(active(conditions, 390), 'phone navigation is not an icon-only rail')
        self.assertTrue(any(declarations.get('--sidebar-width') == 'var(--sidebar-collapsed-width,4.5rem)'
                            for declarations, _ in collapse_rules))
        for selector, declarations, _ in self.component_rules:
            if selector == '.main' and 'margin-left' in declarations:
                self.assertIn(declarations['margin-left'], ('0', 'var(--sidebar-width)'))

    def test_table_cells_share_header_insets_with_a_safe_cached_token_fallback(self):
        values = self.values(1440)
        self.assertEqual(values['--table-cell-padding'], 'var(--table-block-padding) var(--table-inline-padding)')
        self.assertGreaterEqual(self.pixels(values['--table-block-padding'], 1440), 12)
        self.assertGreaterEqual(self.pixels(values['--table-inline-padding'], 1440), 16)
        expected = 'var(--table-cell-padding,var(--space-12px) var(--space-16px))'
        for selector in ('.results-table th', '.results-table td'):
            declarations = next(body for selectors, body, _ in self.component_rules if selectors == selector)
            self.assertEqual(declarations['padding'], expected)

    def test_expanded_forms_and_detail_headings_have_a_shared_content_gap(self):
        self.assertGreaterEqual(self.pixels(self.values(1440)['--heading-content-gap'], 1440), 12)
        self.assertRegex(self.css, r'\.raw-details>summary\+\*\{[^}]*margin-top:var\(--heading-content-gap,var\(--space-16px\)\)')
        self.assertRegex(self.css, r'\.detail-subheading\{[^}]*margin:[^;]*var\(--heading-content-gap,var\(--space-16px\)\)')

    def test_group_cards_use_fixed_desktop_track_minima_and_explicit_phone_columns(self):
        for selector, declarations, _ in self.component_rules:
            if selector == '.group-grid':
                self.assertNotIn('%', declarations.get('grid-template-columns', ''),
                                 'percentage track minima can collapse auto-repeat to one full-width card')
        for width, expected in ((1024, 'repeat(auto-fit,minmax(var(--group-card-min-width),1fr))'),
                                (1539, 'repeat(auto-fit,minmax(var(--group-card-min-width),1fr))'),
                                (1920, 'repeat(auto-fit,minmax(var(--group-card-min-width),1fr))'),
                                (390, 'repeat(2,minmax(0,1fr))'),
                                (320, 'minmax(0,1fr)')):
            applicable = [declarations['grid-template-columns'] for selector, declarations, conditions
                          in self.component_rules if selector == '.group-grid'
                          and 'grid-template-columns' in declarations and active(conditions, width)]
            self.assertEqual(applicable[-1], expected, f'group grid at {width}px')

    def test_help_trigger_stays_a_small_circle_even_with_an_older_token_sheet(self):
        values = self.values(1440)
        self.assertEqual(self.pixels(values['--help-trigger-size'], 1440), 24)
        self.assertEqual(self.pixels(values['--help-trigger-font-size'], 1440), 13)
        trigger = next(declarations for selector, declarations, _ in self.component_rules if selector == '.help-trigger')
        for dimension in ('width', 'height', 'min-width', 'min-height'):
            self.assertEqual(trigger.get(dimension), 'var(--help-trigger-size,24px)', dimension)
        self.assertEqual(trigger.get('font-size'), 'var(--help-trigger-font-size,13px)')
        self.assertEqual(trigger.get('aspect-ratio'), '1')
        self.assertEqual(trigger.get('flex'), 'none')
        self.assertEqual(trigger.get('line-height'), '1')
        self.assertEqual(self.pixels('var(--missing-cached-token,24px)', 1440), 24)
        self.assertEqual(self.pixels('var(--missing-cached-font,13px)', 1440), 13)

    def test_switch_help_is_beside_the_associated_label_without_nesting_in_it(self):
        tree = MarkupTree()
        tree.feed((STATIC / 'index.html').read_text(encoding='utf-8'))
        for identifier, disabled in (('parallel-run', False), ('allow-reset', True)):
            control = tree.ids[identifier]
            help_host = tree.ids[identifier + '-help-control']
            header = help_host['parent']
            self.assertIn('label-with-help', header['attrs'].get('class', '').split())
            labels = [node for node in header['children'] if node['tag'] == 'label']
            self.assertEqual(len(labels), 1)
            self.assertEqual(labels[0]['attrs'].get('for'), identifier)
            self.assertNotEqual(help_host['parent']['tag'], 'label', 'clicking help must not activate the switch')
            outer = control['parent']
            self.assertEqual(outer['tag'], 'div')
            self.assertIn('switch-row', outer['attrs'].get('class', '').split())
            self.assertIs(outer['children'][-1], control, 'the switch remains at the right edge')
            self.assertIs(header['parent']['parent'], outer, 'help stays with the label copy at the left')
            self.assertEqual(control['attrs'].get('type'), 'checkbox')
            self.assertEqual(control['attrs'].get('role'), 'switch')
            self.assertEqual('disabled' in control['attrs'], disabled)
            self.assertNotIn('checked', control['attrs'])

    def test_connection_dot_aligns_with_the_title_and_version_has_its_own_line(self):
        tree = MarkupTree()
        tree.feed((STATIC / 'index.html').read_text(encoding='utf-8'))
        dot, title, version = (tree.ids[identifier] for identifier in ('connection-dot', 'connection-label', 'server-version'))
        heading = dot['parent']
        self.assertIn('connection-heading', heading['attrs'].get('class', '').split())
        self.assertEqual([node['attrs'].get('id') for node in heading['children']], ['connection-dot', 'connection-label'])
        self.assertIs(title['parent'], heading)
        self.assertIs(version['parent'], heading['parent'])
        self.assertIn('local-card', version['parent']['attrs'].get('class', '').split())
        styles = next(declarations for selector, declarations, _ in self.component_rules if selector == '.connection-heading')
        self.assertEqual(styles['align-items'], 'center')
        self.assertIn('var(--action-gap,', styles['gap'])
        version_styles = next(declarations for selector, declarations, _ in self.component_rules if selector == '.local-card #server-version')
        self.assertIn('var(--status-marker-size,', version_styles['padding-inline-start'])
        self.assertIn('var(--action-gap,', version_styles['padding-inline-start'])
