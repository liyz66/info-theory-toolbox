"""Interactive capacity demonstrations for a binary symmetric and AWGN channel."""

from __future__ import annotations

import math
import subprocess
import sys
from typing import Iterable
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


TEAL = "#0F766E"
ORANGE = "#D97706"
INK = "#18212B"
MUTED = "#5B6773"
GRID = "#E5E7EB"


def _validate_probability(p: float) -> None:
    if not 0.0 <= p <= 1.0:
        raise ValueError("错误概率 p 必须位于 [0, 1]。")


def _binary_entropy(p: float) -> float:
    """Return the binary entropy function H2(p) in bits."""
    _validate_probability(p)
    if p == 0.0 or p == 1.0:
        return 0.0
    return -p * math.log2(p) - (1.0 - p) * math.log2(1.0 - p)


def bsc_capacity(p: float) -> float:
    """Capacity of a BSC with crossover probability p, in bits per use."""
    return 1.0 - _binary_entropy(p)


def cascade(p: float, n: int) -> float:
    """Equivalent crossover probability after n identical BSCs in series."""
    _validate_probability(p)
    if not isinstance(n, int) or n < 1:
        raise ValueError("串联级数 n 必须是大于等于 1 的整数。")
    return 0.5 * (1.0 - (1.0 - 2.0 * p) ** n)


def awgn_capacity(W: float, snr_db: float) -> float:
    """AWGN capacity in bit/s for bandwidth W Hz and SNR in dB."""
    if W < 0:
        raise ValueError("带宽 W 不能为负数。")
    snr_linear = 10.0 ** (snr_db / 10.0)
    return W * math.log2(1.0 + snr_linear)


@st.cache_data
def _capacity_curve(p_values: tuple[float, ...], n: int) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "错误概率 p": p_values,
            "信道容量 C (bit/次)": [bsc_capacity(cascade(p, n)) for p in p_values],
        }
    )


@st.cache_data
def _awgn_curve(W_values_khz: tuple[float, ...], snr_db: float) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "带宽 W (kHz)": W_values_khz,
            "信道容量 C (kbit/s)": [
                awgn_capacity(W * 1_000.0, snr_db) / 1_000.0
                for W in W_values_khz
            ],
        }
    )


def _line_chart(
    data: pd.DataFrame,
    x_name: str,
    y_name: str,
    current_x: float,
    current_y: float,
    y_domain: Iterable[float] | None = None,
) -> None:
    line = (
        alt.Chart(data)
        .mark_line(strokeWidth=3, color=TEAL)
        .encode(
            x=alt.X(f"{x_name}:Q", title=x_name),
            y=alt.Y(
                f"{y_name}:Q",
                title=y_name,
                scale=alt.Scale(domain=list(y_domain)) if y_domain else alt.Undefined,
            ),
            tooltip=[
                alt.Tooltip(f"{x_name}:Q", format=".3f"),
                alt.Tooltip(f"{y_name}:Q", format=".3f"),
            ],
        )
    )
    current_df = pd.DataFrame({x_name: [current_x], y_name: [current_y]})
    point = (
        alt.Chart(current_df)
        .mark_circle(size=170, color=ORANGE, stroke="white", strokeWidth=3)
        .encode(
            x=f"{x_name}:Q",
            y=f"{y_name}:Q",
            tooltip=[
                alt.Tooltip(x_name, title="当前点", format=".3f"),
                alt.Tooltip(y_name, title="容量", format=".3f"),
            ],
        )
    )
    rule = (
        alt.Chart(current_df)
        .mark_rule(color=ORANGE, strokeDash=[4, 4], opacity=0.65)
        .encode(
            x=f"{x_name}:Q",
            y=f"{y_name}:Q",
        )
    )
    chart = (
        (line + rule + point)
        .properties(height=338)
        .configure_axis(
            gridColor=GRID,
            labelColor=MUTED,
            titleColor=INK,
            domainColor="#CBD5E1",
            tickColor="#CBD5E1",
        )
        .configure_view(stroke=None)
    )
    st.altair_chart(chart, width="stretch")


def _page_a() -> None:
    st.subheader("页面 A | 二进制对称信道")
    st.write(
        "调整单个信道的误码率 p 与串联级数 n，观察有效误码率和信道容量如何同步变化。"
    )
    left, right = st.columns([0.88, 1.72], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### 参数")
            p = st.slider(
                "单个信道的错误概率 p",
                min_value=0.0,
                max_value=1.0,
                value=0.10,
                step=0.01,
                help="横轴是每一级的错误概率 p，等效误码率是经过全部 n 级后的错误概率。p = 0.5 时容量为零。",
            )
            n = st.slider(
                "相同信道串联级数 n",
                min_value=1,
                max_value=5,
                value=1,
                step=1,
            )
            if p > 0.5:
                st.caption("提示：BSC 容量满足 C(p) = C(1-p)，p > 0.5 时曲线会回升。")
            st.divider()
            st.markdown("#### 计算关系")
            st.latex(r"p_{\mathrm{eff}}=\frac{1-(1-2p)^n}{2}")
            st.latex(r"C=1-H_2(p_{\mathrm{eff}})")

    effective_p = cascade(p, n)
    capacity = bsc_capacity(effective_p)
    with right:
        metric_a, metric_b = st.columns(2)
        metric_a.metric("信道容量 C", f"{capacity:.3f} bit/信道使用")
        metric_b.metric("等效误码率", f"{effective_p:.3f}")
        st.markdown("#### 容量随错误概率变化")
        p_values = tuple(i / 100.0 for i in range(101))
        _line_chart(
            _capacity_curve(p_values, n),
            "错误概率 p",
            "信道容量 C (bit/次)",
            p,
            capacity,
            y_domain=(0.0, 1.0),
        )

    with st.expander("查看本周标准测试用例"):
        data = pd.DataFrame(
            [
                {
                    "输入": "p = 0.10, n = 1",
                    "等效 p": "0.100",
                    "计算容量": "0.531 bit",
                    "课件答案": "0.531 bit",
                },
                {
                    "输入": "p = 0.10, n = 2",
                    "等效 p": "0.180",
                    "计算容量": "0.320 bit",
                    "课件答案": "0.320 bit",
                },
            ]
        )
        st.dataframe(data, width="stretch", hide_index=True)


def _page_b() -> None:
    st.subheader("页面 B | 高斯信道")
    st.write(
        "调整带宽与信噪比，查看以 kbit/s 为单位的 AWGN 信道容量；橙点表示当前参数。"
    )
    left, right = st.columns([0.88, 1.72], gap="large")

    with left:
        with st.container(border=True):
            st.markdown("#### 参数")
            W_khz = st.slider(
                "带宽 W (kHz)",
                min_value=0.1,
                max_value=10.0,
                value=3.3,
                step=0.1,
            )
            snr_db = st.slider(
                "信噪比 SNR (dB)",
                min_value=0.0,
                max_value=40.0,
                value=20.0,
                step=1.0,
            )
            st.divider()
            st.markdown("#### 计算关系")
            st.latex(r"\mathrm{SNR}_{\mathrm{linear}}=10^{\mathrm{SNR_{dB}}/10}")
            st.latex(r"C=W\log_2(1+\mathrm{SNR}_{\mathrm{linear}})")

    W = W_khz * 1_000.0
    snr_linear = 10.0 ** (snr_db / 10.0)
    capacity_kbps = awgn_capacity(W, snr_db) / 1_000.0
    with right:
        metric_a, metric_b = st.columns(2)
        metric_a.metric("信道容量 C", f"{capacity_kbps:.2f} kbit/s")
        metric_b.metric("线性信噪比", f"{snr_linear:.0f}")
        st.markdown("#### 容量随带宽变化")
        W_values = tuple(round(0.1 + i * 0.1, 1) for i in range(100))
        _line_chart(
            _awgn_curve(W_values, snr_db),
            "带宽 W (kHz)",
            "信道容量 C (kbit/s)",
            W_khz,
            capacity_kbps,
        )

    with st.expander("查看本周标准测试用例"):
        current = awgn_capacity(3_300.0, 20.0) / 1_000.0
        doubled = awgn_capacity(6_600.0, 20.0) / 1_000.0
        data = pd.DataFrame(
            [
                {
                    "输入": "W = 3.3 kHz, SNR = 20 dB",
                    "计算容量": f"{current:.2f} kbit/s",
                    "课件约值": "22 kbit/s",
                },
                {
                    "输入": "W = 6.6 kHz, SNR = 20 dB",
                    "计算容量": f"{doubled:.2f} kbit/s",
                    "课件约值": "43.9 kbit/s",
                },
            ]
        )
        st.dataframe(data, width="stretch", hide_index=True)


def main() -> None:
    st.set_page_config(
        page_title="信道容量演示",
        page_icon="📶",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        """
        <style>
        .stApp { background: #F7F8FA; }
        .block-container { max-width: 1240px; padding-top: 2.2rem; padding-bottom: 2rem; }
        h1 { color: #111827; letter-spacing: -0.035em; margin-bottom: 0.25rem; }
        h2, h3, h4 { color: #18212B; }
        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 14px;
            padding: 0.95rem 1.05rem;
        }
        [data-testid="stMetricValue"] { color: #0F766E; }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: #FFFFFF;
            border-radius: 16px;
        }
        .stTabs [data-baseweb="tab-list"] { gap: 0.4rem; }
        .stTabs [data-baseweb="tab"] {
            background: #EEF2F6;
            border-radius: 10px 10px 0 0;
            padding: 0.75rem 1.15rem;
        }
        .stTabs [aria-selected="true"] { background: #FFFFFF; }
        #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDeployButton"] {
            visibility: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.caption("INFO THEORY TOOLBOX · WEEK 3")
    st.title("信道容量演示")
    st.write(
        "同一套交互框架比较离散与连续信道。左侧调节模型参数，右侧即时更新容量、"
        "曲线与当前工作点。"
    )
    page_a, page_b = st.tabs(["页面 A  二进制对称信道", "页面 B  高斯信道"])
    with page_a:
        _page_a()
    with page_b:
        _page_b()
    st.caption("计算依据：BSC 的 H₂(p) 与 AWGN 香农容量公式。")


def _inside_streamlit() -> bool:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx

        return get_script_run_ctx() is not None
    except ImportError:
        return False


if __name__ == "__main__":
    if _inside_streamlit():
        main()
    else:
        command = [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(Path(__file__).resolve()),
            "--server.headless",
            "false",
        ]
        raise SystemExit(subprocess.call(command))
