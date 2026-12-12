#!/usr/bin/env python3
"""Update a 560-Mesh Compose deployment using a matching published Mesh image."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen


RELEASE_API = "https://api.github.com/repos/juanfont/headscale/releases/latest"
DEFAULT_IMAGE = "zhangxw560/560-mesh:edge"
IMAGE_REF = re.compile(r"[a-z0-9][A-Za-z0-9._:/@-]{0,240}")
IMAGE_ANCHOR = re.compile(
    r"""^  image:[ \t]+&image[ \t]+(?P<image>"[^"\r\n]+"|'[^'\r\n]+'|[a-z0-9][A-Za-z0-9._:/@-]*)"""
    r"[ \t]*(?:#[^\r\n]*)?\r?$",
    re.M,
)
DIGEST = re.compile(r"sha256:[a-f0-9]{64}")
STABLE = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")
MOUNTS = {
    "/etc/headscale": ("config/headscale", False),
    "/etc/headplane": ("config/headplane", False),
    "/var/lib/headscale": ("data/headscale", True),
    "/var/lib/headplane": ("data/headplane", True),
}


class UpgradeError(RuntimeError):
    pass


def stable_version(value):
    match = STABLE.fullmatch(value)
    if not match:
        raise UpgradeError("无法确认 Headscale 稳定版本。")
    return tuple(map(int, match.groups()))


def version_text(version):
    return ".".join(map(str, version))


def latest_release():
    request = Request(RELEASE_API, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "560-Mesh-upgrade",
    })
    with urlopen(request, timeout=10) as response:
        release = json.loads(response.read(512 * 1024))
    if release.get("draft") is not False or release.get("prerelease") is not False:
        raise UpgradeError("官方接口未返回稳定版。")
    return stable_version(release.get("tag_name", ""))


def check_migration(current, target):
    if target[0] != current[0] or target[1] > current[1] + 1:
        raise UpgradeError("升级跨度超过一个次版本。请先按官方说明逐级迁移。")


def configured_image(config):
    matches = list(IMAGE_ANCHOR.finditer(config))
    if len(matches) != 1:
        raise UpgradeError("找不到唯一的 image: &image 镜像配置。")
    match = matches[0]
    image = match["image"].strip("\"'")
    if not IMAGE_REF.fullmatch(image):
        raise UpgradeError("请在镜像锚点中填写完整的 Docker 镜像名称。")
    return image, match.span("image")


def replace_image(config, image):
    if not IMAGE_REF.fullmatch(image):
        raise UpgradeError("镜像名称或摘要无效。")
    _, (start, end) = configured_image(config)
    return config[:start] + json.dumps(image) + config[end:]


def registry_repository(image):
    name = image.split("@", 1)[0]
    if ":" in name.rsplit("/", 1)[-1]:
        name = name.rsplit(":", 1)[0]
    for prefix in ("docker.io/", "index.docker.io/", "registry-1.docker.io/"):
        name = name.removeprefix(prefix)
    return name


def regular_path(path):
    for parent in (path, *path.parents):
        if parent.is_symlink():
            raise UpgradeError(f"部署路径包含符号链接：{parent}")


def run(root, *args, timeout=180):
    try:
        return subprocess.run(
            args, cwd=root, check=True, text=True, capture_output=True, timeout=timeout,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as error:
        raise UpgradeError(f"{' '.join(args[:2])} 执行失败（{type(error).__name__}）。") from None


def atomic_write(path, content):
    original = path.stat()
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False,
        ) as out:
            temp = Path(out.name)
            if hasattr(os, "fchown"):
                info = os.fstat(out.fileno())
                if (info.st_uid, info.st_gid) != (original.st_uid, original.st_gid):
                    os.fchown(out.fileno(), original.st_uid, original.st_gid)
            temp.chmod(stat.S_IMODE(original.st_mode))
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        temp.replace(path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def image_version(output):
    match = re.search(r"(?m)^headscale version (v?\d+\.\d+\.\d+)(?:\+[^\s]+)?\s*$", output)
    if not match:
        raise UpgradeError("无法识别镜像或容器中的 Headscale 版本。")
    return stable_version(match[1])


class Deployment:
    def __init__(self, root):
        self.root = root
        names = [name for name in ("docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml")
                 if (root / name).is_file()]
        if len(names) != 1:
            raise UpgradeError("请在只有一个 Compose 主配置的部署目录执行。")
        self.file = root / names[0]
        regular_path(self.file)
        self.original = self.file.read_bytes().decode("utf-8")
        self.image, _ = configured_image(self.original)
        try:
            run(root, "docker", "compose", "version")
            compose = ("docker", "compose")
        except UpgradeError:
            run(root, "docker-compose", "version")
            compose = ("docker-compose",)
        self.base = (*compose, "--project-directory", str(root), "-f", str(self.file))

    def compose(self, *args, timeout=180):
        return run(self.root, *self.base, *args, timeout=timeout)

    def inspect(self):
        cfg = json.loads(self.compose("config", "--format", "json"))
        services = cfg["services"]
        if set(services) != {"initialize", "platform"}:
            raise UpgradeError("升级脚本仅支持 initialize 与 platform 两个服务的标准部署。")
        if any(service.get("image") != self.image for service in services.values()):
            raise UpgradeError("两个服务必须引用同一个镜像锚点。")
        container = self.running_container()
        labels = container["Config"]["Labels"]
        if (labels.get("com.docker.compose.project") != cfg["name"]
                or labels.get("com.docker.compose.project.working_dir") != str(self.root)
                or labels.get("com.docker.compose.project.config_files") != str(self.file)
                or not container["State"]["Running"]):
            raise UpgradeError("运行中的容器与当前 Compose 文件不匹配。")
        for dest, (source, writable) in MOUNTS.items():
            path = self.root / source
            regular_path(path)
            mounts = [mount for mount in container["Mounts"] if mount["Destination"] == dest]
            if (len(mounts) != 1 or mounts[0]["Type"] != "bind"
                    or Path(mounts[0]["Source"]) != path or mounts[0]["RW"] != writable):
                raise UpgradeError(f"容器挂载不符合标准部署：{dest}")
        return container["Image"]

    def running_container(self):
        ids = self.compose("ps", "--quiet", "platform").splitlines()
        if len(ids) != 1:
            raise UpgradeError("请先启动一个正常运行的平台容器。")
        return json.loads(run(self.root, "docker", "inspect", ids[0]))[0]

    def current_version(self):
        return image_version(self.compose("exec", "-T", "platform", "/usr/local/bin/headscale", "version"))

    def candidate(self, image):
        if not IMAGE_REF.fullmatch(image):
            raise UpgradeError("候选镜像名称无效。")
        run(self.root, "docker", "pull", image, timeout=600)
        repo = registry_repository(image)
        details = json.loads(run(self.root, "docker", "image", "inspect", image))[0]
        digests = {
            value.split("@", 1)[1] for value in details.get("RepoDigests", [])
            if "@" in value and registry_repository(value) == repo
            and DIGEST.fullmatch(value.split("@", 1)[1])
        }
        image_id = details.get("Id", "")
        if len(digests) != 1 or not DIGEST.fullmatch(image_id):
            raise UpgradeError("无法确认候选镜像的仓库摘要。")
        pinned = repo + "@" + digests.pop()
        output = run(
            self.root, "docker", "run", "--rm", "--network", "none", "--read-only",
            "--cap-drop", "ALL", "--entrypoint", "/usr/local/bin/headscale", pinned, "version",
        )
        return pinned, image_id, image_version(output)

    def backup(self):
        root = Path.home() / ".560-mesh-backups"
        root.mkdir(mode=0o700, exist_ok=True)
        regular_path(root)
        if root.stat().st_mode & 0o077:
            raise UpgradeError("备份目录须仅允许当前用户访问。")
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-")
        private_dir = Path(tempfile.mkdtemp(prefix=stamp, dir=root))
        archive = private_dir / "mesh.tar.gz"
        run(self.root, "tar", "-czf", str(archive), "config", "data", self.file.name, timeout=1800)
        archive.chmod(0o600)
        run(self.root, "tar", "-tzf", str(archive), timeout=900)
        return archive

    def restore(self, archive, rollback_image):
        self.compose("stop", "--timeout", "60")
        stage = Path(tempfile.mkdtemp(prefix=".mesh-rollback-", dir=self.root))
        run(self.root, "tar", "--numeric-owner", "-xzpf", str(archive), "-C", str(stage), timeout=1800)
        moved = []
        try:
            for name in ("config", "data"):
                previous = self.root / name
                quarantine = stage / ("failed-" + name)
                previous.rename(quarantine)
                moved.append((previous, quarantine))
                (stage / name).rename(previous)
            atomic_write(self.file, replace_image(self.original, rollback_image))
        except BaseException:
            for previous, quarantine in reversed(moved):
                if previous.exists():
                    previous.rename(stage / ("restored-" + previous.name))
                quarantine.rename(previous)
            raise
        self.compose("up", "-d", "--pull", "never", "--wait", "--wait-timeout", "150", timeout=240)

    def upgrade(self, old_image, pinned, candidate_id, target):
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        rollback_image = f"560-mesh-rollback:{stamp}-{old_image.split(':')[-1][:12]}"
        run(self.root, "docker", "image", "tag", old_image, rollback_image)
        self.compose("stop", "--timeout", "60", "platform")
        try:
            archive = self.backup()
        except BaseException:
            self.compose("start", "platform")
            raise
        print(f"备份已创建于 {archive}", flush=True)
        try:
            atomic_write(self.file, replace_image(self.original, pinned))
            self.compose("up", "-d", "--pull", "never", "--wait", "--wait-timeout", "150", timeout=240)
            running = self.running_container()
            if running["Image"] != candidate_id or self.current_version() != target:
                raise UpgradeError("启动后的镜像或 Headscale 版本不匹配。")
        except BaseException:
            try:
                self.restore(archive, rollback_image)
            except Exception:
                raise UpgradeError(f"升级失败，自动回退未完成。请用 {archive} 和 {rollback_image} 恢复。") from None
            raise UpgradeError(f"升级失败，已恢复原容器和数据。备份位于 {archive}。") from None
        print(f"升级完成。Headscale {version_text(target)}，原镜像保留为 {rollback_image}。")


def require_local_engine(root):
    host = os.environ.get("DOCKER_HOST", "") if not os.environ.get("DOCKER_CONTEXT") else ""
    if not host:
        context = run(root, "docker", "context", "show")
        endpoints = json.loads(run(root, "docker", "context", "inspect", context))
        host = endpoints[0]["Endpoints"]["docker"]["Host"]
    if not host.startswith("unix://"):
        raise UpgradeError("需要本机 Docker Unix socket，远程引擎的数据无法在此目录备份。")


def upgrade(args):
    if args.apply:
        require_local_engine(Path.cwd())
    deployment = Deployment(Path.cwd().resolve())
    old_image = deployment.inspect()
    current = deployment.current_version()
    print(f"当前 Headscale {version_text(current)}。", flush=True)
    target = None
    if not args.mesh:
        target = latest_release()
        print(f"官方稳定版 {version_text(target)}。", flush=True)
        if current >= target:
            print("当前部署无需升级 Headscale。")
            return
        check_migration(current, target)
    if not args.apply:
        return

    pinned, candidate_id, bundled = deployment.candidate(args.image)
    if target is not None and bundled != target:
        print(f"候选 Mesh 镜像包含 {version_text(bundled)}。等待包含 {version_text(target)} 的镜像发布。")
        return
    if bundled < current:
        raise UpgradeError("候选镜像会降级 Headscale，已取消。")
    check_migration(current, bundled)
    if candidate_id == old_image:
        print("当前已经运行指定的 560-Mesh 镜像。")
        return
    if deployment.inspect() != old_image or deployment.file.read_bytes().decode("utf-8") != deployment.original:
        raise UpgradeError("下载期间部署发生变化，请重新检查。")
    deployment.upgrade(old_image, pinned, candidate_id, bundled)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="检查后备份并安装匹配的发布镜像")
    parser.add_argument("--image", default=DEFAULT_IMAGE, help="受信的 560-Mesh 发布镜像")
    parser.add_argument("--mesh", action="store_true", help="升级指定的 560-Mesh 镜像，允许 Headscale 版本相同")
    args = parser.parse_args()
    if args.mesh and not args.apply:
        parser.error("--mesh 须与 --apply 一起使用")
    try:
        if args.apply:
            import fcntl
            os.umask(0o077)
            fd = os.open(".mesh-upgrade.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "w") as lock:
                try:
                    fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    raise UpgradeError("另一项部署升级正在执行。") from None
                upgrade(args)
        else:
            upgrade(args)
    except (UpgradeError, OSError, ValueError, KeyError, IndexError, ImportError) as error:
        print(f"升级未完成。{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
