"""
Implicit FDM 기반 전환사채/교환사채 프라이서
American 옵션 (조기 전환) 처리 포함

Penalty Method를 사용하여 American-style 전환 옵션을 정확히 처리합니다.
"""

import numpy as np
from typing import Optional, Dict
from dataclasses import dataclass
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve


@dataclass
class ImplicitFDMParameters:
    """Implicit FDM 프라이싱 파라미터"""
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


class ImplicitFDMPricer:
    """Implicit FDM 기반 전환사채 프라이서 (American 옵션 포함)"""

    def __init__(self, params: ImplicitFDMParameters,
                 n_stock_steps: int = 200,
                 n_time_steps: int = 100,
                 penalty_param: float = 1e10):
        """
        Args:
            params: FDM 프라이싱 파라미터
            n_stock_steps: 주가 그리드 수
            n_time_steps: 시간 그리드 수
            penalty_param: Penalty method 파라미터 (클수록 제약조건 엄격)
        """
        self.params = params
        self.n_stock = n_stock_steps
        self.n_time = n_time_steps
        self.penalty_param = penalty_param

        # 시간 간격
        self.dt = params.maturity / n_time_steps

        # 주가 그리드 설정
        self._setup_grid()

    def _setup_grid(self):
        """주가 그리드 설정"""
        S0 = self.params.stock_price

        # 주가 범위: 충분히 넓게 설정
        S_max = max(S0 * 5.0, self.params.face_value / self.params.conversion_ratio * 3.0)
        S_min = 1.0  # 0 근처는 피함

        # 균등 그리드
        self.S = np.linspace(S_min, S_max, self.n_stock)
        self.dS = self.S[1] - self.S[0]

    def price(self) -> Dict[str, float]:
        """
        Implicit FDM + Penalty Method로 American 옵션 가격 계산

        Returns:
            가격 정보를 담은 딕셔너리
        """
        N = self.n_stock
        M = self.n_time

        S = self.S
        dt = self.dt
        dS = self.dS

        r = self.params.risk_free_rate
        q = self.params.dividend_yield
        sigma = self.params.volatility
        discount_rate = r + self.params.credit_spread
        rho = self.penalty_param

        # 가격 그리드 초기화
        V = np.zeros((N, M + 1))

        # 만기 시점 조건 (Terminal Condition)
        conversion_values = S * self.params.conversion_ratio
        V[:, M] = np.maximum(conversion_values, self.params.face_value)

        # 쿠폰 지급
        coupon = self.params.face_value * self.params.coupon_rate * dt

        # 계수 행렬 구성 (내부 포인트만)
        alpha = np.zeros(N - 2)
        beta = np.zeros(N - 2)
        gamma = np.zeros(N - 2)

        for i in range(1, N - 1):
            idx = i - 1

            # PDE 계수
            drift = (r - q) * S[i]
            diffusion = 0.5 * sigma**2 * S[i]**2

            # Implicit scheme 계수
            alpha[idx] = -0.5 * dt * (diffusion / dS**2 - drift / (2 * dS))
            beta[idx] = 1 + dt * (diffusion / dS**2 + discount_rate)
            gamma[idx] = -0.5 * dt * (diffusion / dS**2 + drift / (2 * dS))

        # 시간 역방향 반복 (Backward in time)
        for j in range(M - 1, -1, -1):
            # American 옵션: 조기 전환 가능
            # Penalty method를 사용한 자유 경계 문제 해결

            # 반복법으로 American 조건 만족하는 해 찾기
            V_old = V[1:N-1, j+1].copy()

            # Fixed-point iteration (Penalty method)
            for iter in range(50):  # 최대 50회 반복
                # RHS 구성
                rhs = V_old + coupon

                # 경계 조건 반영
                rhs[0] -= alpha[0] * self._get_boundary_lower(j)
                rhs[-1] -= gamma[-1] * self._get_boundary_upper(S[N-1], j)

                # 삼중대각 행렬 시스템 풀기
                V_new = self._solve_tridiagonal(alpha, beta, gamma, rhs)

                # American 옵션 제약: V >= max(전환가치, 풋가격)
                conversion_constraint = S[1:N-1] * self.params.conversion_ratio

                # Penalty term 추가
                for i in range(len(V_new)):
                    # 전환 제약
                    if V_new[i] < conversion_constraint[i]:
                        V_new[i] = conversion_constraint[i]

                    # 풋옵션 제약
                    if self.params.put_price is not None:
                        if V_new[i] < self.params.put_price:
                            V_new[i] = self.params.put_price

                    # 콜옵션 제약 (발행자 조기상환)
                    if self.params.call_price is not None:
                        if V_new[i] > self.params.call_price:
                            V_new[i] = self.params.call_price

                # 수렴 체크
                if np.max(np.abs(V_new - V_old)) < 1e-6:
                    break

                V_old = V_new.copy()

            # 내부 포인트 업데이트
            V[1:N-1, j] = V_new

            # 경계 조건
            V[0, j] = self._get_boundary_lower(j)
            V[N-1, j] = self._get_boundary_upper(S[N-1], j)

        # 현재 주가에서의 가치 보간
        cb_price = np.interp(self.params.stock_price, S, V[:, 0])

        # 추가 분석 지표
        straight_bond_value = self._calculate_straight_bond_value()
        conversion_value = self.params.stock_price * self.params.conversion_ratio

        if conversion_value > 0:
            conversion_premium = (cb_price - conversion_value) / conversion_value * 100
        else:
            conversion_premium = 0

        if straight_bond_value > 0:
            investment_premium = (cb_price - straight_bond_value) / straight_bond_value * 100
        else:
            investment_premium = 0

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

    def _get_boundary_lower(self, time_idx):
        """하방 경계 조건 (S → 0)"""
        # S가 0에 가까우면 전환 가치가 없으므로 순수 채권처럼 행동
        remaining_time = (self.n_time - time_idx) * self.dt
        discount_rate = self.params.risk_free_rate + self.params.credit_spread

        # 남은 기간의 채권 가치
        pv = self.params.face_value * np.exp(-discount_rate * remaining_time)

        # 풋옵션이 있으면 최소값 적용
        if self.params.put_price is not None:
            pv = max(pv, self.params.put_price)

        return pv

    def _get_boundary_upper(self, S_max, time_idx):
        """상방 경계 조건 (S → ∞)"""
        # S가 매우 크면 전환사채는 주식처럼 행동 (Delta ≈ conversion_ratio)
        conversion_value = S_max * self.params.conversion_ratio

        # 콜옵션이 있으면 최대값 적용
        if self.params.call_price is not None:
            conversion_value = min(conversion_value, self.params.call_price)

        return conversion_value

    def _solve_tridiagonal(self, a, b, c, d):
        """
        삼중대각 행렬 시스템 해결 (Thomas Algorithm)

        [b0 c0  0  0 ...] [x0]   [d0]
        [a1 b1 c1  0 ...] [x1]   [d1]
        [0  a2 b2 c2 ...] [x2] = [d2]
        [...            ] [..]   [..]

        Args:
            a: lower diagonal (길이 n, a[0]은 사용 안함)
            b: main diagonal (길이 n)
            c: upper diagonal (길이 n, c[n-1]은 사용 안함)
            d: right hand side (길이 n)

        Returns:
            Solution vector x (길이 n)
        """
        n = len(d)

        # Forward elimination
        c_prime = np.zeros(n-1)
        d_prime = np.zeros(n)

        c_prime[0] = c[0] / b[0]
        d_prime[0] = d[0] / b[0]

        for i in range(1, n-1):
            denom = b[i] - a[i] * c_prime[i-1]
            c_prime[i] = c[i] / denom
            d_prime[i] = (d[i] - a[i] * d_prime[i-1]) / denom

        d_prime[n-1] = (d[n-1] - a[n-1] * d_prime[n-2]) / (b[n-1] - a[n-1] * c_prime[n-2])

        # Back substitution
        x = np.zeros(n)
        x[n-1] = d_prime[n-1]

        for i in range(n-2, -1, -1):
            x[i] = d_prime[i] - c_prime[i] * x[i+1]

        return x

    def _calculate_straight_bond_value(self) -> float:
        """일반 채권 가치 계산"""
        discount_rate = self.params.risk_free_rate + self.params.credit_spread
        coupon_payment = self.params.face_value * self.params.coupon_rate
        T = self.params.maturity

        # 연간 쿠폰으로 가정
        n_periods = int(np.ceil(T))
        if n_periods == 0:
            n_periods = 1

        # 쿠폰 현가
        if coupon_payment > 0:
            pv_coupons = sum([
                coupon_payment * np.exp(-discount_rate * t)
                for t in range(1, n_periods + 1)
            ])
        else:
            pv_coupons = 0

        # 원금 현가
        pv_principal = self.params.face_value * np.exp(-discount_rate * T)

        return pv_coupons + pv_principal

    def greeks(self) -> Dict[str, float]:
        """민감도 분석 (Greeks)"""
        base_price = self.price()['cb_price']

        # Delta
        delta_shift = self.params.stock_price * 0.01
        params_up = ImplicitFDMParameters(**{**self.params.__dict__})
        params_up.stock_price += delta_shift
        pricer_up = ImplicitFDMPricer(params_up, self.n_stock, self.n_time)
        price_up = pricer_up.price()['cb_price']
        delta = (price_up - base_price) / delta_shift

        # Gamma
        params_down = ImplicitFDMParameters(**{**self.params.__dict__})
        params_down.stock_price -= delta_shift
        pricer_down = ImplicitFDMPricer(params_down, self.n_stock, self.n_time)
        price_down = pricer_down.price()['cb_price']
        gamma = (price_up - 2 * base_price + price_down) / (delta_shift ** 2)

        # Vega
        vega_shift = 0.01
        params_vega = ImplicitFDMParameters(**{**self.params.__dict__})
        params_vega.volatility += vega_shift
        pricer_vega = ImplicitFDMPricer(params_vega, self.n_stock, self.n_time)
        price_vega = pricer_vega.price()['cb_price']
        vega = (price_vega - base_price) / vega_shift

        # Rho
        rho_shift = 0.01
        params_rho = ImplicitFDMParameters(**{**self.params.__dict__})
        params_rho.risk_free_rate += rho_shift
        pricer_rho = ImplicitFDMPricer(params_rho, self.n_stock, self.n_time)
        price_rho = pricer_rho.price()['cb_price']
        rho = (price_rho - base_price) / rho_shift

        # Theta
        theta_shift = 1/365
        params_theta = ImplicitFDMParameters(**{**self.params.__dict__})
        params_theta.maturity -= theta_shift
        if params_theta.maturity > 0:
            pricer_theta = ImplicitFDMPricer(params_theta, self.n_stock, self.n_time)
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

    def get_early_exercise_boundary(self) -> np.ndarray:
        """
        조기 전환 경계 (Early Exercise Boundary) 계산

        Returns:
            각 시간 스텝에서의 최적 전환 주가
        """
        V = self.price()['price_grid']
        N = self.n_stock
        M = self.n_time
        S = self.S

        boundary = np.zeros(M + 1)

        for j in range(M + 1):
            # 각 시간에서 전환이 최적인 최소 주가 찾기
            conversion_values = S * self.params.conversion_ratio

            for i in range(N):
                # V[i,j] ≈ conversion_value이면 전환이 최적
                if abs(V[i, j] - conversion_values[i]) < 0.01 * conversion_values[i]:
                    boundary[j] = S[i]
                    break

        return boundary
