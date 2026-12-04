# Python 练习项目集（10 关，从「会点皮毛」到「能对外提供东西」）

这套代码配套《Python练习阶梯.md》使用。**每关都是完整可运行的，但不建议直接抄。**

## 怎么用这套代码（重要）

每关的推荐打开方式：

1. **先自己写**，只读文件顶部的「需求」和「验收」，不往下看
2. 卡住 15 分钟以上再看参考实现，重点看「为什么这样写」的注释
3. 看完把 `main.py` 里某一段删掉，试着不看原版补回来
4. 每关至少改一处：换个字段、加个命令、换个数据源 —— 改得动才算真的懂

**只看不写，等于没学。**直接跑通一遍的收益，只有自己写一遍的三分之一。

---

## 目录总览

| 关卡 | 目录 | 一行说明 | 依赖 |
|---|---|---|---|
| L0 | `00_hello_io` | 读文件求和，处理脏数据 | 标准库 |
| L1-1 | `01_file_renamer` | 批量改名（带干跑 + 幂等） | 标准库 |
| L1-2 | `02_csv_bookkeeper` | CSV 记账统计（Decimal 精度） | 标准库 |
| L2-1 | `03_web_scrape` | 抓网页存 CSV | requests + lxml |
| L2-2 | `04_daily_report` | 生成每日日报 + 幂等写历史 | 标准库 |
| L3-1 | `05_sqlite_ledger` | SQLite 记账 CLI | 标准库 |
| L3-2 | `06_checkin_streak` | 打卡 + 连续天数 | 标准库 |
| L4-1 | `07_fastapi_ledger` | FastAPI 记账网页 | fastapi + uvicorn + jinja2 |
| L4-2 | `08_streamlit_dash` | Streamlit 数据看板 | streamlit + pandas |
| L5 | `09_docker_tests` | pytest 测试 + Docker 部署 | fastapi + pytest |

前 7 关里 6 关只用标准库，装包都不用，先跑起来最重要。

> 部分目录里已经带了示例数据跑出来的产物（`result.txt`、`quotes.csv`、`ledger.db`、`reports/`），
> 方便你先看清「跑通是什么样」。想从头来一遍，直接删掉这些产物文件即可，程序会自己重建。

---

## 开始

```bat
cd /d D:\代码\practice\00_hello_io
python main.py
```

能跑通 L0 再看 L1。按顺序来，跳跃做没意义。

需要第三方包的三关（03/07/08/09）：

```bat
cd /d D:\代码\practice\07_fastapi_ledger
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

---

## 各关详解

### L0 求和（`00_hello_io`）

```bat
cd /d D:\代码\practice\00_hello_io
python main.py
```

**验收**：`numbers.txt` 里已埋了一行 `abc`，程序应跳过它并算出 `117.0`；把文件改名再跑，应提示「找不到」而不是报错。

**坑**：用相对路径 `open("numbers.txt")` 时，你在别的目录运行就会 `FileNotFoundError`。参考实现用 `Path(__file__).with_name(...)`，文件在哪都能找到。

---

### L1-1 批量改名（`01_file_renamer`）

```bat
cd /d D:\代码\practice\01_file_renamer
python main.py --dry-run
python main.py
```

**验收**：`--dry-run` 不改任何文件；真跑后再跑一次，输出全是「跳过」，文件名不变。

**坑**：
- 一定要先 `--dry-run`。批量操作真实文件时，没有干跑模式就是在拿数据赌博
- 幂等靠正则 `^\d{4}-\d{2}-\d{2}_\d{2,3}_` 判断「是不是我改的」，不是靠「名字里有没有日期」
- `sample/` 里的文件跑完会变成带前缀的，想重来就把前缀删掉

---

### L1-2 CSV 统计（`02_csv_bookkeeper`）

```bat
cd /d D:\代码\practice\02_csv_bookkeeper
python main.py
python main.py --month 2026-10
```

**验收**：合计 `2167.00`，分类占比加起来正好 100.0%，脏行 `abc` 被跳过。

**坑**：
- 金额必须 `Decimal`。用 float 累加 100 笔会差几分钱，账目上这是 bug 不是误差
- Excel 存的 CSV 带 BOM，读的时候用 `encoding="utf-8-sig"`，否则第一列表头会变成 `\ufeff日期`

---

### L2-1 抓网页（`03_web_scrape`）

```bat
cd /d D:\代码\practice\03_web_scrape
python main.py
python main.py --pages 5
```

**验收**：2 页共 20 条存进 `quotes.csv`；把 `--url` 改成 `https://no-such-site-xyz.com`，应打印「无法获取」并退出码 1。

**坑**：
- 不带 User-Agent 很多站点直接 403
- `resp.raise_for_status()` 必须写，`requests` 遇到 404/500 不抛异常，你会默默解析一个错误页
- 请求之间要 `sleep`，这是底线，不是优化
- 只抓明确允许爬的站（本关用的 `quotes.toscrape.com` 就是官方的练习靶场）。抓需要登录、有反爬、或声明禁止抓取的站点，是法律和道德问题

---

### L2-2 每日报告（`04_daily_report`）

```bat
cd /d D:\代码\practice\04_daily_report
python main.py
python main.py --date 2026-11-19
```

**验收**：连跑两次，`reports/history.csv` 里同一天只有一行。

**坑**：
- 「每天自动」不是 `while True: time.sleep(86400)`。脚本只管跑一次，定时交给系统（Windows 任务计划程序），脚本崩了不影响下一次
- 写历史时用「读全量 → dict 按 key 覆盖 → 整体重写」，比 `if 存在: 追加 else: 插入` 稳得多

---

### L3-1 记账 CLI（`05_sqlite_ledger`）

```bat
cd /d D:\代码\practice\05_sqlite_ledger
python main.py add --amount 28.5 --category 餐饮 --note 午饭
python main.py list
python main.py stat
python main.py del --id 1
```

**验收**：关掉窗口重开，数据还在；`add --amount abc` 提示格式错、退出码 1；`del --id 999` 提示没有这条。

**坑**：
- SQLite 没有 DECIMAL 类型。金额存成「分的整数」（`cents INTEGER`），显示时再除 100。存 REAL 就是给未来的自己对账制造麻烦
- `day` 上建索引，否则数据上万后按月查询会变慢
- 每个命令都单独开关连接，写完必须 `commit()`，不然退出就丢

---

### L3-2 打卡（`06_checkin_streak`）

```bat
cd /d D:\代码\practice\06_checkin_streak
python main.py checkin --note 学字典
python main.py status
python main.py export
```

**验收**：五种情况全对（规则见文件头）：
- 今天打了 → 从今天数
- 今天没打、昨天打了 → 从昨天数，**不算断**
- 昨天也没打 → **0**
- 一条记录都没有 → 0
- 同一天打两次 → 总数只 +1

**坑**：`day` 设成主键，天然保证一天一条，重复打卡变成 `ON CONFLICT DO UPDATE`。新手常写「查一下有没有，没有就插」，并发下会插两条。

---

### L4-1 FastAPI 记账（`07_fastapi_ledger`）

```bat
cd /d D:\代码\practice\07_fastapi_ledger
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

浏览器打开 http://127.0.0.1:8000 ，接口文档在 `/docs`。

**验收**：新增记录后重启服务数据还在；金额填 `abc` 页面出现红色提示（不是 500）。

**坑**：
- 表单提交必须装 `python-multipart`，不然 500 且报错信息很难懂
- 成功后用 `303 RedirectResponse` 回首页（Post/Redirect/Get），直接返回 HTML 会让用户按 F5 时重复提交
- 要让局域网手机访问，用 `--host 0.0.0.0`，监听 `127.0.0.1` 只有本机能连
- `templates` 目录路径用绝对路径，相对路径会随启动目录变化

---

### L4-2 Streamlit 看板（`08_streamlit_dash`）

```bat
cd /d D:\代码\practice\08_streamlit_dash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

**验收**：能切换月份、上传自己的 CSV、传一个缺列的 CSV 时有提示不白屏。

**坑**：
- Streamlit 每次交互都会从头重跑整个脚本，所以状态要放 `st.session_state`，别指望模块级变量保留
- `pd.to_numeric(..., errors="coerce")` 把脏数据变 NaN 再 `dropna`，是清洗 CSV 的标准动作

---

### L5 测试 + Docker（`09_docker_tests`）

```bat
cd /d D:\代码\practice\09_docker_tests
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pytest -v
```

有 Docker 就：

```bat
docker compose up --build
```

然后访问 http://127.0.0.1:8000/docs 。

**验收**：`pytest` 全绿（约 20 条用例）；容器起来后 `/health` 返回 `{"status":"ok"}`。

**坑**：
- `tests/conftest.py` 把项目根加进 `sys.path`，少了它 `from app.core import ...` 会 `ModuleNotFoundError`
- Dockerfile 里先 `COPY requirements.txt` 再 `pip install`，最后才 `COPY . .` —— 顺序反了每次改代码都要重装依赖
- 容器内必须监听 `0.0.0.0`；容器里的 `127.0.0.1` 是容器自己，不是你的电脑
- 测试要清全局状态（本项目的 `RECORDS`），否则用例之间互相污染，跑的顺序一变就红

---

## 报错速查

| 报错 | 真正原因 | 解法 |
|---|---|---|
| `ModuleNotFoundError` | 包装到了另一个 Python | `D:\Python\python.exe -m pip install 包名` 显式指定 |
| `FileNotFoundError` | 当前目录和你以为的不一样 | 先 `print(Path.cwd())`，再用 `Path(__file__)` 定位 |
| `SyntaxError: invalid character '，'` | 中文逗号/引号写进代码了 | 检查是不是全角标点 |
| `UnicodeDecodeError: 'gbk'` | 读文件没指定 encoding | 一律 `encoding="utf-8"`，Excel 存的用 `utf-8-sig` |
| `IndentationError` | Tab 和空格混用 | VS Code → Convert Indentation to Spaces |
| `sqlite3.OperationalError: no such table` | 没建表就查询 | 先 `CREATE TABLE IF NOT EXISTS` |

---

## 打卡表

| 关卡 | 自己写完了 | 跑通验收 | 改过一处 |
|---|---|---|---|
| L0 求和 | [ ] | [ ] | [ ] |
| L1-1 批量改名 | [ ] | [ ] | [ ] |
| L1-2 CSV 统计 | [ ] | [ ] | [ ] |
| L2-1 抓网页 | [ ] | [ ] | [ ] |
| L2-2 每日报告 | [ ] | [ ] | [ ] |
| L3-1 记账 CLI | [ ] | [ ] | [ ] |
| L3-2 打卡 | [ ] | [ ] | [ ] |
| L4-1 FastAPI | [ ] | [ ] | [ ] |
| L4-2 Streamlit | [ ] | [ ] | [ ] |
| L5 测试 + Docker | [ ] | [ ] | [ ] |

做完 L3，你已经能给自己写工具。做完 L4-1，你有了第一个能给别人看的东西。
