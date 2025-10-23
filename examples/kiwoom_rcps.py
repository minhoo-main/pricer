"""
키움증권 RCPS (상환전환우선주) 프라이싱 예제
DART 공시번호: 20210622000375

공시 정보:
- 발행일: 2021년 6월
- 총 발행액: 4,400억 원
- 유형 1 (할증률 25%): 4,000억 원, 발행가 150,417원, 배당률 3.3%
- 유형 2 (할증률 100%): 400억 원, 발행가 240,667원, 배당률 3.9%
- 전환권 행사기간: 2022.06.30 ~ 2031.06.30
- 상환권 행사기간: 2026.06.30 ~ 2041.06.30 (발행사 보유)
"""

import sys
sys.path.append('../src')

from convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer
from datetime import datetime
import numpy as np


def calculate_years_to_maturity(target_date_str):
    """만기까지 기간 계산"""
    current_date = datetime(2025, 10, 23)
    target_date = datetime.strptime(target_date_str, "%Y.%m.%d")

    days_to_maturity = (target_date - current_date).days
    years_to_maturity = days_to_maturity / 365.25

    return max(years_to_maturity, 0.01)  # 최소 0.01년


def price_kiwoom_rcps_type1(stock_price, volatility=0.30):
    """
    키움증권 RCPS 유형1 프라이싱 (할증률 25%)

    Args:
        stock_price: 현재 키움증권 주가
        volatility: 주가 변동성 (기본값: 30%)
    """

    # 공시 정보 - 유형1 (할증률 25%)
    total_amount = 400_000_000_000  # 4,000억 원
    issue_price = 150_417          # 발행가
    dividend_rate = 0.033          # 우선배당률 3.3%

    # 발행 주식수
    total_shares = total_amount / issue_price

    # 액면가 10,000원 기준으로 환산
    bond_unit = 10_000
    face_value = bond_unit

    # 전환비율: 액면 10,000원당 받을 수 있는 보통주 수
    # 발행가 150,417원 = 1주 우선주이므로, 10,000원/150,417원 비율로 전환
    conversion_ratio = bond_unit / issue_price

    # 만기까지 기간 (전환권 만기)
    years_to_conversion_maturity = calculate_years_to_maturity("2031.06.30")

    print("=" * 70)
    print("키움증권 RCPS 유형1 프라이싱 (할증률 25%)")
    print("=" * 70)

    print("\n[공시 정보]")
    print(f"발행사: 키움증권")
    print(f"발행총액: {total_amount:,.0f}원")
    print(f"발행 주식수: {total_shares:,.0f}주")
    print(f"주당 발행가액: {issue_price:,.0f}원")
    print(f"우선배당률: {dividend_rate:.2%}")
    print(f"전환권 행사기간: 2022.06.30 ~ 2031.06.30")
    print(f"상환권 행사기간: 2026.06.30 ~ 2041.06.30 (발행사 보유)")

    print("\n[계산된 파라미터]")
    print(f"우선주 단위: {bond_unit:,.0f}원")
    print(f"전환비율: 액면가 {bond_unit:,}원당 {conversion_ratio:.6f}주")
    print(f"전환권 만기까지: {years_to_conversion_maturity:.2f}년")

    print("\n[가정 사항]")
    print(f"현재 주가: {stock_price:,.0f}원")
    print(f"주가 변동성: {volatility:.2%}")
    print(f"무위험이자율: 2.50%")
    print(f"배당수익률: 1.00%")
    print(f"신용스프레드: 1.00%")
    print(f"복합할인율: 3.50%")

    # RCPS 파라미터 설정
    # RCPS는 우선배당을 받으므로 coupon_rate 사용
    params = ConvertibleBondParameters(
        face_value=face_value,
        coupon_rate=dividend_rate,  # 우선배당률
        maturity=years_to_conversion_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=stock_price,
        volatility=volatility,
        risk_free_rate=0.025,
        dividend_yield=0.01,
        credit_spread=0.01
    )

    # 프라이서 생성
    pricer = ConvertibleBondPricer(params, steps=100)

    print("\n[프라이싱 계산 중...]")
    result = pricer.price()

    print("\n[프라이싱 결과 - 액면가 10,000원 기준]")
    print(f"RCPS 이론가격: {result['cb_price']:,.2f}원")
    print(f"순수 우선주 가치: {result['straight_bond_value']:,.2f}원")
    print(f"전환 가치 (패리티): {result['conversion_value']:,.2f}원")
    print(f"전환 옵션 가치: {result['option_value']:,.2f}원")
    print(f"전환 프리미엄: {result['conversion_premium_pct']:.2f}%")
    print(f"투자 프리미엄: {result['investment_premium_pct']:.2f}%")

    # 발행총액 기준 환산
    total_units = total_amount / bond_unit
    total_rcps_value = result['cb_price'] * total_units
    print(f"\n[발행 규모]")
    print(f"총 발행 우선주수: {total_units:,.0f}매 (액면 {bond_unit:,}원 기준)")
    print(f"발행총액 기준 평가액: {total_rcps_value:,.0f}원")

    # 발행가 대비 현재가 프리미엄
    issue_premium = (stock_price - issue_price) / issue_price * 100
    print(f"\n[주가 분석]")
    print(f"발행가 대비 현재가 프리미엄: {issue_premium:.2f}%")

    # 손익분기 주가
    break_even_price = result['cb_price'] / conversion_ratio
    print(f"손익분기 주가: {break_even_price:,.2f}원")

    # 연간 우선배당금
    annual_dividend = bond_unit * dividend_rate
    print(f"\n[배당 정보]")
    print(f"액면 {bond_unit:,}원당 연간 우선배당: {annual_dividend:,.2f}원 ({dividend_rate:.2%})")

    # Greeks 계산
    print("\n[민감도 분석 계산 중...]")
    greeks = pricer.greeks()

    print("\n[민감도 분석 (Greeks)]")
    print(f"Delta (주가 민감도): {greeks['delta']:.4f}")
    print(f"Gamma (Delta 변화율): {greeks['gamma']:.6f}")
    print(f"Vega (변동성 민감도): {greeks['vega']:.2f}")
    print(f"Rho (금리 민감도): {greeks['rho']:.2f}")
    print(f"Theta (시간 민감도): {greeks['theta']:.2f}")

    return result, greeks


def price_kiwoom_rcps_type2(stock_price, volatility=0.30):
    """
    키움증권 RCPS 유형2 프라이싱 (할증률 100%)

    Args:
        stock_price: 현재 키움증권 주가
        volatility: 주가 변동성 (기본값: 30%)
    """

    # 공시 정보 - 유형2 (할증률 100%)
    total_amount = 40_000_000_000   # 400억 원
    issue_price = 240_667           # 발행가
    dividend_rate = 0.039           # 우선배당률 3.9%

    # 발행 주식수
    total_shares = total_amount / issue_price

    # 액면가 10,000원 기준으로 환산
    bond_unit = 10_000
    face_value = bond_unit

    # 전환비율
    conversion_ratio = bond_unit / issue_price

    # 만기까지 기간
    years_to_conversion_maturity = calculate_years_to_maturity("2031.06.30")

    print("=" * 70)
    print("키움증권 RCPS 유형2 프라이싱 (할증률 100%)")
    print("=" * 70)

    print("\n[공시 정보]")
    print(f"발행사: 키움증권")
    print(f"발행총액: {total_amount:,.0f}원")
    print(f"발행 주식수: {total_shares:,.0f}주")
    print(f"주당 발행가액: {issue_price:,.0f}원")
    print(f"우선배당률: {dividend_rate:.2%}")
    print(f"전환권 행사기간: 2022.06.30 ~ 2031.06.30")

    print("\n[계산된 파라미터]")
    print(f"우선주 단위: {bond_unit:,.0f}원")
    print(f"전환비율: 액면가 {bond_unit:,}원당 {conversion_ratio:.6f}주")
    print(f"전환권 만기까지: {years_to_conversion_maturity:.2f}년")

    print("\n[가정 사항]")
    print(f"현재 주가: {stock_price:,.0f}원")
    print(f"주가 변동성: {volatility:.2%}")
    print(f"무위험이자율: 2.50%")
    print(f"배당수익률: 1.00%")
    print(f"신용스프레드: 1.00%")

    # RCPS 파라미터 설정
    params = ConvertibleBondParameters(
        face_value=face_value,
        coupon_rate=dividend_rate,  # 우선배당률
        maturity=years_to_conversion_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=stock_price,
        volatility=volatility,
        risk_free_rate=0.025,
        dividend_yield=0.01,
        credit_spread=0.01
    )

    pricer = ConvertibleBondPricer(params, steps=100)

    print("\n[프라이싱 계산 중...]")
    result = pricer.price()

    print("\n[프라이싱 결과 - 액면가 10,000원 기준]")
    print(f"RCPS 이론가격: {result['cb_price']:,.2f}원")
    print(f"순수 우선주 가치: {result['straight_bond_value']:,.2f}원")
    print(f"전환 가치 (패리티): {result['conversion_value']:,.2f}원")
    print(f"전환 옵션 가치: {result['option_value']:,.2f}원")
    print(f"전환 프리미엄: {result['conversion_premium_pct']:.2f}%")

    # 발행총액 기준 환산
    total_units = total_amount / bond_unit
    total_rcps_value = result['cb_price'] * total_units
    print(f"\n[발행 규모]")
    print(f"총 발행 우선주수: {total_units:,.0f}매")
    print(f"발행총액 기준 평가액: {total_rcps_value:,.0f}원")

    # 발행가 대비 현재가 프리미엄
    issue_premium = (stock_price - issue_price) / issue_price * 100
    print(f"\n[주가 분석]")
    print(f"발행가 대비 현재가 프리미엄: {issue_premium:.2f}%")

    # 손익분기 주가
    break_even_price = result['cb_price'] / conversion_ratio
    print(f"손익분기 주가: {break_even_price:,.2f}원")

    # 연간 우선배당금
    annual_dividend = bond_unit * dividend_rate
    print(f"\n[배당 정보]")
    print(f"액면 {bond_unit:,}원당 연간 우선배당: {annual_dividend:,.2f}원 ({dividend_rate:.2%})")

    # Greeks 계산
    print("\n[민감도 분석 계산 중...]")
    greeks = pricer.greeks()

    print("\n[민감도 분석 (Greeks)]")
    print(f"Delta (주가 민감도): {greeks['delta']:.4f}")
    print(f"Vega (변동성 민감도): {greeks['vega']:.2f}")
    print(f"Rho (금리 민감도): {greeks['rho']:.2f}")

    return result, greeks


def compare_two_types(stock_price):
    """두 유형 비교 분석"""
    print("\n\n" + "=" * 70)
    print("키움증권 RCPS 유형별 비교 (액면 10,000원 기준)")
    print("=" * 70)

    type1_issue = 150_417
    type2_issue = 240_667
    type1_dividend = 0.033
    type2_dividend = 0.039

    years_to_maturity = calculate_years_to_maturity("2031.06.30")
    bond_unit = 10_000

    # 유형1
    params1 = ConvertibleBondParameters(
        face_value=bond_unit,
        coupon_rate=type1_dividend,
        maturity=years_to_maturity,
        conversion_ratio=bond_unit / type1_issue,
        stock_price=stock_price,
        volatility=0.30,
        risk_free_rate=0.025,
        dividend_yield=0.01,
        credit_spread=0.01
    )
    pricer1 = ConvertibleBondPricer(params1, steps=50)
    result1 = pricer1.price()

    # 유형2
    params2 = ConvertibleBondParameters(
        face_value=bond_unit,
        coupon_rate=type2_dividend,
        maturity=years_to_maturity,
        conversion_ratio=bond_unit / type2_issue,
        stock_price=stock_price,
        volatility=0.30,
        risk_free_rate=0.025,
        dividend_yield=0.01,
        credit_spread=0.01
    )
    pricer2 = ConvertibleBondPricer(params2, steps=50)
    result2 = pricer2.price()

    print(f"\n현재 주가: {stock_price:,}원")
    print("\n" + "-" * 70)
    print(f"{'구분':^20} {'유형1 (할증25%)':^20} {'유형2 (할증100%)':^20}")
    print("-" * 70)
    print(f"{'발행가':^20} {type1_issue:^20,} {type2_issue:^20,}")
    print(f"{'우선배당률':^20} {type1_dividend:^20.2%} {type2_dividend:^20.2%}")
    print(f"{'RCPS 가격':^20} {result1['cb_price']:^20,.2f} {result2['cb_price']:^20,.2f}")
    print(f"{'전환가치':^20} {result1['conversion_value']:^20,.2f} {result2['conversion_value']:^20,.2f}")
    print(f"{'옵션가치':^20} {result1['option_value']:^20,.2f} {result2['option_value']:^20,.2f}")
    print(f"{'전환프리미엄':^20} {result1['conversion_premium_pct']:^20.2f}% {result2['conversion_premium_pct']:^20.2f}%")
    print("-" * 70)


if __name__ == "__main__":
    current_stock_price = 267_500  # 현재 주가

    # 유형1 프라이싱 (할증률 25%, 4,000억 원)
    print("\n### 유형1: 할증률 25%, 발행액 4,000억 원 ###")
    price_kiwoom_rcps_type1(stock_price=current_stock_price)

    # 유형2 프라이싱 (할증률 100%, 400억 원)
    print("\n\n### 유형2: 할증률 100%, 발행액 400억 원 ###")
    price_kiwoom_rcps_type2(stock_price=current_stock_price)

    # 두 유형 비교
    compare_two_types(stock_price=current_stock_price)

    print("\n" + "=" * 70)
    print("분석 완료")
    print("=" * 70)

    print("\n주요 특징:")
    print("- RCPS는 우선배당을 받는 전환 가능한 우선주입니다")
    print("- 상환권은 발행사(키움증권)가 보유하여 자본으로 인정됩니다")
    print("- 전환권은 투자자가 보유하여 주가 상승 시 전환 가능합니다")
    print("- 유형1은 발행가가 낮고 배당률도 낮지만 물량이 큽니다")
    print("- 유형2는 발행가가 높고 배당률도 높지만 소량 발행되었습니다")
