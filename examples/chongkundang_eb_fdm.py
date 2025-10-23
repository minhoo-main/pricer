"""
종근당 교환사채 FDM 프라이싱
Finite Difference Method (유한차분법) 사용
"""

import sys
sys.path.append('../src')

from fdm_pricer import FDMParameters, FDMConvertibleBondPricer
from convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer
from datetime import datetime
import time


def calculate_years_to_maturity():
    """만기까지 기간 계산"""
    current_date = datetime(2025, 10, 23)
    maturity_date = datetime(2030, 10, 14)
    days_to_maturity = (maturity_date - current_date).days
    years_to_maturity = days_to_maturity / 365.25
    return years_to_maturity


def compare_pricing_methods():
    """이항 트리 vs FDM 비교"""

    # 공시 정보
    total_amount = 61_104_420_000
    exchange_shares = 626_712
    exchange_price = 97_500
    bond_unit = 10_000
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()

    # 시장 파라미터
    stock_price = 80_300
    volatility = 0.30
    risk_free_rate = 0.025
    dividend_yield = 0.01
    credit_spread = 0.01

    print("=" * 80)
    print("종근당 교환사채 프라이싱 방법론 비교")
    print("=" * 80)

    print("\n[기본 정보]")
    print(f"발행사: 종근당")
    print(f"교환가격: {exchange_price:,}원")
    print(f"현재 주가: {stock_price:,}원")
    print(f"액면가: {bond_unit:,}원")
    print(f"만기: {years_to_maturity:.2f}년")

    print("\n[시장 파라미터]")
    print(f"변동성: {volatility:.2%}")
    print(f"무위험이자율: {risk_free_rate:.2%}")
    print(f"신용스프레드: {credit_spread:.2%}")
    print(f"배당수익률: {dividend_yield:.2%}")

    # 1. 이항 트리 모델 (기존)
    print("\n" + "=" * 80)
    print("【방법 1: 이항 트리 모델 (Binomial Tree)】")
    print("=" * 80)

    binomial_params = ConvertibleBondParameters(
        face_value=bond_unit,
        coupon_rate=0.00,
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=stock_price,
        volatility=volatility,
        risk_free_rate=risk_free_rate,
        dividend_yield=dividend_yield,
        credit_spread=credit_spread
    )

    print("\n계산 중 (Steps=100)...")
    start_time = time.time()
    binomial_pricer = ConvertibleBondPricer(binomial_params, steps=100)
    binomial_result = binomial_pricer.price()
    binomial_time = time.time() - start_time

    print(f"\n✓ 계산 완료 (소요 시간: {binomial_time:.3f}초)")
    print(f"\n[프라이싱 결과]")
    print(f"교환사채 가격: {binomial_result['cb_price']:,.2f}원")
    print(f"순수 채권 가치: {binomial_result['straight_bond_value']:,.2f}원")
    print(f"전환 가치: {binomial_result['conversion_value']:,.2f}원")
    print(f"옵션 가치: {binomial_result['option_value']:,.2f}원")
    print(f"전환 프리미엄: {binomial_result['conversion_premium_pct']:.2f}%")

    # 2. FDM - Explicit Method
    print("\n" + "=" * 80)
    print("【방법 2: FDM - Explicit Method (명시적 유한차분법)】")
    print("=" * 80)

    fdm_params = FDMParameters(
        face_value=bond_unit,
        coupon_rate=0.00,
        maturity=years_to_maturity,
        conversion_ratio=conversion_ratio,
        stock_price=stock_price,
        volatility=volatility,
        risk_free_rate=risk_free_rate,
        dividend_yield=dividend_yield,
        credit_spread=credit_spread
    )

    print("\n계산 중 (Stock Grid=200, Time Steps=100)...")
    start_time = time.time()
    fdm_pricer = FDMConvertibleBondPricer(fdm_params,
                                          n_stock_steps=200,
                                          n_time_steps=100)
    fdm_explicit_result = fdm_pricer.price()
    fdm_explicit_time = time.time() - start_time

    print(f"\n✓ 계산 완료 (소요 시간: {fdm_explicit_time:.3f}초)")
    print(f"\n[프라이싱 결과]")
    print(f"교환사채 가격: {fdm_explicit_result['cb_price']:,.2f}원")
    print(f"순수 채권 가치: {fdm_explicit_result['straight_bond_value']:,.2f}원")
    print(f"전환 가치: {fdm_explicit_result['conversion_value']:,.2f}원")
    print(f"옵션 가치: {fdm_explicit_result['option_value']:,.2f}원")
    print(f"전환 프리미엄: {fdm_explicit_result['conversion_premium_pct']:.2f}%")

    # 3. FDM - Crank-Nicolson Method
    print("\n" + "=" * 80)
    print("【방법 3: FDM - Crank-Nicolson Method (크랭크-니콜슨법)】")
    print("=" * 80)

    print("\n계산 중 (Stock Grid=200, Time Steps=100)...")
    start_time = time.time()
    fdm_cn_result = fdm_pricer.price_crank_nicolson()
    fdm_cn_time = time.time() - start_time

    print(f"\n✓ 계산 완료 (소요 시간: {fdm_cn_time:.3f}초)")
    print(f"\n[프라이싱 결과]")
    print(f"교환사채 가격: {fdm_cn_result['cb_price']:,.2f}원")
    print(f"순수 채권 가치: {fdm_cn_result['straight_bond_value']:,.2f}원")
    print(f"전환 가치: {fdm_cn_result['conversion_value']:,.2f}원")
    print(f"옵션 가치: {fdm_cn_result['option_value']:,.2f}원")
    print(f"전환 프리미엄: {fdm_cn_result['conversion_premium_pct']:.2f}%")

    # 비교 요약
    print("\n" + "=" * 80)
    print("방법론 비교 요약")
    print("=" * 80)

    print(f"\n{'방법':^30} {'EB 가격':>15} {'계산시간':>12} {'상대오차':>12}")
    print("-" * 80)

    # Crank-Nicolson을 기준으로 상대 오차 계산
    base_price = fdm_cn_result['cb_price']

    binomial_error = abs(binomial_result['cb_price'] - base_price) / base_price * 100
    explicit_error = abs(fdm_explicit_result['cb_price'] - base_price) / base_price * 100

    print(f"{'이항 트리 (100 steps)':^30} {binomial_result['cb_price']:>15,.2f} "
          f"{binomial_time:>11.3f}초 {binomial_error:>11.3f}%")
    print(f"{'FDM Explicit (200x100)':^30} {fdm_explicit_result['cb_price']:>15,.2f} "
          f"{fdm_explicit_time:>11.3f}초 {explicit_error:>11.3f}%")
    print(f"{'FDM Crank-Nicolson (200x100)':^30} {fdm_cn_result['cb_price']:>15,.2f} "
          f"{fdm_cn_time:>11.3f}초 {'기준':>12}")
    print("-" * 80)

    # 방법론 설명
    print("\n" + "=" * 80)
    print("방법론 설명")
    print("=" * 80)

    print("""
【이항 트리 모델 (Binomial Tree)】
- 장점: 구현이 간단하고 직관적, American-style 옵션에 적합
- 단점: 수렴 속도가 느림, 많은 스텝 필요
- 적용: 일반적인 전환사채 프라이싱

【FDM Explicit Method (명시적 유한차분법)】
- 장점: 구현이 비교적 간단
- 단점: 안정성 조건이 엄격함 (CFL 조건), 시간 스텝 제약
- 적용: 간단한 PDE 문제, 교육용

【FDM Crank-Nicolson Method (크랭크-니콜슨법)】
- 장점: 무조건 안정적(Unconditionally Stable), 2차 정확도
- 단점: 삼중대각 행렬 시스템 해결 필요 (Thomas algorithm)
- 적용: 실무 전환사채 프라이싱, 높은 정확도 요구 시
- ✓ 권장: 가장 정확하고 안정적인 방법
    """)

    return binomial_result, fdm_explicit_result, fdm_cn_result


def detailed_fdm_analysis():
    """FDM 상세 분석"""

    print("\n\n" + "=" * 80)
    print("FDM 상세 분석 (Crank-Nicolson Method)")
    print("=" * 80)

    # 파라미터
    bond_unit = 10_000
    exchange_price = 97_500
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()
    stock_price = 80_300

    fdm_params = FDMParameters(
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

    # 그리드 해상도 테스트
    print("\n[그리드 해상도별 정확도 분석]")
    print(f"\n{'Stock Grid':>15} {'Time Steps':>12} {'EB 가격':>15} {'계산시간':>12}")
    print("-" * 65)

    configs = [
        (100, 50),
        (150, 75),
        (200, 100),
        (250, 125),
        (300, 150),
    ]

    results = []
    for n_stock, n_time in configs:
        start = time.time()
        pricer = FDMConvertibleBondPricer(fdm_params, n_stock_steps=n_stock, n_time_steps=n_time)
        result = pricer.price_crank_nicolson()
        elapsed = time.time() - start

        results.append((n_stock, n_time, result['cb_price'], elapsed))
        print(f"{n_stock:>15} {n_time:>12} {result['cb_price']:>15,.2f} {elapsed:>11.3f}초")

    print("-" * 65)

    # 수렴 분석
    if len(results) > 1:
        print("\n[수렴 분석]")
        print("그리드를 세분화할수록 가격이 수렴합니다:")
        for i in range(1, len(results)):
            prev_price = results[i-1][2]
            curr_price = results[i][2]
            diff = abs(curr_price - prev_price)
            print(f"  ({results[i-1][0]}x{results[i-1][1]}) → ({results[i][0]}x{results[i][1]}): "
                  f"차이 {diff:.2f}원 ({diff/prev_price*100:.3f}%)")

    # Greeks 계산
    print("\n[민감도 분석 - Greeks]")
    print("고해상도 그리드로 Greeks 계산 중...")

    pricer_high_res = FDMConvertibleBondPricer(fdm_params, n_stock_steps=200, n_time_steps=100)
    start = time.time()
    greeks = pricer_high_res.greeks()
    greeks_time = time.time() - start

    print(f"✓ 계산 완료 (소요 시간: {greeks_time:.2f}초)\n")
    print(f"Delta: {greeks['delta']:.6f}")
    print(f"  → 주가 1,000원 상승 시 EB 가격 {greeks['delta'] * 1000:.2f}원 상승")
    print(f"\nGamma: {greeks['gamma']:.8f}")
    print(f"  → Delta의 변화율")
    print(f"\nVega: {greeks['vega']:,.2f}")
    print(f"  → 변동성 1% 상승 시 EB 가격 {greeks['vega']:.2f}원 상승")
    print(f"\nRho: {greeks['rho']:,.2f}")
    print(f"  → 금리 1% 상승 시 EB 가격 {greeks['rho']:.2f}원 변화")
    print(f"\nTheta: {greeks['theta']:,.2f}")
    print(f"  → 1년 경과 시 EB 가격 {greeks['theta']:.2f}원 변화")


def scenario_analysis_fdm():
    """FDM을 이용한 시나리오 분석"""

    print("\n\n" + "=" * 80)
    print("FDM 시나리오 분석 (주가별)")
    print("=" * 80)

    bond_unit = 10_000
    exchange_price = 97_500
    conversion_ratio = bond_unit / exchange_price
    years_to_maturity = calculate_years_to_maturity()

    stock_prices = [60000, 70000, 80300, 90000, 97500, 110000, 120000, 130000]

    print(f"\n{'주가':>12} {'EB가격':>12} {'전환가치':>12} {'옵션가치':>12} {'프리미엄%':>12}")
    print("-" * 72)

    for stock_price in stock_prices:
        params = FDMParameters(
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

        pricer = FDMConvertibleBondPricer(params, n_stock_steps=200, n_time_steps=100)
        result = pricer.price_crank_nicolson()

        print(f"{stock_price:>12,} {result['cb_price']:>12,.2f} {result['conversion_value']:>12,.2f} "
              f"{result['option_value']:>12,.2f} {result['conversion_premium_pct']:>11.2f}%")

    print("-" * 72)


if __name__ == "__main__":
    # 1. 방법론 비교
    binomial_result, fdm_explicit_result, fdm_cn_result = compare_pricing_methods()

    # 2. FDM 상세 분석
    detailed_fdm_analysis()

    # 3. 시나리오 분석
    scenario_analysis_fdm()

    print("\n" + "=" * 80)
    print("분석 완료")
    print("=" * 80)

    print("\n【결론】")
    print("✓ FDM Crank-Nicolson 방법이 가장 정확하고 안정적입니다")
    print("✓ 이항 트리보다 더 세밀한 가격 분포를 계산할 수 있습니다")
    print("✓ 실무에서는 FDM을 사용하여 정확한 프라이싱을 수행합니다")
