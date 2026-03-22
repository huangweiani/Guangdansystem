# 掼蛋游戏系统 - 部署指南

## 📋 部署方式选择

### 方式一：本地开发环境（已完成）
适合：开发测试、个人使用
状态：✅ 已运行在 `http://127.0.0.1:5000`

### 方式二：局域网访问（推荐）
适合：朋友间娱乐、小型聚会
状态：需要配置防火墙和固定 IP

### 方式三：云服务器部署
适合：公开服务、多用户访问
状态：需要购买服务器和域名

---

## 🚀 快速部署方案

### 方案 A：Windows 本地运行（当前状态）

**优点：**
- ✅ 简单快捷，无需额外配置
- ✅ 适合开发和测试
- ✅ 数据完全本地控制

**缺点：**
- ❌ 只能在本机访问
- ❌ 关闭程序后服务停止

**启动命令：**
```bash
cd F:\guandan_game_system
python app.py
```

**访问地址：**
- http://127.0.0.1:5000/

---

### 方案 B：局域网部署（推荐给朋友使用）

#### 1. 获取本机 IP 地址
```bash
ipconfig
```
找到类似 `192.168.x.x` 或 `10.x.x.x` 的 IPv4 地址

#### 2. 修改 app.py 允许外部访问
当前代码已支持（`host='0.0.0.0'`），无需修改

#### 3. 配置 Windows 防火墙
```powershell
# 以管理员身份运行 PowerShell
netsh advfirewall firewall add rule name="Flask App" dir=in action=allow program="C:\Python39\python.exe" enable=yes
```

或者手动添加：
- 控制面板 → Windows Defender 防火墙 → 高级设置
- 入站规则 → 新建规则 → 端口 → TCP → 特定本地端口 → 5000
- 允许连接 → 完成

#### 4. 在同一局域网的设备访问
```
http://你的IP地址:5000
例如：http://192.168.1.100:5000
```

---

### 方案 C：云服务器部署（公网访问）

#### 推荐云服务商：
- **阿里云** - 经济型服务器约 ¥60/年
- **腾讯云** - 轻量应用服务器约 ¥80/年
- **华为云** - 入门级服务器约 ¥100/年

#### 部署步骤：

##### 1. 购买服务器配置
- CPU：1 核
- 内存：1GB
- 带宽：1Mbps
- 系统：Ubuntu 20.04 LTS 或 CentOS 7

##### 2. 上传代码到服务器
```bash
# 方法 1：使用 Git
git clone <你的代码仓库>

# 方法 2：使用 SCP 上传
scp -r F:\guandan_game_system root@服务器 IP:/root/guandan_game_system

# 方法 3：使用 FTP 工具（FileZilla）
```

##### 3. 安装 Python 环境
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install python3 python3-pip python3-venv -y

# CentOS/RHEL
sudo yum install python3 python3-pip -y
```

##### 4. 创建虚拟环境并安装依赖
```bash
cd /root/guandan_game_system
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

##### 5. 使用 Gunicorn 运行（生产环境）
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app --daemon
```

##### 6. 配置防火墙
```bash
# Ubuntu
sudo ufw allow 5000/tcp
sudo ufw enable

# CentOS
sudo firewall-cmd --permanent --add-port=5000/tcp
sudo firewall-cmd --reload
```

##### 7. 配置 Nginx 反向代理（可选但推荐）
```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

##### 8. 配置 Systemd 开机自启
```bash
sudo nano /etc/systemd/system/guandan.service
```

内容：
```ini
[Unit]
Description=Guandan Game System
After=network.target

[Service]
User=root
WorkingDirectory=/root/guandan_game_system
ExecStart=/root/guandan_game_system/venv/bin/python app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl start guandan
sudo systemctl enable guandan
```

---

## 🔧 数据库备份与迁移

### 备份数据库
```bash
# 复制数据库文件
cp guandan.db guandan_backup_$(date +%Y%m%d).db

# 压缩备份
tar -czf guandan_backup_$(date +%Y%m%d).tar.gz guandan.db
```

### 恢复数据库
```bash
# 解压
tar -xzf guandan_backup_YYYYMMDD.tar.gz

# 覆盖原数据库
cp guandan.db guandan.db.bak
mv guandan_backup_*.db guandan.db
```

---

## 📊 性能优化建议

### 1. 启用 SQLite WAL 模式（已完成）
```sql
PRAGMA journal_mode=WAL;
```

### 2. 定期清理数据
```sql
-- 删除 30 天前的终止比赛
DELETE FROM matches WHERE status='terminated' AND start_time < datetime('now', '-30 days');
```

### 3. 数据库索引优化（已优化）
```sql
CREATE INDEX IF NOT EXISTS idx_status ON matches(status);
CREATE INDEX IF NOT EXISTS idx_start_time ON matches(start_time);
```

---

## 🔒 安全建议

### 1. 添加访问密码保护
在 app.py 中添加：
```python
from functools import wraps

def check_auth(username, password):
    return username == 'admin' and password == 'your_password'

def authenticate():
    return Response(
    'Could not verify your access level for that URL.\n'
    'You have to login with proper credentials', 401,
    {'WWW-Authenticate': 'Basic realm="Login Required"'})

def requires_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.authorization
        if not auth or not check_auth(auth.username, auth.password):
            return authenticate()
        return f(*args, **kwargs)
    return decorated

@app.route('/match/<int:match_id>')
@requires_auth
def match_detail(match_id):
    # ...
```

### 2. 定期备份数据
设置定时任务每天备份数据库

### 3. 限制访问 IP（可选）
```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(app, key_func=get_remote_address)

@app.route("/")
@limiter.limit("100 per minute")
def index():
    # ...
```

---

## 📝 日常维护

### 查看运行状态
```bash
# Linux
sudo systemctl status guandan

# Windows
# 查看进程是否在运行
tasklist | findstr python
```

### 重启服务
```bash
# Linux
sudo systemctl restart guandan

# Windows
# 按 Ctrl+C 停止，重新运行 python app.py
```

### 查看日志
```bash
# 查看应用日志
tail -f /var/log/guandan.log

# Windows 事件查看器
eventvwr.msc
```

---

## 🎯 推荐部署方案

根据你的需求，我推荐：

### 个人使用：
保持当前的本地运行方式即可，简单方便。

### 朋友间使用：
使用**方案 B（局域网部署）**，在同一 WiFi 下的朋友都可以访问。

### 公开服务：
使用**方案 C（云服务器）**，配合域名备案，提供稳定的公网服务。

---

## 💡 下一步建议

1. **添加用户认证系统** - 防止未授权访问
2. **实现数据导出功能** - 支持 Excel 导出统计报表
3. **增加比赛回放功能** - 查看历史比赛详情
4. **移动端适配优化** - 更好的手机体验
5. **实时通知功能** - 比赛开始/结束提醒

---

## 📞 技术支持

如遇到问题，请检查：
1. Python 版本是否正确（推荐 3.8+）
2. 依赖包是否安装完整
3. 端口 5000 是否被占用
4. 数据库文件权限是否正确
5. 防火墙设置是否允许访问

祝部署顺利！🎉
