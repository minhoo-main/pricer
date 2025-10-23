"""
전환사채 프라이싱 고급 예제
콜/풋 옵션이 포함된 전환사채
"""

import sys
sys.path.append('../src')

from convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer
import numpy as np

try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


def scenario_analysis():
    """시나리오 분석 예제"""
    print("=" * 60)
    print("시나리오 분석: 주가 변화에 따른 전환사채 가격")
    print("=" * 60)

    # 기본 파라미터
    base_params = ConvertibleBondParameters(
        face_value=10000,
        coupon_rate=0.02,
        maturity=3.0,
        conversion_ratio=100,
        stock_price=95,
        volatility=0.30,
        risk_free_rate=0.03,
        dividend_yield=0.01,
        credit_spread=0.02,
        call_price=11000,  # 콜옵션: 11,000원
        put_price=9500     # 풋옵션: 9,500원
    )

    # 주가 범위 설정
    stock_prices = np.linspace(50, 150, 21)
    cb_prices = []
    conversion_values = []
    straight_bond_values = []

    print("\n주가에 따른 전환사채 가격 변화:")
    print("-" * 60)
    print(f"{'주가':>8} {'전환사채가격':>12} {'전환가치':>12} {'순수채권':>12}")
    print("-" * 60)

    for stock_price in stock_prices:
        params = ConvertibleBondParameters(**{**base_params.__dict__})
        params.stock_price = stock_price

        pricer = ConvertibleBondPricer(params, steps=50)
        result = pricer.price()

        cb_prices.append(result['cb_price'])
        conversion_values.append(result['conversion_value'])
        straight_bond_values.append(result['straight_bond_value'])

        print(f"{stock_price:>8.0f} {result['cb_price']:>12,.0f} "
              f"{result['conversion_value']:>12,.0f} {result['straight_bond_value']:>12,.0f}")

    print("-" * 60)

    # 그래프 생성 (matplotlib 사용)
    if HAS_MATPLOTLIB:
        try:
            plt.figure(figsize=(12, 6))

            plt.plot(stock_prices, cb_prices, 'b-', linewidth=2, label='전환사채 가격')
            plt.plot(stock_prices, conversion_values, 'g--', linewidth=1.5, label='전환 가치')
            plt.plot(stock_prices, straight_bond_values, 'r--', linewidth=1.5, label='순수 채권 가치')

            plt.xlabel('주가', fontsize=12)
            plt.ylabel('가격', fontsize=12)
            plt.title('주가에 따른 전환사채 가격 변화', fontsize=14, fontweight='bold')
            plt.legend(fontsize=10)
            plt.grid(True, alpha=0.3)
            plt.tight_layout()

            # 그래프 저장
            plt.savefig('../examples/cb_price_analysis.png', dpi=150)
            print("\n그래프가 'examples/cb_price_analysis.png'에 저장되었습니다.")

        except Exception as e:
            print(f"\n그래프 생성 중 오류 발생: {e}")
    else:
        print("\nmatplotlib가 설치되지 않아 그래프를 생성하지 않습니다.")
        print("그래프를 보려면: pip install matplotlib")


def volatility_analysis():
    """변동성 민감도 분석"""
    print("\n" + "=" * 60)
    print("변동성 민감도 분석")
    print("=" * 60)

    base_params = ConvertibleBondParameters(
        face_value=10000,
        coupon_rate=0.02,
        maturity=3.0,
        conversion_ratio=100,
        stock_price=95,
        volatility=0.30,
        risk_free_rate=0.03,
        dividend_yield=0.01,
        credit_spread=0.02
    )

    volatilities = np.linspace(0.10, 0.60, 11)

    print("\n변동성에 따른 전환사채 가격 변화:")
    print("-" * 60)
    print(f"{'변동성':>10} {'전환사채가격':>15} {'옵션가치':>15}")
    print("-" * 60)

    for vol in volatilities:
        params = ConvertibleBondParameters(**{**base_params.__dict__})
        params.volatility = vol

        pricer = ConvertibleBondPricer(params, steps=50)
        result = pricer.price()

        print(f"{vol:>10.2%} {result['cb_price']:>15,.2f} {result['option_value']:>15,.2f}")

    print("-" * 60)


def time_to_maturity_analysis():
    """만기까지 시간에 따른 분석"""
    print("\n" + "=" * 60)
    print("만기까지 시간에 따른 분석")
    print("=" * 60)

    base_params = ConvertibleBondParameters(
        face_value=10000,
        coupon_rate=0.02,
        maturity=3.0,
        conversion_ratio=100,
        stock_price=95,
        volatility=0.30,
        risk_free_rate=0.03,
        dividend_yield=0.01,
        credit_spread=0.02
    )

    maturities = [0.25, 0.5, 1.0, 2.0, 3.0, 5.0]

    print("\n만기에 따른 전환사채 가격 변화:")
    print("-" * 60)
    print(f"{'만기(년)':>10} {'전환사채가격':>15} {'시간가치':>15}")
    print("-" * 60)

    for maturity in maturities:
        params = ConvertibleBondParameters(**{**base_params.__dict__})
        params.maturity = maturity

        pricer = ConvertibleBondPricer(params, steps=50)
        result = pricer.price()

        time_value = result['cb_price'] - result['conversion_value']

        print(f"{maturity:>10.2f} {result['cb_price']:>15,.2f} {time_value:>15,.2f}")

    print("-" * 60)


if __name__ == "__main__":
    scenario_analysis()
    volatility_analysis()
    time_to_maturity_analysis()
    print("\n" + "=" * 60)
