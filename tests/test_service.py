"""The notes service, report.py and layers.py, without Docker."""
import io
import json
import os
import subprocess
import sys
import tarfile
import time
import urllib.request

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import layers  # noqa: E402
import report  # noqa: E402

PORT = "18303"


@pytest.fixture()
def service(tmp_path):
    env = dict(os.environ, PORT=PORT, DB_PATH=str(tmp_path / "notes.db"))
    env.pop("DB_HOST", None)
    proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "app.py")], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    banner = proc.stdout.readline()
    yield banner
    proc.terminate()
    proc.wait()


def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", data=data) as response:
        return response.status, json.loads(response.read())


def test_health_and_notes(service):
    assert "(database: sqlite)" in service
    assert call("/health") == (200, {"status": "ok", "database": "sqlite"})
    assert call("/notes", {"text": "first note"}) == (201, {"id": 1, "text": "first note"})
    assert call("/notes") == (200, [{"id": 1, "text": "first note"}])


def test_read_only_database_folder_stops_the_service(tmp_path):
    folder = tmp_path / "data"
    folder.mkdir()
    folder.chmod(0o500)
    env = dict(os.environ, PORT=PORT, DB_PATH=str(folder / "notes.db"))
    env.pop("DB_HOST", None)
    run = subprocess.run([sys.executable, os.path.join(ROOT, "app.py")], env=env,
                         capture_output=True, text=True, timeout=10)
    assert run.returncode == 1
    assert "cannot open the sqlite database" in run.stderr


def test_password_file_wins(tmp_path, monkeypatch):
    import app
    secret = tmp_path / "db_password"
    secret.write_text("from-a-file\n")
    monkeypatch.setenv("DB_PASSWORD", "from-the-environment")
    monkeypatch.setenv("DB_PASSWORD_FILE", str(secret))
    assert app.db_password() == "from-a-file"


def test_report_reads_capabilities_and_limits():
    fields = {"Uid": "65532\t65532\t65532\t65532", "CapBnd": "00000000a80425fb", "CapEff": "0",
              "NoNewPrivs": "0", "Seccomp": "2"}
    text = report.report(fields, False, None, None)
    assert "capabilities kept:  14" in text
    assert "net_bind_service" in text and "sys_admin" not in text
    assert "no new privileges:  no" in text
    locked = report.report(dict(fields, CapBnd="0", NoNewPrivs="1"), True, 128 * 2**20, 64)
    assert "capabilities kept:  0" in locked
    assert "no new privileges:  yes" in locked
    assert "root file system:   read-only" in locked
    assert "memory limit:       128 MiB" in locked
    assert "process limit:      64" in locked


def tar_bytes(files, gzip=False):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz" if gzip else "w") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def test_layers_finds_a_file_deleted_in_a_later_layer(tmp_path, capsys):
    config = {"history": [{"created_by": "WORKDIR /app", "empty_layer": True},
                          {"created_by": "COPY . . # buildkit"},
                          {"created_by": "RUN /bin/sh -c rm -rf secrets # buildkit"}]}
    saved = tmp_path / "image.tar"
    files = {
        "manifest.json": json.dumps([{"Config": "config.json",
                                      "Layers": ["one.tar", "two.tar"]}]).encode(),
        "config.json": json.dumps(config).encode(),
        "one.tar": tar_bytes({"app/secrets/db_password.txt": b"practice\n"}, gzip=True),
        "two.tar": tar_bytes({"app/.wh.secrets": b""}),
    }
    saved.write_bytes(tar_bytes(files))
    layers.main(str(saved), "app/secrets")
    out = capsys.readouterr().out
    assert "layer 1: COPY . ." in out
    assert "adds    app/secrets/db_password.txt" in out
    assert "practice" in out
    assert "layer 2: RUN /bin/sh -c rm -rf secrets" in out
    assert "deletes app/secrets" in out
    layers.main(str(saved), "nothing-here")
    assert "no layer adds or deletes anything named nothing-here" in capsys.readouterr().out


def test_no_lesson_numbers_in_shown_files():
    for name in ("app.py", "report.py", "layers.py", "Dockerfile", "compose.yaml"):
        text = open(os.path.join(ROOT, name)).read().lower()
        assert "lesson" not in text and "week" not in text
