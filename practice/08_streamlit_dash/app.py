"""L4-2 个人数据看板：Streamlit 最快出成果的一关。

【需求】
  1. 浏览器里打开一个页面，看到本月支出总额、分类柱状图、明细表
  2. 侧边栏能切换月份
  3. 默认读 02_csv_bookkeeper/expenses.csv，也能自己上传 CSV 替换
  4. 数据里有脏行（金额是 abc）时，界面上提示「已忽略 N 行」而不是崩

【验收】
  [ ] streamlit run app.py 后浏览器自动打开，能看到图和表
  [ ] 切换月份，数字跟着变
  [ ] 上传一个自己做的 CSV 也能看
  [ ] 故意传一个缺列的 CSV，页面给出提示，不白屏

【运行】
  cd /d D:/代码/practice/08_streamlit_dash
  python -m venv .venv
  .venv\\Scripts\\activate
  pip install -r requirements.txt
  streamlit run app.py

【这一关真正在练什么】
  把已经写好的「计算逻辑」包一层界面。
  注意本文件几乎没有业务逻辑 —— 全是展示。
  这就是分层的意义：逻辑能复用，界面随便换。
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

DEFAULT_CSV = Path(__file__).resolve().parents[1] / "02_csv_bookkeeper" / "expenses.csv"
REQUIRED = {"日期", "分类", "金额"}

st.set_page_config(page_title="记账看板", page_icon="📊", layout="centered")
st.title("记账看板")
st.caption("L4-2 练习：Streamlit + Pandas")

# ---------------------------------------------------------------- 读数据
uploaded = st.sidebar.file_uploader("上传自己的 CSV（可选）", type=["csv"])
if uploaded is not None:
    raw = pd.read_csv(uploaded, encoding="utf-8-sig")
    source = uploaded.name
elif DEFAULT_CSV.exists():
    raw = pd.read_csv(DEFAULT_CSV, encoding="utf-8-sig")
    source = DEFAULT_CSV.name
else:
    st.error(f"找不到默认数据文件：{DEFAULT_CSV}")
    st.stop()

missing = REQUIRED - set(raw.columns)
if missing:
    st.error(f"CSV 缺少列：{'、'.join(sorted(missing))}。需要：日期,分类,金额,备注")
    st.stop()

# ---------------------------------------------------------------- 清洗
before = len(raw)
df = raw.copy()
df["金额"] = pd.to_numeric(df["金额"], errors="coerce")  # abc 会变成 NaN
df = df.dropna(subset=["金额", "日期"])
dropped = before - len(df)

df["日期"] = pd.to_datetime(df["日期"], errors="coerce")
df = df.dropna(subset=["日期"])
df["月份"] = df["日期"].dt.strftime("%Y-%m")

if df.empty:
    st.warning("没有可用的数据行（日期或金额都解析失败）")
    st.stop()

if dropped:
    st.info(f"已忽略 {dropped} 行脏数据（金额或日期不是合法值）")

# ---------------------------------------------------------------- 交互
months = sorted(df["月份"].unique(), reverse=True)
month = st.sidebar.selectbox("月份", months, index=0)
view = df[df["月份"] == month]

col1, col2, col3 = st.columns(3)
col1.metric("本月支出", f"{view['金额'].sum():.2f} 元")
col2.metric("笔数", f"{len(view)}")
col3.metric("笔均", f"{view['金额'].mean():.2f} 元" if len(view) else "0.00 元")

st.subheader("分类支出")
by_cat = view.groupby("分类")["金额"].sum().sort_values(ascending=False)
st.bar_chart(by_cat)

st.subheader("月度趋势")
st.line_chart(df.groupby("月份")["金额"].sum().sort_index())

st.subheader("明细")
st.dataframe(
    view.sort_values("日期", ascending=False)[["日期", "分类", "金额", "备注"]],
    hide_index=True,
)

st.caption(f"数据来源：{source}")
