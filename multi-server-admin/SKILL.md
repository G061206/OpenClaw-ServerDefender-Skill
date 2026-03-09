---
name: multi-server-admin
description: SSH-based multi-server operations for Linux hosts, including batch command execution, grouped host targeting, and quick security/docker checks. Use when users ask to manage multiple servers, run the same command across several hosts, perform routine inspections, or standardize ops checks from one place.
---

# Multi Server Admin

Use this skill to run one command across many servers with consistent output and basic guardrails.

## 1) Prepare host inventory

1. Copy `references/servers.example.json` to a local config file outside Git, e.g. `servers.local.json`.
2. Fill server entries:
   - `name`, `host`, `user`
   - optional: `port`, `groups`, `key`, `password`
3. Prefer SSH key authentication. Use `password` only when unavoidable.

## 2) Run operations

Script: `scripts/fleet_exec.py`

Common usage:

```bash
# Quick dry-run to verify target selection and SSH command generation
python3 scripts/fleet_exec.py --config servers.local.json --group prod --cmd "uptime" --dry-run

# Run one command on a group
python3 scripts/fleet_exec.py --config servers.local.json --group prod --cmd "df -h"

# Run predefined check from config.checks
python3 scripts/fleet_exec.py --config servers.local.json --check quick_security

# Run on specific hosts only
python3 scripts/fleet_exec.py --config servers.local.json --host prod-a --host vps-b --cmd "docker ps"
```

## 3) Safety and execution rules

- Start with `--dry-run` before real execution, especially with broad group filters.
- For write/destructive operations (`rm`, `reboot`, `systemctl restart`, firewall changes), require explicit user confirmation first.
- Keep default parallelism conservative (`--parallel 3`), then increase as needed.
- Report failures with host-level stderr and return code.

## 4) Typical checks to keep in config.checks

- `quick_security`: uptime, top CPU processes, listening ports, docker container status
- `disk_and_mem`: `df -h`, `free -h`
- `docker_health`: `docker ps`, `docker stats --no-stream`
- `service_status`: `systemctl --failed` or specific service checks

Update `checks` centrally so recurring operations are reusable and consistent.
