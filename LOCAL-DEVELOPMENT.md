# Run the CAWPILE Oasis locally

Run the commands from this repository with Docker Compose 2.24.4 or newer, the Docker Buildx plugin, and a running Docker engine. Check that `docker buildx version` works before building. On the Mac, use the Colima Docker context. The template runs NOMAD and NORTH as `linux/amd64`, so an ARM host needs x86 emulation. Port 80 on `127.0.0.1` must be available.

The local worker has a two-minute startup grace period to allow Python imports under x86 emulation.

Generate the two ignored environment files once, with owner-only permissions.

```sh
(umask 077; bash scripts/generate-env.sh)
```

Build the image and start the instance.

```sh
docker compose -f docker-compose.yaml -f compose.local.yaml config --quiet
docker compose -f docker-compose.yaml -f compose.local.yaml build app
docker compose -f docker-compose.yaml -f compose.local.yaml up -d --wait proxy cpu_worker
curl --fail http://localhost/backend/alive
```

Open `http://localhost` and sign in with a NOMAD account. The `cawpile` Compose project uses its own containers, volumes, and network. Keep the spreadsheet, exported archives, and import reports in the parent workspace or another private location outside the distro and plugin repositories.

The reading form is available through **New entry → CAWPILE Book Reading** inside a project. Search reading records at [CAWPILE](http://localhost/apps/cawpile).

The app list contains Entries and CAWPILE. The built-in ELN and Calculations app
entry points are excluded in `configs/nomad.yaml`. The CAWPILE schema remains
available through **Create from schema**.

New reading forms include **Find book metadata**. Its native buttons save pending
edits through NOMAD's edit endpoint, preserving unopened subsections, and launch the
reusable **Find book metadata** NOMAD action, collect candidates and editions,
and show checked-field proposals before applying changes. Ordinary saves and
reprocessing use stored data and do not query Open Library. Existing readings can
add the optional metadata-lookup subsection when needed. See the
[plugin workflow](https://github.com/JFRudzinski/nomad-plugin-cawpile#use-the-reading-form).

The dedicated `cpu_worker` uses the same local image. Keep one replica with
`temporal.cpu_worker.pool_size: 1` and `max_concurrent_activities: 1` so its shared
cache and one-request-per-second catalogue limit cover all lookups. Multiworker
scaling requires coordinated rate limiting before increasing these values.

The image build applies `scripts/patch_nomad_gui.py` to NOMAD GUI 2.0.1. This
uses the plugin's small JavaScript helper to order reading months newest first
and whole-star ratings highest first, in widgets and sidebar filters. The patch
also mounts the plugin's calendar-month histogram for the reporting-month field.
It uses the existing monthly count aggregation and NOMAD's search context,
including viewer permissions, other filters, and bar-click month selection. Its
initial view spans 12 calendar months ending at the latest matching record.
Moving the view does not change the search query. Calendar bins include months
with zero readings. The categorical month index avoids equal-duration timestamp
bins that could split a calendar month. No schema or record changes are needed.
The patch
checks the release bundle's SHA-256 and exact component fragments. When upgrading
NOMAD GUI, review and update this patch against the new Terms component before
building. Other Terms fields retain the upstream behavior. No entry reprocessing
is needed for ordering changes.

After updating the plugin commit in `pyproject.toml` and regenerating `uv.lock`, rebuild and recreate the app and both workers. Reload Nginx so it resolves the recreated app container.

```sh
docker compose -f docker-compose.yaml -f compose.local.yaml build app
docker compose -f docker-compose.yaml -f compose.local.yaml up -d --wait --no-build app worker cpu_worker
docker compose -f docker-compose.yaml -f compose.local.yaml exec -T proxy nginx -s reload
curl --fail http://localhost/backend/alive
```

Stop the instance and keep the local data.

```sh
docker compose -f docker-compose.yaml -f compose.local.yaml down
```
