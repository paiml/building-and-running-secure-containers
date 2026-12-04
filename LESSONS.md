# The commands from each lesson

Every command typed in the lesson videos, in order. Run them from the root of
this repository, after the setup in README.md.

## 2.1.2 Building and verifying a practice image

```bash
ls
cat Dockerfile
docker build -t notes-service .
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 notes-service
curl http://127.0.0.1:8303/health
curl -d '{"text": "first note"}' http://127.0.0.1:8303/notes
```

## 2.1.3 Linting a Dockerfile with Hadolint

```bash
docker run --rm -i hadolint/hadolint:v2.15.1 < Dockerfile
cat fixes/pin-uv.patch
patch Dockerfile fixes/pin-uv.patch
docker run --rm -i hadolint/hadolint:v2.15.1 < Dockerfile
echo $?
```

## 2.2.1 Finding a secret in an image's layers

```bash
grep -n secrets Dockerfile
ls secrets
docker run --rm notes-service ls
docker save notes-service -o notes.tar
uv run layers.py notes.tar app/secrets
```

## 2.2.2 Keeping files out of an image build

```bash
docker run --rm notes-service ls -a
cat fixes/dockerignore
cp fixes/dockerignore .dockerignore
docker build -t notes-service .
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 notes-service
curl http://127.0.0.1:8303/health
docker run --rm notes-service ls -a
docker save notes-service -o notes.tar
uv run layers.py notes.tar app/secrets
```

## 2.2.3 Passing a build secret without keeping it

```bash
cat build-secret/Dockerfile
docker build --no-cache -t token-demo build-secret
docker build --no-cache --secret id=build_token,src=secrets/build_token.txt -t token-demo build-secret
docker history token-demo
```

## 2.3.2 Splitting a build into stages

```bash
docker images notes-service
docker run --rm --entrypoint uv notes-service --version
cat fixes/Dockerfile.stages
cp fixes/Dockerfile.stages Dockerfile
docker build -t notes-service .
docker run --rm --entrypoint uv notes-service --version
docker images notes-service
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 notes-service
curl http://127.0.0.1:8303/health
```

## 2.3.4 Switching to a distroless image and verifying

```bash
docker run --rm --entrypoint sh notes-service -c pwd
cat fixes/distroless.patch
patch Dockerfile fixes/distroless.patch
docker build -t notes-service .
docker run --rm --entrypoint sh notes-service -c pwd
docker images notes-service
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 notes-service
curl http://127.0.0.1:8303/health
```

## 2.3.5 Pinning a base image by its digest

```bash
docker images notes-service
grep FROM Dockerfile
docker pull gcr.io/distroless/python3-debian13:nonroot
cat fixes/pin-digests.patch
patch Dockerfile fixes/pin-digests.patch
docker build -t notes-service .
docker images notes-service
```

## 3.1.1 Dropping and verifying capabilities

```bash
docker run --rm notes-service report.py
docker run --rm --cap-drop ALL notes-service report.py
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 --cap-drop ALL notes-service
curl http://127.0.0.1:8303/health
```

## 3.1.2 Running with a read-only file system

```bash
docker run --rm --read-only notes-service
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 --read-only -v notes-data:/data notes-service
curl -d '{"text": "saved on a volume"}' http://127.0.0.1:8303/notes
docker exec notes python3 report.py
```

## 3.1.3 Blocking privilege escalation in a container

```bash
docker run --rm notes-service report.py
docker run --rm --security-opt no-new-privileges notes-service report.py
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 --security-opt no-new-privileges notes-service
curl http://127.0.0.1:8303/health
```

## 3.1.5 Setting and verifying resource limits

```bash
docker run --rm notes-service report.py
docker run --rm --memory 128m --pids-limit 64 notes-service report.py
docker run --rm --memory 64m notes-service -c "bytearray(200_000_000)"
echo $?
docker run -d --rm --name notes -p 127.0.0.1:8303:8303 --memory 128m --pids-limit 64 notes-service
curl http://127.0.0.1:8303/health
```

## 3.2.2 Starting a practice app with Compose

```bash
head -n 15 compose.yaml
tail -n 16 compose.yaml
docker compose up -d
curl http://127.0.0.1:8303/health
curl -d '{"text": "kept in postgres"}' http://127.0.0.1:8303/notes
docker compose logs web
```

## 3.2.4 Separating and verifying service networks

```bash
docker compose port db 5432
cat fixes/networks.patch
patch compose.yaml fixes/networks.patch
docker compose up -d
docker compose port db 5432
docker run --rm --network notes_front postgres:18.7-alpine pg_isready -h db
curl http://127.0.0.1:8303/health
```

## 3.2.5 Passing a secret to a service in Compose

```bash
docker inspect notes-db-1 | grep PASSWORD
cat fixes/compose-secret.patch
patch compose.yaml fixes/compose-secret.patch
docker compose up -d
docker inspect notes-db-1 | grep PASSWORD
curl http://127.0.0.1:8303/health
```

## 3.3.1 Hardening every service in a Compose file

```bash
cat fixes/harden-web.patch
patch compose.yaml fixes/harden-web.patch
cat fixes/harden-db.patch
patch compose.yaml fixes/harden-db.patch
docker compose up -d
curl http://127.0.0.1:8303/health
```

## 3.3.2 Verifying the hardened app

```bash
docker compose exec web python3 report.py
docker compose exec db id
docker compose exec db touch /test
docker compose port db 5432
grep -c docker.sock compose.yaml
docker run --rm --network notes_front postgres:18.7-alpine pg_isready -h db
curl -d '{"text": "hardened and working"}' http://127.0.0.1:8303/notes
```
