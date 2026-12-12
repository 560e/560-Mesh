# 560-Mesh

**让设备互联，让管理简单。**

基于 [Headscale](https://github.com/juanfont/headscale) 与 [Headplane](https://github.com/tale/headplane) 的自托管组网管理平台。提供中文控制台、按用户分组的设备工作台、可复用的设备接入命令，以及 Docker Compose 部署。

[镜像发布配置](docs/DOCKERHUB.md) · [快速部署](docs/DEPLOYMENT.md) · [使用教程](docs/USER-GUIDE.md) · [配置参考](docs/CONFIGURATION.md) · [升级备份](docs/UPGRADE.md) · [开发指南](docs/DEVELOPMENT.md) · [常见问题](docs/TROUBLESHOOTING.md)

## 界面预览

以下截图来自独立演示环境，使用示例账号和设备。点击图片查看原图。

| 公开客户端下载首页 | 管理员登录 |
| --- | --- |
| [![客户端下载首页](docs/images/public-home.jpg)](docs/images/public-home.jpg) | [![管理员登录](docs/images/admin-login.jpg)](docs/images/admin-login.jpg) |

| 按用户分组的设备工作台 | 主题颜色与默认显示模式 |
| --- | --- |
| [![设备工作台](docs/images/devices-cards.jpg)](docs/images/devices-cards.jpg) | [![主题设置](docs/images/settings-theme.jpg)](docs/images/settings-theme.jpg) |

[查看接入表单与更多截图](docs/SCREENSHOTS.md)。

## 主要功能

| 模块 | 功能 |
| --- | --- |
| 设备工作台 | 卡片按在线与离线分区，再按用户分组，支持搜索、筛选与折叠 |
| 统一设备接入 | 集中管理接入配置、通用加入命令与预认证密钥 |
| 命令生成 | DNS、子网路由、出口节点、强制重新认证等客户端选项 |
| 选项记忆 | 记住当前浏览器、服务器和管理员上次成功创建时的选项 |
| 密钥管理 | 保存可再次查看的完整密钥，支持删除；新建可复用密钥默认999天 |
| 用户隔离与互通 | 新安装保留设备隔离并允许访问已批准的 IPv4 私有子网，可选择参与互通的用户 |
| DERP | 官方中继与最多16个自建 DERP，逐项检测、独立 STUN，HTTPS端口可省略 |
| 系统设置 | DNS、访问控制、DERP、账号安全、自定义主题与公开首页标题 |
| 下载与教程 | 官方稳定版客户端下载入口、带图标的三步接入教程 |
| 部署 | 单一业务镜像；一次性 initialize 完成后退出，platform 持续运行 |

新建接入配置默认不接收服务器 DNS；发布空白子网列表时建议 192.168.0.0/24。
客户端优先尝试建立直连，无法直连时使用可用 DERP。控制台不会把未知连接状态标为直连。

## 快速开始

[查看 1.3.0-dev.3 发布说明与离线部署包](https://github.com/560e/560-Mesh/releases/tag/v1.3.0-dev.3)。

默认使用已发布的 [Docker Hub镜像](https://hub.docker.com/r/zhangxw560/560-mesh)：**zhangxw560/560-mesh:edge**，无需Git、源码或本地构建。

环境：Linux x86_64 / amd64、已运行的 Docker Engine 和 Docker Compose V2，可访问Docker Hub。

下载一个Compose文件到新的项目目录：

~~~sh
mkdir -p 560-Mesh
cd 560-Mesh
curl -fL https://raw.githubusercontent.com/560e/560-Mesh/main/docker-compose.yml -o docker-compose.yml
~~~

打开docker-compose.yml，只修改顶部x-settings的public_url、admin_username、admin_password、admin_port和headscale_port，然后运行：

~~~sh
docker compose up -d
docker compose ps -a
~~~

使用独立命令的系统可改为docker-compose up -d。Compose会自动下载缺少的镜像；initialize退出0表示初始化完成，platform应持续运行并变为healthy。
必须替换密码占位符CHANGE_ME_BEFORE_START。新安装默认关闭MagicDNS，base_domain可留空。

有效HTTPS与手工反代配置完成后：
- 下载首页与控制入口：https://你的域名/
- 管理台：https://你的域名/adminis/

edge会随维护者发布更新；升级前备份config/data，再执行docker compose pull和docker compose up -d。详细步骤见 [部署说明](docs/DEPLOYMENT.md) 与 [升级说明](docs/UPGRADE.md)。
项目不改动Nginx、FRP、DNS、防火墙或其他项目，也不占用宿主80/443。[源码构建](docs/DEVELOPMENT.md) 仍供开发者选择。

## 端口与数据

| 入口 | 模板宿主监听 | 容器端口 |
| --- | --- | --- |
| 管理台 | 127.0.0.1:56011 | 3000 |
| 下载首页 / Headscale协议 | 127.0.0.1:56012 | 8080 |

两个宿主端口均可在 YAML 修改；容器端口保留。容器内8081无需发布。
config/ 与 data/ 是持久目录。数据库与 enrollment-vault.key 必须一起备份。不要将整个部署目录作为公开静态站点。

## 文档

- [部署与宝塔反代](docs/DEPLOYMENT.md)
- [用户、接入命令、路由和 DERP 使用教程](docs/USER-GUIDE.md)
- [配置项与默认值](docs/CONFIGURATION.md)
- [备份、迁移、升级及回退](docs/UPGRADE.md)
- [架构与数据流](docs/ARCHITECTURE.md)
- [源码开发与验证](docs/DEVELOPMENT.md)
- [Docker Hub用户名、Token与自动发布](docs/DOCKERHUB.md)
- [故障排查](docs/TROUBLESHOOTING.md)
- [截图说明与隐私处理](docs/SCREENSHOTS.md)

## 技术与上游

Headscale 使用官方 v0.29.8，管理台版本为 0.8.2-560.7，基于 Headplane v0.8.2。具体提交、镜像摘要与补丁校验见 headscale/sources.lock.json。Headscale 使用官方未修改二进制；Headplane 修改以完整补丁维护。Tailscale 客户端使用官方应用。

560-Mesh 是独立衍生项目，与上游不存在官方隶属关系。已有部署可以按升级说明保留原配置和数据。

## 贡献与许可

欢迎通过 [Issues](https://github.com/560e/560-Mesh/issues) 与 Pull Request 参与。请先阅读 [贡献指南](CONTRIBUTING.md)，安全问题见 [SECURITY.md](SECURITY.md)。

560-Mesh 自有新增代码采用 [MIT License](LICENSE)。上游和第三方组件遵循各自许可，原始声明保存在 [许可目录](headscale/LICENSES/NOTICE.md)。感谢 Headscale、Headplane、Tailscale 及其贡献者。
