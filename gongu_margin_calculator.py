import streamlit as st
import pandas as pd

st.set_page_config(layout="wide")
st.title("📦 공동구매 마진 계산기 (공급사 입장)")

tab1, tab2 = st.tabs(["📦 셀러와 직접 공구", "🤝 벤더사와 협업 공구"])

def create_result_table(
    공구가, 할인율, 셀러수수료율, 벤더수수료율, pg수수료율,
    결제주체, 공급사PG부담시_셀러사업자, 제품원가, 포장비, 택배비,
    is_벤더사거래=False
):
    net_price = int(공구가 * (1 - 할인율 / 100))
    셀러_회계상_비용 = 0
    셀러_실지급액 = 0
    셀러_원천징수 = 0

    # 1) 비사업자 셀러+공급사 PG인 경우
    if not is_벤더사거래 and 결제주체 == "공급사" and not 공급사PG부담시_셀러사업자:
        예상_지급총액 = net_price * 셀러수수료율 / 100
        세전 = 예상_지급총액 / 1.1
        셀러_원천징수 = 세전 * 0.033
        셀러_회계상_비용 = 세전
        셀러_실지급액 = 세전 - 셀러_원천징수
    else:
        셀러_회계상_비용 = net_price * 셀러수수료율 / 100
        셀러_실지급액 = 셀러_회계상_비용

    vendor_fee = net_price * 벤더수수료율 / 100 if is_벤더사거래 else 0
    pg_fee = net_price * pg수수료율 / 100 if 결제주체 == "공급사" else 0

    supplier_income_before_expense = net_price - 셀러_회계상_비용 - vendor_fee
    supplier_costs = 제품원가 + 포장비 + 택배비

    taxable_base = supplier_income_before_expense - pg_fee - supplier_costs
    vat = taxable_base / 11 if taxable_base > 0 else 0

    margin_before_tax = supplier_income_before_expense - pg_fee - supplier_costs
    margin_after_tax = margin_before_tax - 셀러_원천징수 - vat
    margin_rate = round(margin_after_tax / net_price * 100, 1)

    # 2) 실질 마진/마진율을 마진요약표에 명확히 표기(비사업자/사업자 기준 안내)
    if not is_벤더사거래 and 결제주체 == "공급사" and not 공급사PG부담시_셀러사업자:
        margin_desc = "실마진(원천징수/부가세 차감)"
        seller_type_note = "비사업자 셀러(공급사 PG, 3.3% 원천징수 포함)"
    else:
        margin_desc = "실마진(부가세 차감)"
        seller_type_note = "사업자 셀러 또는 셀러/벤더사 PG"

    y_summary = pd.DataFrame({
        "구매점": ["셀러", "벤더사", f"공급사 ({margin_desc})"],
        "마진액 (원)": [
            int(셀러_실지급액),
            int(vendor_fee) if is_벤더사거래 else 0,
            int(margin_after_tax)
        ],
        "공구가 대비 (%)": [
            round(셀러_실지급액 / net_price * 100, 1),
            round(vendor_fee / net_price * 100, 1) if is_벤더사거래 else 0,
            margin_rate
        ]
    })

    # 3) 상세 계산표에도 '실마진(실입금)' 명확히
    details = pd.DataFrame({
        "항목": [
            "1. 공구가 (판매가)",
            "2. 셀러 수수료 (회계상 비용 기준)",
            "3. 벤더사 수수료" if is_벤더사거래 else "3. 벤더사 수수료 (해당 없음)",
            "4. PG 수수료 (공급사 부담 시)",
            "5. 수수료 차감 후 입금액",
            "6. 공급사 총비용 (제품+포장+택배)",
            "7. 원천징수 (비사업자)",
            "8. 부가세 (VAT)",
            "9. 결제수수료·비용 차감 후 마진",
            f"10. 공급사 실마진 ({margin_desc})"
        ],
        "금액(원)": [
            net_price,
            int(셀러_회계상_비용),
            int(vendor_fee) if is_벤더사거래 else 0,
            int(pg_fee),
            int(supplier_income_before_expense),
            int(supplier_costs),
            int(셀러_원천징수),
            int(vat),
            int(margin_before_tax),
            int(margin_after_tax)
        ],
        "계산식": [
            "공구가 × (1 - 할인율%)",
            "공구가(할인후) × 셀러수수료율%",
            "공구가(할인후) × 벤더수수료율%" if is_벤더사거래 else "해당없음",
            "공구가(할인후) × PG수수료율%" if 결제주체 == "공급사" else "해당없음",
            "공구가(할인후) - 셀러수수료 - 벤더사수수료",
            "제품원가 + 포장비 + 택배비",
            "셀러수수료(세전) × 3.3%" if not 공급사PG부담시_셀러사업자 and not is_벤더사거래 and 결제주체 == "공급사" else "해당없음",
            "(수수료차감 후 입금액 - PG수수료 - 공급사총비용) ÷ 11" if (supplier_income_before_expense - pg_fee - supplier_costs) > 0 else "0",
            "수수료차감후 입금액 - PG수수료 - 공급사총비용",
            "결제수수료·비용 차감 후 마진 - (원천징수 + 부가세)"
        ]
    })

    # 셀러 비사업자 계산 상세
    셀러_detail = None
    if not 공급사PG부담시_셀러사업자 and not is_벤더사거래 and 결제주체 == "공급사":
        셀러_detail = pd.DataFrame({
            "항목": [
                "1. 셀러 수수료율 기반 지급총액",
                "2. 세금계산서 미발급으로 부가세 제거",
                "3. 원천징수 3.3% 공제",
                "4. 최종 셀러 입금액"
            ],
            "금액(원)": [
                round(net_price * 셀러수수료율 / 100),
                round(셀러_회계상_비용),
                round(셀러_원천징수),
                round(셀러_실지급액)
            ],
            "계산식": [
                f"{net_price} * {셀러수수료율}%",
                "÷ 1.1",
                "× 3.3%",
                "세전금액 - 원천징수"
            ]
        })

    return net_price, margin_after_tax, margin_rate, y_summary, details, 셀러_detail, seller_type_note

# 탭 1: 셀러 직거래 공구
with tab1:
    st.markdown("#### 💡 기본 설정")
    공구가 = st.number_input("공구가 (판매가)", value=37600)
    할인율 = st.slider("공급 할인율 (%)", 0, 100, 10)
    셀러수수료율 = st.slider("셀러 수수료율 (%)", 0, 100, 40)
    pg수수료율 = st.slider("결제 수수료율 (PG, %)", 0.0, 10.0, 3.0)

    st.markdown("---")
    결제주체 = st.radio("결제창 주체", ["셀러", "공급사"], index=1)
    공급사PG부담시_셀러사업자 = True
    if 결제주체 == "공급사":
        공급사PG부담시_셀러사업자 = st.checkbox("셀러가 사업자입니다", value=True)

    st.markdown("---")
    제품원가 = st.number_input("제품 원가", value=5200)
    포장비 = st.number_input("포장비", value=300)
    택배비 = st.number_input("택배비", value=3300)

    net_price, net_profit, margin_rate, y_summary, details, 셀러_detail, seller_type_note = create_result_table(
        공구가=공구가,
        할인율=할인율,
        셀러수수료율=셀러수수료율,
        벤더수수료율=0,
        pg수수료율=pg수수료율,
        결제주체=결제주체,
        공급사PG부담시_셀러사업자=공급사PG부담시_셀러사업자,
        제품원가=제품원가,
        포장비=포장비,
        택배비=택배비,
        is_벤더사거래=False
    )

    col1, col2 = st.columns(2)
    with col1:
        st.metric("공구가 (판매가)", f"{net_price:,} 원")
        st.metric(f"공급사 실마진(실입금, {seller_type_note})", f"{int(net_profit):,} 원 ({margin_rate}%)")
    with col2:
        st.markdown("### 📋 마진 요약표")
        st.dataframe(y_summary, use_container_width=True)

    st.markdown("---")
    st.markdown("### 📑 상세 계산표 (계산식 포함)")
    st.dataframe(details, use_container_width=True)

    if 셀러_detail is not None:
        st.markdown("### 💡 비사업자 셀러 수령액 계산 과정")
        st.dataframe(셀러_detail, use_container_width=True)


with tab2:
    st.markdown("#### 💡 기본 설정")
    공구가2 = st.number_input("공구가 (판매가)", value=37600, key="공구가2")
    할인율2 = st.slider("공급 할인율 (%)", 0, 100, 10, key="할인율2")
    셀러수수료율2 = st.slider("셀러 수수료율 (%)", 0, 100, 20, key="셀러수수료율2")
    벤더수수료율2 = st.slider("벤더사 수수료율 (%)", 0, 100, 20, key="벤더수수료율2")
    pg수수료율2 = st.slider("결제 수수료율 (PG, %)", 0.0, 10.0, 3.0, key="pg수수료율2")

    st.markdown("---")
    결제주체2 = st.radio("결제창 주체", ["셀러", "벤더사", "공급사"], index=2, key="결제주체2")

    st.markdown("---")
    제품원가2 = st.number_input("제품 원가", value=5200, key="제품원가2")
    포장비2 = st.number_input("포장비", value=300, key="포장비2")
    택배비2 = st.number_input("택배비", value=3300, key="택배비2")

    # 계산
    net_price2, net_profit2, margin_rate2, y_summary2, details2, _, _ = create_result_table(
        공구가=공구가2,
        할인율=할인율2,
        셀러수수료율=셀러수수료율2,
        벤더수수료율=벤더수수료율2,
        pg수수료율=pg수수료율2,
        결제주체=결제주체2,
        공급사PG부담시_셀러사업자=True,  # 벤더사 협업은 사업자만 가정
        제품원가=제품원가2,
        포장비=포장비2,
        택배비=택배비2,
        is_벤더사거래=True
    )

    col1, col2 = st.columns(2)
    with col1:
        st.metric("공구가 (판매가)", f"{net_price2:,} 원")
        st.metric("공급사 실마진(실입금, 벤더사 협업)", f"{int(net_profit2):,} 원 ({margin_rate2}%)")
    with col2:
        st.markdown("### 📋 마진 요약표")
        st.dataframe(y_summary2, use_container_width=True)

    st.markdown("---")
    st.markdown("### 📑 상세 계산표 (계산식 포함)")
    st.dataframe(details2, use_container_width=True)
