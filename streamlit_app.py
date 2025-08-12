import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="台股比價分析工具",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_stock_data_batch(stock_ids, period="1y") -> dict:
    """以單一請求批次抓取多檔股票資料；回傳 {ticker: DataFrame}。"""
    stocks_data: dict[str, pd.DataFrame] = {}
    if not stock_ids:
        return stocks_data
    try:
        df = yf.download(stock_ids, period=period, group_by="ticker", auto_adjust=False, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            for sid in stock_ids:
                if sid in df.columns.get_level_values(0):
                    sub = df[sid].copy().dropna(how="all")
                    if not sub.empty:
                        needed = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in sub.columns]
                        if needed:
                            stocks_data[sid] = sub[needed]
        else:
            sub = df.copy().dropna(how="all")
            if not sub.empty:
                needed = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in sub.columns]
                if needed:
                    stocks_data[stock_ids[0]] = sub[needed]
    except Exception:
        # fallback: single fetch per ticker
        for sid in stock_ids:
            try:
                tkr = yf.Ticker(sid)
                sub = tkr.history(period=period).dropna(how="all")
                if not sub.empty:
                    needed = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in sub.columns]
                    if needed:
                        stocks_data[sid] = sub[needed]
            except Exception:
                continue
    return stocks_data

class StockComparisonTool:
    def __init__(self):
        self.stocks_data: dict[str, pd.DataFrame] = {}
        self.colors = px.colors.qualitative.Plotly

    def plot_candlestick_chart(self, stock_ids, height_per_chart=400):
        max_show = 4
        ids = stock_ids[:max_show]
        if len(stock_ids) > max_show:
            st.warning("⚠️ 蠟燭圖最多顯示 4 檔股票，以避免畫面擁擠")

        fig = make_subplots(
            rows=len(ids), cols=1, shared_xaxes=True, vertical_spacing=0.05,
            subplot_titles=[f"{sid} 蠟燭圖" for sid in ids]
        )

        for i, sid in enumerate(ids, 1):
            data = self.stocks_data.get(sid)
            if data is None or data.empty:
                continue
            fig.add_trace(
                go.Candlestick(
                    x=data.index,
                    open=data.get("Open"),
                    high=data.get("High"),
                    low=data.get("Low"),
                    close=data.get("Close"),
                    name=sid,
                    increasing_line_color="#FF4B4B",
                    decreasing_line_color="#00CC88",
                    increasing_fillcolor="#FF4B4B",
                    decreasing_fillcolor="#00CC88",
                ),
                row=i, col=1,
            )

        fig.update_layout(
            title="📊 股票蠟燭圖比較",
            height=height_per_chart * max(1, len(ids)),
            showlegend=False,
            xaxis_rangeslider_visible=False,
            template="plotly_white",
        )
        return fig

    def plot_line_chart(self, stock_ids, price_type="Close"):
        fig = go.Figure()
        for i, sid in enumerate(stock_ids):
            data = self.stocks_data.get(sid)
            if data is None or data.empty or price_type not in data.columns:
                continue
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=data[price_type],
                    mode="lines",
                    name=sid,
                    line=dict(width=3, color=self.colors[i % len(self.colors)]),
                    hovertemplate=(
                        f"<b>{sid}</b><br>日期: %{{x}}<br>{price_type}: %{{y:.2f}}<extra></extra>"
                    ),
                )
            )
        fig.update_layout(
            title=f"📈 股票 {price_type} 價格比較",
            xaxis_title="日期",
            yaxis_title=f"{price_type} 價格 (TWD)",
            hovermode="x unified",
            template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        return fig

    def plot_normalized_comparison(self, stock_ids):
        fig = go.Figure()
        for i, sid in enumerate(stock_ids):
            data = self.stocks_data.get(sid)
            if data is None or data.empty or "Close" not in data.columns:
                continue
            base_price = data["Close"].iloc[0]
            if pd.isna(base_price) or base_price == 0:
                continue
            norm = (data["Close"] / base_price) * 100.0
            fig.add_trace(
                go.Scatter(
                    x=data.index,
                    y=norm,
                    mode="lines",
                    name=sid,
                    line=dict(width=3, color=self.colors[i % len(self.colors)]),
                    hovertemplate=(
                        f"<b>{sid}</b><br>日期: %{{x}}<br>標準化價格: %{{y:.2f}}<extra></extra>"
                    ),
                )
            )
        fig.add_hline(y=100, line_dash="dash", line_color="gray", annotation_text="基準線 (100)")
        fig.update_layout(
            title="📊 股票標準化價格比較 (起始點=100)",
            xaxis_title="日期",
            yaxis_title="標準化價格",
            hovermode="x unified",
            template="plotly_white",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        return fig

    def get_stock_statistics(self, stock_ids) -> pd.DataFrame:
        rows = []
        for sid in stock_ids:
            data = self.stocks_data.get(sid)
            if data is None or data.empty or "Close" not in data.columns:
                continue
            close = data["Close"].dropna()
            if close.empty:
                continue
            total_return = (close.iloc[-1] / close.iloc[0] - 1.0) * 100.0
            volatility = (close.pct_change().dropna().std() * np.sqrt(252)) * 100.0  # 年化波動
            rows.append(
                {
                    "股票": sid,
                    "最新價格": f"${close.iloc[-1]:.2f}",
                    "最高價": f"${close.max():.2f}",
                    "最低價": f"${close.min():.2f}",
                    "平均價": f"${close.mean():.2f}",
                    "總報酬率": f"{total_return:.2f}%",
                    "年化波動率": f"{volatility:.2f}%",
                }
            )
        return pd.DataFrame(rows)

def main():
    st.title("📈 台股比價分析工具")
    st.markdown("### 🚀 專業的台灣股市分析平台")
    st.markdown("---")

    st.sidebar.header("⚙️ 分析設定")
    popular = {
        "台積電 (2330)": "2330.TW",
        "聯發科 (2454)": "2454.TW",
        "鴻海 (2317)": "2317.TW",
        "台達電 (2308)": "2308.TW",
        "廣達 (2382)": "2382.TW",
        "元大台灣50 (0050)": "0050.TW",
        "元大高股息 (0056)": "0056.TW",
    }

    st.sidebar.subheader("📝 股票代碼")
    selected_popular = st.sidebar.multiselect(
        "選擇股票（可搜尋）",
        options=list(popular.keys()),
        default=["台積電 (2330)", "聯發科 (2454)"],
    )
    manual_input = st.sidebar.text_input(
        "或手動輸入股票代碼（逗號分隔）",
        placeholder="例如: 2330.TW, 2454.TW",
    )

    stock_ids: list[str] = []
    if selected_popular:
        stock_ids.extend([popular[k] for k in selected_popular])
    if manual_input:
        ids = [s.strip() for s in manual_input.split(",") if s.strip()]
        ids = [sid if sid.upper().endswith(".TW") else f"{sid}.TW" for sid in ids]
        stock_ids.extend(ids)
    stock_ids = list(dict.fromkeys(stock_ids))

    if not stock_ids:
        st.warning("⚠️ 請選擇或輸入至少一檔股票代碼")
        st.stop()

    st.sidebar.subheader("📅 分析期間")
    period_map = {"1個月": "1mo", "3個月": "3mo", "6個月": "6mo", "1年": "1y", "2年": "2y", "5年": "5y"}
    period_label = st.sidebar.selectbox("選擇分析期間", options=list(period_map.keys()), index=3)
    period = period_map[period_label]

    st.sidebar.subheader("📊 圖表選項")
    show_candle = st.sidebar.checkbox("蠟燭圖", value=True)
    show_line = st.sidebar.checkbox("折線圖", value=True)
    show_norm = st.sidebar.checkbox("標準化比較圖", value=True)
    show_stats = st.sidebar.checkbox("統計數據", value=True)

    if st.sidebar.button("🚀 開始分析", type="primary"):
        tool = StockComparisonTool()
        st.info(f"📊 正在分析：{', '.join(stock_ids)}（{period_label}）")

        with st.spinner("正在獲取股票數據..."):
            tool.stocks_data = fetch_stock_data_batch(stock_ids, period)

        if not tool.stocks_data:
            st.error("❌ 無法獲取任何股票數據，請檢查股票代碼是否正確或稍後再試。")
            st.stop()

        if show_stats:
            st.subheader("📈 股票統計數據")
            stats_df = tool.get_stock_statistics(stock_ids)
            if not stats_df.empty:
                st.dataframe(stats_df, use_container_width=True)

                cols = st.columns(3)
                valid = [sid for sid in stock_ids if sid in tool.stocks_data and not tool.stocks_data[sid].empty]

                def metric_for(col, sid):
                    data = tool.stocks_data[sid]
                    close = data["Close"].dropna()
                    latest = close.iloc[-1]
                    delta = (latest / close.iloc[0] - 1.0) * 100.0
                    with col:
                        st.metric(label=f"{sid} 最新價格", value=f"${latest:.2f}", delta=f"{delta:.2f}%")

                if len(valid) >= 1:
                    metric_for(cols[0], valid[0])
                if len(valid) >= 2:
                    metric_for(cols[1], valid[1])

                rets = []
                for sid in valid:
                    close = tool.stocks_data[sid]["Close"].dropna()
                    if not close.empty and close.iloc[0] != 0:
                        rets.append((close.iloc[-1] / close.iloc[0] - 1.0) * 100.0)
                avg_ret = np.mean(rets) if rets else 0.0
                with cols[2]:
                    st.metric(label="平均報酬率", value=f"{avg_ret:.2f}%")
            else:
                st.warning("⚠️ 目前無可用的統計資料。")

        if show_candle:
            st.subheader("🕯️ 蠟燭圖分析")
            st.plotly_chart(tool.plot_candlestick_chart(stock_ids), use_container_width=True)

        if show_line:
            st.subheader("📈 收盤價走勢比較")
            st.plotly_chart(tool.plot_line_chart(stock_ids, "Close"), use_container_width=True)

        if show_norm:
            st.subheader("📊 標準化表現比較")
            st.info("💡 此圖將所有股票的第一天收盤價標準化為 100，方便跨股比較。")
            st.plotly_chart(tool.plot_normalized_comparison(stock_ids), use_container_width=True)

        st.success("✅ 分析完成！圖表支援縮放、平移與懸停查看。")

def show_info():
    with st.expander("ℹ️ 使用說明"):
        st.markdown(
            """
            ### 🎯 功能特色
            - **多檔股票比較**：一次分析多檔台股表現
            - **多種圖表**：蠟燭圖、折線圖、標準化比較
            - **互動圖表**：可縮放、平移、懸停查看細節
            - **統計分析**：自動計算報酬率、年化波動率

            ### 📝 使用方式
            1. 在側邊欄選擇或輸入股票代碼
            2. 選擇分析期間（1 個月～ 5 年）
            3. 勾選欲顯示的圖表
            4. 點擊「開始分析」

            ### 📊 股票代碼格式
            - 台股代碼需加上 `.TW` 後綴（例如：2330.TW）
            - 若未加後綴，系統會自動補上

            ### ⚠️ 注意事項
            - 數據來源：Yahoo Finance（已快取 1 小時）
            - 建議同時分析不超過 5 檔，以獲得較佳體驗
            """
        )

if __name__ == "__main__":
    main()
    show_info()
