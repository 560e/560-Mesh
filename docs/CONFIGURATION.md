# 配置参考

## 根目录Compose参数

| 参数 | 默认值/格式 | 含义 |
| --- | --- | --- |
| image | zhangxw560/560-mesh:edge | 直接拉取已发布的Docker Hub镜像，无需本地构建 |
| public_url | HTTPS域名 | 统一公开控制入口，当前初始化限定标准443，无路径 |
| admin_username | admin560 | 首次管理员；不代表存在可登录的默认账号 |
| admin_password | 占位符 | 必须修改，已有管理员不会被重置 |
| admin_port | 127.0.0.1:56011:3000 | 只改宿主端口 |
| headscale_port | 127.0.0.1:56012:8080 | 根页面和控制协议入口 |
| magic_dns | false | 仅用于首次初始化，之后在后台修改DNS |
| base_domain | 空字符串 | MagicDNS关闭时可空；开启时需独立内部域名 |

initialize与platform默认pull_policy为missing；本地没有镜像时自动拉取。edge更新需先docker compose pull再up。

不要用新的YAML模板覆盖已有生产文件。根Compose是直接部署入口；head-docker/docker-compose.yml是维护者单服务运维模板，二者数据目录和初始化步骤不同，不混用。

## 持久化目录

| 位置 | 主要内容 |
| --- | --- |
| config/headscale | Headscale基础配置 |
| config/headplane | 管理台、会话及服务端连接配置 |
| data/headscale | 控制数据库、身份与运行时配置 |
| data/headplane | 管理员数据库、密钥保险库、网络与站点设置 |
| data/headplane/enrollment-vault.key | 已保存密钥的加密主文件 |

不要手动编辑生成的运行时覆盖文件。基础配置只读挂载，网页DNS/DERP等设置持久化于network-settings，受控生成有效运行配置。
网页已保存的覆盖字段以覆盖值为准；更改基础YAML不会自动取消覆盖。DNS不会无故替换原有分离DNS、自定义记录与搜索域。

## 网络与访问

容器3000提供管理台；8080对外提供精确根页和Headscale控制透传，8081仅为容器内控制后端。
应用内部服务端API Key不发送浏览器。不要把预认证密钥与服务器API Key混淆。
只读根文件系统、非root业务用户、有限可写数据目录和无Docker Socket是默认运行约束。不要为了修复目录权限随意开放整个挂载目录。

## 兼容名称

历史离线镜像使用560-headscale-platform:1.2.0-dev.2。内部路径、已有卷与/adminis为兼容保留，不因项目更名迁移数据。
已交付历史镜像不包含后来仅在源码完成的品牌更新。仓库当前没有承诺公开镜像仓库和自动升级通道。


## 后台微信登录

使用管理台账号密码登录，进入「系统设置 → 登录方式 → 微信扫码 SSO 配置」。将页面显示的应用回调地址登记到统一账号中心的 560-Mesh 专用应用。填写签发者、客户端 ID 和密钥、客户端认证方式、微信提供商标识、扫码校验地址和令牌，以及授权管理员 `sub`（每行一个）。核对当前管理台密码后保存，配置即时生效。生产站点使用 HTTPS 和安全 Cookie。

手动配置优先于部署文件。客户端密钥和扫码校验令牌加密保存，重新打开页面时只显示保存状态。备份应同时保留管理台数据库和原部署配置中的 `server.cookie_secret` 或对应密钥文件，以便恢复后解密。保存或恢复部署配置会结束旧的 SSO 会话，账号密码登录仍可使用。

也可在持久化的 `config/headplane/config.yaml` 配置独立的 SSO 客户端。常用回调格式为 `https://你的管理台域名/adminis/oidc/callback`。

```yaml
oidc:
  issuer: https://auth.example.com
  client_id: "<Mesh 专用客户端 ID>"
  client_secret_path: /etc/headplane/mesh-sso-client-secret
  token_endpoint_auth_method: client_secret_post
  wechat:
    provider: "<Mesh 专用公众号提供方>"
    admin_subjects:
      - "<授权管理员 ID Token 的 sub>"
    resolve_url: https://<私网适配服务>/internal/wechat/resolve
    resolve_token_path: /etc/headplane/mesh-wechat-resolve-token
```

密钥文件放在挂载的 Headplane 配置目录中，只授予容器运行用户读取权限。管理员名单填写中心签名 ID Token 的稳定 `sub`。名单内的微信可以扫码验证并绑定现有管理台账号。管理权限沿用绑定账号的角色。

中心端为 Mesh 登记独立机密应用，启用授权码和 S256 PKCE。公众号适配服务需要支持 Mesh 的客户端、回调和专用解析凭据，在本次扫码关注完成后，为对应的 `state` 与 `wx560_` 身份登记短期凭证。Mesh 发送 `provider_hint`、`prompt=login` 和 `mesh_follow=1`；私网接口通过 Bearer 凭据接收 `subject` 和 `scanState`，校验成功返回 `scanVerified: true`。现有创作站专用生产入口应继续服务原应用，Mesh 需要单独登记并联调。

使用账号密码登录后，在「系统设置 → 账号安全」确认当前密码，再扫码绑定已授权的微信。也可从登录页先扫码，首次扫码验证通过后输入已有的管理台账号和密码，绑定并登录。一个微信对应一个管理台账号。升级前已建立的微信登录账号可继续扫码登录。绑定关系保存在管理台数据库 `data/headplane/hp_persist.db`，备份时随该目录一起保留。

关闭密码登录前，先在无痕窗口验证能用绑定的微信进入现有管理台账号，再在「系统设置 → 登录方式」关闭密码登录。切换后，本地密码会话失效，登录入口直接打开 SSO 二维码页。此模式禁止解绑，支持验证当前密码后扫码更换为名单内另一微信。中心不可用时，可在宿主机原部署目录恢复密码入口。

```sh
docker compose exec -T platform /nodejs/bin/node /app/build/cli/admin.mjs enable-password-login
```
