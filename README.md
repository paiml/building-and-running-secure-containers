# Building and Running Secure Containers: examples

A small notes service with a database, and the steps that make its image safer to build
and its containers safer to run: first with Docker, then with Docker Compose. Each step
is the same three moves: check the image or container as it is, make one small change,
and run the same check again.

Everything runs on your own computer, at `127.0.0.1:8303`. The files in `secrets/` are
made-up practice values, there to be found: never put a real password in them.

## Setup

You need:

* [Docker](https://docs.docker.com/get-started/get-docker/), Docker Engine or Docker
  Desktop, with Docker Compose (`docker compose version`).
* [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python 3.13
  and the pinned packages for `layers.py` and the tests. Nothing else runs on your
  computer: the service itself runs in containers.
* `curl` and `patch`, which most systems already have.

Hadolint, the Dockerfile linter, is never installed: it runs from its pinned image,
`hadolint/hadolint:v2.15.1`.

Then, from the root of this repository, build the image and start it:

```bash
docker build -t notes-service .
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 notes-service
curl http://127.0.0.1:8303/health
```

You should see `{"status": "ok", "database": "sqlite"}`. Stop it with `docker stop notes`
before starting it again with other options.

## What's here

* `app.py`: the service. `/health` says it's alive and which database it uses; `/notes`
  lists notes (GET) and adds one (POST, `{"text": "..."}`). On its own it keeps notes in
  SQLite at `DB_PATH`; with `DB_HOST` set, in PostgreSQL.
* `Dockerfile`: the recipe for its image, with a few weak spots on purpose.
* `compose.yaml`: the service and a PostgreSQL database, with a few weak spots too.
* `report.py`: prints what a container's main process is allowed to do (user,
  capabilities, no new privileges, seccomp, read-only root, memory and process limits).
  Run it inside a container: `docker run --rm notes-service report.py` once the image is
  distroless, or `docker exec notes python3 report.py`.
* `layers.py`: looks through every layer of a saved image (`docker save`) for a path.
* `build-secret/`: a three-line example of a build secret.
* `fixes/`: each change, as a patch or a file, applied in order below.

## The changes, in order

They build on each other, so apply them in this order. `LESSONS.md` lists every command
the lessons type.

1. `patch Dockerfile fixes/pin-uv.patch`: uv pinned, no pip cache (Hadolint passes)
2. `cp fixes/dockerignore .dockerignore`: secrets, tests and extras stay out of the build
3. `cp fixes/Dockerfile.stages Dockerfile`: a two-stage build; uv stays behind
4. `patch Dockerfile fixes/distroless.patch`: a distroless final stage, no shell
5. `patch Dockerfile fixes/pin-digests.patch`: both base images pinned by digest
6. Run the container with `--cap-drop ALL`, `--read-only -v notes-data:/data`,
   `--security-opt no-new-privileges`, `--memory 128m --pids-limit 64`
7. `docker compose up -d`: the app with PostgreSQL
8. `patch compose.yaml fixes/networks.patch`: front and back networks, the database's port
   no longer published
9. `patch compose.yaml fixes/compose-secret.patch`: the password as a Compose secret
10. `patch compose.yaml fixes/harden-web.patch` and `fixes/harden-db.patch`: every service
    hardened

Rebuild the image after each Dockerfile change (`docker build -t notes-service .`), and
run `docker compose up -d` after each Compose change. To start over, copy the `Dockerfile`
and `compose.yaml` from a fresh clone, remove `.dockerignore`, and run
`docker compose down -v` to remove the app's containers, networks and database volume.

## Notes for your system

* The starting `compose.yaml` publishes the database on port 5432. If something on your
  computer already uses that port, `docker compose up` says so: stop it first, or apply
  `fixes/networks.patch` first, which removes that published port.
* `report.py` shows a process limit even when none is set: that number is your system's
  own ceiling for the container, not one Docker sets, and it differs from computer to
  computer.
* The secret files must be readable by the containers' users. They are, as cloned
  (`chmod 644 secrets/*.txt` if your copy says otherwise).

## Tests

`uv run pytest` runs the service, `report.py` and `layers.py` without Docker.
