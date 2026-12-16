<div align="center">
  <h1>560-Mesh · 五六零组网</h1>
  <p><strong>在自己的服务器上管理跨网络设备接入、访问权限和子网路由。</strong></p>
  <p>
    <a href="https://github.com/560e/560-Mesh/actions/workflows/ci.yml"><img alt="源码检查" src="https://github.com/560e/560-Mesh/actions/workflows/ci.yml/badge.svg?branch=main"></a>
    <a href="https://hub.docker.com/r/zhangxw560/560-mesh/tags"><img alt="Docker Hub 镜像 v1.3.0-dev.5" src="https://img.shields.io/badge/Docker%20Hub-1.3.0--dev.5-215FE5"></a>
    <a href="docs/DEPLOYMENT.md"><img alt="Linux amd64" src="https://img.shields.io/badge/Linux-amd64-215FE5"></a>
    <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-087F6A"></a>
  </p>
  <p>
    <a href="#快速开始">快速开始</a> ·
    <a href="#使用场景">使用场景</a> ·
    <a href="#部署与升级">部署与升级</a> ·
    <a href="https://github.com/560e/560-Mesh/releases">下载发行包</a> ·
    <a href="#文档导航">文档导航</a>
  </p>
</div>

<a href="docs/SCREENSHOTS.md"><img src="docs/images/devices-cards.jpg" alt="560-Mesh 设备工作台，展示按用户分组的设备卡片。截图使用演示数据。" width="100%"></a>

560-Mesh 基于 Headscale 与 Headplane，提供中文控制台。你可以让家里、办公室和云服务器上的设备加入同一私有网络，从外地访问已批准的内网服务，也可以按用户管理设备之间的访问权限。已有 560 Gateway 的环境可将 Mesh 接入命令导入网关。 [五六零网关](https://github.com/560e/560-Gateway)

> [!NOTE]
> 当前 Docker Hub 预览版为 **`1.3.0-dev.5`**，可使用 `zhangxw560/560-mesh:1.3.0-dev.5` 固定版本，或使用 `zhangxw560/560-mesh:edge` 跟随预览更新。 [Docker Hub 标签](https://hub.docker.com/r/zhangxw560/560-mesh/tags)
>
> 离线部署可下载 `v1.3.0-dev.3` 部署包，其中包含该版本的镜像、Compose 文件和部署说明。 [离线部署包](https://github.com/560e/560-Mesh/releases/tag/v1.3.0-dev.3)

## 快速开始

### 1. 下载 Compose 文件

准备一台 Linux x86-64（`amd64`）服务器，安装 Docker Engine 和 Docker Compose V2。在线部署直接拉取 `zhangxw560/560-mesh:edge`。

```bash
mkdir -p 560-Mesh
cd 560-Mesh
curl -fL https://raw.githubusercontent.com/560e/560-Mesh/main/docker-compose.yml -o docker-compose.yml
```

### 2. 配置并打开管理台

编辑 `docker-compose.yml` 顶部的 `x-settings`。将 `public_url` 改为实际 HTTPS 域名，设置管理员账号，替换 `admin_password` 的占位值（12–128 字符）。需要调整宿主监听端口时，修改 `admin_port` 和 `headscale_port`。

```bash
docker compose up -d
docker compose ps -a
```

`initialize` 完成后应显示 `Exited (0)`，`platform` 应持续运行并变为 `healthy`。配置域名、HTTPS 证书及反向代理后，打开 `https://你的域名/adminis/`，使用刚设置的管理员账号登录。域名根路径提供客户端和接入教程。 [HTTPS 反代配置](docs/DEPLOYMENT.md#4-手工配置https反代)

### 3. 验证第一台设备

1. 在 **用户与互通** 准备一个设备归属用户，在 **设备接入** 创建配置并复制接入命令。
2. 在测试设备安装 Tailscale，然后执行复制的命令。 [官方客户端下载](https://tailscale.com/download)
3. 返回 **设备工作台**，确认设备已上线并取得组网 IP，再从另一台有权限的组网设备验证所需服务。

## 使用场景

| 你想做什么 | 控制台入口 | 可以完成什么 |
| --- | --- | --- |
| 让新设备加入私有网络 | **设备接入** | 创建或复用接入配置，管理预认证密钥，生成客户端命令 |
| 给设备设置易识别的名称 | **设备工作台** | 在设备菜单里编辑中文别名，卡片和列表均可显示并按别名搜索，保留原设备名和 MagicDNS 域名 |
| 从外地访问家里或办公室的内网服务 | **设备工作台** | 审批设备通告的子网路由。访问设备启用接受路由后，按访问策略使用已批准的网段 |
| 通过指定设备访问互联网 | **设备工作台** | 审批出口节点，再在客户端选择该出口 |
| 管理账号之间的网络访问 | **用户与互通** | 管理设备归属和用户之间的互通策略 |
| 配置内网域名和中继 | **系统设置** | 管理 MagicDNS、DNS 服务器、官方 DERP 与自建 DERP |
| 自定义管理台外观 | **系统设置 → 站点外观** | 编辑左上角标题和副标题，选择主题色和默认显示模式，在侧栏底部查看 560-Mesh 版本 |
| 使用微信登录管理台 | **系统设置 → 登录方式** | 配置兼容的微信 SSO 适配器，绑定已有管理员账号，验证后可切换为仅扫码登录 |

## 部署与升级

| 入口 | 默认宿主监听 | 容器端口 |
| --- | --- | --- |
| 管理台 `/adminis/` | `127.0.0.1:56011` | `3000` |
| 下载首页 `/` 与 Headscale 控制服务 | `127.0.0.1:56012` | `8080` |

部署在公网时，由反向代理提供 HTTPS。

### 更新已有的 Compose 部署

先备份原 Compose 文件、`config/` 和 `data/`。在原部署目录执行以下命令，保留原有项目名、域名、端口和数据挂载。 [备份、迁移与回退](docs/UPGRADE.md)

```bash
docker pull zhangxw560/560-mesh:edge &&
docker compose up -d --no-build &&
docker compose ps -a
```

如果 Compose 中使用镜像代理，`docker pull` 使用文件里的完整镜像名。如果要固定在本版，把 Compose 的镜像标签和拉取命令都改为 `1.3.0-dev.5`。使用独立 Compose 命令的环境可将 `docker compose` 替换为 `docker-compose`。

升级后检查 `platform` 是否为 `healthy`，并在管理台左下角确认 560-Mesh 版本。

## 文档导航

| 主题 | 资料 |
| --- | --- |
| 安装维护 | [部署与反代](docs/DEPLOYMENT.md) · [升级与恢复](docs/UPGRADE.md) · [故障排查](docs/TROUBLESHOOTING.md) |
| 组网使用 | [设备接入与路由](docs/USER-GUIDE.md) · [配置参考](docs/CONFIGURATION.md) · [界面截图](docs/SCREENSHOTS.md) |
| 开发与发布 | [架构与数据流](docs/ARCHITECTURE.md) · [源码开发与验证](docs/DEVELOPMENT.md) · [Docker Hub 自动发布](docs/DOCKERHUB.md) |

<details>
<summary><strong>上游组件与源码开发</strong></summary>

控制服务使用官方 Headscale `v0.29.8`。管理台基于 Headplane `v0.8.2`，以完整补丁维护。上游提交和镜像摘要见[源码锁定文件](headscale/sources.lock.json)。准备依赖、运行测试和从源码构建的步骤见[开发指南](docs/DEVELOPMENT.md)。

</details>

## 反馈与许可

提交 Issue 时，请附上 Mesh 版本、部署方式、复现步骤和脱敏日志。请勿上传接入命令、密钥或完整备份。安全问题请按安全策略报告。 [问题反馈](https://github.com/560e/560-Mesh/issues) · [安全策略](SECURITY.md) · [贡献指南](CONTRIBUTING.md)

560-Mesh 自有新增代码采用 MIT License，上游和第三方组件遵循各自许可。 [MIT License](LICENSE) · [第三方软件声明](headscale/LICENSES/NOTICE.md)

© 2026 五六零人工智能
