# Run the CAWPILE Oasis locally

Run the commands from this repository with Docker Compose 2.24.4 or newer, the Docker Buildx plugin, and a running Docker engine. Check that `docker buildx version` works before building. On the Mac, use the Colima Docker context. The template runs NOMAD and NORTH as `linux/amd64`, so an ARM host needs x86 emulation. Port 80 on `127.0.0.1` must be available.

Generate the two ignored environment files once, with owner-only permissions.

```sh
(umask 077; bash scripts/generate-env.sh)
```

Build the image and start the instance.

```sh
docker compose -f docker-compose.yaml -f compose.local.yaml config --quiet
docker compose -f docker-compose.yaml -f compose.local.yaml build app
docker compose -f docker-compose.yaml -f compose.local.yaml up -d --wait proxy
curl --fail http://localhost/backend/alive
```

Open `http://localhost` and sign in with a NOMAD account. The `cawpile` Compose project uses its own containers, volumes, and network. Keep the spreadsheet, exported archives, and import reports in the parent workspace or another private location outside the distro and plugin repositories.

Stop the instance and keep the local data.

```sh
docker compose -f docker-compose.yaml -f compose.local.yaml down
```
