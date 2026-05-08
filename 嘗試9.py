# %%
import streamlit as st
import random
import pandas as pd
import os
import smtplib
from email.mime.text import MIMEText
import secrets

# --- 1. 頁面基本設定 ---
st.set_page_config(page_title="成大美食導航 NCKU Foodie", page_icon="🍱", layout="centered")

# --- 📧 寄信功能設定 (從 Secrets 讀取) ---
MY_EMAIL = st.secrets.get("MY_EMAIL", "dogee1likego@gmail.com")
APP_PASSWORD = st.secrets.get("APP_PASSWORD", "dmfstlzrbhsqopds")

# 寄送管理員驗證碼
def send_otp_email(otp_code):
    try:
        msg = MIMEText(f"您好！\n\n您的管理員驗證碼為：【 {otp_code} 】")
        msg['Subject'] = '【驗證碼】成大美食管理員登入'
        msg['From'] = MY_EMAIL
        msg['To'] = MY_EMAIL
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(MY_EMAIL, APP_PASSWORD)
            server.send_message(msg)
        return True
    except:
        return False

# 寄送檢舉通知信
def send_report_email(res_name, reason):
    try:
        content = f"管理員您好，有使用者對以下餐廳提出檢舉：\n\n餐廳名稱：{res_name}\n檢舉原因：{reason}\n\n請登入 App 管理後台查看並決定是否刪除。"
        msg = MIMEText(content)
        msg['Subject'] = f'🚨 【餐廳檢舉通知】：{res_name}'
        msg['From'] = MY_EMAIL
        msg['To'] = MY_EMAIL
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(MY_EMAIL, APP_PASSWORD)
            server.send_message(msg)
        return True
    except:
        return False

# --- 2. 資料庫邏輯 ---
DATA_FILE = "restaurants_v5.csv"

def load_data():
    default_list = [
        {"name": "元味屋", "price": 150, "rating": 4.5, "count": 1},
        {"name": "成大館", "price": 100, "rating": 4.0, "count": 1},
        {"name": "麥當勞", "price": 120, "rating": 4.2, "count": 1}
    ]
    if os.path.exists(DATA_FILE):
        try:
            return pd.read_csv(DATA_FILE).to_dict('records')
        except:
            return default_list
    return default_list

# 初始化 Session State
if 'restaurant_db' not in st.session_state:
    st.session_state.restaurant_db = load_data()
if 'has_rated' not in st.session_state:
    st.session_state.has_rated = False
if 'has_reported' not in st.session_state:
    st.session_state.has_reported = False

# --- 3. 側邊欄：管理員入口 ---
with st.sidebar:
    st.title("🍔 搜尋過濾")
    budget = st.slider("💰 預算上限", 0, 500, 200, 10)
    min_rating = st.slider("⭐ 最低評分要求", 1.0, 5.0, 3.5, 0.1)
    
    st.divider()
    st.subheader("🔐 管理員控制台")
    if st.button("📩 取得電子郵件驗證碼"):
        st.session_state.current_otp = str(secrets.randbelow(900000) + 100000)
        if send_otp_email(st.session_state.current_otp):
            st.success("驗證碼已發送至您的信箱！")
    
    entered_otp = st.text_input("請輸入驗證碼", type="password")
    
    if 'current_otp' in st.session_state and entered_otp == st.session_state.current_otp:
        st.warning("🔓 管理員模式已開啟")
        
        if st.button("🚪 退出管理模式", use_container_width=True):
            if 'current_otp' in st.session_state:
                del st.session_state.current_otp
            st.rerun()
            
        st.divider()
        if st.session_state.restaurant_db:
            names = [res['name'] for res in st.session_state.restaurant_db]
            target = st.selectbox("選擇要刪除的餐廳", names)
            if st.button("❌ 確定刪除這家餐廳"):
                st.session_state.restaurant_db = [r for r in st.session_state.restaurant_db if r['name'] != target]
                pd.DataFrame(st.session_state.restaurant_db).to_csv(DATA_FILE, index=False)
                st.success(f"已刪除 {target}")
                st.rerun()

# --- 4. 主頁面：抽選功能 ---
st.title("🍴 成大生今天吃什麼？")
st.caption("集結地圖導航、真實評價與檢舉功能的校園美食地圖")

if st.button("🚀 幫我選一家！", type="primary", use_container_width=True):
    filtered = [r for r in st.session_state.restaurant_db if int(r['price']) <= budget and float(r['rating']) >= min_rating]
    if filtered:
        st.session_state.last_pick = random.choice(filtered)
        st.session_state.has_rated = False
        st.session_state.has_reported = False
        st.balloons()
    else:
        st.error("找不到符合預算或評分要求的餐廳，請調整側邊欄條件！")

if 'last_pick' in st.session_state and st.session_state.last_pick:
    res = st.session_state.last_pick
    st.success(f"### 🎊 推薦：**{res['name']}**")
    
    # 顯示指標
    c1, c2, c3 = st.columns(3)
    c1.metric("預估價位", f"${res['price']}")
    c2.metric("平均評分", f"⭐ {res['rating']:.1f}")
    c3.metric("評價次數", f"{int(res['count'])} 次")
    
    # Google 地圖導航連結
    map_url = f"https://www.google.com/maps/search/{res['name']}+成大"
    st.markdown(f"#### 📍 [前往 Google 地圖導航連結]({map_url})")
    
    # 評價區塊 (評價後消失)
    st.divider()
    if not st.session_state.has_rated:
        with st.expander(f"✨ 我吃完了，我要給「{res['name']}」新評分"):
            score = st.slider("你的評分 (1.0-5.0)", 1.0, 5.0, 4.0, 0.1)
            if st.button("提交評分並關閉"):
                for item in st.session_state.restaurant_db:
                    if item['name'] == res['name']:
                        # 計算新平均分
                        item['rating'] = round((item['rating'] * item['count'] + score) / (item['count'] + 1), 1)
                        item['count'] += 1
                        break
                pd.DataFrame(st.session_state.restaurant_db).to_csv(DATA_FILE, index=False)
                st.session_state.has_rated = True
                st.rerun()
    else:
        st.info("✅ 感謝您的回饋！評價已納入統計。")

    # 檢舉功能區塊 (檢舉後消失)
    if not st.session_state.has_reported:
        with st.expander("🚨 發現資訊有誤？我要檢舉"):
            st.write("點擊下方原因提交檢舉，系統將發送信件通知管理員：")
            col_a, col_b, col_c = st.columns(3)
            if col_a.button("餐廳名稱不雅", use_container_width=True):
                send_report_email(res['name'], "餐廳名稱不雅")
                st.session_state.has_reported = True
                st.rerun()
            if col_b.button("實際價格不符", use_container_width=True):
                send_report_email(res['name'], "實際價格不符")
                st.session_state.has_reported = True
                st.rerun()
            if col_c.button("其他原因", use_container_width=True):
                send_report_email(res['name'], "其他原因")
                st.session_state.has_reported = True
                st.rerun()
    else:
        st.warning("📩 檢舉資訊已送達管理員信箱，感謝您的協助！")

# --- 5. 貢獻新餐廳 (防止重複) ---
st.divider()
st.subheader("📝 貢獻新餐廳")
with st.form("add_form", clear_on_submit=True):
    new_name = st.text_input("餐廳名稱 (請輸入全名)")
    c1, c2 = st.columns(2)
    new_price = c1.number_input("預估價位", value=100, step=10)
    new_rating = c2.slider("初始評分", 1.0, 5.0, 4.0, 0.1)
    
    submitted = st.form_submit_button("✅ 提交餐廳資料", use_container_width=True)
    if submitted:
        if not new_name.strip():
            st.error("請輸入有效的餐廳名稱！")
        else:
            # 重複檢查
            existing_names = [r['name'].strip().lower() for r in st.session_state.restaurant_db]
            if new_name.strip().lower() in existing_names:
                st.warning(f"「{new_name}」已經在名單中囉！")
            else:
                new_entry = {"name": new_name.strip(), "price": int(new_price), "rating": float(new_rating), "count": 1}
                st.session_state.restaurant_db.append(new_entry)
                pd.DataFrame(st.session_state.restaurant_db).to_csv(DATA_FILE, index=False)
                st.success(f"成功將 {new_name} 加入地圖！")
                st.rerun()

# --- 6. 完整清單 ---
st.divider()
st.subheader("📊 目前所有餐廳數據")
if st.session_state.restaurant_db:
    st.dataframe(pd.DataFrame(st.session_state.restaurant_db), use_container_width=True, hide_index=True)


