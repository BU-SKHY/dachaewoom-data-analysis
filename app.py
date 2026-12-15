import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="다채움 | 부산진구 1인 세대 데이터 분석",
    page_icon="🏠",
    layout="wide",
)

DATA_FILE = Path(__file__).parent / "부산진구_행정동별_1인세대_2024년12월.csv"

@st.cache_data
def load_data():
    # CSV 인코딩 차이를 고려해 순서대로 읽기 시도
    for enc in ("utf-8-sig", "cp949", "euc-kr"):
        try:
            data = pd.read_csv(DATA_FILE, encoding=enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ValueError("CSV 파일 인코딩을 확인해 주세요.")

    required = {"행정동", "전체세대수", "1인세대수", "1인세대비율_pct"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError(f"CSV에 필요한 열이 없습니다: {', '.join(sorted(missing))}")

    data["행정동"] = data["행정동"].astype(str).str.strip()
    for col in ("전체세대수", "1인세대수", "1인세대비율_pct"):
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data = data.dropna(subset=list(required))
    data = data[~data["행정동"].isin(["소계", "합계", "계"])].copy()
    return data.reset_index(drop=True)

try:
    df = load_data()
except Exception as e:
    st.error(f"데이터를 불러오지 못했습니다: {e}")
    st.info("CSV 파일이 app.py와 같은 GitHub 저장소 폴더에 있는지 확인해 주세요.")
    st.stop()

st.title("🏠 부산진구 1인 세대 데이터 분석")
st.caption("다채움 서비스 활성화 전략을 위한 행정동별 1인 세대 분포 분석")
st.markdown("---")

# Sidebar
st.sidebar.header("분석 메뉴")
section = st.sidebar.radio(
    "확인할 항목을 선택하세요",
    ["분석 개요", "데이터 탐색(EDA)", "행정동별 데이터 분석", "결과 해석 및 전략 제안", "데이터 원본"]
)
st.sidebar.markdown("---")
st.sidebar.caption("데이터 기준: 2024년 12월")
st.sidebar.caption("자료: 사용자가 제공한 부산진구 행정동별 1인 세대 CSV")

total_households = int(df["전체세대수"].sum())
total_single = int(df["1인세대수"].sum())
overall_ratio = total_single / total_households * 100 if total_households else 0
top_count = df.loc[df["1인세대수"].idxmax()]
top_ratio = df.loc[df["1인세대비율_pct"].idxmax()]

if section == "분석 개요":
    st.header("1. 기획 의도")
    st.markdown(
        """
        부산진구 행정동별 1인 세대 분포를 파악하고, 지역별 수요 차이를 바탕으로
        1인 가구 대상 배달·혼밥 서비스인 **다채움**의 우선 론칭 지역과 제휴 전략을
        검토하는 것을 목적으로 합니다.
        """
    )
    st.subheader("분석 목적")
    st.write(
        "1인 세대 수와 전체 세대 대비 비율을 함께 살펴보면, "
        "절대적인 잠재 고객 규모가 큰 지역과 1인 세대의 비중이 높은 지역을 구분할 수 있습니다."
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("분석 행정동 수", f"{len(df):,}개")
    c2.metric("전체 세대 수", f"{total_households:,}세대")
    c3.metric("1인 세대 수", f"{total_single:,}세대")
    c4.metric("전체 대비 1인 세대 비율", f"{overall_ratio:.1f}%")

    st.subheader("핵심 관찰")
    a, b = st.columns(2)
    with a:
        st.metric("1인 세대 수 최다 지역", str(top_count["행정동"]), f'{int(top_count["1인세대수"]):,}세대')
    with b:
        st.metric("1인 세대 비율 최고 지역", str(top_ratio["행정동"]), f'{top_ratio["1인세대비율_pct"]:.1f}%')
    st.info(
        "해석 시 유의사항: 이 자료는 주민등록상 '1인 세대' 기준입니다. "
        "통계청의 실제 거주 기준 '1인 가구' 통계와는 차이가 있을 수 있습니다."
    )

elif section == "데이터 탐색(EDA)":
    st.header("2. 데이터 탐색(EDA)")
    st.markdown("원본 데이터의 규모, 변수 구성, 결측치 및 기초 통계를 확인합니다.")
    c1, c2, c3 = st.columns(3)
    c1.metric("행(Row)", f"{df.shape[0]:,}")
    c2.metric("열(Column)", f"{df.shape[1]:,}")
    c3.metric("결측 셀 수", f"{int(df.isna().sum().sum()):,}")

    st.subheader("변수 구성 및 자료형")
    schema = pd.DataFrame({
        "변수명": df.columns,
        "자료형": [str(x) for x in df.dtypes],
        "결측치 수": [int(x) for x in df.isna().sum()],
    })
    st.dataframe(schema, use_container_width=True, hide_index=True)

    st.subheader("기초 통계")
    st.dataframe(df.select_dtypes(include="number").describe().T, use_container_width=True)

    st.subheader("결측치 확인")
    missing_df = df.isna().sum().rename("결측치 수").reset_index().rename(columns={"index": "변수명"})
    st.dataframe(missing_df, use_container_width=True, hide_index=True)

elif section == "행정동별 데이터 분석":
    st.header("3. 행정동별 데이터 분석 및 시각화")
    st.markdown("분석 지표를 선택하고 행정동별 분포를 비교할 수 있습니다.")
    metric = st.selectbox(
        "비교할 지표",
        ["1인세대수", "1인세대비율_pct", "전체세대수"],
        format_func=lambda x: {
            "1인세대수": "1인 세대 수",
            "1인세대비율_pct": "1인 세대 비율(%)",
            "전체세대수": "전체 세대 수",
        }[x],
    )
    sort_order = st.radio("정렬", ["높은 순", "낮은 순"], horizontal=True)
    chart_df = df.sort_values(metric, ascending=(sort_order == "낮은 순"))
    label = {"1인세대수": "1인 세대 수", "1인세대비율_pct": "1인 세대 비율(%)", "전체세대수": "전체 세대 수"}[metric]
    fig = px.bar(
        chart_df, x="행정동", y=metric, text=metric,
        title=f"부산진구 행정동별 {label} 비교",
        color=metric, color_continuous_scale="Blues",
        hover_data={"전체세대수": ":,", "1인세대수": ":,", "1인세대비율_pct": ":.1f"},
    )
    fig.update_traces(texttemplate="%{text:,.1f}" if metric == "1인세대비율_pct" else "%{text:,.0f}", textposition="outside")
    fig.update_layout(xaxis_title="행정동", yaxis_title=label, xaxis_tickangle=-40, coloraxis_showscale=False)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("1인 세대 수와 비율 함께 보기")
    scatter = px.scatter(
        df, x="1인세대수", y="1인세대비율_pct", text="행정동",
        size="전체세대수", color="1인세대비율_pct",
        color_continuous_scale="Oranges",
        hover_data={"전체세대수": ":,", "1인세대수": ":,", "1인세대비율_pct": ":.1f"},
        title="행정동별 1인 세대 수와 비율의 관계",
    )
    scatter.update_traces(textposition="top center")
    scatter.update_layout(xaxis_title="1인 세대 수(세대)", yaxis_title="1인 세대 비율(%)")
    st.plotly_chart(scatter, use_container_width=True)
    st.caption("원의 크기는 전체 세대 수를 나타냅니다.")

    st.subheader("상위 5개 행정동")
    left, right = st.columns(2)
    with left:
        st.write("**1인 세대 수 상위 5개**")
        st.dataframe(df.nlargest(5, "1인세대수")[["행정동", "1인세대수", "1인세대비율_pct"]], use_container_width=True, hide_index=True)
    with right:
        st.write("**1인 세대 비율 상위 5개**")
        st.dataframe(df.nlargest(5, "1인세대비율_pct")[["행정동", "1인세대수", "1인세대비율_pct"]], use_container_width=True, hide_index=True)

elif section == "결과 해석 및 전략 제안":
    st.header("4. 결과 해석 및 다채움 전략 제안")
    st.subheader("분석 결과")
    st.write(
        f"제공된 데이터에서 부산진구 {len(df)}개 행정동의 전체 세대는 "
        f"{total_households:,}세대이며, 1인 세대는 {total_single:,}세대입니다. "
        f"전체 세대 대비 1인 세대 비율은 합계 기준 약 {overall_ratio:.1f}%입니다."
    )
    st.write(
        f"1인 세대 수가 가장 많은 지역은 **{top_count['행정동']}** "
        f"({int(top_count['1인세대수']):,}세대)이고, "
        f"1인 세대 비율이 가장 높은 지역은 **{top_ratio['행정동']}** "
        f"({top_ratio['1인세대비율_pct']:.1f}%)입니다."
    )
    st.subheader("서비스 전략 제안")
    st.markdown(
        """
        **① 우선 론칭 지역 검토**  
        1인 세대 수가 많고 비율도 높은 지역을 함께 검토해 초기 제휴 후보지를 선정합니다.
        단일 지표만으로 확정하지 않고 실제 상권, 경쟁 서비스, 배달 가능 범위를 추가 확인합니다.

        **② 소용량·혼밥 메뉴 제휴**  
        지역 음식점과 협력해 1인분 메뉴, 소용량 구성, 혼밥 패키지 등 1인 세대의 이용 상황에 맞는 상품을 기획합니다.

        **③ 지역별 제휴 전략 차별화**  
        1인 세대 수가 많은 지역은 잠재 고객 규모를 고려한 제휴 확장을, 비율이 높은 지역은 집중 홍보와 맞춤형 상품 테스트를 우선 검토합니다.
        """
    )
    st.warning(
        "현재 분석에는 행정동별 음식점 수·업종·매출·배달 접근성 데이터가 포함되어 있지 않습니다. "
        "따라서 음식점 인프라가 부족한 지역이라고 단정하거나, 인과관계를 주장할 수는 없습니다."
    )
    st.subheader("추가 분석이 필요한 데이터")
    st.markdown("- 행정동별 음식점 수 및 업종 분포\n- 음식점 위치와 1인 세대 거주지 간 거리\n- 1인 메뉴 제공 여부 및 가격\n- 배달 가능 범위와 경쟁 서비스 현황")

else:
    st.header("5. 분석 데이터 원본")
    st.caption("필터링·정렬 없이 전처리된 행정동 데이터를 표시합니다.")
    st.dataframe(df, use_container_width=True, hide_index=True)
    csv_bytes = df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button(
        "분석 데이터 CSV 다운로드",
        data=csv_bytes,
        file_name="부산진구_1인세대_분석데이터.csv",
        mime="text/csv",
    )

st.markdown("---")
st.caption("다채움 데이터 분석 프로젝트 | 본 대시보드는 제공된 CSV와 Colab 노트북의 분석 범위를 바탕으로 구성했습니다.")
