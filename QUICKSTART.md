# 掼蛋游戏系统 - 快速开始指南

## 🎯 5 分钟快速部署

### 方式一：Windows 一键启动（最简单）

1. **双击运行** `deploy.bat`
2. 等待自动完成环境配置
3. 浏览器访问：http://127.0.0.1:5000

**就这么简单！** ✅

---

### 方式二：手动启动

```bash
# 1. 进入项目目录
cd F:\guandan_game_system

# 2. 创建虚拟环境（可选但推荐）
python -m venv venv

# 3. 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 4. 安装依赖
pip install -r requirements.txt

# 5. 启动应用
python app.py

# 6. 访问 http://127.0.0.1:5000
```

---

## 🌐 局域网访问配置

### 让同一 WiFi 的朋友都能访问

1. **获取本机 IP 地址**
   ```bash
   ipconfig
   # 找到类似 192.168.1.100 的 IPv4 地址
   ```

2. **配置防火墙**（管理员权限运行）
   ```powershell
   netsh advfirewall firewall add rule name="Flask" dir=in action=allow program="C:\Python39\python.exe" enable=yes
   ```

3. **朋友访问**
   ```
   http://你的IP地址:5000
   ```

---

## ☁️ 云服务器部署（公网访问）

### 使用 Docker（推荐）

```bash
# 1. 安装 Docker
# Ubuntu:
sudo apt install docker.io docker-compose

# 2. 构建并启动
docker-compose up -d

# 3. 查看日志
docker-compose logs -f

# 4. 停止服务
docker-compose down
```

### 传统部署

```bash
# 1. 安装 Python 和依赖
sudo apt update
sudo apt install python3 python3-pip python3-venv -y

# 2. 上传代码
scp -r . user@server:/var/www/guandan

# 3. 配置虚拟环境
cd /var/www/guandan
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. 使用 Gunicorn 运行
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# 5. 配置 Systemd 开机自启（参考 guandan.service）
```

---

## 📊 功能验证清单

部署完成后，请检查以下功能：

- [ ] 首页能正常访问
- [ ] 可以创建新比赛
- [ ] 可以添加玩家
- [ ] 可以记录小局名次
- [ ] 统计页面数据正确
- [ ] 玩家排行榜显示正常
- [ ] 删除比赛后数据正确回滚

---

## 🔧 常见问题解决

### Q1: 端口 5000 被占用
**解决方案：** 修改 app.py 中的端口号
```python
app.run(host='0.0.0.0', port=5001)  # 改为 5001
```

### Q2: 数据库锁定
**解决方案：** 关闭所有访问，重启应用即可

### Q3: 无法局域网访问
**解决方案：** 
1. 检查防火墙设置
2. 确认 IP 地址正确
3. 确保设备在同一网络

### Q4: 中文显示乱码
**解决方案：** 
- Windows: 确保系统编码为 UTF-8
- Linux: 设置环境变量 `export LANG=zh_CN.UTF-8`

---

## 📝 下一步建议

### 基础配置（必须）
1. ✅ 完成部署
2. ✅ 测试基本功能
3. ⬜ 配置定期备份

### 进阶优化（推荐）
1. ⬜ 添加用户认证
2. ⬜ 配置 HTTPS
3. ⬜ 设置 Nginx 反向代理
4. ⬜ 启用日志记录

### 高级功能（可选）
1. ⬜ 数据导出 Excel
2. ⬜ 移动端优化
3. ⬜ 实时通知功能
4. ⬜ 多房间支持

---

## 🎉 部署成功！

现在你可以：
- ✅ 记录每场掼蛋比赛
- ✅ 统计玩家数据
- ✅ 查看排行榜
- ✅ 分析比赛历史

**享受你的掼蛋游戏管理系统吧！** 🃏

---

## 📞 需要帮助？

如果遇到问题：
1. 查看详细部署文档：DEPLOY.md
2. 检查应用日志
3. 查看 GitHub Issues（如果有）

祝你使用愉快！🚀
