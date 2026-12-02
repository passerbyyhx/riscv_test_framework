# Console component inventory and spacing standard

The standard has three layers: semantic roles in `tokens.css`, shared components
in `app.css`, and page composition. Change a role before adding per-page values.
Existing pixel primitives remain literal compatibility values. New spacing-role
consumers include a legacy primitive fallback for mixed cached asset versions.

## Reading scale

Body, tables, controls, labels and navigation use 1.125rem (18px with the default
16px browser root). Help, metadata, code, table headers and small buttons use
1rem (16px); badges use .875rem (14px); section headings use 1.375rem (22px).
Controls have a 3rem (48px) minimum height. Page headings remain 32-40px.
The help trigger is an independent 24px circle with a 13px question mark; it does
not grow with reading text or control height. Brand size is also independent.

## Workspace and navigation widths

The functional workspace fills the viewport after reserving navigation width;
`--content-max-width` is `none`. Shared gutters remain 24px on desktop, rather
than leaving an unused reading-column margin on wide screens. The desktop
sidebar is 18rem (288px) expanded and 4.5rem (72px) collapsed. The same active
`--sidebar-width` drives both sidebar width and the workspace's left margin.
Collapse preserves the RV mark, navigation icons, appearance icon, connection
marker and an always reachable expansion button. Hidden text remains available
through accessible labels and name hints. This browser remembers the preference;
storage failure does not prevent toggling. At widths up to 700px the existing
horizontal navigation remains and the desktop toggle is hidden.

The toggle shares a fixed-height row with WORKSPACE. This row is retained in
collapsed mode, as are navigation row heights, keeping the toggle and navigation
icons at the same vertical positions. Desktop rail width and workspace offset
animate together for 180ms; the reduced-motion preference disables transitions.
The footer retains its heading/version/appearance row heights in both states.
Hidden footer text reserves its vertical space, stays on one line and is clipped
inside the moving rail, preventing temporary wrapping from lifting the footer
during expansion. Check intermediate animation frames as well as end positions.

Instruction cards remain a grid. Their copy reads `01 ADD 392 Cases`, with
number, instruction and count in that order. The shared 14rem desktop track
minimum normally accommodates one line; narrower phone tracks wrap the copy
without shrinking text. The checkbox centers on the first line rather than the
full height of wrapped copy.

## Spacing roles

Values below use the default browser root. All spacing follows a four-pixel rhythm.

| Role | Value | Boundary |
| --- | --- | --- |
| `--layout-gap` | 24px | Main cards and card stacks |
| `--card-padding` | 24px; compact breakpoint 20px | Cards, note cards, device cards and dialogs |
| `--heading-content-gap` | 16px | Heading to content, list or expanded material |
| `--subheading-gap` | 20px | Space before an internal section heading |
| `--label-control-gap` | 8px | Label to control or supporting description |
| `--field-gap` | 20px | Form fields and content blocks |
| `--list-row-gap` | 12px | Repeated candidates, checks and activity rows |
| `--row-block-padding` / `--row-inline-padding` | 12px / 16px | Candidate and dependency rows; common badge right inset |
| `--action-gap` | 8px | Buttons, adjacent help and related actions |
| `--detail-padding` | 16px | Progress containers, logs, details and filter panels |
| `--metadata-gap` | 8px | Primary information to supporting information |
| `--form-column-gap` | 16px | Form and key/value columns |
| `--control-block-padding` / `--control-inline-padding` | 8px / 12px | Input and button interiors |
| `--status-block-padding` / `--status-inline-padding` | 4px / 8px | Badge interiors |
| `--table-block-padding` / `--table-inline-padding` | 12px / 16px | Header and body cells; compose `--table-cell-padding` |

## Existing component families

| Family | Actual selectors | States and behavior | Shared contract |
| --- | --- | --- | --- |
| Shell and navigation | `.sidebar`, `.sidebar-header`, `.sidebar-toggle`, `.main`, `.topbar`, `.nav-link`, `#main-nav` | active, expanded, collapsed, focus, narrow-screen scrolling, feature hidden, light/dark | Fluid workspace; shared rail widths; labels stay accessible in icon-only mode |
| Cards and composition | `.card`, `.note-card`, `.device-tile`, `.stack`, `.workspace-grid`, `.split-layout` | regular, compact breakpoint, empty content | Card padding and layout gap; retain existing layout types |
| Headings | `.page-title`, `.section-title`, `.page-heading`, `.card-heading`, `.detail-subheading` | page, card and internal section headings | Heading-to-content gap; internal headings also have a preceding section gap |
| Forms and supporting text | `.field`, `.form-grid`, `.input-action`, `.help`, `.field-error`, `.label-with-help` | placeholder, entered, focus, invalid, disabled | Field gap 20, label gap 8, readable supporting text |
| Selects | `.field select` | placeholder, selected, focus, disabled | Control padding plus a separate indicator inset and content reservation |
| Switches | `.switch-row`, `.switch-copy` | unchecked, checked, disabled | Help is a sibling of the explicit label; switch stays right, description stays below |
| Checkbox cards | `.group-grid`, `.group-choice`, `.board-choice`, `.board-choice-list` | checked, unchecked, device availability | Preserve selection and column algorithms; row/action spacing inside cards |
| Buttons and menus | `.button`, `.button.small`, `.button-row`, `.control-menu` | primary, secondary, quiet, danger, hover, focus, disabled, busy, expanded menu | Action gap 8; states consume their corresponding semantic roles |
| Status and notices | `.pill`, `.inline-notice`, `.toast`, `.status-dot`, `.connection-heading` | success, warning, error, info, subtle, online/offline | Shared badge padding; connection dot aligns with its title, version stays on a separate aligned line |
| Lists and checks | `.record-list`, `.record-button`, `.validation-list`, `.validation-row`, `.dependency-fact`, `.activity-list`, `.activity-row` | selected, running, completed, missing, unavailable | Row gap 12; candidate and dependency rows share 12/16 insets for Pass and Yes badges |
| Tables | `.table-wrap`, `.results-table`, `.report-library-list`, `.report-library-table` | hover, selected report, expanded Detail, no matches | Shared header/body padding; retain local scrolling and table presentation |
| Progress | `.progress-block`, `.progress-label`, `.progress-track`, `.stage-list`, `.job-stage-header` | known total, indeterminate, finished, failed, reduced motion | Current and recorded stages share container padding; dots stay centered; counts retain their meaning |
| Disclosures | `.raw-details`, `.activity-summary`, `.latest-job` | open, closed, focus | Shared summary-to-content gap; detail headings own the following list gap without a second top margin |
| Tooltips | `.help-tip`, `.help-trigger`, `.tooltip-content` | hover, focus, click to pin, Escape and outside-click dismissal | Independent small circle, row padding, viewport scrolling and the existing safe text API |
| Confirmation dialogs | `.confirmation-dialog` | open, cancel, Escape, confirm, disabled | Card padding, heading gap and action gap; authorization logic is unchanged |
| Metadata and code | `.record-caption`, `.key-value`, `.key-value-list`, `.report-meta`, `.compact-pre`, `.log-output` | recorded, missing, scrolling, expanded | 16px text, metadata gap 8, detail padding 16; preserve exact evidence |
| Pagination | `.pagination` | previous, next, disabled, more history, end of history | Action gap 8; preceding block gap 12 |
| Empty states | `.empty-state`, `.empty-inline` | initial, no search matches, no devices | Shared layout/detail spacing; unexecuted work is not passing work |

## Explicit consistency rules

Candidate models and Parameters use the same internal-heading roles. A heading
owns the 16px space before its list; the list adds no second top margin. Candidate
names have an 8px metadata gap before Source and Matched fields. Catalog summary
to upload field uses the same heading-to-content role.

Header and body cells share table padding. Candidate validation badges and
dependency Yes/No values share row inline padding. Current and recorded progress
use the same `.stage-list` padding rather than compensating for dot indentation.
The connection version indentation is derived from the shared marker size and
action gap, so the dot aligns with the title rather than the whole two-line block.

## Validation scope

Offline contracts check role values, legacy fallbacks, component and breakpoint
consistency, label associations, interaction states and existing business flows.
They do not measure browser pixel geometry. Verify card columns, badge right
edges, candidate spacing, tooltip circles, connection status alignment and
expanded content separately in the browser at normal zoom.

Long help explanations use separate text paragraphs, divided by meaning rather
than arbitrary character counts. Paragraphs share the metadata gap (8px);
single-topic short explanations stay in one paragraph. Definitions use concise
`Label: explanation` lines; separate status definitions retain their line breaks.
Help text remains literal
text, with the same readable font, focus/hover behavior, viewport cap and scrolling.

All dependencies reuses the existing validation-list and status-row components.
Each row keeps profile readiness separate from its operation outcome; aggregate
results never become an unlabeled JSON block or invented child job IDs.
See `ALL_DEPENDENCIES.md` for operation and ownership boundaries.
