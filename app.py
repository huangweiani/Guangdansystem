from sqlite3 import Connection
from typing import Optional

from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import random
from decimal import Decimal, ROUND_HALF_UP
import re

# Flask 应用初始化
app = Flask(__name__, template_folder='templates')
app.secret_key = 'guandan_final_2026_new_design'


# 数据库连接优化
_db_connection = None

def get_db_connection() -> Optional[Connection]:
    """获取数据库连接，使用 WAL 模式提升并发性能，增加超时重试机制"""
    global _db_connection
    
    # 如果已有连接且有效，则复用
    if _db_connection is not None:
        try:
            # 测试连接是否有效
            _db_connection.execute('SELECT 1')
            return _db_connection
        except sqlite3.Error:
            _db_connection = None
    
    # 创建新连接，增加超时时间和重试机制
    max_retries = 3
    conn: Optional[Connection] = None
    for attempt in range(max_retries):
        try:
            conn = sqlite3.connect('guandan.db', timeout=30, isolation_level=None)
            conn.row_factory = sqlite3.Row
            # 启用 WAL 模式以提升并发读写性能
            conn.execute('PRAGMA journal_mode=WAL')
            # 设置同步模式为 NORMAL，平衡性能和安全性
            conn.execute('PRAGMA synchronous=NORMAL')
            # 增加缓存大小 (20MB)
            conn.execute('PRAGMA cache_size=-20000')
            # 增加临时存储大小 (50MB)
            conn.execute('PRAGMA temp_store=MEMORY')
            _db_connection = conn
            return conn
        except sqlite3.OperationalError as e:
            if 'locked' in str(e) and attempt < max_retries - 1:
                import time
                time.sleep(0.5 * (attempt + 1))  # 递增等待时间
                continue
            raise
    
    # 如果所有重试都失败，创建新连接（可能再次抛出异常）
    try:
        conn = sqlite3.connect('guandan.db', timeout=30, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA synchronous=NORMAL')
        conn.execute('PRAGMA cache_size=-20000')
        _db_connection = conn
        return conn
    except sqlite3.OperationalError as e:
        # 最后一次尝试，不捕获异常让它抛出
        conn = sqlite3.connect('guandan.db', timeout=30, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA synchronous=NORMAL')
        conn.execute('PRAGMA cache_size=-20000')
        _db_connection = conn
        return conn


def close_db_connection():
    """关闭数据库连接，用于应用关闭时清理资源"""
    global _db_connection
    if _db_connection is not None:
        _db_connection.close()
        _db_connection = None


# 初始化数据库
def init_database():
    conn = get_db_connection()
    
    # 玩家表
    conn.execute('''
        CREATE TABLE IF NOT EXISTS players
        (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            total_games INTEGER DEFAULT 0,
            win_games INTEGER DEFAULT 0,
            win_rate REAL DEFAULT 0.0,
            total_score INTEGER DEFAULT 0,
            create_time TIMESTAMP DEFAULT (datetime('now', 'localtime')),
            update_time TIMESTAMP DEFAULT (datetime('now', 'localtime'))
        )
    ''')
    
    # 比赛表 - 检查是否存在 batch_tag 字段，不存在则添加
    try:
        # 尝试查询 batch_tag 字段
        conn.execute('SELECT batch_tag FROM matches LIMIT 1')
    except sqlite3.OperationalError:
        # 字段不存在，需要添加
        print("检测到比赛表缺少 batch_tag 字段，正在添加...")
        
        # 创建新表（带 batch_tag）
        conn.execute('''
            CREATE TABLE IF NOT EXISTS matches_new
            (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TIMESTAMP DEFAULT (datetime('now', 'localtime')),
                end_time TIMESTAMP,
                status TEXT NOT NULL DEFAULT 'ongoing',
                winner_team TEXT,
                total_rounds INTEGER DEFAULT 0,
                note TEXT,
                team_a_players TEXT,
                team_b_players TEXT,
                terminated INTEGER DEFAULT 0,
                winner_level INTEGER,
                score_change INTEGER,
                batch_tag TEXT
            )
        ''')
        
        # 复制旧数据到新表
        conn.execute('''
            INSERT INTO matches_new 
            (id, start_time, end_time, status, winner_team, total_rounds, note, 
             team_a_players, team_b_players, terminated, winner_level, score_change)
            SELECT id, start_time, end_time, status, winner_team, total_rounds, note, 
                   team_a_players, team_b_players, terminated, winner_level, score_change
            FROM matches
        ''')
        
        # 删除旧表
        conn.execute('DROP TABLE IF EXISTS matches')
        
        # 重命名新表
        conn.execute('ALTER TABLE matches_new RENAME TO matches')
        
        # 重新创建索引
        conn.execute('CREATE INDEX IF NOT EXISTS idx_matches_status ON matches(status)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_matches_batch_tag ON matches(batch_tag)')
        
        conn.commit()
        print("✓ 成功添加 batch_tag 字段到比赛表")
    
    # 检查比赛表是否已存在（如果上面通过迁移创建了）
    try:
        conn.execute('SELECT batch_tag FROM matches LIMIT 1')
        # 如果能查询，说明表已存在
    except sqlite3.OperationalError:
        # 表不存在，需要创建
        conn.execute('''
            CREATE TABLE IF NOT EXISTS matches
            (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                start_time TIMESTAMP DEFAULT (datetime('now', 'localtime')),
                end_time TIMESTAMP,
                status TEXT NOT NULL DEFAULT 'ongoing',
                winner_team TEXT,
                total_rounds INTEGER DEFAULT 0,
                note TEXT,
                team_a_players TEXT,
                team_b_players TEXT,
                terminated INTEGER DEFAULT 0,
                winner_level INTEGER,
                score_change INTEGER,
                batch_tag TEXT
            )
        ''')
        
        # 创建索引
        conn.execute('CREATE INDEX IF NOT EXISTS idx_matches_status ON matches(status)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_matches_batch_tag ON matches(batch_tag)')
        conn.commit()
    
    # 小局记录表
    conn.execute('''
        CREATE TABLE IF NOT EXISTS game_records
        (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_id INTEGER NOT NULL,
            round_num INTEGER NOT NULL,
            team_a_level INTEGER NOT NULL,
            team_b_level INTEGER NOT NULL,
            team_a_ranks TEXT NOT NULL,
            team_b_ranks TEXT NOT NULL,
            team_a_new_level INTEGER,
            team_b_new_level INTEGER,
            stage TEXT NOT NULL DEFAULT 'basic',
            create_time TIMESTAMP DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (match_id) REFERENCES matches(id)
        )
    ''')
    
    # 创建索引以加速查询
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_game_records_match_id 
        ON game_records(match_id)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_game_records_match_round 
        ON game_records(match_id, round_num DESC)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_matches_status 
        ON matches(status)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_players_name 
        ON players(name)
    ''')
    
    # 队伍数据表
    conn.execute('''
        CREATE TABLE IF NOT EXISTS game_teams
        (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            match_id INTEGER NOT NULL,
            player_ids TEXT NOT NULL,
            current_level INTEGER NOT NULL DEFAULT 2,
            FOREIGN KEY (match_id) REFERENCES matches(id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("数据库初始化完成")


# 计算胜率
def calculate_win_rate(win_count, total_count):
    if total_count == 0:
        return 0.0
    rate = (win_count / total_count) * 100
    return float(Decimal(str(rate)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP))


# 计算队伍等级
def calculate_team_level(start_level, ranks):
    """
    根据起始等级和名次计算队伍最终等级
    :param start_level: 起始等级
    :param ranks: 该队两名玩家的名次列表，如 [1, 3]
    :return: (end_level, score_change, is_winner, stage)
    """
    sorted_ranks = sorted(ranks)
    
    if start_level < 14:
        # 普通阶段升级逻辑
        if sorted_ranks == [1, 2]:
            add_level = 3
        elif sorted_ranks == [1, 3]:
            add_level = 2
        elif sorted_ranks == [1, 4]:
            add_level = 1
        else:
            add_level = 0
        
        end_level = min(start_level + add_level, 14)
        return end_level, 0, False, 'basic' if end_level < 14 else 'impact'
    
    elif start_level == 14:
        # 冲刺阶段胜利条件
        if sorted_ranks == [1, 2]:
            return 17, 1, True, 'settled'  # 升 3 级，赢得比赛
        elif sorted_ranks == [1, 3]:
            return 16, 1, True, 'settled'  # 升 2 级，赢得比赛
        else:
            return 14, 0, False, 'impact'
    
    return start_level, 0, False, 'unknown'


# 全局请求处理器 - 在每次请求前清理 session 中的比赛信息
# 注意：此处理器可能会导致路由注册问题，已注释掉
# @app.before_request
# def before_request():
#     """在每次请求前执行，清理临时 session 数据"""
#     # 清除新创建比赛的提示信息（只在首页显示一次）
#     if request.endpoint and request.endpoint != 'index':
#         if 'team_a_ids' in session:
#             del session['team_a_ids']
#         if 'team_b_ids' in session:
#             del session['team_b_ids']
#         if 'new_match_id' in session:
#             del session['new_match_id']


# ---------------------- 页面路由 ----------------------
@app.route('/')
def index():
    try:
        # 获取页码，默认为第 1 页
        page = request.args.get('page', 1, type=int)
        per_page = 5  # 每页显示 5 条
        
        conn = get_db_connection()
        
        # 优化：只获取玩家 ID 和名称，减少数据传输
        players = conn.execute('SELECT id, name FROM players').fetchall()
        
        # 获取所有进行中的比赛（按 ID 倒序）
        ongoing_matches = conn.execute('''
            SELECT * FROM matches WHERE status = 'ongoing' ORDER BY id DESC
        ''').fetchall()
        
        # 优化：使用集合推导式快速计算忙碌玩家
        busy_player_ids = set()
        for match in ongoing_matches:
            busy_player_ids.update(int(x) for x in match['team_a_players'].split(','))
            busy_player_ids.update(int(x) for x in match['team_b_players'].split(','))
        
        # 优化：使用 COUNT 查询和 LIMIT/OFFSET 分页
        total_matches = conn.execute("SELECT COUNT(*) as count FROM matches WHERE status = 'settled'").fetchone()['count']
        
        # 获取当前页的历史比赛记录（带分页）
        offset = (page - 1) * per_page
        recent_matches = conn.execute('''
            SELECT * FROM matches WHERE status = 'settled' ORDER BY end_time DESC LIMIT ? OFFSET ?
        ''', (per_page, offset)).fetchall()
        
        # 从 session 中获取新创建的比赛信息
        team_a_ids = session.get('team_a_ids', None)
        team_b_ids = session.get('team_b_ids', None)
        new_match_id = session.get('new_match_id', None)
        
        # 清除 session 中的比赛信息（只清除一次）
        if 'team_a_ids' in session:
            del session['team_a_ids']
        if 'team_b_ids' in session:
            del session['team_b_ids']
        if 'new_match_id' in session:
            del session['new_match_id']
        
        conn.close()
        
        # 计算总页数
        total_pages = (total_matches + per_page - 1) // per_page
        
        # 如果是 AJAX 请求，只返回比赛记录部分 HTML
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            from flask import make_response
            html = render_template('index.html', 
                                 recent_matches=recent_matches,
                                 page=page,
                                 total_pages=total_pages,
                                 total_matches=total_matches,
                                 players=players,
                                 _partial=True)
            return make_response(html)
        
        return render_template('index.html', 
                             players=players, 
                             ongoing_matches=ongoing_matches,
                             recent_matches=recent_matches,
                             team_a_ids=team_a_ids,
                             team_b_ids=team_b_ids,
                             new_match_id=new_match_id,
                             busy_player_ids=busy_player_ids,
                             page=page,
                             total_pages=total_pages,
                             total_matches=total_matches)
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f'/index 路由错误：{error_detail}')
        flash(f'页面加载失败：{str(e)}', 'danger')
        return render_template('index.html', 
                             players=[], 
                             ongoing_matches=[],
                             recent_matches=[],
                             team_a_ids=None,
                             team_b_ids=None,
                             new_match_id=None,
                             busy_player_ids=set(),
                             page=1,
                             total_pages=0,
                             total_matches=0)


# 玩家管理页面
@app.route('/players')
def players_manage():
    import traceback
    try:
        conn = get_db_connection()
        
        players = conn.execute('''
            SELECT id, name, total_games, win_games, win_rate, total_score, create_time 
            FROM players ORDER BY id DESC
        ''').fetchall()
        conn.close()
        
        return render_template('players.html', players=players)
        
    except Exception as e:
        error_detail = traceback.format_exc()
        print(f'/players 路由错误：{error_detail}')
        flash(f'页面加载失败：{str(e)}', 'danger')
        # 返回一个简单的 HTML 显示错误
        from flask import Response
        error_html = f'''<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Error</title></head>
<body style="font-family: Arial; padding: 40px;">
<h1 style="color: red;">/players 路由错误</h1>
<h3>错误信息:</h3>
<pre>{error_detail}</pre>
<a href="/">返回首页</a>
</body></html>'''
        return Response(error_html, status=500, mimetype='text/html')


# 新的玩家管理路由 (用于测试)
@app.route('/players_test')
def players_test():
    from flask import Response
    import traceback
    
    try:
        conn = get_db_connection()
        players = conn.execute('''
            SELECT id, name, total_games, win_games, win_rate, total_score, create_time 
            FROM players ORDER BY id DESC
        ''').fetchall()
        conn.close()
        
        html = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>玩家测试</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
<div class="container mt-4">
    <h2>玩家列表 (测试版)</h2>
    <table class="table table-striped">
        <thead>
            <tr><th>ID</th><th>姓名</th><th>总场数</th><th>胜率</th><th>总分</th></tr>
        </thead>
        <tbody>
        '''
        for p in players:
            html += f'''<tr>
                <td>{p['id']}</td>
                <td>{p['name'] or 'N/A'}</td>
                <td>{p['total_games'] or 0}</td>
                <td>{p['win_rate'] or 0}%</td>
                <td>{p['total_score'] or 0}</td>
            </tr>'''
        html += '''</tbody></table>
    <a href="/players" class="btn btn-primary">返回正常版本</a>
</div>
</body></html>'''
        
        return Response(html, mimetype='text/html')
    except Exception as e:
        error_detail = traceback.format_exc()
        error_html = f'''<!DOCTYPE html>
<html><head><title>Error</title></head>
<body><h1>Error</h1><pre>{error_detail}</pre></body></html>'''
        return Response(error_html, status=500, mimetype='text/html')

# 添加玩家
@app.route('/add_player', methods=['POST'])
def add_player():
    name = request.form['name'].strip()
    
    # 输入验证
    if not name:
        flash('玩家名称不能为空', 'warning')
        return redirect(url_for('players_manage'))
    
    if len(name) > 20:
        flash('玩家名称不能超过 20 个字符', 'warning')
        return redirect(url_for('players_manage'))
    
    # 检查是否包含非法字符（只允许中文、英文、数字和常见符号）
    if not re.match(r'^[\u4e00-\u9fa5a-zA-Z0-9\s_.-]+$', name):
        flash('玩家名称只能包含中文、英文、数字、空格、下划线、连字符和点号', 'warning')
        return redirect(url_for('players_manage'))

    try:
        conn = get_db_connection()
        conn.execute('INSERT INTO players (name) VALUES (?)', (name,))
        conn.commit()
        flash(f'玩家「{name}」添加成功', 'success')
    except sqlite3.IntegrityError:
        flash(f'玩家「{name}」已存在', 'warning')
    except sqlite3.Error:
        flash('添加玩家失败，请稍后重试', 'warning')
    finally:
        if conn:
            conn.close()

    return redirect(url_for('players_manage'))


@app.route('/delete_player/<int:player_id>', methods=['POST'])
def delete_player(player_id):
    conn = None
    try:
        conn = get_db_connection()
        conn.execute('BEGIN TRANSACTION')
        conn.execute('DELETE FROM players WHERE id = ?', (player_id,))
        conn.commit()
        flash('玩家删除成功', 'success')
    except sqlite3.Error:
        if conn:
            conn.rollback()
        flash('删除玩家失败，请稍后重试', 'danger')
    finally:
        if conn:
            conn.close()

    return redirect(url_for('players_manage'))


@app.route('/update_player', methods=['POST'])
def update_player():
    player_id = int(request.form.get('id'))
    new_name = request.form.get('name', '').strip()
    conn = None

    # 输入验证
    if not new_name:
        flash('玩家名称不能为空', 'warning')
        return redirect(url_for('players_manage'))
    
    if len(new_name) > 20:
        flash('玩家名称不能超过 20 个字符', 'warning')
        return redirect(url_for('players_manage'))
    
    # 检查是否包含非法字符
    if not re.match(r'^[\u4e00-\u9fa5a-zA-Z0-9\s_.-]+$', new_name):
        flash('玩家名称只能包含中文、英文、数字、空格、下划线、连字符和点号', 'warning')
        return redirect(url_for('players_manage'))

    try:
        conn = get_db_connection()
        conn.execute('UPDATE players SET name = ?, update_time = datetime("now", "localtime") WHERE id = ?',
                     (new_name, player_id))
        conn.commit()
        flash(f'玩家信息更新成功', 'success')
    except sqlite3.IntegrityError as e:
        print(f' IntegrityError: {e}')
        flash(f'玩家名称「{new_name}」已存在', 'warning')
    except sqlite3.Error as e:
        print(f'SQLite Error: {e}')
        flash(f'更新玩家信息失败：{str(e)}', 'danger')
    except Exception as e:
        print(f'Unexpected error: {e}')
        import traceback
        traceback.print_exc()
        flash('更新玩家信息失败，请稍后重试', 'danger')
    finally:
        if conn:
            conn.close()

    return redirect(url_for('players_manage'))


@app.route('/stats')
def stats():
    conn = get_db_connection()
    
    # 获取当前激活的标签页
    active_tab = request.args.get('tab', 'charts', type=str)
    if active_tab not in ['charts', 'rankings', 'batches', 'combinations']:
        active_tab = 'charts'
    
    # 获取组合分页参数
    combo_page = request.args.get('combo_page', 1, type=int)
    combo_per_page = 10  # 每页显示 10 条
    
    # 优化：只获取需要的字段
    players = conn.execute('''
        SELECT id, name, total_games, win_games, win_rate, total_score 
        FROM players 
        ORDER BY win_rate DESC, win_games DESC
    ''').fetchall()
    
    # 优化：使用单个查询获取所有统计信息
    stats_data = conn.execute('''
        SELECT 
            SUM(CASE WHEN status = 'settled' THEN 1 ELSE 0 END) as completed,
            SUM(CASE WHEN status = 'ongoing' THEN 1 ELSE 0 END) as ongoing,
            SUM(CASE WHEN status = 'terminated' THEN 1 ELSE 0 END) as terminated
        FROM matches
    ''').fetchone()
    
    # 总场数 = 已完成的比赛场数（与首页保持一致）
    total_matches = stats_data['completed'] or 0
    completed_matches = stats_data['completed'] or 0
    ongoing_matches = stats_data['ongoing'] or 0
    
    # 获取图表数据 - 玩家胜率分布
    chart_players = []
    chart_win_rates = []
    chart_total_games = []
    chart_scores = []
    for player in players[:15]:  # 前 15 名玩家
        chart_players.append(player['name'])
        chart_win_rates.append(player['win_rate'])
        chart_total_games.append(player['total_games'])
        chart_scores.append(player['total_score'])
    
    # 获取图表数据 - 每月比赛数量
    monthly_matches = conn.execute('''
        SELECT strftime('%Y-%m', start_time) as month, COUNT(*) as count
        FROM matches
        GROUP BY month
        ORDER BY month DESC
        LIMIT 6
    ''').fetchall()
    
    chart_months = [row['month'] for row in monthly_matches]
    chart_month_counts = [row['count'] for row in monthly_matches]
    
    # 获取图表数据 - 平均等级变化
    avg_level_data = conn.execute('''
        SELECT 
            AVG(team_a_new_level - team_a_level) as avg_a_change,
            AVG(team_b_new_level - team_b_level) as avg_b_change
        FROM game_records
    ''').fetchone()
    
    # 获取所有批次标签
    batches = conn.execute('''
        SELECT DISTINCT batch_tag 
        FROM matches 
        WHERE batch_tag IS NOT NULL AND status = 'settled'
        ORDER BY batch_tag DESC
    ''').fetchall()
    
    # 获取组合总数（用于分页）
    combo_count_result = conn.execute('''
        WITH all_teams AS (
            SELECT 
                CAST(SUBSTR(team_a_players, 1, INSTR(team_a_players, ',') - 1) AS INTEGER) as pid1,
                CAST(SUBSTR(team_a_players, INSTR(team_a_players, ',') + 1) AS INTEGER) as pid2
            FROM matches
            WHERE status = 'settled'
            AND team_a_players IS NOT NULL
            AND team_b_players IS NOT NULL
            
            UNION ALL
            
            SELECT 
                CAST(SUBSTR(team_b_players, 1, INSTR(team_b_players, ',') - 1) AS INTEGER) as pid1,
                CAST(SUBSTR(team_b_players, INSTR(team_b_players, ',') + 1) AS INTEGER) as pid2
            FROM matches
            WHERE status = 'settled'
            AND team_a_players IS NOT NULL
            AND team_b_players IS NOT NULL
        ),
        normalized AS (
            SELECT 
                CASE WHEN pid1 < pid2 THEN pid1 ELSE pid2 END as player1_id,
                CASE WHEN pid1 < pid2 THEN pid2 ELSE pid1 END as player2_id
            FROM all_teams
        )
        SELECT COUNT(DISTINCT player1_id || '-' || player2_id) as total
        FROM normalized
    ''').fetchone()
    
    total_combinations = combo_count_result['total'] or 0
    total_combo_pages = (total_combinations + combo_per_page - 1) // combo_per_page if total_combinations > 0 else 1
    
    # 确保页码在有效范围内
    if combo_page < 1:
        combo_page = 1
    elif combo_page > total_combo_pages and total_combo_pages > 0:
        combo_page = total_combo_pages
    
    # 计算偏移量
    combo_offset = (combo_page - 1) * combo_per_page
    
    # 获取组合胜率排行榜数据（带分页）
    combinations = conn.execute('''
        WITH all_teams AS (
            -- 提取所有比赛的两队信息（A 队）
            SELECT 
                CAST(SUBSTR(team_a_players, 1, INSTR(team_a_players, ',') - 1) AS INTEGER) as pid1,
                CAST(SUBSTR(team_a_players, INSTR(team_a_players, ',') + 1) AS INTEGER) as pid2,
                CASE WHEN winner_team = 'A' THEN 1 ELSE 0 END as is_win
            FROM matches
            WHERE status = 'settled'
            AND team_a_players IS NOT NULL
            AND team_b_players IS NOT NULL
            
            UNION ALL
            
            -- B 队
            SELECT 
                CAST(SUBSTR(team_b_players, 1, INSTR(team_b_players, ',') - 1) AS INTEGER) as pid1,
                CAST(SUBSTR(team_b_players, INSTR(team_b_players, ',') + 1) AS INTEGER) as pid2,
                CASE WHEN winner_team = 'B' THEN 1 ELSE 0 END as is_win
            FROM matches
            WHERE status = 'settled'
            AND team_a_players IS NOT NULL
            AND team_b_players IS NOT NULL
        ),
        normalized AS (
            -- 归一化组合（确保 player1_id < player2_id）
            SELECT 
                CASE WHEN pid1 < pid2 THEN pid1 ELSE pid2 END as player1_id,
                CASE WHEN pid1 < pid2 THEN pid2 ELSE pid1 END as player2_id,
                is_win
            FROM all_teams
        )
        SELECT 
            n.player1_id,
            n.player2_id,
            p1.name as player1_name,
            p2.name as player2_name,
            COUNT(*) as total_games,
            SUM(n.is_win) as win_games,
            ROUND(CAST(SUM(n.is_win) AS REAL) * 100 / COUNT(*), 2) as win_rate
        FROM normalized n
        JOIN players p1 ON p1.id = n.player1_id
        JOIN players p2 ON p2.id = n.player2_id
        GROUP BY n.player1_id, n.player2_id
        HAVING COUNT(*) > 0
        ORDER BY win_rate DESC, total_games DESC
        LIMIT ? OFFSET ?
    ''', (combo_per_page, combo_offset)).fetchall()
    
    conn.close()
    
    return render_template('stats.html', 
                         players=players,
                         total_matches=total_matches,
                         completed_matches=completed_matches,
                         ongoing_matches=ongoing_matches,
                         chart_players=chart_players,
                         chart_win_rates=chart_win_rates,
                         chart_total_games=chart_total_games,
                         chart_scores=chart_scores,
                         chart_months=chart_months,
                         chart_month_counts=chart_month_counts,
                         avg_level_data=avg_level_data,
                         batches=batches,
                         combinations=combinations,
                         active_tab=active_tab,
                         combo_page=combo_page,
                         total_combo_pages=total_combo_pages,
                         total_combinations=total_combinations)

# 创建比赛路由
@app.route('/create_match', methods=['POST'])
def create_match():
    try:
        player_ids = request.form.getlist('player_ids')
        match_note = request.form.get('match_note', '').strip()
        batch_tag = request.form.get('batch_tag', '').strip()
        team_mode = request.form.get('teamMode', 'random')  # random 或 custom
        team_a_custom = request.form.get('team_a_custom', '')
        team_b_custom = request.form.get('team_b_custom', '')
        
        if len(player_ids) != 4:
            flash('请选择恰好 4 名玩家', 'warning')
            return redirect(url_for('index'))
        
        # 转换为整数 ID
        selected_ids = [int(pid) for pid in player_ids]
        
        # 验证比赛备注长度
        if len(match_note) > 100:
            flash('比赛备注不能超过 100 个字符', 'warning')
            return redirect(url_for('index'))
        
        # 如果没有设置批次标签，默认使用当前日期
        if not batch_tag:
            from datetime import datetime
            batch_tag = datetime.now().strftime('%Y-%m-%d')
        
        # 根据模式分配队伍
        if team_mode == 'custom' and team_a_custom and team_b_custom:
            # 自由组队模式
            team_a_ids = [int(x) for x in team_a_custom.split(',')]
            team_b_ids = [int(x) for x in team_b_custom.split(',')]
            
            # 验证自定义队伍是否合法
            if len(team_a_ids) != 2 or len(team_b_ids) != 2:
                flash('每队必须有 2 名玩家', 'warning')
                return redirect(url_for('index'))
            
            # 验证玩家是否重复
            if set(team_a_ids) & set(team_b_ids):
                flash('玩家不能同时在两队', 'warning')
                return redirect(url_for('index'))
            
            # 验证是否所有选中的玩家都被分配
            if set(team_a_ids + team_b_ids) != set(selected_ids):
                flash('必须分配所有选中的玩家', 'warning')
                return redirect(url_for('index'))
        else:
            # 随机匹配模式
            random.shuffle(selected_ids)
            team_a_ids = selected_ids[:2]
            team_b_ids = selected_ids[2:]
        
        conn = get_db_connection()
        
        # 优化：一次性获取所有玩家名称，减少查询
        all_players = dict(conn.execute('SELECT id, name FROM players').fetchall())
        
        team_a_names = [all_players[pid] for pid in team_a_ids]
        team_b_names = [all_players[pid] for pid in team_b_ids]
        
        # 创建比赛记录
        cursor = conn.execute('''
            INSERT INTO matches (team_a_players, team_b_players, note, status, total_rounds, batch_tag)
            VALUES (?, ?, ?, 'ongoing', 0, ?)
        ''', (','.join(map(str, team_a_ids)), ','.join(map(str, team_b_ids)), match_note, batch_tag))
        
        match_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        mode_text = '自由组队' if team_mode == 'custom' else '随机匹配'
        flash(f'比赛创建成功。A 队：{team_a_names} vs B 队：{team_b_names} ({mode_text})', 'success')
        
        # 将队伍信息存入 session
        session['team_a_ids'] = team_a_ids
        session['team_b_ids'] = team_b_ids
        session['new_match_id'] = match_id
        
        return redirect(url_for('index'))
    except sqlite3.Error as e:
        flash(f'创建比赛失败：{str(e)}', 'danger')
        return redirect(url_for('index'))


# 终止比赛路由
@app.route('/terminate_match/<int:match_id>', methods=['POST'])
def terminate_match(match_id):
    conn = get_db_connection()
    conn.execute('UPDATE matches SET terminated = 1, status = "terminated" WHERE id = ?', (match_id,))
    conn.commit()
    conn.close()
    flash('比赛已终止', 'info')
    return redirect(url_for('index'))


# 删除比赛路由
@app.route('/delete_match/<int:match_id>', methods=['POST'])
def delete_match(match_id):
    conn = None
    try:
        conn = get_db_connection()
        # 获取比赛信息
        match = conn.execute('SELECT * FROM matches WHERE id = ?', (match_id,)).fetchone()
        
        if not match:
            flash('比赛不存在', 'danger')
            return redirect(url_for('index'))
        
        # 只处理已完成的比赛（需要回滚统计数据）
        if match['status'] == 'settled':
            team_a_ids = [int(x) for x in match['team_a_players'].split(',')]
            team_b_ids = [int(x) for x in match['team_b_players'].split(',')]
            winner_team = match['winner_team']
            score_change = match['score_change'] or 0
            
            # 计算每个玩家的积分变化
            per_player_score = score_change / 2
            
            # 确定获胜和失败队伍
            if winner_team == 'A':
                winner_ids = team_a_ids
                loser_ids = team_b_ids
            else:
                winner_ids = team_b_ids
                loser_ids = team_a_ids
            
            # 回滚获胜队伍玩家的统计数据
            for player_id in winner_ids:
                player = conn.execute('SELECT * FROM players WHERE id = ?', (player_id,)).fetchone()
                if player:
                    new_total = max(0, player['total_games'] - 1)
                    new_wins = max(0, player['win_games'] - 1)
                    new_rate = calculate_win_rate(new_wins, new_total)
                    new_score = player['total_score'] - per_player_score
                    
                    conn.execute('''
                        UPDATE players 
                        SET total_games = ?, win_games = ?, win_rate = ?, total_score = ?, update_time = datetime('now', 'localtime')
                        WHERE id = ?
                    ''', (new_total, new_wins, new_rate, new_score, player_id))
            
            # 回滚失败队伍玩家的统计数据
            for player_id in loser_ids:
                player = conn.execute('SELECT * FROM players WHERE id = ?', (player_id,)).fetchone()
                if player:
                    new_total = max(0, player['total_games'] - 1)
                    new_wins = player['win_games']  # 失败不减少胜场
                    new_rate = calculate_win_rate(new_wins, new_total)
                    new_score = player['total_score'] + per_player_score
                    
                    conn.execute('''
                        UPDATE players 
                        SET total_games = ?, win_games = ?, win_rate = ?, total_score = ?, update_time = datetime('now', 'localtime')
                        WHERE id = ?
                    ''', (new_total, new_wins, new_rate, new_score, player_id))
        
        # 删除相关记录
        conn.execute('BEGIN TRANSACTION')
        conn.execute('DELETE FROM game_teams WHERE match_id = ?', (match_id,))
        conn.execute('DELETE FROM game_records WHERE match_id = ?', (match_id,))
        conn.execute('DELETE FROM matches WHERE id = ?', (match_id,))
        conn.commit()
        
        flash('比赛记录已删除', 'success')
        
    except sqlite3.Error:
        if conn:
            conn.rollback()
        flash('删除比赛失败，请稍后重试', 'danger')
        import traceback
        print(f"删除比赛时出错：{traceback.format_exc()}")
    finally:
        if conn:
            conn.close()
    
    return redirect(url_for('index'))


# 批次详情路由
@app.route('/batch/<batch_tag>')
def batch_detail(batch_tag):
    try:
        conn = get_db_connection()
        
        # 获取该批次的所有比赛
        matches = conn.execute('''
            SELECT * FROM matches 
            WHERE batch_tag = ? 
            ORDER BY end_time DESC
        ''', (batch_tag,)).fetchall()
        
        # 统计每个玩家的积分
        player_scores = {}
        all_player_ids_set = set()  # 收集所有玩家 ID
        
        for match in matches:
            # 先收集所有比赛的玩家 ID（包括进行中的比赛）
            team_a_ids = [int(x) for x in match['team_a_players'].split(',')]
            team_b_ids = [int(x) for x in match['team_b_players'].split(',')]
            all_player_ids_set.update(team_a_ids)
            all_player_ids_set.update(team_b_ids)
            
            # 只统计已完成比赛的积分
            if match['status'] != 'settled':
                continue
            
            winner_team = match['winner_team']
            score_change = match['score_change'] or 0
            per_player_score = score_change / 2
            
            # 确定获胜和失败队伍
            if winner_team == 'A':
                winner_ids = team_a_ids
                loser_ids = team_b_ids
            else:
                winner_ids = team_b_ids
                loser_ids = team_a_ids
            
            # 统计获胜方积分
            for player_id in winner_ids:
                if player_id not in player_scores:
                    player_scores[player_id] = {'wins': 0, 'losses': 0, 'total_score': 0}
                player_scores[player_id]['wins'] += 1
                player_scores[player_id]['total_score'] += per_player_score
            
            # 统计失败方积分
            for player_id in loser_ids:
                if player_id not in player_scores:
                    player_scores[player_id] = {'wins': 0, 'losses': 0, 'total_score': 0}
                player_scores[player_id]['losses'] += 1
                player_scores[player_id]['total_score'] -= per_player_score
        
        # 获取玩家名称
        all_player_ids = list(all_player_ids_set)
        if all_player_ids:
            placeholders = ','.join('?' * len(all_player_ids))
            players_result = conn.execute(f'''
                SELECT id, name FROM players WHERE id IN ({placeholders})
            ''', all_player_ids).fetchall()
            players = {row['id']: row['name'] for row in players_result}
            
            # 检查是否有玩家 ID 在数据库中不存在
            missing_ids = all_player_ids_set - set(players.keys())
            if missing_ids:
                print(f"警告：以下玩家 ID 在数据库中不存在：{missing_ids}")
        else:
            players = {}
        
        conn.close()
        
        # 计算总比赛场数
        total_matches = len([m for m in matches if m['status'] == 'settled'])
        
        # 对玩家积分进行排序（按总积分降序）
        sorted_player_scores = sorted(player_scores.items(), key=lambda x: x[1]['total_score'], reverse=True)
        
        return render_template('batch_detail.html', 
                             batch_tag=batch_tag,
                             matches=matches,
                             player_scores=sorted_player_scores,
                             players=players,
                             total_matches=total_matches)
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f'/batch 路由错误：{error_detail}')
        flash(f'批次详情加载失败：{str(e)}', 'danger')
        return redirect(url_for('stats'))


# 小局记录界面路由
@app.route('/match/<int:match_id>')
def match_detail(match_id):
    conn = get_db_connection()
    
    # 获取比赛信息
    match = conn.execute('SELECT * FROM matches WHERE id = ?', (match_id,)).fetchone()
    
    if not match:
        flash('比赛不存在', 'danger')
        return redirect(url_for('index'))
    
    # 只获取需要的玩家（当前比赛的 4 位玩家），而不是所有玩家
    team_a_ids = [int(x) for x in match['team_a_players'].split(',')]
    team_b_ids = [int(x) for x in match['team_b_players'].split(',')]
    all_player_ids = team_a_ids + team_b_ids
    
    # 使用 IN 子句一次性获取所有相关玩家
    placeholders = ','.join('?' * len(all_player_ids))
    players = conn.execute(f'''
        SELECT * FROM players WHERE id IN ({placeholders})
    ''', all_player_ids).fetchall()
    
    # 优化：使用单个查询获取最新小局记录
    latest_round = conn.execute('''
        SELECT team_a_new_level, team_b_new_level, team_a_ranks, team_b_ranks
        FROM game_records 
        WHERE match_id = ? 
        ORDER BY round_num DESC 
        LIMIT 1
    ''', (match_id,)).fetchone()
    
    if latest_round:
        team_a_level = latest_round['team_a_new_level']
        team_b_level = latest_round['team_b_new_level']
        
        # 根据上一小局的名次，决定当前徽章大小（只有小号，没有大号）
        team_a_ranks = [int(x) for x in latest_round['team_a_ranks'].split(',')]
        team_b_ranks = [int(x) for x in latest_round['team_b_ranks'].split(',')]
        
        # 判断谁是第一名（名次为 1）
        if 1 in team_a_ranks:
            team_a_badge_size = 'normal'  # A 队有第一名，正常大小
            team_b_badge_size = 'small'   # B 队没有第一名，缩小
        elif 1 in team_b_ranks:
            team_a_badge_size = 'small'
            team_b_badge_size = 'normal'
        else:
            team_a_badge_size = 'normal'
            team_b_badge_size = 'normal'
    else:
        team_a_level = 2
        team_b_level = 2
        # 第一小局，都显示正常大小
        team_a_badge_size = 'normal'
        team_b_badge_size = 'normal'
    
    # 获取该比赛的所有小局记录（已优化，使用索引）
    rounds = conn.execute('''
        SELECT * FROM game_records 
        WHERE match_id = ? 
        ORDER BY round_num DESC
    ''', (match_id,)).fetchall()
    
    conn.close()
    
    return render_template('match_round.html', 
                         match=match, 
                         players=players,
                         rounds=rounds,
                         team_a=team_a_ids,
                         team_b=team_b_ids,
                         team_a_level=team_a_level,
                         team_b_level=team_b_level,
                         team_a_badge_size=team_a_badge_size,
                         team_b_badge_size=team_b_badge_size)


# 记录小局路由
@app.route('/record_round/<int:match_id>', methods=['POST'])
def record_round(match_id):
    # 获取表单数据
    team_a_ranks = request.form.getlist('team_a_ranks')
    team_b_ranks = request.form.getlist('team_b_ranks')
    
    if len(team_a_ranks) != 2 or len(team_b_ranks) != 2:
        flash(f'每队必须选择 2 个名次。当前：A 队{len(team_a_ranks)}个，B 队{len(team_b_ranks)}个', 'warning')
        return redirect(url_for('match_detail', match_id=match_id))
    
    # 转换为整数
    team_a_ranks = [int(r) for r in team_a_ranks]
    team_b_ranks = [int(r) for r in team_b_ranks]
    
    # 检查名次是否重复（1-4 名不能重复）
    all_ranks = team_a_ranks + team_b_ranks
    if len(set(all_ranks)) != 4:
        flash('名次不能重复。请选择 1-4 名不同的名次', 'warning')
        return redirect(url_for('match_detail', match_id=match_id))
    
    conn = get_db_connection()
    
    # 获取比赛信息
    match = conn.execute('SELECT * FROM matches WHERE id = ?', (match_id,)).fetchone()
    
    # 解析队伍玩家 ID
    team_a_ids = [int(x) for x in match['team_a_players'].split(',')]
    team_b_ids = [int(x) for x in match['team_b_players'].split(',')]
    
    # 获取当前等级
    latest_round = conn.execute('''
        SELECT team_a_new_level, team_b_new_level 
        FROM game_records 
        WHERE match_id = ? 
        ORDER BY round_num DESC 
        LIMIT 1
    ''', (match_id,)).fetchone()
    
    if latest_round:
        team_a_start_level = latest_round['team_a_new_level']
        team_b_start_level = latest_round['team_b_new_level']
    else:
        team_a_start_level = 2
        team_b_start_level = 2
    
    # 计算新等级
    team_a_new_level, _, team_a_wins, stage_a = calculate_team_level(team_a_start_level, team_a_ranks)
    team_b_new_level, _, team_b_wins, stage_b = calculate_team_level(team_b_start_level, team_b_ranks)
    
    # 确定比赛阶段（取较高的阶段）
    if stage_a == 'settled' or stage_b == 'settled':
        final_stage = 'settled'
    elif stage_a == 'impact' or stage_b == 'impact':
        final_stage = 'impact'
    else:
        final_stage = 'basic'
    
    # 新增小局数
    new_round_num = match['total_rounds'] + 1
    
    # 插入小局记录
    conn.execute('''
        INSERT INTO game_records (
            match_id, round_num, team_a_level, team_b_level,
            team_a_ranks, team_b_ranks, team_a_new_level, team_b_new_level, stage
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        match_id, new_round_num,
        team_a_start_level, team_b_start_level,
        ','.join(map(str, team_a_ranks)),
        ','.join(map(str, team_b_ranks)),
        team_a_new_level, team_b_new_level,
        final_stage
    ))
    
    # 更新比赛信息
    if final_stage == 'settled':
        # 比赛结束，结算积分
        winner_team = 'A' if team_a_wins else 'B'
        winner_level = team_a_new_level if team_a_wins else team_b_new_level
        total_score_change = abs(team_a_new_level - team_b_new_level) * 5
        
        # 计算每个玩家的积分变化（团队积分平分）
        per_player_score = total_score_change / 2  # 每个队员获得一半积分（可以是小数）
        
        conn.execute('''
            UPDATE matches 
            SET status = 'settled', 
                end_time = datetime('now', 'localtime'),
                winner_team = ?,
                winner_level = ?,
                score_change = ?,
                total_rounds = ?
            WHERE id = ?
        ''', (winner_team, winner_level, total_score_change, new_round_num, match_id))
        
    # 更新获胜队伍玩家的统计数据（每人获得一半积分）
        winner_ids = team_a_ids if winner_team == 'A' else team_b_ids
        
        # 批量获取玩家信息，减少数据库查询
        winner_players = {}
        for player_id in winner_ids:
            player = conn.execute('SELECT * FROM players WHERE id = ?', (player_id,)).fetchone()
            winner_players[player_id] = player
        
        # 批量更新获胜队伍玩家（增加比赛场数和胜场）
        for player_id in winner_ids:
            player = winner_players[player_id]
            new_total = player['total_games'] + 1
            new_wins = player['win_games'] + 1
            new_rate = calculate_win_rate(new_wins, new_total)
            new_score = player['total_score'] + per_player_score
            
            conn.execute('''
                UPDATE players 
                SET total_games = ?, win_games = ?, win_rate = ?, total_score = ?, update_time = datetime('now', 'localtime')
                WHERE id = ?
            ''', (new_total, new_wins, new_rate, new_score, player_id))
        
        # 更新失败队伍玩家的统计数据（每人扣除一半积分）
        loser_ids = team_b_ids if winner_team == 'A' else team_a_ids
        
        # 批量获取玩家信息，减少数据库查询
        loser_players = {}
        for player_id in loser_ids:
            player = conn.execute('SELECT * FROM players WHERE id = ?', (player_id,)).fetchone()
            loser_players[player_id] = player
        
        # 批量更新失败队伍玩家（只增加比赛场数，不增加胜场和积分）
        for player_id in loser_ids:
            player = loser_players[player_id]
            new_total = player['total_games'] + 1
            new_wins = player['win_games']  # 失败不增加胜场
            new_rate = calculate_win_rate(new_wins, new_total)
            new_score = player['total_score'] - per_player_score
            
            conn.execute('''
                UPDATE players 
                SET total_games = ?, win_games = ?, win_rate = ?, total_score = ?, update_time = datetime('now', 'localtime')
                WHERE id = ?
            ''', (new_total, new_wins, new_rate, new_score, player_id))
        
        flash(f'比赛结束。{winner_team}队获胜，等级达到{winner_level}级，总积分变化：+{total_score_change}/-{total_score_change}（每人±{per_player_score}分）', 'success')
    else:
        # 比赛继续（未结算）
        conn.execute('''
            UPDATE matches SET total_rounds = ? WHERE id = ?
        ''', (new_round_num, match_id))
        
        # 注意：在比赛未结束时，不更新玩家的 total_games
        # 只有当比赛完全结束时，才统计为 1 场比赛
        
        if final_stage == 'impact':
            flash(f'第 {new_round_num} 小局已记录。进入冲刺阶段', 'success')
        else:
            flash(f'第 {new_round_num} 小局已记录。当前等级：A 队{team_a_new_level}级，B 队{team_b_new_level}级', 'success')
    
    conn.commit()
    conn.close()
    
    return redirect(url_for('match_detail', match_id=match_id))


@app.route('/delete_round/<int:match_id>/<int:round_num>', methods=['POST'])
def delete_round(match_id, round_num):
    conn = None
    try:
        conn = get_db_connection()
        # 获取要删除的小局记录
        round_record = conn.execute('''
            SELECT * FROM game_records 
            WHERE match_id = ? AND round_num = ?
        ''', (match_id, round_num)).fetchone()
        
        if not round_record:
            flash('小局记录不存在', 'danger')
            return redirect(url_for('match_detail', match_id=match_id))
        
        # 获取比赛信息
        match = conn.execute('SELECT * FROM matches WHERE id = ?', (match_id,)).fetchone()
        team_a_ids = [int(x) for x in match['team_a_players'].split(',')]
        team_b_ids = [int(x) for x in match['team_b_players'].split(',')]
        all_player_ids = team_a_ids + team_b_ids
        
        # 检查是否是最后一个小局
        latest_round = conn.execute('''
            SELECT MAX(round_num) as max_round FROM game_records WHERE match_id = ?
        ''', (match_id,)).fetchone()
        
        if latest_round['max_round'] != round_num:
            flash('只能删除最后一个小局', 'warning')
            return redirect(url_for('match_detail', match_id=match_id))
        
        # 获取所有相关玩家的当前数据（用于验证）
        all_players_data = {}
        for player_id in all_player_ids:
            player = conn.execute('SELECT * FROM players WHERE id = ?', (player_id,)).fetchone()
            all_players_data[player_id] = player
        
        # 如果是已结算的比赛，需要回滚积分
        if round_record['stage'] == 'settled':
            # 计算每个玩家的积分变化
            total_score_change = abs(round_record['team_a_new_level'] - round_record['team_b_new_level']) * 5
            per_player_score = total_score_change / 2
            
            # 确定获胜和失败队伍
            winner_team = 'A' if round_record['team_a_new_level'] > round_record['team_b_new_level'] else 'B'
            winner_ids = team_a_ids if winner_team == 'A' else team_b_ids
            loser_ids = team_b_ids if winner_team == 'A' else team_a_ids
            
            # 回滚获胜队伍玩家的积分
            for player_id in winner_ids:
                player = all_players_data[player_id]
                new_total = max(0, player['total_games'] - 1)
                new_wins = max(0, player['win_games'] - 1)
                new_rate = calculate_win_rate(new_wins, new_total)
                new_score = player['total_score'] - per_player_score
                
                conn.execute('''
                    UPDATE players 
                    SET total_games = ?, win_games = ?, win_rate = ?, total_score = ?, update_time = datetime('now', 'localtime')
                    WHERE id = ?
                ''', (new_total, new_wins, new_rate, new_score, player_id))
            
            # 回滚失败队伍玩家的积分
            for player_id in loser_ids:
                player = all_players_data[player_id]
                new_total = max(0, player['total_games'] - 1)
                new_wins = player['win_games']  # 失败不减少胜场
                new_rate = calculate_win_rate(new_wins, new_total)
                new_score = player['total_score'] + per_player_score
                
                conn.execute('''
                    UPDATE players 
                    SET total_games = ?, win_games = ?, win_rate = ?, total_score = ?, update_time = datetime('now', 'localtime')
                    WHERE id = ?
                ''', (new_total, new_wins, new_rate, new_score, player_id))
            
            # 重置比赛状态
            conn.execute('''
                UPDATE matches 
                SET status = 'ongoing', end_time = NULL, winner_team = NULL, 
                    winner_level = NULL, score_change = NULL
                WHERE id = ?
            ''', (match_id,))
        else:
            # 未结算的比赛，不需要回滚（因为比赛进行中时没有增加 total_games）
            pass
        
        # 删除小局记录
        conn.execute('''
            DELETE FROM game_records 
            WHERE match_id = ? AND round_num = ?
        ''', (match_id, round_num))
        
        # 更新比赛的总小局数
        new_total_rounds = match['total_rounds'] - 1
        conn.execute('''
            UPDATE matches SET total_rounds = ? WHERE id = ?
        ''', (new_total_rounds, match_id))
        
        conn.commit()
        flash(f'第 {round_num} 小局已删除，可以重新记录', 'success')
        
    except sqlite3.Error:
        if conn:
            conn.rollback()
        flash('删除小局失败，请稍后重试', 'danger')
        import traceback
        print(f"删除小局时出错：{traceback.format_exc()}")
    finally:
        if conn:
            conn.close()
    
    return redirect(url_for('match_detail', match_id=match_id))


# 全局错误处理器
@app.errorhandler(500)
def internal_server_error(error: Exception) -> tuple[str, int]:
    import traceback
    error_detail = traceback.format_exc()
    print(f"500 错误详情：{error_detail}")  # 输出到控制台
    # error 参数虽然没有直接使用，但它是 Flask 错误处理器的必需参数
    return f'''<!DOCTYPE html>
<html><head><title>500 Internal Server Error</title></head>
<body style="font-family: Arial; padding: 40px;">
<h1 style="color: #dc3545;">Internal Server Error</h1>
<h3>错误详情:</h3>
<pre style="background: #f5f5f5; padding: 15px; border-radius: 5px;">{error_detail}</pre>
<a href="/" class="btn btn-primary">返回首页</a>
</body></html>''', 500

# 应用启动入口
if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=5000, debug=True)
