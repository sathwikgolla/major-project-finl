"""Start the local Django project with its dedicated loopback SQL instance."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

import MySQLdb

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / ".private" / "xampp.json"
DATABASE = "a_multiperspective_fraud_detection"


def ready(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def start_database(config):
    port = int(config["port"])
    if not ready(port):
        proc = subprocess.Popen(
            [
                config["server"],
                "--defaults-file=" + config["defaults"],
                "--bind-address=127.0.0.1",
                f"--port={port}",
            ],
            cwd=config["basedir"],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        for _ in range(60):
            if ready(port):
                break
            if proc.poll() is not None:
                raise SystemExit("SQL startup failed. Check the MariaDB error log.")
            time.sleep(0.5)
    connection = MySQLdb.connect(
        host="127.0.0.1",
        port=port,
        user=config["user"],
        passwd=config["password"],
        db=DATABASE,
        connect_timeout=5,
    )
    with connection.cursor() as cursor:
        cursor.execute("SELECT @@datadir, VERSION(), DATABASE()")
        folder, version, name = cursor.fetchone()
        if (Path(config["basedir"]) / folder).resolve() != Path(
            config["datadir"]
        ).resolve():
            raise SystemExit("Unexpected SQL data directory. Check the database port.")
        print(f"Connected to {version} / {name} on port {port}", flush=True)
    connection.close()


if __name__ == "__main__":
    os.chdir(ROOT)
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    start_database(config)
    os.environ.update(FRAUD_LOCAL="0", DJANGO_DEBUG="1", PYTHONDONTWRITEBYTECODE="1")
    for name in ("MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_PORT"):
        os.environ.pop(name, None)
    args = sys.argv[1:] or ["runserver", "127.0.0.1:8018", "--noreload"]
    if args[0] == "runserver" and ready(8018):
        raise SystemExit(
            "Port 8018 is already in use. Close the previous Django server before restarting."
        )
    sys.exit(subprocess.call([sys.executable, "manage.py", *args]))
