# 掼蛋游戏系统 - 部署检查清单

## ✅ 部署前检查

### 环境准备
- [ ] Python 3.8+ 已安装
- [ ] pip 包管理器可用
- [ ] 项目目录完整（所有文件都存在）
- [ ] requirements.txt 包含 Flask==2.3.3
- [ ] 数据库文件 guandan.db 存在且可读写

### 功能测试
- [ ] 首页可以正常访问
- [ ] 可以成功创建比赛
- [ ] 可以添加新玩家
- [ ] 可以记录小局名次
- [ ] 统计数据计算正确
- [ ] 删除比赛后数据正确回滚

---

## 🚀 快速部署（5 分钟）

### Windows 用户
```bash
# 1. 双击运行
deploy.bat

# 2. 等待自动完成
# - 检查 Python 环境
# - 创建虚拟环境
# - 安装依赖
# - 启动应用

# 3. 访问系统
浏览器打开：http://127.0.0.1:5000
```

### Linux/Mac 用户
```bash
# 1. 进入项目目录
cd /path/to/guandan_game_system

# 2. 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate     # Windows

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动应用
python app.py

# 5. 访问系统
浏览器打开：http://127.0.0.1:5000
```

---

## 🌐 局域网部署检查清单

### 配置步骤
- [ ] 获取本机 IP地址（ipconfig）
- [ ] 确认 IP地址格式正确（192.168.x.x 或 10.x.x）
- [ ] 配置 Windows 防火墙允许 5000 端口
- [ ] 在同一网络的其他设备测试访问

### 防火墙配置命令（管理员权限）
```powershell
# Windows
netsh advfirewall firewall add rule name="Flask App" dir=in action=allow program="C:\Python39\python.exe" enable=yes

# 或者手动添加端口规则
netsh advfirewall firewall add rule name="Port 5000" dir=in action=allow protocol=TCP localport=5000
```

### 验证访问
- [ ] 本机访问：http://127.0.0.1:5000 ✓
- [ ] 局域网访问：http://你的IP:5000 ✓
- [ ] 朋友手机访问正常 ✓

---

## ☁️ 云服务器部署检查清单

### 基础配置
- [ ] 购买云服务器（阿里云/腾讯云/华为云）
- [ ] 选择 Ubuntu 20.04 或 CentOS 7
- [ ] 配置安全组开放 5000 端口
- [ ] 获取公网 IP地址

### 服务器环境搭建
```bash
# 1. 连接服务器
ssh root@你的服务器 IP

# 2. 安装 Python
sudo apt update
sudo apt install python3 python3-pip python3-venv git -y

# 3. 上传代码（方法选其一）
# Git 克隆
git clone <你的仓库地址>
# 或 SCP 上传
scp -r . root@服务器 IP:/root/guandan_game_system

# 4. 安装依赖
cd /root/guandan_game_system
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 5. 使用 Gunicorn 运行（生产环境）
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app --daemon
```

### Docker 部署（推荐）
```bash
# 1. 安装 Docker
sudo apt install docker.io docker-compose -y

# 2. 构建并启动
docker-compose up -d

# 3. 查看状态
docker-compose ps
docker-compose logs -f

# 4. 停止服务
docker-compose down
```

### 配置检查
- [ ] 防火墙开放 5000 端口
- [ ] 安全组开放 5000 端口
- [ ] Systemd 服务配置正确（guandan.service）
- [ ] 开机自启已启用
- [ ] 日志输出正常

---

## 🔒 安全检查清单

### 基础安全
- [ ] 修改默认 SECRET_KEY
- [ ] 设置 FLASK_ENV=production
- [ ] 设置 FLASK_DEBUG=False
- [ ] 定期备份数据库

### 进阶安全（可选）
- [ ] 添加用户认证系统
- [ ] 配置 HTTPS（SSL 证书）
- [ ] 设置访问频率限制
- [ ] 启用 CSRF 保护
- [ ] 配置 Nginx 反向代理

### 备份策略
```bash
# 每天备份数据库
0 2 * * * cp /root/guandan_game_system/guandan.db /backup/guandan_$(date +\%Y\%m\%d).db

# 每周压缩旧备份
0 3 * * 0 tar -czf /backup/guandan_$(date +\%Y\%m\%d).tar.gz /backup/guandan_*.db
```

---

## 📊 性能优化检查清单

### 数据库优化
- [ ] 启用 WAL 模式（已启用）
- [ ] 设置合适的缓存大小（20MB）
- [ ] 创建必要的索引
- [ ] 定期清理历史数据

### 应用优化
- [ ] 使用 Gunicorn 多进程（生产环境）
- [ ] 配置 Nginx 静态文件缓存
- [ ] 启用 gzip 压缩
- [ ] 设置合理的超时时间

### 前端优化
- [ ] 启用浏览器缓存
- [ ] 压缩 CSS/JS 文件
- [ ] 使用 CDN 加速（可选）
- [ ] 图片懒加载

---

## 🎯 上线前最终检查

### 功能完整性
- [ ] 所有页面正常显示
- [ ] 所有按钮正常工作
- [ ] 表单提交成功
- [ ] 数据统计准确
- [ ] 图表渲染正常
- [ ] 分页功能正常

### 兼容性测试
- [ ] Chrome 浏览器测试通过
- [ ] Firefox 浏览器测试通过
- [ ] Safari 浏览器测试通过
- [ ] Edge 浏览器测试通过
- [ ] 手机端浏览器测试通过

### 压力测试
- [ ] 同时 10 人访问不卡顿
- [ ] 连续运行 24 小时稳定
- [ ] 数据库操作无锁死
- [ ] 内存占用正常（<200MB）

### 文档完整性
- [ ] DEPLOY.md 详细部署文档 ✓
- [ ] QUICKSTART.md 快速开始指南 ✓
- [ ] PROJECT_SUMMARY.md 项目总结 ✓
- [ ] CHECKLIST.md 本检查清单 ✓
- [ ] .env.example 配置示例 ✓
- [ ] nginx.conf.example Nginx 配置 ✓
- [ ] guandan.service Systemd 配置 ✓
- [ ] Dockerfile Docker 配置 ✓
- [ ] docker-compose.yml Docker 编排 ✓

---

## 🎉 上线成功！

如果以上所有检查项都打勾✓，恭喜你！

**系统已成功部署上线！** 🚀

### 后续维护

#### 日常监控
- [ ] 每天检查服务运行状态
- [ ] 每周检查磁盘空间
- [ ] 每月检查系统日志
- [ ] 定期更新系统补丁

#### 数据管理
- [ ] 每天自动备份数据库
- [ ] 每周验证备份可用性
- [ ] 每月清理过期数据
- [ ] 每季度导出完整数据

#### 用户反馈
- [ ] 收集用户使用体验
- [ ] 记录功能改进建议
- [ ] 统计常见问题
- [ ] 持续优化系统

---

## 📞 故障排查

### 常见问题速查

**Q1: 服务无法启动**
```bash
# 检查端口占用
netstat -ano | findstr :5000

# 检查 Python 版本
python --version

# 重新安装依赖
pip install -r requirements.txt --force-reinstall
```

**Q2: 数据库锁定**
```bash
# 重启应用
# 杀死所有 Python 进程
taskkill /F /IM python.exe

# 或删除 WAL 文件
del guandan.db-wal
del guandan.db-shm
```

**Q3: 页面显示空白**
```bash
# 检查 Flask 日志
# 查看浏览器控制台错误
# 清除浏览器缓存
```

**Q4: 中文乱码**
```bash
# Windows 设置 UTF-8
chcp 65001

# Linux 设置语言
export LANG=zh_CN.UTF-8
```

---

## ✨ 部署完成后的下一步

1. **邀请朋友测试**
   - 分享访问链接
   - 收集使用反馈
   - 记录问题建议

2. **制定运营计划**
   - 确定开放时间
   - 设置管理员
   - 制定使用规则

3. **规划后续开发**
   - 用户认证系统
   - 数据导出功能
   - 移动端优化
   - 更多统计维度

---

**祝你部署顺利，使用愉快！** 🃏🎊

如有任何问题，请参考相关文档或联系技术支持。
