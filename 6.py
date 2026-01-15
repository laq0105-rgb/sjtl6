import streamlit as st
import math

# 设置页面配置
st.set_page_config(page_title="矿热炉低压补偿计算器", layout="wide")

st.title("⚡ 矿热炉低压无功补偿计算系统")
st.caption("依据锦州世纪通力技术方案标准开发")

# --- 侧边栏：输入参数 ---
st.sidebar.header("1. 系统基本参数")
p_active = st.sidebar.number_input("有功功率 P (kW)", value=52000, step=100)
cos_phi1 = st.sidebar.slider("自然功率因数 cosφ1", 0.40, 0.85, 0.55, 0.01)
cos_phi2 = st.sidebar.slider("目标功率因数 cosφ2", 0.85, 0.98, 0.90, 0.01)
u_sys_common = st.sidebar.number_input("二次常用电压 (V)", value=315, step=1)

st.sidebar.header("2. 硬件与选型参数")
u_cap_rated = st.sidebar.selectbox("电容器额定电压 (V)", [380, 400, 480, 525], index=0)
reactor_rate = st.sidebar.selectbox("串联电抗率 (%)", [1, 6, 12], index=0) / 100
q_single_unit = st.sidebar.number_input("单台电容器容量 (kVar)", value=84.0)
contactor_rated = st.sidebar.number_input("真空接触器额定电流 (A)", value=1800)

# --- 核心算法逻辑 (根据技术协议完善) ---
# 1. 计算有效补偿容量
tan_phi1 = math.tan(math.acos(cos_phi1))
tan_phi2 = math.tan(math.acos(cos_phi2))
q_effective_total = p_active * (tan_phi1 - tan_phi2)

# 2. 计算安装容量 (考虑端电压抬升)
# 算法依据：Uc = Usys / (1 - p)； Q安装 = Q有效 * (Un/Uc)^2
u_terminal = u_sys_common / (1 - reactor_rate)
q_install_total = q_effective_total * (u_cap_rated / u_terminal)**2

# 3. 物理分配算法 (分相配置)
q_install_phase = q_install_total / 3
units_per_step = 6  # 协议标准每路支路6台电容
q_step = q_single_unit * units_per_step
total_steps_phase = math.ceil(q_install_phase / q_step)
steps_per_cabinet = 6  # 协议标准每柜6路
num_cabinets_phase = math.ceil(total_steps_phase / steps_per_cabinet)

# 4. 电流安全核算
# I = Q / (1.732 * U)
i_step_run = q_step / (math.sqrt(3) * u_sys_common / 1000)
load_ratio = (i_step_run / contactor_rated) * 100

# --- 界面结果展示 ---
st.subheader("一、 综合计算结论")
m1, m2, m3, m4 = st.columns(4)
m1.metric("总有效容量 (kVar)", f"{q_effective_total:.0f}")
m2.metric("总安装容量 (kVar)", f"{q_install_total:.0f}")
m3.metric("每相安装容量 (kVar)", f"{q_install_phase:.0f}")
m4.metric("端电压 (V)", f"{u_terminal:.1f}")

st.divider()

st.subheader("二、 物理配置清单 (每相)")
col_a, col_b = st.columns(2)

with col_a:
    st.info(f"""
    **柜体与路数推算**:
    * **建议柜数**: {num_cabinets_phase} 台/相 (共 {num_cabinets_phase * 3} 台)
    * [cite_start]**投切路数**: {total_steps_phase} 路/相 [cite: 5]
    * **柜内配置**: {steps_per_cabinet} 路/柜
    """)

with col_b:
    # 状态判定
    status_color = "green" if load_ratio < 70 else "orange"
    st.markdown(f"""
    **电气性能核查**:
    * **单路(支路)容量**: {q_step:.2f} kVar
    * **运行电流**: {i_step_run:.2f} A
    * **接触器负载率**: :{status_color}[{load_ratio:.1f}%] (协议要求控制在70%左右)
    """)

# 自动化建议
if load_ratio > 75:
    st.warning("⚠️ 警告：支路电流接近或超过接触器长期承载能力，建议通过增加路数或减小单路容量来降低负载率。")
else:
    st.success("✅ 校验通过：单路电流设计符合真空接触器安全运行裕量要求。")

st.caption("注：以上计算已考虑电抗器引起的端电压抬升及电容器降压运行功率损耗。")
