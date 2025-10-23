"""
키움증권 RCPS 투자자 관점 프라이싱
현재 주가: 267,500원
전환가격: 150,417원
변동성: 40%
무위험이자율: 2.5%
신용스프레드: 0.5% (위험금리 3% - 무위험 2.5%)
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
    return max(years_to_maturity, 0.01)


def investor_perspective_pricing():
    """투자자 관점 RCPS 프라이싱"""

    # 투자자 관점 파라미터
    conversion_price = 150_417     # 전환가격
    current_price = 267_500        # 현재 주가
    dividend_rate = 0.033          # 우선배당률 3.3%
    volatility = 0.40              # 변동성 40%
    risk_free_rate = 0.025         # 무위험이자율 2.5%
    credit_spread = 0.005          # 신용스프레드 0.5% (위험금리 3% - 무위험 2.5%)

    # 액면가 10,000원 기준
    bond_unit = 10_000

    # 전환비율: 액면 10,000원당 받을 수 있는 보통주 수
    conversion_ratio = bond_unit / conversion_price

    # 전환권 만기
    years_to_maturity = calculate_years_to_maturity("2031.06.30")

    print("=" * 80)
    print("키움증권 RCPS 투자자 관점 프라이싱")
    print("=" * 80)

    print("\n[투자 조건]")
    print(f"전환가격: {conversion_price:,}원")
    print(f"현재 주가: {current_price:,}원")
    print(f"주가 프리미엄: {(current_price - conversion_price) / conversion_price * 100:.2f}%")
    print(f"우선배당률: {dividend_rate:.2%}")

    print("\n[시장 파라미터]")
    print(f"주가 변동성: {volatility:.2%}")
    print(f"무위험이자율: {risk_free_rate:.2%}")
    print(f"신용스프레드: {credit_spread:.2%}")
    print(f"위험할인율: {risk_free_rate + credit_spread:.2%}")

    print("\n[전환 조건]")
    print(f"액면가: {bond_unit:,}원")
    print(f"전환비율: 액면 {bond_unit:,}원당 {conversion_ratio:.6f}주")
    print(f"전환권 만기: 2031년 6월 30일 ({years_to_maturity:.2f}년)")
    print(f"상환권: 발행사 보유 (2026.06.30~2041.06.30)")

    # RCPS 파라미터 설정
    params = ConvertibleBondParameters(
        face_value=bond_unit,
        coupon_rate=dividend_rate,
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=current_price,
        volatility=volatility,
        risk_free_rate=risk_free_rate,
        dividend_yield=0.01,  # 보통주 배당수익률 1%
        credit_spread=credit_spread
    )

    # 프라이싱
    pricer = ConvertibleBondPricer(params, steps=100)

    print("\n[프라이싱 계산 중...]")
    result = pricer.price()

    print("\n" + "=" * 80)
    print("프라이싱 결과 (액면 10,000원 기준)")
    print("=" * 80)

    print(f"\n✓ RCPS 이론가격: {result['cb_price']:,.2f}원")
    print(f"  - 순수 우선주 가치: {result['straight_bond_value']:,.2f}원")
    print(f"  - 전환 가치 (패리티): {result['conversion_value']:,.2f}원")
    print(f"  - 전환 옵션 가치: {result['option_value']:,.2f}원")

    print(f"\n✓ 투자 지표")
    print(f"  - 전환 프리미엄: {result['conversion_premium_pct']:.2f}%")
    print(f"  - 투자 프리미엄: {result['investment_premium_pct']:.2f}%")

    # 손익분기 분석
    break_even_price = result['cb_price'] / conversion_ratio
    print(f"\n✓ 손익분기 분석")
    print(f"  - 손익분기 주가: {break_even_price:,.2f}원")
    print(f"  - 현재가 대비: {(break_even_price - current_price) / current_price * 100:+.2f}%")
    print(f"  - 전환가 대비: {(break_even_price - conversion_price) / conversion_price * 100:+.2f}%")

    # 배당 수익
    annual_dividend = bond_unit * dividend_rate
    total_dividend_years = years_to_maturity
    cumulative_dividend = annual_dividend * total_dividend_years

    print(f"\n✓ 배당 수익 분석")
    print(f"  - 연간 우선배당: {annual_dividend:,.2f}원 ({dividend_rate:.2%})")
    print(f"  - 만기까지 예상 누적배당: {cumulative_dividend:,.2f}원")
    print(f"  - 배당수익률 (RCPS가격 대비): {annual_dividend / result['cb_price'] * 100:.2f}%")

    # 전환 시 수익
    conversion_value = current_price * conversion_ratio
    immediate_conversion_gain = conversion_value - result['cb_price']

    print(f"\n✓ 즉시 전환 시 분석")
    print(f"  - 전환 후 주식 가치: {conversion_value:,.2f}원")
    print(f"  - 즉시 전환 손익: {immediate_conversion_gain:,.2f}원 ({immediate_conversion_gain / result['cb_price'] * 100:+.2f}%)")

    if immediate_conversion_gain > 0:
        print(f"  → 즉시 전환이 유리합니다!")
    else:
        print(f"  → 배당 수익을 받으며 보유하는 것이 유리합니다.")

    # Greeks
    print("\n" + "=" * 80)
    print("민감도 분석 (Greeks)")
    print("=" * 80)

    greeks = pricer.greeks()

    print(f"\n✓ Delta: {greeks['delta']:.6f}")
    print(f"  → 주가 1,000원 상승 시 RCPS 가격 {greeks['delta'] * 1000:.2f}원 상승")

    print(f"\n✓ Gamma: {greeks['gamma']:.8f}")
    print(f"  → Delta의 변화율")

    print(f"\n✓ Vega: {greeks['vega']:,.2f}")
    print(f"  → 변동성 1% 상승 시 RCPS 가격 {greeks['vega']:.2f}원 상승")

    print(f"\n✓ Rho: {greeks['rho']:,.2f}")
    print(f"  → 금리 1% 상승 시 RCPS 가격 {greeks['rho']:.2f}원 변화")

    print(f"\n✓ Theta: {greeks['theta']:,.2f}")
    print(f"  → 1년 경과 시 RCPS 가격 {greeks['theta']:.2f}원 변화")

    return result, greeks


def scenario_analysis():
    """시나리오 분석"""

    print("\n\n" + "=" * 80)
    print("시나리오 분석: 주가 변동에 따른 RCPS 가격")
    print("=" * 80)

    conversion_price = 150_417
    stock_prices = [150000, 180000, 210000, 240000, 267500, 300000, 350000, 400000]

    bond_unit = 10_000
    conversion_ratio = bond_unit / conversion_price
    dividend_rate = 0.033
    years_to_maturity = calculate_years_to_maturity("2031.06.30")

    print(f"\n{'주가':>12} {'RCPS가격':>12} {'전환가치':>12} {'옵션가치':>12} {'프리미엄%':>12} {'즉시전환손익':>15}")
    print("-" * 90)

    for stock_price in stock_prices:
        params = ConvertibleBondParameters(
            face_value=bond_unit,
            coupon_rate=dividend_rate,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.40,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.005
        )

        pricer = ConvertibleBondPricer(params, steps=50)
        result = pricer.price()

        conversion_value = stock_price * conversion_ratio
        immediate_gain = conversion_value - result['cb_price']

        print(f"{stock_price:>12,} {result['cb_price']:>12,.0f} {result['conversion_value']:>12,.0f} "
              f"{result['option_value']:>12,.0f} {result['conversion_premium_pct']:>11.2f}% "
              f"{immediate_gain:>14,.0f}")

    print("-" * 90)


def volatility_analysis():
    """변동성 민감도 분석"""

    print("\n\n" + "=" * 80)
    print("변동성 시나리오 분석 (현재 주가 267,500원)")
    print("=" * 80)

    conversion_price = 150_417
    current_price = 267_500
    volatilities = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]

    bond_unit = 10_000
    conversion_ratio = bond_unit / conversion_price
    dividend_rate = 0.033
    years_to_maturity = calculate_years_to_maturity("2031.06.30")

    print(f"\n{'변동성':>12} {'RCPS가격':>12} {'옵션가치':>12} {'전환프리미엄%':>15} {'즉시전환손익':>15}")
    print("-" * 80)

    for vol in volatilities:
        params = ConvertibleBondParameters(
            face_value=bond_unit,
            coupon_rate=dividend_rate,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=current_price,
            volatility=vol,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.005
        )

        pricer = ConvertibleBondPricer(params, steps=50)
        result = pricer.price()

        conversion_value = current_price * conversion_ratio
        immediate_gain = conversion_value - result['cb_price']

        print(f"{vol:>12.1%} {result['cb_price']:>12,.0f} {result['option_value']:>12,.0f} "
              f"{result['conversion_premium_pct']:>14.2f}% {immediate_gain:>14,.0f}")

    print("-" * 80)


def investment_strategy():
    """투자 전략 제안"""

    print("\n\n" + "=" * 80)
    print("투자자를 위한 전략 분석")
    print("=" * 80)

    conversion_price = 150_417
    current_price = 267_500
    bond_unit = 10_000
    conversion_ratio = bond_unit / conversion_price
    dividend_rate = 0.033
    years_to_maturity = calculate_years_to_maturity("2031.06.30")

    # 현재 조건으로 프라이싱
    params = ConvertibleBondParameters(
        face_value=bond_unit,
        coupon_rate=dividend_rate,
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=current_price,
        volatility=0.40,
        risk_free_rate=0.025,
        dividend_yield=0.01,
        credit_spread=0.005
    )

    pricer = ConvertibleBondPricer(params, steps=100)
    result = pricer.price()

    rcps_price = result['cb_price']
    conversion_value = result['conversion_value']
    option_value = result['option_value']
    annual_dividend = bond_unit * dividend_rate

    print("\n【전략 1: 즉시 전환 후 매도】")
    print(f"  - 전환 후 주식 가치: {conversion_value:,.2f}원")
    print(f"  - RCPS 가격: {rcps_price:,.2f}원")
    print(f"  - 즉시 실현 손익: {conversion_value - rcps_price:,.2f}원 ({(conversion_value - rcps_price) / rcps_price * 100:+.2f}%)")

    print("\n【전략 2: 보유하며 배당 수취】")
    print(f"  - 연간 배당: {annual_dividend:,.2f}원")
    print(f"  - 배당수익률: {annual_dividend / rcps_price * 100:.2f}%")
    print(f"  - 만기까지 누적배당: {annual_dividend * years_to_maturity:,.2f}원")
    print(f"  - 옵션 가치 보유: {option_value:,.2f}원 (추가 상승 여력)")

    # 손익분기 분석
    break_even_price = rcps_price / conversion_ratio
    downside_to_breakeven = (break_even_price - current_price) / current_price * 100

    print("\n【리스크 분석】")
    print(f"  - 손익분기 주가: {break_even_price:,.2f}원")
    print(f"  - 현재가 대비: {downside_to_breakeven:+.2f}%")

    if downside_to_breakeven > 0:
        print(f"  - 주가가 {abs(downside_to_breakeven):.2f}% 더 상승해야 손익분기")
        print(f"  ⚠️  주의: 현재 주가가 손익분기보다 낮습니다")
    else:
        print(f"  - 주가가 {abs(downside_to_breakeven):.2f}%까지 하락해도 손실 없음")
        print(f"  ✓ 하방 보호: {abs(downside_to_breakeven):.2f}%")

    # 주가 하락 시나리오
    downside_prices = [250000, 230000, 200000, 180000, 150000]
    print(f"\n【주가 하락 시나리오】")
    print(f"  주가 하락 시 RCPS 예상 가격:")

    for down_price in downside_prices:
        down_params = ConvertibleBondParameters(
            face_value=bond_unit,
            coupon_rate=dividend_rate,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=down_price,
            volatility=0.40,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.005
        )
        down_pricer = ConvertibleBondPricer(down_params, steps=50)
        down_result = down_pricer.price()

        loss_pct = (down_result['cb_price'] - rcps_price) / rcps_price * 100
        print(f"    주가 {down_price:,}원 ({(down_price - current_price) / current_price * 100:+.1f}%) "
              f"→ RCPS {down_result['cb_price']:,.0f}원 ({loss_pct:+.2f}%)")

    print("\n【투자 권고】")

    immediate_gain = conversion_value - rcps_price
    if immediate_gain > annual_dividend * 2:
        print(f"  ✓ 전환 프리미엄이 낮고({result['conversion_premium_pct']:.2f}%) 즉시 전환 이익이 큽니다")
        print(f"  ✓ 즉시 전환 후 매도를 고려하세요 (수익: {immediate_gain:,.2f}원)")
    elif result['conversion_premium_pct'] < 10:
        print(f"  ✓ 전환 프리미엄이 낮습니다({result['conversion_premium_pct']:.2f}%)")
        print(f"  → 배당을 받으며 단기 보유 후 전환을 고려하세요")
    else:
        print(f"  ✓ 전환 프리미엄이 있으므로({result['conversion_premium_pct']:.2f}%) 보유가 유리합니다")
        print(f"  → 배당 수익({annual_dividend / rcps_price * 100:.2f}%)을 받으며 장기 보유하세요")


if __name__ == "__main__":
    # 메인 프라이싱
    result, greeks = investor_perspective_pricing()

    # 시나리오 분석
    scenario_analysis()

    # 변동성 분석
    volatility_analysis()

    # 투자 전략
    investment_strategy()

    print("\n" + "=" * 80)
    print("분석 완료")
    print("=" * 80)
