"""Create a private, short-lived cluster. Never accept a DSN or reuse a server."""

import os
import secrets
import shutil
import socket
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import psycopg
from psycopg import sql
from psycopg_pool import ConnectionPool

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def disposable_postgres(*, evidence=False, experiments=False):
    bindir = os.environ.get("PG_BINDIR")
    if not bindir:
        server = shutil.which("postgres")
        if not server:
            raise RuntimeError("Set PG_BINDIR to the PostgreSQL server bin directory")
        bindir = Path(server).resolve().parent
    # Ignore libpq service, endpoint, authentication and session overrides.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PG")}
    scratch = ROOT / ".local"
    scratch.mkdir(exist_ok=True)
    with (
        patch.dict(os.environ, env, clear=True),
        TemporaryDirectory(dir=scratch, prefix="pg-test-") as tmp,
    ):
        data = Path(tmp) / "data"
        password = secrets.token_urlsafe(32)
        subprocess.run(
            [
                Path(bindir) / "initdb",
                "-D",
                data,
                "-U",
                "lab_owner",
                "--pwfile=/dev/stdin",
                "--auth-host=scram-sha-256",
                "--auth-local=reject",
                "--no-sync",
                "--locale=C",
                "--encoding=UTF8",
            ],
            input=password + "\n",
            text=True,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        ctl = [Path(bindir) / "pg_ctl", "-D", data, "-w", "-s"]
        log = Path(tmp) / "postgres.log"
        try:
            subprocess.run(
                [*ctl, "-l", log, "-o", f"-h 127.0.0.1 -p {port} -k '' -F", "start"],
                check=True,
            )
            endpoint = {"host": "127.0.0.1", "port": port, "dbname": "postgres"}
            role = "assurance_evidence" if evidence else "assurance_catalogue"
            reader_password = secrets.token_urlsafe(32)
            study_password = secrets.token_urlsafe(32)
            with psycopg.connect(
                **endpoint, user="lab_owner", password=password, autocommit=True
            ) as owner:
                with owner.transaction():
                    owner.execute("CREATE ROLE assurance_catalogue")
                    owner.execute("CREATE ROLE assurance_evidence")
                    owner.execute("CREATE ROLE assurance_experiments")
                    if experiments:
                        owner.execute(
                            sql.SQL("ALTER ROLE assurance_experiments LOGIN PASSWORD {}").format(
                                sql.Literal(study_password)
                            )
                        )
                    owner.execute(
                        sql.SQL("ALTER ROLE {} LOGIN PASSWORD {}").format(
                            sql.Identifier(role), sql.Literal(reader_password)
                        )
                    )
                    for path in sorted((ROOT / "migrations").glob("*.sql")):
                        owner.execute(path.read_text(encoding="utf-8"))
                with ConnectionPool(
                    kwargs={**endpoint, "user": role, "password": reader_password},
                    min_size=1,
                    max_size=1,
                    timeout=5,
                    open=False,
                ) as pool:
                    if experiments:
                        with ConnectionPool(
                            kwargs={
                                **endpoint,
                                "user": "assurance_experiments",
                                "password": study_password,
                            },
                            min_size=1,
                            max_size=2,
                            timeout=5,
                            open=False,
                        ) as experiment_pool:
                            yield owner, pool, experiment_pool
                    else:
                        yield owner, pool
        finally:
            if (data / "postmaster.pid").exists():
                subprocess.run([*ctl, "-m", "fast", "stop"], check=True)
