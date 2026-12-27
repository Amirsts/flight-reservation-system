"""Load the original SQL file into a TEST database (the file is only read)."""
import re

from django.conf import settings

SQL_FILE = settings.BASE_DIR / "database" / "flight_reservation_complete_v2.sql"


def load_sample_data(connection):
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE()")
        current = cursor.fetchone()[0]
        # The script drops tables, so refuse anything that is not a test database.
        if not current or not current.startswith("test_"):
            raise RuntimeError(f"Refusing to load sample SQL into database {current!r}")

        text = SQL_FILE.read_text(encoding="utf-8")
        text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("--"))
        for statement in re.split(r";\s*$", text, flags=re.MULTILINE):
            statement = statement.strip()
            # Skip database selection (it names the real database) and check queries.
            if statement and not statement.upper().startswith(("CREATE DATABASE", "USE ", "SELECT")):
                cursor.execute(statement.replace("%", "%%"), [])
