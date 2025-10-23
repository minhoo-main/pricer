"""
전환사채(Convertible Bond) 프라이싱 모듈

이 모듈은 이항 트리 모델(Binomial Tree Model)을 사용하여
전환사채의 가치를 평가합니다.
"""

import numpy as np
from typing import Optional, Dict, TYPE_CHECKING
from dataclasses import dataclass

if TYPE_CHECKING:
    from term_structure import TermStructure


@dataclass
class ConvertibleBondParameters:
    """전환사채 파라미터"""
    face_value: float           # 액면가
    coupon_rate: float          # 표면이자율 (연율)
    maturity: float             # 만기 (년)
    conversion_ratio: float     # 전환비율 (주식수/사채액면가)
    stock_price: float          # 현재 주가
    volatility: float           # 주가 변동성
    risk_free_rate: float       # 무위험 이자율
    dividend_yield: float = 0.0 # 배당수익률
    call_price: Optional[float] = None    # 콜옵션 행사가격
    put_price: Optional[float] = None     # 풋옵션 행사가격
    credit_spread: float = 0.0  # 신용 스프레드


class ConvertibleBondPricer:
    """전환사채 프라이서"""

    def __init__(self, params: ConvertibleBondParameters, steps: int = 100,
                 risk_free_curve: Optional['TermStructure'] = None,
                 credit_curve: Optional['TermStructure'] = None):
        """
        Args:
            params: 전환사채 파라미터
            steps: 이항 트리 스텝 수
            risk_free_curve: 무위험 금리 곡선 (옵션 없으면 params.risk_free_rate 사용)
            credit_curve: 신용 리스크 포함 금리 곡선 (옵션 없으면 risk_free_curve + credit_spread)
        """
        self.params = params
        self.steps = steps
        self.dt = params.maturity / steps
        self.risk_free_curve = risk_free_curve
        self.credit_curve = credit_curve

    def price(self) -> Dict[str, float]:
        """
        전환사채 가격 계산

        Returns:
            가격 정보를 담은 딕셔너리
        """
        # 이항 트리 파라미터 계산
        u = np.exp(self.params.volatility * np.sqrt(self.dt))  # 상승 팩터
        d = 1 / u  # 하락 팩터

        # 무위험 확률 (금리 커브 사용 시 평균 금리 사용)
        if self.risk_free_curve:
            avg_rf_rate = self.risk_free_curve.zero_rate(self.params.maturity / 2)
        else:
            avg_rf_rate = self.params.risk_free_rate

        r_adj = avg_rf_rate - self.params.dividend_yield
        p = (np.exp(r_adj * self.dt) - d) / (u - d)

        # 주가 트리 생성
        stock_tree = self._build_stock_tree(u, d)

        # 만기 시점의 전환사채 가치 계산
        bond_values = self._get_terminal_values(stock_tree[:, -1])

        # 후진 귀납법으로 현재 가치 계산
        for i in range(self.steps - 1, -1, -1):
            # 쿠폰 지급
            coupon = self.params.face_value * self.params.coupon_rate * self.dt

            # 현재 시점까지의 시간
            time_to_node = (self.steps - i) * self.dt
            time_to_next = (self.steps - i - 1) * self.dt

            # 할인율 (금리 커브 사용)
            if self.credit_curve:
                discount_rate = self.credit_curve.zero_rate(time_to_node)
            elif self.risk_free_curve:
                discount_rate = self.risk_free_curve.zero_rate(time_to_node) + self.params.credit_spread
            else:
                discount_rate = self.params.risk_free_rate + self.params.credit_spread

            discount_factor = np.exp(-discount_rate * self.dt)

            # 계속 보유 가치
            hold_value = discount_factor * (p * bond_values[:-1] + (1 - p) * bond_values[1:]) + coupon

            # 전환 가치
            conversion_value = stock_tree[:i+1, i] * self.params.conversion_ratio

            # 최적 전환 결정
            bond_values = np.maximum(hold_value, conversion_value)

            # 콜옵션 조건 (조기상환)
            if self.params.call_price is not None:
                bond_values = np.minimum(bond_values, self.params.call_price)

            # 풋옵션 조건 (조기상환청구)
            if self.params.put_price is not None:
                bond_values = np.maximum(bond_values, self.params.put_price)

        cb_price = bond_values[0]

        # 추가 분석 지표 계산
        straight_bond_value = self._calculate_straight_bond_value()
        conversion_value = self.params.stock_price * self.params.conversion_ratio
        conversion_premium = (cb_price - conversion_value) / conversion_value * 100
        investment_premium = (cb_price - straight_bond_value) / straight_bond_value * 100

        return {
            'cb_price': cb_price,
            'straight_bond_value': straight_bond_value,
            'conversion_value': conversion_value,
            'conversion_premium_pct': conversion_premium,
            'investment_premium_pct': investment_premium,
            'option_value': cb_price - straight_bond_value
        }

    def _build_stock_tree(self, u: float, d: float) -> np.ndarray:
        """주가 이항 트리 생성"""
        tree = np.zeros((self.steps + 1, self.steps + 1))

        for i in range(self.steps + 1):
            for j in range(i + 1):
                tree[j, i] = self.params.stock_price * (u ** (i - j)) * (d ** j)

        return tree

    def _get_terminal_values(self, terminal_stock_prices: np.ndarray) -> np.ndarray:
        """만기 시점의 전환사채 가치"""
        # 만기 시 액면가 상환 vs 전환 가치
        conversion_values = terminal_stock_prices * self.params.conversion_ratio
        redemption_value = self.params.face_value

        return np.maximum(conversion_values, redemption_value)

    def _calculate_straight_bond_value(self) -> float:
        """일반 채권 가치 계산 (전환권 없는 순수 채권)"""
        coupon_payment = self.params.face_value * self.params.coupon_rate
        periods = int(self.params.maturity)

        if periods == 0:
            periods = 1

        # 금리 커브 사용
        if self.credit_curve:
            # 각 쿠폰 지급일의 할인율 사용
            pv_coupons = sum([
                coupon_payment * self.credit_curve.discount_factor(t)
                for t in range(1, periods + 1)
            ])
            pv_principal = self.params.face_value * self.credit_curve.discount_factor(self.params.maturity)

        elif self.risk_free_curve:
            # 무위험 금리 커브 + 신용 스프레드
            pv_coupons = 0
            for t in range(1, periods + 1):
                r = self.risk_free_curve.zero_rate(t) + self.params.credit_spread
                pv_coupons += coupon_payment * np.exp(-r * t)

            r_mat = self.risk_free_curve.zero_rate(self.params.maturity) + self.params.credit_spread
            pv_principal = self.params.face_value * np.exp(-r_mat * self.params.maturity)

        else:
            # Flat 금리 사용 (기존 방식)
            discount_rate = self.params.risk_free_rate + self.params.credit_spread
            pv_coupons = sum([
                coupon_payment / ((1 + discount_rate) ** t)
                for t in range(1, periods + 1)
            ])
            pv_principal = self.params.face_value / ((1 + discount_rate) ** self.params.maturity)

        return pv_coupons + pv_principal

    def greeks(self) -> Dict[str, float]:
        """민감도 분석 (Greeks)"""
        base_price = self.price()['cb_price']

        # Delta: 주가 변화에 대한 민감도
        delta_shift = self.params.stock_price * 0.01
        params_up = ConvertibleBondParameters(**{**self.params.__dict__})
        params_up.stock_price += delta_shift
        pricer_up = ConvertibleBondPricer(params_up, self.steps)
        price_up = pricer_up.price()['cb_price']
        delta = (price_up - base_price) / delta_shift

        # Gamma: Delta 변화율
        params_down = ConvertibleBondParameters(**{**self.params.__dict__})
        params_down.stock_price -= delta_shift
        pricer_down = ConvertibleBondPricer(params_down, self.steps)
        price_down = pricer_down.price()['cb_price']
        gamma = (price_up - 2 * base_price + price_down) / (delta_shift ** 2)

        # Vega: 변동성에 대한 민감도
        vega_shift = 0.01
        params_vega = ConvertibleBondParameters(**{**self.params.__dict__})
        params_vega.volatility += vega_shift
        pricer_vega = ConvertibleBondPricer(params_vega, self.steps)
        price_vega = pricer_vega.price()['cb_price']
        vega = (price_vega - base_price) / vega_shift

        # Rho: 금리에 대한 민감도
        rho_shift = 0.01
        params_rho = ConvertibleBondParameters(**{**self.params.__dict__})
        params_rho.risk_free_rate += rho_shift
        pricer_rho = ConvertibleBondPricer(params_rho, self.steps)
        price_rho = pricer_rho.price()['cb_price']
        rho = (price_rho - base_price) / rho_shift

        # Theta: 시간에 대한 민감도
        theta_shift = 1/365  # 1일
        params_theta = ConvertibleBondParameters(**{**self.params.__dict__})
        params_theta.maturity -= theta_shift
        if params_theta.maturity > 0:
            pricer_theta = ConvertibleBondPricer(params_theta, self.steps)
            price_theta = pricer_theta.price()['cb_price']
            theta = (price_theta - base_price) / theta_shift
        else:
            theta = 0.0

        return {
            'delta': delta,
            'gamma': gamma,
            'vega': vega,
            'rho': rho,
            'theta': theta
        }
