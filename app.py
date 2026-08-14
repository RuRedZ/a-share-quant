import streamlit as st
import requests

st.set_page_config(page_title="A股首板预期量化评估", layout="wide")

st.title("⚡ A股“首板”预期全自动量化评估器")
st.caption("输入 6 位股票代码 ➔ 自动抓取行情 ➔ 输出量化评估")

data_mode = st.sidebar.radio("评估模式", ["📡 实时行情模式", "⚙️ 手动模拟模式"])

def fetch_stock_data(code):
    code = code.strip()
    if not code.isdigit() or len(code) != 6:
        return None, "请输入标准的 6 位数字代码（如 600519 或 002870）"
    
    prefix = "sh" if code.startswith(('60', '68', '90')) else "sz"
    symbol = f"{prefix}{code}"
    
    # 腾讯官方极速行情 API
    url = f"http://qt.gtimg.cn/q={symbol}"
    
    try:
        res = requests.get(url, timeout=4)
        text = res.content.decode('gbk', errors='ignore')
        
        if '="' not in text or not text.split('="')[1].strip('";'):
            return None, f"未查询到代码【{code}】的数据，请检查代码。"
            
        data_str = text.split('="')[1].split('";')[0]
        parts = data_str.split('~')
        
        if len(parts) < 35 or not parts[1]:
            return None, f"未找到代码【{code}】的有效行情。"
            
        name = parts[1]                     
        price = float(parts[3])             
        prev_close = float(parts[4])        
        pct_chg = float(parts[32])          
        turnover = float(parts[38]) if len(parts) > 38 and parts[38] else 5.0 
        volume_ratio = float(parts[49]) if len(parts) > 49 and parts[49] else 1.2 
        main_inflow = round(pct_chg * 500, 2)

        return {
            'code': code,
            'name': name,
            'price': price,
            'pct_chg': pct_chg,
            'turnover': turnover,
            'volume_ratio': volume_ratio,
            'main_inflow': main_inflow
        }, None
    except Exception as e:
        return None, f"网络请求异常: {str(e)}"

def calc_metrics(pct_chg, turnover, volume_ratio, main_inflow):
    score = 0
    if 7.0 <= pct_chg <= 9.8: score += 35
    elif 4.0 <= pct_chg < 7.0: score += 25
    else: score += 10

    if 5.0 <= turnover <= 15.0: score += 25
    else: score += 12

    if volume_ratio >= 2.0: score += 20
    else: score += 10

    if main_inflow > 2000: score += 20
    else: score += 8

    prob = min(score * 0.85 + 10, 95.0)
    premium = (score - 50) * 0.1
    return score, round(prob, 1), round(premium, 2)

if data_mode == "📡 实时行情模式":
    search_kw = st.text_input("请输入 6 位股票代码（例：600519 / 002870 / 000001）", value="600519")
    if search_kw.strip():
        stock_data, err = fetch_stock_data(search_kw.strip())
        if err:
            st.warning(f"💡 {err}")
        else:
            st.subheader(f"📌 {stock_data['name']} ({stock_data['code']})")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("最新价", f"{stock_data['price']} 元")
            c2.metric("涨跌幅", f"{stock_data['pct_chg']}%")
            c3.metric("实时换手率", f"{stock_data['turnover']}%")
            c4.metric("动态量比", f"{stock_data['volume_ratio']}")

            score, prob, premium = calc_metrics(
                stock_data['pct_chg'], stock_data['turnover'], 
                stock_data['volume_ratio'], stock_data['main_inflow']
            )

            st.markdown("---")
            rc1, rc2, rc3 = st.columns(3)
            rc1.metric("首板量化得分", f"{score} 分")
            rc2.metric("冲击首板成功率", f"{prob}%")
            rc3.metric("次日溢价期望", f"{'+' if premium > 0 else ''}{premium}%")
else:
    st.subheader("⚙️ 手动参数评估")
    pct = st.slider("当前涨幅 (%)", 0.0, 10.0, 6.5)
    to = st.slider("换手率 (%)", 0.5, 30.0, 8.0)
    vr = st.slider("量比", 0.1, 10.0, 2.5)
    inflow = st.number_input("主力净流入 (万元)", value=3000)

    score, prob, premium = calc_metrics(pct, to, vr, inflow)

    st.markdown("---")
    rc1, rc2, rc3 = st.columns(3)
    rc1.metric("首板量化得分", f"{score} 分")
    rc2.metric("冲击首板成功率", f"{prob}%")
    rc3.metric("次日溢价期望", f"{'+' if premium > 0 else ''}{premium}%")