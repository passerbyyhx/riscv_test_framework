# Database feature status

Test database is temporarily hidden while its interface is developed further.
The shared `DATABASE_FEATURE_ENABLED` setting in `web_console/settings.py`
defaults to `False`. Health and session responses publish that decision through
`features.database`; the browser uses it for navigation and data refresh.

In the default mode, the reconciliation worker continues storing finished local
reports but never constructs a database manager or checks or synchronizes a saved
connection. Local report browsing, CSV import, and report exports remain available.
Existing connections, credentials, database files, reports, and pending sync state
are retained without migration or deletion.

Database code and its existing HTTP endpoints remain available for development;
this flag controls the interface and automatic background work, not API access
authorization. Token, origin, and local host checks remain in force. Development
tests may explicitly pass `enable_database=True` to `create_app`; normal launchers
use the shared default. Re-enabling can resume saved connection synchronization,
so offline tests use a fake manager rather than a real database connection.
