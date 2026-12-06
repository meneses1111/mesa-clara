from pathlib import Path

MIGRATIONS = Path(__file__).with_name("migrations")


def migrate(pool):
    with pool.connection() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (0x4D455341,))
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migration (version TEXT PRIMARY KEY)")
        applied = {row["version"] for row in conn.execute("SELECT version FROM schema_migration")}
        for script in sorted(MIGRATIONS.glob("*.sql")):
            if script.name not in applied:
                conn.execute(script.read_text(encoding="utf-8"), prepare=False)
                conn.execute("INSERT INTO schema_migration (version) VALUES (%s)", (script.name,))
