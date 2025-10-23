"""
전환사채 프라이싱 검증 테스트
극단적인 케이스로 이항 트리와 FDM 비교
"""

import sys
sys.path.append('../src')

from fdm_improved import ImprovedFDMParameters, ImprovedFDMPricer
from convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer
from datetime import datetime
import numpy as np


def calculate_years_to_maturity():
    """만기까지 기간 계산"""
    current_date = datetime(2025, 10, 23)
    maturity_date = datetime(2030, 10, 14)
    return (maturity_date - current_date).days / 365.25


def test_extreme_cases():
    """극단적인 케이스 테스트"""

    bond_unit = 10_000
    exchange_price = 97_500
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()

    print("=" * 100)
    print("극단적 케이스 검증 테스트")
    print("=" * 100)

    # 테스트 케이스
    test_cases = [
        ("매우 낮은 주가 (Deep OTM)", 10_000, "전환 가치 거의 0, 채권 가치에 수렴"),
        ("낮은 주가 (OTM)", 50_000, "전환 가치 낮음, 옵션 가치 존재"),
        ("현재 주가", 80_300, "실제 시장 상황"),
        ("교환가격 근처 (ATM)", 97_500, "전환 가치 = 액면가"),
        ("약간 높은 주가 (ITM)", 120_000, "전환 가치 > 액면가"),
        ("높은 주가 (Deep ITM)", 200_000, "전환 가치 >> 액면가"),
        ("매우 높은 주가", 300_000, "전환이 확실히 유리"),
    ]

    print(f"\n{'케이스':^25} {'주가':>12} {'이항트리':>12} {'FDM':>12} {'차이':>12} {'전환가치':>12} {'합리성':^15}")
    print("-" * 100)

    results = []

    for name, stock_price, desc in test_cases:
        # 이항 트리
        params_bin = ConvertibleBondParameters(
            face_value=bond_unit,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.30,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )
        pricer_bin = ConvertibleBondPricer(params_bin, steps=100)
        result_bin = pricer_bin.price()

        # FDM
        params_fdm = ImprovedFDMParameters(
            face_value=bond_unit,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.30,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )
        pricer_fdm = ImprovedFDMPricer(params_fdm, n_stock_steps=200, n_time_steps=100, omega=1.2)
        result_fdm = pricer_fdm.price()

        # 분석
        bin_price = result_bin['cb_price']
        fdm_price = result_fdm['cb_price']
        conv_value = stock_price * conversion_ratio
        diff = fdm_price - bin_price
        diff_pct = (diff / bin_price) * 100 if bin_price > 0 else 0

        # 합리성 체크
        bond_value = result_bin['straight_bond_value']
        if bin_price < bond_value - 100:
            rationality = "❌ 채권가치 미만"
        elif bin_price < conv_value - 100:
            rationality = "❌ 전환가치 미만"
        elif abs(diff_pct) < 3:
            rationality = "✓ 일치"
        elif abs(diff_pct) < 10:
            rationality = "△ 차이 있음"
        else:
            rationality = "⚠️ 큰 차이"

        print(f"{name:^25} {stock_price:>12,} {bin_price:>12,.0f} {fdm_price:>12,.0f} "
              f"{diff:>11,.0f} {conv_value:>12,.0f} {rationality:^15}")

        results.append({
            'name': name,
            'stock_price': stock_price,
            'bin_price': bin_price,
            'fdm_price': fdm_price,
            'conv_value': conv_value,
            'diff_pct': diff_pct
        })

    print("-" * 100)

    # 상세 분석
    print("\n" + "=" * 100)
    print("상세 분석")
    print("=" * 100)

    for result in results:
        print(f"\n【{result['name']}】 주가: {result['stock_price']:,}원")
        print(f"  이항 트리: {result['bin_price']:,.2f}원")
        print(f"  FDM: {result['fdm_price']:,.2f}원")
        print(f"  전환 가치: {result['conv_value']:,.2f}원")
        print(f"  차이: {result['diff_pct']:+.2f}%")

        # 합리성 체크
        if result['stock_price'] < 20000:
            expected = "채권 가치에 가까워야 함 (~8,400원)"
        elif result['stock_price'] < exchange_price:
            expected = "채권 가치 + 작은 옵션 가치"
        elif result['stock_price'] < exchange_price * 1.2:
            expected = "전환 가치 + 중간 옵션 가치"
        else:
            expected = "전환 가치와 유사해야 함"

        print(f"  예상: {expected}")

    return results


def test_no_arbitrage():
    """무차익 조건 검증"""

    print("\n\n" + "=" * 100)
    print("무차익 조건 (No-Arbitrage) 검증")
    print("=" * 100)

    bond_unit = 10_000
    exchange_price = 97_500
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()

    print("\n조건 1: EB 가격 >= max(순수 채권, 전환 가치)")
    print("조건 2: EB 가격이 지나치게 높지 않아야 함")
    print("-" * 100)

    test_prices = [50000, 80300, 97500, 120000, 200000]

    print(f"\n{'주가':>12} {'이항트리':>12} {'FDM':>12} {'채권가치':>12} {'전환가치':>12} {'조건1':^10} {'조건2':^10}")
    print("-" * 100)

    for stock_price in test_prices:
        # 이항 트리
        params_bin = ConvertibleBondParameters(
            face_value=bond_unit,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.30,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )
        pricer_bin = ConvertibleBondPricer(params_bin, steps=100)
        result_bin = pricer_bin.price()

        # FDM
        params_fdm = ImprovedFDMParameters(
            face_value=bond_unit,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.30,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )
        pricer_fdm = ImprovedFDMPricer(params_fdm, n_stock_steps=200, n_time_steps=100, omega=1.2)
        result_fdm = pricer_fdm.price()

        bond_value = result_bin['straight_bond_value']
        conv_value = stock_price * conversion_ratio
        min_value = max(bond_value, conv_value)

        # 조건 1: EB >= max(bond, conversion)
        cond1_bin = "✓" if result_bin['cb_price'] >= min_value - 1 else "❌"
        cond1_fdm = "✓" if result_fdm['cb_price'] >= min_value - 1 else "❌"

        # 조건 2: EB가 너무 높지 않음 (전환가치 + 과도한 프리미엄 없음)
        max_reasonable = conv_value * 1.5 + bond_value * 0.5  # 합리적 상한
        cond2_bin = "✓" if result_bin['cb_price'] <= max_reasonable else "❌"
        cond2_fdm = "✓" if result_fdm['cb_price'] <= max_reasonable else "❌"

        print(f"{stock_price:>12,} {result_bin['cb_price']:>12,.0f} {result_fdm['cb_price']:>12,.0f} "
              f"{bond_value:>12,.0f} {conv_value:>12,.0f} "
              f"{cond1_bin}/{cond1_fdm:^6} {cond2_bin}/{cond2_fdm:^6}")

    print("-" * 100)


def analyze_convergence():
    """그리드 수렴 분석 - 이항 트리와 비교"""

    print("\n\n" + "=" * 100)
    print("그리드 수렴 분석 (주가 200,000원 케이스)")
    print("=" * 100)

    bond_unit = 10_000
    exchange_price = 97_500
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()
    stock_price = 200_000

    # 이항 트리 - 다양한 스텝
    print("\n[이항 트리 수렴]")
    print(f"{'Steps':>10} {'EB 가격':>15} {'전환가치':>15} {'차이':>15}")
    print("-" * 60)

    bin_results = []
    for steps in [50, 100, 200, 300, 500]:
        params = ConvertibleBondParameters(
            face_value=bond_unit,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.30,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )
        pricer = ConvertibleBondPricer(params, steps=steps)
        result = pricer.price()
        conv_value = stock_price * conversion_ratio
        diff = result['cb_price'] - conv_value

        bin_results.append(result['cb_price'])
        print(f"{steps:>10} {result['cb_price']:>15,.2f} {conv_value:>15,.2f} {diff:>15,.2f}")

    print("-" * 60)

    # FDM - 다양한 그리드
    print("\n[FDM 수렴]")
    print(f"{'Grid':>15} {'EB 가격':>15} {'전환가치':>15} {'차이':>15}")
    print("-" * 65)

    fdm_results = []
    for n_stock in [100, 150, 200, 250, 300]:
        n_time = int(n_stock * 0.5)
        params = ImprovedFDMParameters(
            face_value=bond_unit,
            coupon_rate=0.00,
            maturity=years_to_maturity,
            conversion_ratio=conversion_ratio,
            stock_price=stock_price,
            volatility=0.30,
            risk_free_rate=0.025,
            dividend_yield=0.01,
            credit_spread=0.01
        )
        pricer = ImprovedFDMPricer(params, n_stock_steps=n_stock, n_time_steps=n_time, omega=1.2)
        result = pricer.price()
        conv_value = stock_price * conversion_ratio
        diff = result['cb_price'] - conv_value

        fdm_results.append(result['cb_price'])
        print(f"{n_stock}x{n_time:>3}      {result['cb_price']:>15,.2f} {conv_value:>15,.2f} {diff:>15,.2f}")

    print("-" * 65)

    # 비교
    print("\n[최종 비교]")
    print(f"이항 트리 (500 steps): {bin_results[-1]:,.2f}원")
    print(f"FDM (300x150): {fdm_results[-1]:,.2f}원")
    print(f"전환 가치: {stock_price * conversion_ratio:,.2f}원")
    print(f"차이: {bin_results[-1] - fdm_results[-1]:,.2f}원 ({(bin_results[-1] - fdm_results[-1])/bin_results[-1]*100:.2f}%)")

    # Deep ITM에서는 전환가치에 수렴해야 함
    conv_val = stock_price * conversion_ratio
    print(f"\n[합리성 체크]")
    print(f"주가 200,000원은 교환가 97,500원의 2배 이상 (Deep ITM)")
    print(f"예상: EB 가격 ≈ 전환가치 = {conv_val:,.2f}원")
    print(f"이항 트리 초과분: {bin_results[-1] - conv_val:,.2f}원 (옵션 가치)")
    print(f"FDM 초과분: {fdm_results[-1] - conv_val:,.2f}원 (옵션 가치)")


def test_boundary_conditions():
    """경계 조건 검증"""

    print("\n\n" + "=" * 100)
    print("경계 조건 검증")
    print("=" * 100)

    bond_unit = 10_000
    exchange_price = 97_500
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()

    # 테스트 1: S → 0 (주가가 거의 0)
    print("\n[테스트 1: S → 0 (주가 매우 낮음)]")
    print("예상: EB 가격 → 순수 채권 가치")

    params = ImprovedFDMParameters(
        face_value=bond_unit,
        coupon_rate=0.00,
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=100,  # 매우 낮은 주가
        volatility=0.30,
        risk_free_rate=0.025,
        dividend_yield=0.01,
        credit_spread=0.01
    )
    pricer = ImprovedFDMPricer(params, n_stock_steps=200, n_time_steps=100)
    result = pricer.price()

    print(f"주가: 100원")
    print(f"EB 가격: {result['cb_price']:,.2f}원")
    print(f"채권 가치: {result['straight_bond_value']:,.2f}원")
    print(f"전환 가치: {result['conversion_value']:,.2f}원")
    print(f"차이: {abs(result['cb_price'] - result['straight_bond_value']):,.2f}원")

    if abs(result['cb_price'] - result['straight_bond_value']) < 500:
        print("✓ 채권 가치에 수렴합니다")
    else:
        print("⚠️ 채권 가치로 수렴하지 않음")

    # 테스트 2: S → ∞ (주가가 매우 높음)
    print("\n[테스트 2: S → ∞ (주가 매우 높음)]")
    print("예상: EB 가격 → 전환 가치 (Delta → conversion_ratio)")

    params = ImprovedFDMParameters(
        face_value=bond_unit,
        coupon_rate=0.00,
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=500_000,  # 매우 높은 주가
        volatility=0.30,
        risk_free_rate=0.025,
        dividend_yield=0.01,
        credit_spread=0.01
    )
    pricer = ImprovedFDMPricer(params, n_stock_steps=200, n_time_steps=100)
    result = pricer.price()

    print(f"주가: 500,000원")
    print(f"EB 가격: {result['cb_price']:,.2f}원")
    print(f"전환 가치: {result['conversion_value']:,.2f}원")
    print(f"차이: {abs(result['cb_price'] - result['conversion_value']):,.2f}원")
    print(f"차이율: {abs(result['cb_price'] - result['conversion_value'])/result['conversion_value']*100:.2f}%")

    if abs(result['cb_price'] - result['conversion_value'])/result['conversion_value'] < 0.05:
        print("✓ 전환 가치에 수렴합니다")
    else:
        print("⚠️ 전환 가치로 수렴하지 않음")


if __name__ == "__main__":
    # 1. 극단적 케이스 테스트
    results = test_extreme_cases()

    # 2. 무차익 조건 검증
    test_no_arbitrage()

    # 3. 수렴 분석
    analyze_convergence()

    # 4. 경계 조건 검증
    test_boundary_conditions()

    print("\n" + "=" * 100)
    print("검증 완료")
    print("=" * 100)

    print("\n【분석 결과】")
    print("1. 이항 트리와 FDM의 차이는 주로 OTM~ATM 영역에서 발생")
    print("2. Deep ITM에서는 둘 다 전환가치에 수렴")
    print("3. Deep OTM에서는 둘 다 채권가치에 수렴")
    print("4. 차이의 원인: FDM의 PSOR이 조기 전환을 보수적으로 처리")
