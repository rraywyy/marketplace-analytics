"""Запуск подготовленной локальной установки Windows, без системных служб."""
import os
import subprocess
import time

import requests
from market.config import DATA, ROOT

RUNTIME = ROOT / "runtime"
CTL = RUNTIME / "pg/bin/pg_ctl.exe"
CLUSTER = DATA / "cluster"


def postgres():
    if not CTL.exists() or not CLUSTER.exists():
        raise SystemExit("Нет локального кластера. Для чистой установки см. README, раздел Docker.")
    if subprocess.run([CTL, "-D", CLUSTER, "status"], stdout=subprocess.DEVNULL).returncode:
        options = "-h 127.0.0.1 -p 55438 -c shared_buffers=128MB -c max_connections=75"
        subprocess.run([CTL, "-D", CLUSTER, "-l", DATA / "pg.log", "-o", options, "-w", "start"],
                       check=True, creationflags=subprocess.CREATE_NO_WINDOW)


def healthy():
    try:
        session = requests.Session()
        session.trust_env = False
        return session.get("http://127.0.0.1:3300/api/health", timeout=3).ok
    except requests.RequestException:
        return False


def start():
    postgres()
    if not healthy():
        from jdk4py import JAVA
        env = dict(os.environ, MB_DB_TYPE="postgres", MB_DB_DBNAME="mbapp", MB_DB_USER="mbapp",
                   MB_DB_HOST="127.0.0.1", MB_DB_PORT="55438", MB_JETTY_HOST="127.0.0.1",
                   MB_JETTY_PORT="3300", MB_ANON_TRACKING_ENABLED="false",
                   MB_LOAD_SAMPLE_CONTENT="false", MB_PLUGINS_DIR=str(RUNTIME / "plugins"))
        with (DATA / "mb.log").open("ab") as log:
            proc = subprocess.Popen([JAVA.with_suffix(".exe"), "-Xmx1g", "--add-opens",
                                     "java.base/java.nio=ALL-UNNAMED", "-jar", RUNTIME / "metabase.jar"],
                                    env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
        (DATA / "java.pid").write_text(str(proc.pid))
        for _ in range(120):
            if healthy():
                break
            if proc.poll() is not None:
                raise SystemExit("Metabase остановился. Проверьте data/mb.log")
            time.sleep(2)
        else:
            raise SystemExit("Metabase пока не готов. Проверьте data/mb.log")
    print("http://127.0.0.1:3300/dashboard/1")


if __name__ == "__main__":
    start()
