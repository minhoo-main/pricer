"""
종근당 교환사채 프라이싱 예제
DART 공시번호: 20250930000617

공시 정보:
- 발행총액: 61,104,420,000원
- 권면총액: 61,104,420,000원
- 표면이자율: 0.0%
- 만기일: 2030년 10월 14일
- 교환대상: 종근당 보통주 626,712주
- 교환가격: 97,500원/주
- 교환청구기간: 2025년 11월 14일 ~ 2030년 09월 14일
"""

import sys
sys.path.append('../src')

from convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer
from datetime import datetime
import numpy as np


def calculate_years_to_maturity():
    """만기까지 기간 계산"""
    # 2025년 10월 23일 기준
    current_date = datetime(2025, 10, 23)
    maturity_date = datetime(2030, 10, 14)

    days_to_maturity = (maturity_date - current_date).days
    years_to_maturity = days_to_maturity / 365.25

    return years_to_maturity


def price_chongkundang_eb(stock_price, volatility=0.30):
    """
    종근당 교환사채 프라이싱

    Args:
        stock_price: 현재 종근당 주가
        volatility: 주가 변동성 (기본값: 30%)
    """

    # 공시 정보
    total_amount = 61_104_420_000  # 발행총액
    exchange_shares = 626_712      # 교환 주식수
    exchange_price = 97_500        # 교환가격

    # 액면가 10,000원 기준으로 환산
    bond_unit = 10_000             # 사채 단위: 10,000원
    face_value_per_bond = bond_unit

    # 교환비율 계산: 액면가 10,000원당 받을 수 있는 주식수
    # 교환가격 97,500원 = 1주이므로, 10,000원/97,500원 = 0.102564주
    conversion_ratio = bond_unit / exchange_price

    # 만기까지 기간
    years_to_maturity = calculate_years_to_maturity()

    print("=" * 70)
    print("종근당 교환사채 프라이싱")
    print("=" * 70)

    print("\n[공시 정보]")
    print(f"발행사: 종근당")
    print(f"발행총액: {total_amount:,.0f}원")
    print(f"교환주식수: {exchange_shares:,.0f}주")
    print(f"교환가격: {exchange_price:,.0f}원/주")
    print(f"표면이자율: 0.00%")
    print(f"만기일: 2030년 10월 14일")

    print("\n[계산된 파라미터]")
    print(f"사채 단위: {bond_unit:,.0f}원")
    print(f"교환비율: 액면가 {bond_unit:,}원당 {conversion_ratio:.6f}주")
    print(f"만기까지 기간: {years_to_maturity:.2f}년")

    print("\n[가정 사항]")
    print(f"현재 주가: {stock_price:,.0f}원")
    print(f"주가 변동성: {volatility:.2%}")
    print(f"무위험이자율: 2.50% (한국 국고채 5년 기준)")
    print(f"배당수익률: 1.00%")
    print(f"신용스프레드: 1.00%")
    print(f"복합할인율: 3.50% (무위험이자율 + 신용스프레드)")

    # 교환사채 파라미터 설정
    params = ConvertibleBondParameters(
        face_value=face_value_per_bond,
        coupon_rate=0.00,           # 무이자
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=stock_price,
        volatility=volatility,
        risk_free_rate=0.025,       # 2.5%
        dividend_yield=0.01,        # 1%
        credit_spread=0.01          # 1%
    )

    # 프라이서 생성
    pricer = ConvertibleBondPricer(params, steps=100)

    print("\n[프라이싱 계산 중...]")
    result = pricer.price()

    print("\n[프라이싱 결과 - 액면가 10,000원 기준]")
    print(f"교환사채 이론가격: {result['cb_price']:,.2f}원")
    print(f"순수 채권 가치: {result['straight_bond_value']:,.2f}원")
    print(f"교환 가치 (패리티): {result['conversion_value']:,.2f}원")
    print(f"교환 옵션 가치: {result['option_value']:,.2f}원")
    print(f"전환 프리미엄: {result['conversion_premium_pct']:.2f}%")
    print(f"투자 프리미엄: {result['investment_premium_pct']:.2f}%")

    # 발행총액 기준 환산
    total_bonds = total_amount / bond_unit  # 총 발행 사채 수
    total_eb_value = result['cb_price'] * total_bonds
    print(f"\n[발행 규모]")
    print(f"총 발행 사채수: {total_bonds:,.0f}매 (액면 {bond_unit:,}원 기준)")
    print(f"발행총액 기준 평가액: {total_eb_value:,.0f}원")

    # 교환가격 대비 현재가 프리미엄
    exchange_premium = (stock_price - exchange_price) / exchange_price * 100
    print(f"\n[주가 분석]")
    print(f"교환가격 대비 현재가 프리미엄: {exchange_premium:.2f}%")

    # 손익분기 주가
    break_even_price = result['cb_price'] / conversion_ratio
    print(f"손익분기 주가: {break_even_price:,.2f}원")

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


def scenario_analysis_chongkundang():
    """주가 시나리오별 분석"""
    print("\n\n" + "=" * 70)
    print("주가 시나리오별 교환사채 가격 분석 (액면 10,000원 기준)")
    print("=" * 70)

    # 교환가격 97,500원 기준 다양한 시나리오
    stock_prices = [70000, 80000, 90000, 97500, 100000, 110000, 120000, 130000]

    bond_unit = 10_000
    exchange_price = 97_500

    print(f"\n{'주가':>10} {'EB가격':>15} {'교환가치':>15} {'옵션가치':>15} {'프리미엄%':>12}")
    print("-" * 70)

    for stock_price in stock_prices:
        years_to_maturity = calculate_years_to_maturity()
        face_value_per_bond = bond_unit
        conversion_ratio = bond_unit / exchange_price

        params = ConvertibleBondParameters(
            face_value=face_value_per_bond,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.30,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )

        pricer = ConvertibleBondPricer(params, steps=50)
        result = pricer.price()

        print(f"{stock_price:>10,} {result['cb_price']:>15,.2f} "
              f"{result['conversion_value']:>15,.2f} {result['option_value']:>15,.2f} "
              f"{result['conversion_premium_pct']:>11.2f}%")

    print("-" * 70)


def volatility_scenario():
    """변동성 시나리오 분석"""
    print("\n\n" + "=" * 70)
    print("변동성 시나리오별 분석 (주가 80,300원 기준, 액면 10,000원)")
    print("=" * 70)

    stock_price = 80_300  # 현재 주가
    volatilities = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]

    bond_unit = 10_000
    exchange_price = 97_500

    print(f"\n{'변동성':>10} {'EB가격':>15} {'옵션가치':>15} {'전환프리미엄%':>15}")
    print("-" * 70)

    for vol in volatilities:
        years_to_maturity = calculate_years_to_maturity()
        face_value_per_bond = bond_unit
        conversion_ratio = bond_unit / exchange_price

        params = ConvertibleBondParameters(
            face_value=face_value_per_bond,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=vol,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )

        pricer = ConvertibleBondPricer(params, steps=50)
        result = pricer.price()

        print(f"{vol:>10.2%} {result['cb_price']:>15,.2f} "
              f"{result['option_value']:>15,.2f} {result['conversion_premium_pct']:>14.2f}%")

    print("-" * 70)


if __name__ == "__main__":
    # 메인 분석: 현재 주가 80,300원 기준
    print("\n### 현재 주가 기준 프라이싱 (80,300원) ###")
    price_chongkundang_eb(stock_price=80_300)

    # 시나리오 1: 주가 97,500원 (교환가격과 동일, At-The-Money)
    print("\n\n### 시나리오 1: 주가 = 교환가격 (97,500원, ATM) ###")
    price_chongkundang_eb(stock_price=97_500)

    # 시나리오 2: 주가 110,000원 (In-The-Money)
    print("\n\n### 시나리오 2: 주가 > 교환가격 (110,000원, ITM) ###")
    price_chongkundang_eb(stock_price=110_000)

    # 주가 시나리오 분석
    scenario_analysis_chongkundang()

    # 변동성 시나리오 분석
    volatility_scenario()

    print("\n" + "=" * 70)
    print("분석 완료")
    print("=" * 70)

    print("\n주의사항:")
    print("- 현재 주가: 80,300원 (2025.10.23 기준)")
    print("- 무위험이자율: 2.50%, 신용스프레드: 1.00% (복합할인율: 3.50%)")
    print("- 변동성: 30.00% (가정값)")
    print("- 실제 투자 시 시장 유동성, 거래비용 등을 고려해야 합니다")
