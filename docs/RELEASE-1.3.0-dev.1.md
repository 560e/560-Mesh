# 560-Mesh 1.3.0-dev.1 部署与升级

本包适用于已安装 Docker Engine 和 Docker Compose V2 的 Linux x86_64 主机。组合镜像包含官方 Headscale v0.29.8 和管理台 0.8.2-560.7。

- 设备工作台、接入配置、用户互通和系统设置采用已经确认的紧凑布局。
- 管理台和登录页支持自定义主题色与白天、夜晚、跟随系统三种默认显示模式。
- Headscale 官方版本支持 Tailscale v1.80.0 及以上客户端。[上游发布说明](https://github.com/juanfont/headscale/releases/tag/v0.29.8)

## 全新部署

1. 将压缩包解压到空目录，使用包内的 `SHA256SUMS` 校验文件。
2. 导入镜像。

   ~~~sh
   docker load -i 560-headscale-platform-1.3.0-dev.1-amd64.tar
   ~~~

3. 修改 `docker-compose.yml` 顶部的 `x-settings`。设置公开 HTTPS 域名和管理员账号密码。默认宿主端口为回环地址的 `56005`（管理台）和 `56201`（控制服务与下载首页）。
4. 运行 `docker compose up -d`，用 `docker compose ps -a` 确认初始化服务正常退出、平台服务健康。使用独立的 Compose V2 命令时，将 `docker compose` 写为 `docker-compose`。
5. 手工配置 HTTPS 反代。将 `/adminis/` 保留原路径转发到管理台端口，将根路径及控制协议转发到控制服务端口。

## 已有部署升级

1. 保留原 Compose 文件、项目名、域名、端口和卷挂载。暂停该项目后备份完整的 `config`、`data` 和 Compose 文件。备份含凭据，应私下保存。
2. 导入新镜像，将原 Compose 的镜像标签更新为 `560-headscale-platform:1.3.0-dev.1`。使用独立的初始化服务时，它也应引用同一标签。
3. 在原项目目录启动服务，确认组合健康检查通过，并检查后台登录与设备记录。
4. 如需回退，停止项目，恢复升级前成套的配置、数据和 Compose，并用原镜像启动。[Headscale 官方升级指南](https://headscale.net/stable/setup/upgrade/)

`release.json` 记录镜像 ID、SHA-256 与上游固定版本。包内源码压缩包含补丁和配置模板，运行数据和凭据由目标环境独立生成或恢复。
