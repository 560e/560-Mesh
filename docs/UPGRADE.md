# 升级、备份、迁移与回退

已有服务器升级应保留原目录、Compose项目名、公开域名、宿主端口和config/data。不要直接用新模板覆盖原YAML。

## 一致性备份

在原部署目录，选择维护窗口：

~~~sh
umask 077
docker compose stop
tar -czf "../mesh-backup-$(date +%Y%m%d-%H%M%S).tar.gz" config data docker-compose.yml
~~~

备份成功后才继续升级；失败先docker compose start恢复原服务。
备份包含密码相关数据和密钥，私下保存并限制读取。特别要同时保留Headplane数据库、enrollment-vault.key、network-settings和Headscale数据库；不能只复制一个数据库。

## 使用 Docker Hub 镜像升级

1.3.0-dev.1 采用 Headscale 0.29.8。需要固定版本时使用 `zhangxw560/560-mesh:1.3.0-dev.1`。从 1.2.0-dev.2 升级时，保留原项目配置和完整数据备份。
当前默认镜像为zhangxw560/560-mesh:edge。使用原项目目录，先完成上面的一致性备份；在原YAML中将image改为该完整名称，保留其余参数。使用锚点时改一次，直接设置image时同时修改initialize/platform。

~~~sh
docker compose pull
docker compose up -d
docker compose ps -a
~~~

历史模板若pull_policy为never，可改为missing以允许下载。edge为可更新标签，更新前应备份；普通用户不需要源码构建。Docker Hub中存在的固定版本/摘要也可作为image。

## 自动检查并更新 Headscale

管理台的「系统设置 → 版本更新」会显示当前运行版本与官方最新稳定版。自动应用升级由宿主机上的 [upgrade-headscale.py](../head-docker/scripts/upgrade-headscale.py) 执行，适用于使用镜像锚点的双服务部署。将脚本复制到原 Compose 目录，从该目录运行。

```sh
python3 upgrade-headscale.py
python3 upgrade-headscale.py --apply
```

第一条命令只检查版本。第二条命令在候选 560-Mesh 镜像包含最新稳定版时自动更新；默认检查 `zhangxw560/560-mesh:edge`，也可用 `--image` 指定可信发布镜像。部署继续使用单个业务镜像，并将两个服务锁定到同一个镜像摘要。

如果同时更新 560-Mesh 管理台，而新镜像仍带相同的 Headscale 版本，使用 `--mesh` 并指定已发布的标签：

```sh
python3 upgrade-headscale.py --apply --mesh --image zhangxw560/560-mesh:edge
```

自动应用支持同一主版本及相邻次版本。候选镜像未发布时保留当前版本。脚本停服备份，等待容器健康并核对运行版本；升级失败时使用原镜像与备份回退。备份写入当前运维用户的私有 `~/.560-mesh-backups`。先在测试部署验证，再在维护窗口执行，也可在宿主机定时任务中调用同一个脚本。

## 老服务器启用客户端在线升级

设备卡片可在 Headscale 0.29.8 的单容器 SQLite 部署中显示已上报的客户端版本。控制台发起客户端升级需要含此功能的 560-Mesh 镜像和提供原生升级接口的 Headscale 0.30 或以上版本。0.29.8 不提供该接口。正式版上线情况见 [Headscale 发布页](https://github.com/juanfont/headscale/releases)。

1. 到服务器原有的 560-Mesh 部署目录确认运行版本和项目状态。

   ```sh
   docker compose ps -a
   docker compose exec -T platform /usr/local/bin/headscale version
   ```

2. 配套镜像发布后，把 [升级脚本](../head-docker/scripts/upgrade-headscale.py) 放在该目录，依次运行检查和应用。脚本在确认版本匹配后停服备份，再启动并验证新镜像。跨多个 Headscale 次版本时，先按[官方升级说明](https://headscale.net/stable/setup/upgrade/)逐级升级，使用每一级最新的补丁版。

   ```sh
   python3 upgrade-headscale.py
   python3 upgrade-headscale.py --apply
   ```

3. 升级后打开原管理地址，先确认原有设备、路由和数据都在，再找一台支持客户端自更新的在线测试设备。在设备上执行 `tailscale set --auto-update`，随后在「设备工作台 → 设备详情」点「升级客户端」。等到设备回报新版本，再安排网关或出口节点升级。见 [Headscale 客户端更新说明](https://github.com/juanfont/headscale/blob/main/docs/about/clients.md#update-clients)。

配套镜像发布前，支持自更新的客户端可以在本机执行 `tailscale update`。由系统软件包、应用商店或 Docker 管理的客户端，按对应安装渠道升级。见 [Tailscale 客户端更新说明](https://tailscale.com/docs/features/client/update)。

## 开发者从源码升级

1. 将新源码拉取/克隆到临时开发目录，检查版本与迁移说明，显式构建一个新标签，例如560-mesh:next。不要覆盖仍供回退的旧标签。
2. 完成上面的停机备份。
3. 在原生产YAML中仅替换image标签，保留域名、账号、端口、挂载与项目名。使用锚点时改一次，服务下直接写image时改initialize和platform两处。
4. 在原部署目录运行docker compose up -d，检查ps -a和logs。
5. 访问原HTTPS域名/adminis/并测试设备、策略、密钥、DNS与路由。

默认的用户设备隔离与私有子网访问规则只在无 Headscale 用户和设备、未保存互通设置且使用默认全允许策略的安装上初始化。已有用户或设备、自定义策略、文件策略及明确保存的选择会保留。
数据库与覆盖配置的具体变更应以相应发布说明为准，升级前在测试环境验证。

## 已持有历史离线包

历史560-headscale-platform:1.2.0-dev.2标签仍可在自己的服务器使用。可以docker load导入手头的tar，并在原YAML中填写实际标签。
这不是公共镜像仓库地址，不能假定GitHub已有对应Release附件。历史包可能显示旧品牌；项目源码更名不修改已导入镜像。

## 迁移到另一台服务器

停机备份后，把完整备份、匹配的镜像与原YAML私下复制到新服务器的空目录，恢复并启动。
如需更改宿主端口，只改映射中间值，保留容器3000/8080。手工完成HTTPS入口切换。
不要让新旧两套控制数据库在同一公开入口下并行继续写入。首次使用恢复数据时不要再走空目录初始化替换流程。

## 回退

停止本项目，恢复升级前完整config/data/YAML，再使用保留的原镜像启动。不要只回退镜像而忽略可能不兼容的数据变更。
Nginx、DNS、证书、FRP与防火墙继续由部署者维护。
