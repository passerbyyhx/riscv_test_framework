# Typography validation scope

The offline typography checks validate shared font roles, minimum text sizes,
responsive CSS declarations, and local overflow constraints. They do not measure
browser layout or prove that cards occupy the expected number of columns.

The first readability change incorrectly used a percentage-dependent minimum in
the instruction grid's auto-repeat rules. Its static test accepted that form,
while the browser displayed full-width single-column cards. The corrected
contract uses a fixed length for desktop auto-fit tracks, with explicit two-column
phone and one-column narrow-phone overrides. Existing card markup, labels and
selection behavior are retained. Browser verification of the resulting columns
is required separately from the offline tests.

## Measured follow-up — 2026-11-12

Independent headless Chrome/Blink used the real final CSS and representative
instruction-card markup at exact 3840, 2560, 1920, 1280 and 390px frame viewports.
Both desktop rail states retained 24px content gutters (18px on mobile), with no
page/main horizontal overflow. Desktop rail widths were 288/72px; group columns
remained multi-column. Toggle and the first six navigation-icon vertical centers
were identical between rail states. Normal transitions measured 180ms; forced
reduced-motion mode measured 0s.

The supplied sidebar recording exposed a separate intermediate-frame footer
reflow. A real requestAnimationFrame probe first reproduced the vertical jump.
After reserving footer row heights and preventing transient wrapping, 40 sampled
frames across expansion and collapse measured 0px range for the footer top,
connection dot and appearance icon. End-position checks alone had missed this.

All ten help definitions were rendered in Blink at 390x844 and 1920x1200.
Twenty cases passed: 16px help text, 8px paragraph gaps, explicit definition line
breaks, viewport bounds and content reachability. Long explanations use concise
colon definitions; the three status definitions occupy separate logical lines.
These checks use isolated test profiles, not the user's existing tab, browser
zoom or assistive technology. Local probe results remain under
`.toolchains/ui_geometry_probe/` and are not release artifacts.
