# OpenClaw Server Defender Skill

仓库包含 `multi-server-admin` 技能，用于巡检你有权管理的 Linux 服务器。它从本地清单按名称或分组选取服务器，通过 SSH 查看运行时间、磁盘用量、服务状态或 Docker 容器状态，并按主机汇总结果。

## 准备清单

本机需要 Python 3.8 或以上版本。连接服务器时还需要 OpenSSH 客户端及相应的 SSH 权限。

```bash
git clone https://github.com/G061206/OpenClaw-ServerDefender-Skill.git
cd OpenClaw-ServerDefender-Skill/multi-server-admin
cp references/servers.example.json servers.local.json
```

编辑 `servers.local.json`，用自己管理的主机替换示例数据。每台主机需要填写 `name`、`host` 和 `user`，可以用 `groups` 分组，用 `key` 指定本机 SSH 私钥的路径。请使用 SSH 密钥认证，并将本地清单和凭据留在版本控制之外。

## 预览一次巡检

将 `my-server` 换成清单里的主机名称。下列命令只显示所选主机和拟执行的命令，无需连接服务器。

```bash
python3 scripts/fleet_exec.py --config servers.local.json --host my-server --cmd uptime --dry-run
```

将 [`multi-server-admin/`](multi-server-admin/) 整个目录添加到 OpenClaw 的技能目录，即可在会话中请求对指定主机进行只读巡检。给出目标主机或分组，以及要查看的状态。技能入口和巡检示例见 [`SKILL.md`](multi-server-admin/SKILL.md)。
