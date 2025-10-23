"""
종근당 교환사채 - 금리 기간 구조 반영 프라이싱
Constant 금리 vs 금리 커브 비교
"""

import sys
sys.path.append('../src')

from convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer
from term_structure import BootstrapBuilder, create_credit_spread_curve
from datetime import datetime
import time


def calculate_years_to_maturity():
    """만기까지 기간 계산"""
    current_date = datetime(2025, 10, 23)
    maturity_date = datetime(2030, 10, 14)
    return (maturity_date - current_date).days / 365.25


def main():
    """메인 분석"""
    bond_unit = 10_000
    exchange_price = 97_500
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()
    stock_price = 80_300

    print("=" * 90)
    print("종근당 교환사채 프라이싱 - 금리 기간 구조 반영")
    print("=" * 90)

    print("\n[기본 정보]")
    print(f"발행사: 종근당")
    print(f"교환가격: {exchange_price:,}원")
    print(f"현재 주가: {stock_price:,}원 (교환가 대비 {(stock_price/exchange_price-1)*100:+.2f}%)")
    print(f"액면가: {bond_unit:,}원")
    print(f"전환비율: {conversion_ratio:.6f}주")
    print(f"만기: {years_to_maturity:.2f}년")

    # 파라미터 설정
    params = ConvertibleBondParameters(
        face_value=bond_unit,
        coupon_rate=0.00,
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=stock_price,
        volatility=0.30,
        risk_free_rate=0.025,  # Flat 금리 비교용
        dividend_yield=0.01,
        credit_spread=0.01
    )

    # 1. Flat 금리로 평가 (기존 방식)
    print("\n" + "=" * 90)
    print("【1】 Flat 금리 프라이싱 (기존 방식)")
    print("=" * 90)
    print("\n설정:")
    print("  - 무위험이자율: 2.50% (constant)")
    print("  - 신용스프레드: 1.00% (constant)")
    print("  - 복합할인율: 3.50% (constant)")

    start = time.time()
    pricer_flat = ConvertibleBondPricer(params, steps=100)
    result_flat = pricer_flat.price()
    time_flat = time.time() - start

    print(f"\n[프라이싱 결과]")
    print(f"교환사채 가격: {result_flat['cb_price']:,.2f}원")
    print(f"순수 채권 가치: {result_flat['straight_bond_value']:,.2f}원")
    print(f"전환 가치: {result_flat['conversion_value']:,.2f}원")
    print(f"옵션 가치: {result_flat['option_value']:,.2f}원")
    print(f"전환 프리미엄: {result_flat['conversion_premium_pct']:.2f}%")
    print(f"계산 시간: {time_flat:.3f}초")

    # 2. 한국 국고채 수익률 곡선 생성
    print("\n" + "=" * 90)
    print("【2】 한국 국고채 수익률 곡선 부트스트래핑")
    print("=" * 90)

    rf_curve = BootstrapBuilder.create_korean_government_curve()

    print(f"\n{'만기':>8} {'제로금리':>10} {'할인인자':>12}")
    print("-" * 40)
    for T in [0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0]:
        zero_r = rf_curve.zero_rate(T)
        df = rf_curve.discount_factor(T)
        print(f"{T:>8.2f} {zero_r*100:>9.2f}% {df:>12.6f}")

    # 종근당 만기 금리
    eb_maturity_rate = rf_curve.zero_rate(years_to_maturity)
    print(f"\n종근당 EB 만기 ({years_to_maturity:.2f}년) 금리: {eb_maturity_rate*100:.4f}%")

    # 3. 신용 스프레드 곡선
    print("\n" + "=" * 90)
    print("【3】 신용 스프레드 곡선 생성")
    print("=" * 90)

    credit_spread = 0.01  # 1.00%
    credit_curve = create_credit_spread_curve(rf_curve, credit_spread)

    print(f"\n신용 스프레드: {credit_spread*100:.2f}% (flat)")
    print(f"\n{'만기':>8} {'무위험':>10} {'신용곡선':>12} {'차이':>10}")
    print("-" * 50)
    for T in [0.5, 1.0, 2.0, 3.0, 5.0]:
        rf = rf_curve.zero_rate(T)
        risky = credit_curve.zero_rate(T)
        diff = risky - rf
        print(f"{T:>8.2f} {rf*100:>9.2f}% {risky*100:>11.2f}% {diff*100:>9.2f}%")

    # 4. 금리 커브로 평가
    print("\n" + "=" * 90)
    print("【4】 금리 커브 프라이싱")
    print("=" * 90)

    start = time.time()
    pricer_curve = ConvertibleBondPricer(
        params,
        steps=100,
        risk_free_curve=rf_curve,
        credit_curve=credit_curve
    )
    result_curve = pricer_curve.price()
    time_curve = time.time() - start

    print(f"\n[프라이싱 결과]")
    print(f"교환사채 가격: {result_curve['cb_price']:,.2f}원")
    print(f"순수 채권 가치: {result_curve['straight_bond_value']:,.2f}원")
    print(f"전환 가치: {result_curve['conversion_value']:,.2f}원")
    print(f"옵션 가치: {result_curve['option_value']:,.2f}원")
    print(f"전환 프리미엄: {result_curve['conversion_premium_pct']:.2f}%")
    print(f"계산 시간: {time_curve:.3f}초")

    # 5. 비교 분석
    print("\n" + "=" * 90)
    print("【5】 Flat 금리 vs 금리 커브 비교")
    print("=" * 90)

    print(f"\n{'항목':^30} {'Flat 금리':>15} {'금리 커브':>15} {'차이':>15}")
    print("-" * 80)

    items = [
        ('EB 가격', result_flat['cb_price'], result_curve['cb_price']),
        ('순수 채권 가치', result_flat['straight_bond_value'], result_curve['straight_bond_value']),
        ('전환 가치', result_flat['conversion_value'], result_curve['conversion_value']),
        ('옵션 가치', result_flat['option_value'], result_curve['option_value']),
    ]

    for name, flat_val, curve_val in items:
        diff = curve_val - flat_val
        print(f"{name:^30} {flat_val:>14,.2f} {curve_val:>14,.2f} {diff:>+14,.2f}")

    print("-" * 80)

    # 차이 분석
    eb_diff = result_curve['cb_price'] - result_flat['cb_price']
    eb_diff_pct = (eb_diff / result_flat['cb_price']) * 100

    print(f"\n[차이 분석]")
    print(f"EB 가격 차이: {eb_diff:+,.2f}원 ({eb_diff_pct:+.2f}%)")

    if abs(eb_diff_pct) < 0.5:
        print("→ 차이가 매우 작습니다 (< 0.5%)")
        print("   만기가 짧고 금리 커브가 비교적 평탄하기 때문입니다.")
    elif abs(eb_diff_pct) < 2.0:
        print("→ 차이가 작은 편입니다 (< 2%)")
        print("   금리 커브의 기울기가 완만합니다.")
    else:
        print("→ 차이가 유의미합니다 (>= 2%)")
        print("   금리 커브의 영향이 중요합니다.")

    # 6. 발행 규모
    total_amount = 61_104_420_000
    total_bonds = total_amount / bond_unit

    flat_total_value = result_flat['cb_price'] * total_bonds
    curve_total_value = result_curve['cb_price'] * total_bonds

    print(f"\n" + "=" * 90)
    print("【6】 발행 규모")
    print("=" * 90)

    print(f"\n발행총액: {total_amount:,.0f}원")
    print(f"\n{'방법':^20} {'평가액':>20} {'발행액 대비':>15}")
    print("-" * 60)
    print(f"{'Flat 금리':^20} {flat_total_value:>19,.0f} {(flat_total_value/total_amount-1)*100:>+13.2f}%")
    print(f"{'금리 커브':^20} {curve_total_value:>19,.0f} {(curve_total_value/total_amount-1)*100:>+13.2f}%")
    print("-" * 60)

    # 7. 투자 지표
    print(f"\n" + "=" * 90)
    print("【7】 투자 지표 비교")
    print("=" * 90)

    break_even_flat = result_flat['cb_price'] / conversion_ratio
    break_even_curve = result_curve['cb_price'] / conversion_ratio

    print(f"\n{'방법':^20} {'손익분기 주가':>18} {'현재가 대비':>15} {'교환가 대비':>15}")
    print("-" * 75)
    print(f"{'Flat 금리':^20} {break_even_flat:>17,.2f} {(break_even_flat/stock_price-1)*100:>+13.2f}% {(break_even_flat/exchange_price-1)*100:>+13.2f}%")
    print(f"{'금리 커브':^20} {break_even_curve:>17,.2f} {(break_even_curve/stock_price-1)*100:>+13.2f}% {(break_even_curve/exchange_price-1)*100:>+13.2f}%")
    print("-" * 75)

    # 8. 금리 시나리오 분석
    print(f"\n" + "=" * 90)
    print("【8】 금리 시나리오 분석 (평탄화 vs 가파른 곡선)")
    print("=" * 90)

    # 8-1. 평탄한 곡선 (모든 만기 2.5%)
    flat_curve_25 = BootstrapBuilder.create_flat_curve(0.025, max_maturity=10)
    flat_credit_curve_25 = create_credit_spread_curve(flat_curve_25, 0.01)

    pricer_scenario_flat = ConvertibleBondPricer(
        params, steps=100,
        risk_free_curve=flat_curve_25,
        credit_curve=flat_credit_curve_25
    )
    result_scenario_flat = pricer_scenario_flat.price()

    # 8-2. 가파른 곡선 (단기 2.0%, 장기 3.5%)
    from term_structure import TermStructure
    steep_maturities = [0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0]
    steep_rates = [0.020, 0.022, 0.025, 0.028, 0.030, 0.032, 0.033, 0.035]
    steep_curve = TermStructure(steep_maturities, steep_rates, method='cubic')
    steep_credit_curve = create_credit_spread_curve(steep_curve, 0.01)

    pricer_scenario_steep = ConvertibleBondPricer(
        params, steps=100,
        risk_free_curve=steep_curve,
        credit_curve=steep_credit_curve
    )
    result_scenario_steep = pricer_scenario_steep.price()

    print(f"\n{'시나리오':^20} {'EB가격':>15} {'채권가치':>15} {'옵션가치':>15}")
    print("-" * 70)
    print(f"{'평탄 곡선 (2.5%)':^20} {result_scenario_flat['cb_price']:>14,.2f} "
          f"{result_scenario_flat['straight_bond_value']:>14,.2f} {result_scenario_flat['option_value']:>14,.2f}")
    print(f"{'현실 곡선':^20} {result_curve['cb_price']:>14,.2f} "
          f"{result_curve['straight_bond_value']:>14,.2f} {result_curve['option_value']:>14,.2f}")
    print(f"{'가파른 곡선':^20} {result_scenario_steep['cb_price']:>14,.2f} "
          f"{result_scenario_steep['straight_bond_value']:>14,.2f} {result_scenario_steep['option_value']:>14,.2f}")
    print("-" * 70)

    print("\n[인사이트]")
    print("• 평탄한 곡선: 모든 만기의 할인율이 동일")
    print("• 현실 곡선: 단기 2.5% → 장기 2.6% (약간 상향)")
    print("• 가파른 곡선: 단기 2.0% → 장기 3.5% (크게 상향)")
    print("\n→ 곡선이 가팔라질수록 (장기 금리 ↑):")
    print("   - 채권 가치 감소 (장기 현금흐름 할인율 증가)")
    print("   - 옵션 가치는 상대적으로 덜 영향 (단기 변동성 지배적)")

    print("\n" + "=" * 90)
    print("분석 완료")
    print("=" * 90)

    print("\n【최종 결론】")
    print(f"✓ 금리 커브를 반영한 EB 가격: {result_curve['cb_price']:,.2f}원")
    print(f"✓ Flat 금리 가격 대비 차이: {eb_diff:+,.2f}원 ({eb_diff_pct:+.2f}%)")
    print(f"✓ 금리 기간 구조는 장기 채권일수록 영향이 큽니다")
    print(f"✓ 종근당 EB(만기 {years_to_maturity:.2f}년)의 경우 영향이 {abs(eb_diff_pct):.2f}% 수준입니다")


if __name__ == "__main__":
    main()
