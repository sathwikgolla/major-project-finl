"""Configure a new local XAMPP installation without overwriting existing data."""

import argparse
import getpass
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
from time import sleep

import MySQLdb
from run_sql import CONFIG, DATABASE, ROOT, ready, start_database


def provision(base, port):
    server = base / "mysql/bin/mysqld.exe"
    defaults = base / "mysql/bin/my.ini"
    data = base / "mysql/data"
    if not (server.is_file() and defaults.is_file() and data.is_dir()):
        raise SystemExit("Check --xampp. Expected an installed XAMPP MySQL folder.")
    if not ready(port):
        process = subprocess.Popen(
            [
                str(server),
                f"--defaults-file={defaults}",
                "--bind-address=127.0.0.1",
                f"--port={port}",
            ],
            cwd=base,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        for _ in range(60):
            if ready(port):
                break
            if process.poll() is not None:
                raise SystemExit(
                    "MariaDB did not start. Check mysql/data/mysql_error.log."
                )
            sleep(0.5)
    password = getpass.getpass("Local XAMPP root password (Enter if blank): ")
    with MySQLdb.connect(
        host="127.0.0.1", user="root", passwd=password, port=port
    ) as con:
        with con.cursor() as cur:
            cur.execute("SELECT @@datadir, VERSION()")
            directory, version = cur.fetchone()
            if (base / directory).resolve() != data.resolve():
                raise SystemExit("Another database is using this port. Check --port.")
            if "MariaDB" not in version or tuple(map(int, version.split(".")[:2])) < (
                10,
                5,
            ):
                raise SystemExit("Use XAMPP with MariaDB 10.5 or newer for Django 5.2.")
            cur.execute("SHOW DATABASES")
            if DATABASE in {row[0] for row in cur.fetchall()}:
                raise SystemExit(
                    "Database already exists. Restore the private configuration or use the existing project folder. No records changed."
                )
            config = dict(
                user="fraud_" + secrets.token_hex(5),
                password=secrets.token_urlsafe(32),
                port=port,
                server=str(server),
                defaults=str(defaults),
                basedir=str(base),
                datadir=str(data),
            )
            CONFIG.parent.mkdir(exist_ok=True, mode=0o700)
            sql = (ROOT.parent / "Database" / "create_database.sql").read_text(
                encoding="utf-8"
            )
            cur.execute(sql)
            cur.execute(
                "CREATE USER %s@'127.0.0.1' IDENTIFIED BY %s",
                (config["user"], config["password"]),
            )
            with CONFIG.open("x", encoding="utf-8") as f:
                json.dump(config, f)
            escaped = DATABASE.replace("_", r"\_")
            cur.execute(
                f"GRANT ALL PRIVILEGES ON `{escaped}`.* TO %s@'127.0.0.1'",
                (config["user"],),
            )


if __name__ == "__main__":
    os.chdir(ROOT)
    parser = argparse.ArgumentParser()
    parser.add_argument("--xampp", type=Path, default=Path("C:/xampp"))
    parser.add_argument("--port", type=int, default=3306)
    args = parser.parse_args()
    if not CONFIG.exists():
        provision(args.xampp.resolve(), args.port)
    start_database(json.loads(CONFIG.read_text(encoding="utf-8")))
    os.environ["FRAUD_LOCAL"] = "0"
    for key in ("MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_PORT"):
        os.environ.pop(key, None)
    subprocess.run([sys.executable, "manage.py", "migrate", "--noinput"], check=True)
    subprocess.run(
        [sys.executable, "manage.py", "check", "--database", "default"], check=True
    )
    print(
        "SQL setup complete. Use Create-Administrator.cmd and Train-SQL.cmd on a new installation."
    )
