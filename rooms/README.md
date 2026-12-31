# Shared demo rooms

Run one instance with Python 3.11+ via `ORIGINS=http://localhost:8000 python server.py` and serve the web directory on localhost port 8000. The two apps use port 8080 locally.

Create a sample room explicitly. The initial room contains freshly generated examples only. A link grants edit access to its holder. The fragment never travels in the page request. The room key is passed to this service in the Authorization header. Do not use real names, project data or financial records. Any link holder can make edits and there is no authenticated approval, payment or file upload. The service holds the latest snapshot in memory for up to two hours or until process restart. No database. Each write must supply the current revision. A stale client gets HTTP 409 and can export its own version before refreshing. Limits are 128 concurrent rooms, 64 KiB per update, 200 work packages or 350 ledger rows.
