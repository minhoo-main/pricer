"""
FDM (Finite Difference Method) 기반 전환사채/교환사채 프라이서

유한차분법을 사용하여 PDE를 풀어 전환사채 가격을 계산합니다.
이항 트리 대비 더 정확하고 효율적인 계산이 가능합니다.
"""

import numpy as np
from typing import Optional, Dict
from dataclasses import dataclass


@dataclass
class FDMParameters:
    """FDM 프라이싱 파라미터"""
    face_value: float           # 액면가
    coupon_rate: float          # 표면이자율 (연율)
    maturity: float             # 만기 (년)
    conversion_ratio: float     # 전환비율
    stock_price: float          # 현재 주가
    volatility: float           # 주가 변동성
    risk_free_rate: float       # 무위험 이자율
    dividend_yield: float = 0.0 # 배당수익률
    call_price: Optional[float] = None    # 콜옵션 행사가격
    put_price: Optional[float] = None     # 풋옵션 행사가격
    credit_spread: float = 0.0  # 신용 스프레드


class FDMConvertibleBondPricer:
    """FDM 기반 전환사채 프라이서"""

    def __init__(self, params: FDMParameters,
                 n_stock_steps: int = 200,
                 n_time_steps: int = 100):
        """
        Args:
            params: FDM 프라이싱 파라미터
            n_stock_steps: 주가 그리드 수
            n_time_steps: 시간 그리드 수
        """
        self.params = params
        self.n_stock_steps = n_stock_steps
        self.n_time_steps = n_time_steps

        # 시간 간격
        self.dt = params.maturity / n_time_steps

        # 주가 그리드 설정
        self._setup_stock_grid()

    def _setup_stock_grid(self):
        """주가 그리드 설정"""
        S0 = self.params.stock_price
        sigma = self.params.volatility
        T = self.params.maturity

        # 주가 범위: 0부터 S0의 4배까지
        # 로그 스케일로 그리드 생성하여 작은 주가에서 더 조밀하게
        S_max = S0 * 4.0
        S_min = 0.01

        # 균등 그리드 사용 (Explicit Method에 적합)
        self.S_grid = np.linspace(S_min, S_max, self.n_stock_steps)
        self.dS = self.S_grid[1] - self.S_grid[0]

    def price(self) -> Dict[str, float]:
        """
        FDM을 사용한 전환사채 가격 계산 (Explicit Method)

        Returns:
            가격 정보를 담은 딕셔너리
        """
        N = self.n_stock_steps
        M = self.n_time_steps

        S = self.S_grid
        dt = self.dt
        dS = self.dS

        r = self.params.risk_free_rate
        q = self.params.dividend_yield
        sigma = self.params.volatility
        discount_rate = r + self.params.credit_spread

        # 가격 그리드 초기화
        V = np.zeros((N, M + 1))

        # 만기 시점 조건 (Boundary Condition at maturity)
        conversion_values = S * self.params.conversion_ratio
        redemption_value = self.params.face_value
        V[:, M] = np.maximum(conversion_values, redemption_value)

        # 쿠폰 지급
        coupon_payment = self.params.face_value * self.params.coupon_rate * dt

        # Explicit Finite Difference Method (후진 시간 반복)
        for j in range(M - 1, -1, -1):
            # 내부 그리드 포인트에 대한 PDE 계산
            for i in range(1, N - 1):
                # 계수 계산
                drift = (r - q) * S[i]
                diffusion = 0.5 * sigma**2 * S[i]**2

                # 유한차분 근사
                # dV/dS (central difference)
                dV_dS = (V[i + 1, j + 1] - V[i - 1, j + 1]) / (2 * dS)

                # d2V/dS2 (second order central difference)
                d2V_dS2 = (V[i + 1, j + 1] - 2 * V[i, j + 1] + V[i - 1, j + 1]) / (dS**2)

                # PDE: dV/dt + drift * dV/dS + diffusion * d2V/dS2 - r*V = 0
                # 후진 차분: (V[i,j] - V[i,j+1])/dt = -drift*dV_dS - diffusion*d2V_dS2 + r*V[i,j+1]
                V[i, j] = V[i, j + 1] + dt * (
                    drift * dV_dS +
                    diffusion * d2V_dS2 -
                    discount_rate * V[i, j + 1]
                )

                # 쿠폰 지급 추가
                V[i, j] += coupon_payment

                # 전환 옵션: 보유자가 언제든 전환 가능
                conversion_value = S[i] * self.params.conversion_ratio
                V[i, j] = max(V[i, j], conversion_value)

                # 콜옵션 (발행자 조기상환)
                if self.params.call_price is not None:
                    V[i, j] = min(V[i, j], self.params.call_price)

                # 풋옵션 (보유자 조기상환청구)
                if self.params.put_price is not None:
                    V[i, j] = max(V[i, j], self.params.put_price)

            # 경계 조건 (Boundary Conditions)
            # S = 0: CB는 순수 채권과 유사
            V[0, j] = self.params.face_value * np.exp(-discount_rate * (M - j) * dt)

            # S = S_max: CB는 주식처럼 행동 (Delta = conversion_ratio)
            V[N - 1, j] = S[N - 1] * self.params.conversion_ratio

        # 현재 주가에서의 가치 보간
        cb_price = np.interp(self.params.stock_price, S, V[:, 0])

        # 추가 분석 지표 계산
        straight_bond_value = self._calculate_straight_bond_value()
        conversion_value = self.params.stock_price * self.params.conversion_ratio
        conversion_premium = (cb_price - conversion_value) / conversion_value * 100 if conversion_value > 0 else 0
        investment_premium = (cb_price - straight_bond_value) / straight_bond_value * 100 if straight_bond_value > 0 else 0

        return {
            'cb_price': cb_price,
            'straight_bond_value': straight_bond_value,
            'conversion_value': conversion_value,
            'conversion_premium_pct': conversion_premium,
            'investment_premium_pct': investment_premium,
            'option_value': cb_price - straight_bond_value,
            'price_grid': V,
            'stock_grid': S
        }

    def price_crank_nicolson(self) -> Dict[str, float]:
        """
        Crank-Nicolson 방법을 사용한 전환사채 가격 계산 (더 안정적)

        Returns:
            가격 정보를 담은 딕셔너리
        """
        N = self.n_stock_steps
        M = self.n_time_steps

        S = self.S_grid
        dt = self.dt
        dS = self.dS

        r = self.params.risk_free_rate
        q = self.params.dividend_yield
        sigma = self.params.volatility
        discount_rate = r + self.params.credit_spread

        # 가격 그리드 초기화
        V = np.zeros((N, M + 1))

        # 만기 시점 조건
        conversion_values = S * self.params.conversion_ratio
        redemption_value = self.params.face_value
        V[:, M] = np.maximum(conversion_values, redemption_value)

        # 쿠폰 지급
        coupon_payment = self.params.face_value * self.params.coupon_rate * dt

        # 계수 행렬 구성
        alpha = np.zeros(N)
        beta = np.zeros(N)
        gamma = np.zeros(N)

        for i in range(1, N - 1):
            drift = (r - q) * S[i]
            diffusion = 0.5 * sigma**2 * S[i]**2

            alpha[i] = 0.25 * dt * (diffusion / dS**2 - drift / (2 * dS))
            beta[i] = -0.5 * dt * (2 * diffusion / dS**2 + discount_rate)
            gamma[i] = 0.25 * dt * (diffusion / dS**2 + drift / (2 * dS))

        # 시간 반복
        for j in range(M - 1, -1, -1):
            # Thomas algorithm을 위한 RHS 구성
            rhs = np.zeros(N)

            for i in range(1, N - 1):
                rhs[i] = -alpha[i] * V[i - 1, j + 1] + \
                         (1 + beta[i]) * V[i, j + 1] - \
                         gamma[i] * V[i + 1, j + 1] + \
                         coupon_payment

            # 경계 조건 적용
            rhs[1] -= alpha[1] * V[0, j]
            rhs[N - 2] -= gamma[N - 2] * V[N - 1, j]

            # Thomas algorithm (삼중대각 행렬 해법)
            V_new = self._thomas_algorithm(alpha[1:N-1],
                                          1 - beta[1:N-1],
                                          gamma[1:N-1],
                                          rhs[1:N-1])

            V[1:N-1, j] = V_new

            # 전환 옵션 적용
            for i in range(1, N - 1):
                conversion_value = S[i] * self.params.conversion_ratio
                V[i, j] = max(V[i, j], conversion_value)

                # 콜옵션
                if self.params.call_price is not None:
                    V[i, j] = min(V[i, j], self.params.call_price)

                # 풋옵션
                if self.params.put_price is not None:
                    V[i, j] = max(V[i, j], self.params.put_price)

            # 경계 조건
            V[0, j] = self.params.face_value * np.exp(-discount_rate * (M - j) * dt)
            V[N - 1, j] = S[N - 1] * self.params.conversion_ratio

        # 현재 주가에서의 가치 보간
        cb_price = np.interp(self.params.stock_price, S, V[:, 0])

        # 추가 분석 지표
        straight_bond_value = self._calculate_straight_bond_value()
        conversion_value = self.params.stock_price * self.params.conversion_ratio
        conversion_premium = (cb_price - conversion_value) / conversion_value * 100 if conversion_value > 0 else 0
        investment_premium = (cb_price - straight_bond_value) / straight_bond_value * 100 if straight_bond_value > 0 else 0

        return {
            'cb_price': cb_price,
            'straight_bond_value': straight_bond_value,
            'conversion_value': conversion_value,
            'conversion_premium_pct': conversion_premium,
            'investment_premium_pct': investment_premium,
            'option_value': cb_price - straight_bond_value,
            'price_grid': V,
            'stock_grid': S
        }

    def _thomas_algorithm(self, a, b, c, d):
        """
        Thomas algorithm for tridiagonal matrix system

        Args:
            a: lower diagonal (length n-1)
            b: main diagonal (length n)
            c: upper diagonal (length n-1)
            d: right hand side (length n)

        Returns:
            Solution vector x
        """
        n = len(d)
        c_prime = np.zeros(n - 1)
        d_prime = np.zeros(n)
        x = np.zeros(n)

        # Forward sweep
        c_prime[0] = c[0] / b[0]
        d_prime[0] = d[0] / b[0]

        for i in range(1, n - 1):
            m = b[i] - a[i - 1] * c_prime[i - 1]
            c_prime[i] = c[i] / m
            d_prime[i] = (d[i] - a[i - 1] * d_prime[i - 1]) / m

        d_prime[n - 1] = (d[n - 1] - a[n - 2] * d_prime[n - 2]) / \
                         (b[n - 1] - a[n - 2] * c_prime[n - 2])

        # Back substitution
        x[n - 1] = d_prime[n - 1]
        for i in range(n - 2, -1, -1):
            x[i] = d_prime[i] - c_prime[i] * x[i + 1]

        return x

    def _calculate_straight_bond_value(self) -> float:
        """일반 채권 가치 계산"""
        discount_rate = self.params.risk_free_rate + self.params.credit_spread
        coupon_payment = self.params.face_value * self.params.coupon_rate
        periods = int(self.params.maturity)

        if periods == 0:
            periods = 1

        pv_coupons = sum([
            coupon_payment / ((1 + discount_rate) ** t)
            for t in range(1, periods + 1)
        ])

        pv_principal = self.params.face_value / ((1 + discount_rate) ** self.params.maturity)

        return pv_coupons + pv_principal

    def greeks(self) -> Dict[str, float]:
        """민감도 분석 (Greeks)"""
        base_price = self.price_crank_nicolson()['cb_price']

        # Delta
        delta_shift = self.params.stock_price * 0.01
        params_up = FDMParameters(**{**self.params.__dict__})
        params_up.stock_price += delta_shift
        pricer_up = FDMConvertibleBondPricer(params_up, self.n_stock_steps, self.n_time_steps)
        price_up = pricer_up.price_crank_nicolson()['cb_price']
        delta = (price_up - base_price) / delta_shift

        # Gamma
        params_down = FDMParameters(**{**self.params.__dict__})
        params_down.stock_price -= delta_shift
        pricer_down = FDMConvertibleBondPricer(params_down, self.n_stock_steps, self.n_time_steps)
        price_down = pricer_down.price_crank_nicolson()['cb_price']
        gamma = (price_up - 2 * base_price + price_down) / (delta_shift ** 2)

        # Vega
        vega_shift = 0.01
        params_vega = FDMParameters(**{**self.params.__dict__})
        params_vega.volatility += vega_shift
        pricer_vega = FDMConvertibleBondPricer(params_vega, self.n_stock_steps, self.n_time_steps)
        price_vega = pricer_vega.price_crank_nicolson()['cb_price']
        vega = (price_vega - base_price) / vega_shift

        # Rho
        rho_shift = 0.01
        params_rho = FDMParameters(**{**self.params.__dict__})
        params_rho.risk_free_rate += rho_shift
        pricer_rho = FDMConvertibleBondPricer(params_rho, self.n_stock_steps, self.n_time_steps)
        price_rho = pricer_rho.price_crank_nicolson()['cb_price']
        rho = (price_rho - base_price) / rho_shift

        # Theta
        theta_shift = 1/365
        params_theta = FDMParameters(**{**self.params.__dict__})
        params_theta.maturity -= theta_shift
        if params_theta.maturity > 0:
            pricer_theta = FDMConvertibleBondPricer(params_theta, self.n_stock_steps, self.n_time_steps)
            price_theta = pricer_theta.price_crank_nicolson()['cb_price']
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
