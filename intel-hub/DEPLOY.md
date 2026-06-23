# IntelPulse · 脉讯 — 上线清单

> 域名：**intelpulse-xnts.online** · DNS：**Cloudflare**

---

## 你已就绪的

- ✅ 域名 `intelpulse-xnts.online`（Spaceship）
- ✅ DNS 托管在 Cloudflare
- ✅ 代码已打包（）Dockerfile / docker-compose / Nginx 配置齐全

---

## 你还缺的（接下来要做）

### 第一步：买一台 VPS 服务器

在 **阿里云 / 腾讯云 / Vultr / DigitalOcean** 任选一家，买最低配即可：

| 推荐配置 | 月费 | 购买链接 |
|----------|------|----------|
| 阿里云 ECS 2C4G · 40GB SSD | ~150 元 | ecs.console.aliyun.com |
| 腾讯云轻量 2C4G · 60GB SSD | ~120 元 | console.cloud.tencent.com/lighthouse |
| Vultr 2C4G · 80GB SSD | $24/月 | vultr.com |

> 建议选 **腾讯云轻量**，最便宜，预装 Docker，开箱即用。

买完后你会得到：**服务器 IP 地址**（如 `47.xx.xx.xx`）

---

### 第二步：域名解析到服务器

在 **Cloudflare 控制台** → DNS → 添加记录：

| 类型 | 名称 | 内容 | TTL | 代理 |
|------|------|------|-----|------|
| **A** | `@` | `你的服务器IP` | Auto | ✅ 橙色云朵（开启 CDN） |
| **A** | `www` | `你的服务器IP` | Auto | ✅ 橙色云朵 |

> 开启橙色云朵 = Cloudflare 自动帮你做 DDoS 防护 + HTTPS。

等 1-5 分钟 DNS 生效。验证：

```bash
ping intelpulse-xnts.online
# 应该解析到你的服务器 IP
```

---

### 第三步：服务器上安装 Docker

SSH 登录服务器后：

```bash
# 安装 Docker（一键脚本）
curl -fsSL https://get.docker.com | bash

# 启动 Docker
systemctl enable docker && systemctl start docker

# 安装 Docker Compose
apt install docker-compose -y   # Ubuntu/Debian
# 或
yum install docker-compose -y   # CentOS
```

---

### 第四步：上传代码并启动

在**你本地 Mac** 上执行：

```bash
# 上传代码到服务器
scp -r ~/Desktop/intel-hub root@你的服务器IP:/opt/intelpulse

# 或打包上传
cd ~/Desktop/intel-hub
tar czf /tmp/intelpulse.tar.gz .
scp /tmp/intelpulse.tar.gz root@你的服务器IP:/opt/
ssh root@你的服务器IP "cd /opt && tar xzf intelpulse.tar.gz -C intelpulse"
```

然后 **SSH 到服务器**：

```bash
ssh root@你的服务器IP

cd /opt/intelpulse

# 启动所有服务（MySQL + API + Worker + Nginx）
docker compose up -d

# 查看状态
docker compose ps
# 应该看到 4 个容器都在 running：
# intelpulse-mysql    Up
# intelpulse-api      Up
# intelpulse-worker   Up
# intelpulse-nginx    Up
```

---

### 第五步：验证

```bash
# 在服务器上
curl http://localhost/api/health
# → {"status":"ok","app":"intelpulse","version":"0.2.0"}

# 外网浏览器打开
http://intelpulse-xnts.online
# → 应看到脉讯看板页面
```

---

### 第六步：配置 HTTPS（重要）

Cloudflare 会自动给域名提供免费 SSL（橙色云朵开启时）。

在 Cloudflare → SSL/TLS → 选择 **Full (strict)** 模式。

Nginx 会自动走 Cloudflare → 服务器的 HTTP 连接，用户看到的是 HTTPS。

如果想服务器上也配 SSL（可选，更安全）：

```bash
# 在服务器上安装 certbot
apt install certbot python3-certbot-nginx -y

# 先注释掉 docker-compose 的 nginx 443 端口映射，等证书拿到后再开
```

---

## 当前状态检查表

| # | 项目 | 状态 | 操作 |
|---|------|------|------|
| 1 | 域名 | ✅ 已购 | — |
| 2 | Cloudflare DNS | ✅ 已配 | — |
| 3 | **VPS 服务器** | ❌ 缺 | 去腾讯云/阿里云买一台 |
| 4 | **DNS 解析** | ❌ 缺 | 等有 IP 后配 A 记录 |
| 5 | Docker 环境 | ❌ 缺 | 服务器到位后一键安装 |
| 6 | 代码部署 | ⏳ 已准备 | 文件全在 ~/Desktop/intel-hub/ |
| 7 | HTTPS | ⏳ 免费 | Cloudflare 自动提供 |

---

## 登陆保护（临时方案）

在外网公开前，先加个密码保护。Nginx 已预留，在服务器上执行：

```bash
# 生成密码文件
apt install apache2-utils -y
htpasswd -c /opt/intelpulse/.htpasswd admin
# 输入密码两次

# 然后在 nginx.conf 的 location / 里加上：
# auth_basic "IntelPulse";
# auth_basic_user_file /etc/nginx/.htpasswd;
```

---

**下一步动作**：买一台 VPS → 把 IP 告诉我 → 我帮你配 DNS 和部署命令
