"""
전환사채 프라이싱 기본 예제
"""

import sys
sys.path.append('../src')

from convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer


def main():
    print("=" * 60)
    print("전환사채 프라이싱 예제")
    print("=" * 60)

    # 전환사채 파라미터 설정
    params = ConvertibleBondParameters(
        face_value=10000,           # 액면가: 10,000원
        coupon_rate=0.02,           # 표면이자율: 2%
        maturity=3.0,               # 만기: 3년
        conversion_ratio=100,       # 전환비율: 100주
        stock_price=95,             # 현재 주가: 95원
        volatility=0.30,            # 변동성: 30%
        risk_free_rate=0.03,        # 무위험이자율: 3%
        dividend_yield=0.01,        # 배당수익률: 1%
        credit_spread=0.02          # 신용스프레드: 2%
    )

    # 프라이서 생성 (100 스텝)
    pricer = ConvertibleBondPricer(params, steps=100)

    print("\n[입력 파라미터]")
    print(f"액면가: {params.face_value:,.0f}원")
    print(f"표면이자율: {params.coupon_rate:.2%}")
    print(f"만기: {params.maturity:.1f}년")
    print(f"전환비율: {params.conversion_ratio:.0f}주")
    print(f"현재 주가: {params.stock_price:,.0f}원")
    print(f"주가 변동성: {params.volatility:.2%}")
    print(f"무위험이자율: {params.risk_free_rate:.2%}")
    print(f"배당수익률: {params.dividend_yield:.2%}")
    print(f"신용스프레드: {params.credit_spread:.2%}")

    # 가격 계산
    print("\n[가격 계산 중...]")
    result = pricer.price()

    print("\n[프라이싱 결과]")
    print(f"전환사채 가격: {result['cb_price']:,.2f}원")
    print(f"순수 채권 가치: {result['straight_bond_value']:,.2f}원")
    print(f"전환 가치: {result['conversion_value']:,.2f}원")
    print(f"옵션 가치: {result['option_value']:,.2f}원")
    print(f"전환 프리미엄: {result['conversion_premium_pct']:.2f}%")
    print(f"투자 프리미엄: {result['investment_premium_pct']:.2f}%")

    # Greeks 계산
    print("\n[민감도 분석 (Greeks) 계산 중...]")
    greeks = pricer.greeks()

    print("\n[민감도 분석 결과]")
    print(f"Delta (주가 민감도): {greeks['delta']:.4f}")
    print(f"Gamma (Delta 변화율): {greeks['gamma']:.6f}")
    print(f"Vega (변동성 민감도): {greeks['vega']:.2f}")
    print(f"Rho (금리 민감도): {greeks['rho']:.2f}")
    print(f"Theta (시간 민감도): {greeks['theta']:.2f}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
