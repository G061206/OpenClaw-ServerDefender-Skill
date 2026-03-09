#!/usr/bin/env python3
import argparse
import concurrent.futures
import json
import os
import shlex
import subprocess
import sys
from typing import Any, Dict, List


def load_config(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def select_servers(cfg: Dict[str, Any], names: List[str], groups: List[str]) -> List[Dict[str, Any]]:
    servers = cfg.get("servers", [])
    if names:
        wanted = set(names)
        servers = [s for s in servers if s.get("name") in wanted]
    if groups:
        gset = set(groups)
        servers = [s for s in servers if gset.intersection(set(s.get("groups", [])))]
    return servers


def build_ssh_cmd(defaults: Dict[str, Any], s: Dict[str, Any], remote_cmd: str, timeout: int) -> List[str]:
    user = s.get("user")
    host = s.get("host")
    port = str(s.get("port", defaults.get("port", 22)))
    if not user or not host:
        raise ValueError(f"invalid server entry: {s}")

    ssh_opts = s.get("ssh_options", defaults.get("ssh_options", []))
    cmd = ["ssh", "-p", port, *ssh_opts, f"{user}@{host}", remote_cmd]

    key = s.get("key")
    if key:
        cmd = ["ssh", "-i", os.path.expanduser(key), "-p", port, *ssh_opts, f"{user}@{host}", remote_cmd]

    password = s.get("password")
    if password:
        cmd = ["sshpass", "-p", password] + cmd

    return cmd


def run_one(defaults: Dict[str, Any], server: Dict[str, Any], remote_cmd: str, timeout: int, dry_run: bool = False) -> Dict[str, Any]:
    name = server.get("name", f"{server.get('user')}@{server.get('host')}")
    try:
        cmd = build_ssh_cmd(defaults, server, remote_cmd, timeout)
    except Exception as e:
        return {"name": name, "ok": False, "rc": 2, "stdout": "", "stderr": str(e), "cmd": ""}

    if dry_run:
        return {"name": name, "ok": True, "rc": 0, "stdout": "", "stderr": "", "cmd": shlex.join(cmd)}

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {
            "name": name,
            "ok": proc.returncode == 0,
            "rc": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "cmd": shlex.join(cmd),
        }
    except FileNotFoundError as e:
        return {"name": name, "ok": False, "rc": 127, "stdout": "", "stderr": str(e), "cmd": shlex.join(cmd)}
    except subprocess.TimeoutExpired:
        return {"name": name, "ok": False, "rc": 124, "stdout": "", "stderr": f"timeout after {timeout}s", "cmd": shlex.join(cmd)}


def main() -> int:
    p = argparse.ArgumentParser(description="Execute one command on multiple SSH servers.")
    p.add_argument("--config", required=True, help="Path to servers json config")
    p.add_argument("--cmd", help="Remote shell command")
    p.add_argument("--check", help="Named check from config.checks")
    p.add_argument("--host", action="append", default=[], help="Server name filter (repeatable)")
    p.add_argument("--group", action="append", default=[], help="Group filter (repeatable)")
    p.add_argument("--parallel", type=int, default=3)
    p.add_argument("--timeout", type=int, default=30)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    cfg = load_config(args.config)
    defaults = cfg.get("defaults", {})

    if not args.cmd and not args.check:
        print("Need --cmd or --check", file=sys.stderr)
        return 1

    cmd = args.cmd
    if args.check:
        checks = cfg.get("checks", {})
        if args.check not in checks:
            print(f"Unknown check: {args.check}", file=sys.stderr)
            return 1
        cmd = " && ".join(checks[args.check])

    targets = select_servers(cfg, args.host, args.group)
    if not targets:
        print("No servers matched filters", file=sys.stderr)
        return 1

    print(f"Targets: {', '.join(t.get('name', t.get('host', '?')) for t in targets)}")
    results: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.parallel)) as ex:
        futs = [ex.submit(run_one, defaults, s, cmd, args.timeout, args.dry_run) for s in targets]
        for f in concurrent.futures.as_completed(futs):
            results.append(f.result())

    ok_count = 0
    for r in sorted(results, key=lambda x: x["name"]):
        status = "OK" if r["ok"] else f"FAIL(rc={r['rc']})"
        print(f"\n=== [{r['name']}] {status} ===")
        if args.dry_run:
            print(r["cmd"])
            ok_count += 1
            continue
        if r["stdout"]:
            print(r["stdout"])
        if r["stderr"]:
            print(f"[stderr] {r['stderr']}", file=sys.stderr)
        if r["ok"]:
            ok_count += 1

    print(f"\nSummary: {ok_count}/{len(results)} succeeded")
    return 0 if ok_count == len(results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
