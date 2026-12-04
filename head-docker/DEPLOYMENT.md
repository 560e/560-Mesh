# 560-Mesh 部署说明

适用 Linux x86_64 / amd64，已安装 Docker Engine 与 Docker Compose V2。当前离线包包含组合镜像；从源码构建是另一种开发方式，见源码目录中的开发文档。不要直接将新包覆盖到运行中的旧项目。

## 1. 导入镜像

获取维护者提供或上传到 GitHub Releases 的 1.3.0-dev.1 部署包，解压。

~~~sh
docker load -i 560-headscale-platform-1.3.0-dev.1-amd64.tar
~~~

也可在宝塔 Docker 面板使用“导入镜像”。组合镜像包含官方 Headscale 0.29.8 和 560-Mesh 管理台 0.8.2-560.7。

## 2. 配置 YAML

新服务器将仓库根目录或离线包的 docker-compose.yml 放进空项目目录。两种模板的默认端口可能不同，请以你选用文件为准；都只修改顶部 x-settings。示例：

~~~yaml
x-settings:
  image: &image "560-headscale-platform:1.3.0-dev.1"
  public_url: &public_url "https://mesh.example.com"
  magic_dns: &magic_dns "false"
  base_domain: &base_domain ""
  admin_username: &admin_username "admin560"
  admin_password: &admin_password "CHANGE_ME_BEFORE_START"
  admin_port: &admin_port "127.0.0.1:56011:3000"
  headscale_port: &headscale_port "127.0.0.1:56012:8080"
~~~

必须把密码占位符改为你自己的 12–128 字符密码，UTF-8 不超过 512 字节。账号 3–32 位，以字母开头，仅字母、数字、_.-，自动转小写。不要提交真实密码到 GitHub；YAML 中一个字面美元符号需写成 $$。
公开地址为 HTTPS 域名，不带管理路径和后端端口。新安装关闭 MagicDNS 时 base_domain 可为空；启用时须设置独立内部域名，不能等于或覆盖公开域名。

端口必须写完整的“监听地址:宿主端口:容器端口”，只改中间宿主端口。3000 和 8080 分别是管理台与控制入口，不能省略。两个宿主端口不能相同。多套部署还需不同目录、Compose name、域名与端口。

## 3. 启动与检查

~~~sh
docker-compose up -d
docker-compose ps -a
docker-compose logs --tail=80 initialize
docker-compose logs --tail=100 platform
~~~

也可使用 docker compose 命令。直接部署不执行 SHA 检验，不需要额外参数文件或本地编译。
initialize 是一次性服务，完成后 Exited (0) 正常；platform 是唯一持续运行的业务容器，应显示 healthy。初始化生成 config/data，并创建管理员。已有账号会保留原密码。
Docker 不可用或端口冲突时，请自行修正，不要结束不相关服务。首次初始化退出1应先查看 initialize 日志。

## 4. 手工设置 HTTPS 反代

按上面的示例端口，在宝塔高级反代中填写：

| 项目 | Headscale / 下载首页 | 管理台 |
| --- | --- | --- |
| 代理目录 | / | /adminis/ |
| 目标 URL | http://127.0.0.1:56012 | http://127.0.0.1:56011/adminis |
| 发送域名 | mesh.example.com | mesh.example.com |
| 缓存 | 关闭 | 关闭 |

目标 URL 和端口按实际 YAML 调整。发送域名应是 public_url 中的域名，避免被面板自动设为 127.0.0.1。
保留 Host、Upgrade/Connection 头和控制协议路径。HTTPS 证书、超时与代理策略由部署者手工维护。
管理台 https://mesh.example.com/adminis/；客户端下载/接入控制服务使用 https://mesh.example.com。
同一台云服务器直接反代到本机回环端口即可，不需要 FRP。8081 仅供容器内部使用，不映射到宿主。

项目不会安装、改动、重载或重启 Nginx，也不配置 DNS、防火墙、FRP。容器不会占用宿主80/443。
配置完成后，再通过公网访问首页、登录管理台并尝试实际客户端接入。

## 常见问题

- initialize 停止：退出0表示成功；退出1看日志，常见原因是密码占位符、格式或目录权限。
- 登录 Unexpected Server Error：查看平台日志；核对 public_url、浏览器域名、反代 Host/Origin 是否一致。
- /adminis/ 404：管理路径和目标 URL 要保留 /adminis，资源请求也必须到管理端口。
- 客户端提示需要全部非默认参数：使用控制台生成完整命令，必要时选择重置参数；重置会改变未列出的旧客户端选项。
- 切换控制服务器提示 force-reauth：在接入配置选择“强制重新认证”。先确认该设备需要重新登录。
- YAML 密码修改未生效：已有管理员不会被初始化器重置，请用后台账号安全或管理员 CLI 修改。
- 容器正常但公网打不开：检查你维护的 DNS、证书、反代和安全组，不要把 HTTP 后端端口当成 HTTPS 入口。
