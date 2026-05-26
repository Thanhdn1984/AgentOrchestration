# Local Docker Compose security boundary

The default API and worker profiles do not mount `/var/run/docker.sock` from the host. A worker that can access the host Docker socket can control the host container runtime, so socket access must stay out of normal local development flows.

Container-build tasks are isolated behind the opt-in `builder` profile:

```bash
docker compose -f infra/docker-compose.yml --profile worker up
# build-capable flow, explicit only:
docker compose -f infra/docker-compose.yml --profile worker --profile builder up
```

The `builder` service runs a separate Docker-in-Docker daemon and stores its graph in the `ao-builder-graph` volume. Treat this profile as privileged local infrastructure: enable it only for jobs that need image builds, avoid secrets in build contexts, and tear it down after use when not needed.
