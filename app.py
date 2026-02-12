import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime

# ==========================================
# 1. 設定您的持股資料 (可改為讀取 Excel/Google Sheet)
# ==========================================
# 格式: '股票代號.TW': {'持股數': 股數, '平均成本': 單價}
MY_PORTFOLIO = {
    '0056.TW': {'shares': 100, 'cost': 38.37},  # 範例：富邦台50
    '2317.TW':  {'shares': 150, 'cost': 222.50},  # 範例：國泰永續高股息
    '6696.TW':  {'shares': 100,  'cost': 401.00},  # 範例：元大高息低波
}

# 設定每月定期定額目標 (用於畫預測線)
MONTHLY_SAVING = 6700  # 您目前的設定
TARGET_RATE = 0.06     # 目標年化報酬 6%
START_DATE = datetime(2026, 1, 1) # 開始存錢的日期

# ==========================================
# 2. 核心函數：抓取即時股價 & 計算損益
# ==========================================
def get_current_assets(portfolio):
    tickers = list(portfolio.keys())
    # 透過 yfinance 批次抓取即時股價
    try:
        data = yf.download(tickers, period="1d", progress=False)['Close']
        # 處理只有一支股票時的格式問題
        if len(tickers) == 1:
            current_prices = {tickers[0]: data.iloc[-1].item()}
        else:
            current_prices = data.iloc[-1].to_dict()
    except Exception as e:
        st.error(f"無法抓取股價，請檢查網路或代號: {e}")
        return pd.DataFrame(), 0

    asset_list = []
    total_market_value = 0
    total_cost = 0

    for ticker, info in portfolio.items():
        price = current_prices.get(ticker, 0)
        # 處理 yfinance 可能回傳 NaN 的狀況
        if pd.isna(price): price = 0
            
        shares = info['shares']
        cost_price = info['cost']
        
        market_value = price * shares
        cost_basis = cost_price * shares
        profit = market_value - cost_basis
        profit_pct = (profit / cost_basis) * 100 if cost_basis > 0 else 0
        
        total_market_value += market_value
        total_cost += cost_basis
        
        # 移除 .TW 後綴讓顯示比較乾淨
        clean_ticker = ticker.replace('.TW', '')
        
        asset_list.append({
            "代號": clean_ticker,
            "股數": shares,
            "現價": round(price, 2),
            "市值": round(market_value, 0),
            "損益": round(profit, 0),
            "報酬率%": round(profit_pct, 2)
        })
        
    df = pd.DataFrame(asset_list)
    return df, total_market_value, total_cost

# ==========================================
# 3. 核心函數：計算複利成長曲線 (預測 vs 實際)
# ==========================================
def plot_growth_chart(current_total_value):
    # 計算經過的月份數
    today = datetime.now()
    months_passed = (today.year - START_DATE.year) * 12 + (today.month - START_DATE.month)
    if months_passed < 1: months_passed = 1
    
    # 產生未來 10 年 (120個月) 的預測數據
    months = np.arange(1, 121)
    monthly_rate = TARGET_RATE / 12
    
    # 複利公式：每月存錢的未來價值
    # FV = PMT * (((1 + r)^n - 1) / r)
    projected_values = MONTHLY_SAVING * (((1 + monthly_rate) ** months - 1) / monthly_rate)
    
    # 建立圖表
    fig = go.Figure()
    
    # 1. 畫出「目標複利曲線」 (灰色虛線)
    fig.add_trace(go.Scatter(
        x=months, y=projected_values,
        mode='lines', name='目標 (6%複利)',
        line=dict(color='gray', dash='dash')
    ))
    
    # 2. 標示「目前實際位置」 (紅色大點)
    fig.add_trace(go.Scatter(
        x=[months_passed], y=[current_total_value],
        mode='markers+text', name='目前資產',
        text=[f"${current_total_value:,.0f}"],
        textposition="top center",
        marker=dict(color='red', size=12)
    ))

    fig.update_layout(
        title="資產成長追蹤圖",
        xaxis_title="經過月份",
        yaxis_title="資產總值 (TWD)",
        template="plotly_white",
        height=400
    )
    return fig

# ==========================================
# 4. Streamlit 介面佈局 (手機版面設計)
# ==========================================
st.set_page_config(page_title="我的教育基金儀表板", layout="centered")

st.title("📊 投資追蹤助手")
st.caption(f"目標：每月存 ${MONTHLY_SAVING} | 年化 {TARGET_RATE*100}%")

# 獲取資料
df_assets, total_val, total_cost = get_current_assets(MY_PORTFOLIO)

if not df_assets.empty:
    # A. 顯示總資產與總損益
    total_profit = total_val - total_cost
    total_return = (total_profit / total_cost) * 100 if total_cost > 0 else 0
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("目前總市值", f"${total_val:,.0f}", f"{total_profit:,.0f} ({total_return:.1f}%)")
    with col2:
        st.metric("投入本金", f"${total_cost:,.0f}")

    st.markdown("---")

    # B. 成長進度圖
    st.subheader("📈 離目標還有多遠？")
    fig = plot_growth_chart(total_val)
    st.plotly_chart(fig, use_container_width=True)

    # C. 持股明細表
    st.markdown("---")
    st.subheader("📋 持股明細")
    # 針對手機優化表格顯示
    st.dataframe(
        df_assets.style.highlight_max(axis=0, subset=['報酬率%'], color='#90EE90'),
        use_container_width=True,
        hide_index=True
    )
else:
    st.warning("目前沒有持股數據")

# 手機端重新整理按鈕
if st.button('🔄 更新即時股價'):

    st.rerun()
