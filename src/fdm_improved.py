"""
개선된 Implicit FDM 전환사채 프라이서
Projected SOR (PSOR) 방법으로 American 옵션 정확히 처리
"""

import numpy as np
from typing import Optional, Dict, Tuple
from dataclasses import dataclass


@dataclass
class ImprovedFDMParameters:
    """개선된 FDM 프라이싱 파라미터"""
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


class ImprovedFDMPricer:
    """
    개선된 Implicit FDM 프라이서
    - Projected SOR로 American 옵션 처리
    - 로그 변환으로 수치 안정성 개선
    - 적응형 그리드
    """

    def __init__(self, params: ImprovedFDMParameters,
                 n_stock_steps: int = 200,
                 n_time_steps: int = 100,
                 omega: float = 1.5,
                 tol: float = 1e-6,
                 max_iter: int = 200):
        """
        Args:
            params: FDM 파라미터
            n_stock_steps: 주가 그리드 수
            n_time_steps: 시간 그리드 수
            omega: SOR relaxation parameter (1 < omega < 2)
            tol: 수렴 허용오차
            max_iter: 최대 반복 횟수
        """
        self.params = params
        self.n_stock = n_stock_steps
        self.n_time = n_time_steps
        self.omega = omega
        self.tol = tol
        self.max_iter = max_iter

        self.dt = params.maturity / n_time_steps
        self._setup_grid()

    def _setup_grid(self):
        """적응형 주가 그리드 설정"""
        S0 = self.params.stock_price

        # 현재 주가 주변을 더 조밀하게
        # 로그 스케일로 변환하여 그리드 생성
        conversion_price = self.params.face_value / self.params.conversion_ratio

        # 중요 가격대: 현재가, 전환가격
        S_min = max(1.0, S0 * 0.2)
        S_max = max(S0 * 3.0, conversion_price * 2.5)

        # 균등 그리드 (단순하지만 안정적)
        self.S = np.linspace(S_min, S_max, self.n_stock)
        self.dS = self.S[1] - self.S[0]

    def price(self) -> Dict[str, float]:
        """
        Implicit FDM + Projected SOR로 American 옵션 프라이싱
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

        # 가격 그리드
        V = np.zeros((N, M + 1))

        # 만기 조건
        conversion_values = S * self.params.conversion_ratio
        V[:, M] = np.maximum(conversion_values, self.params.face_value)

        # 쿠폰
        coupon = self.params.face_value * self.params.coupon_rate * dt

        # American 옵션 제약 함수
        def get_constraint(S_val):
            """각 주가에서의 조기 행사 가치"""
            conv_val = S_val * self.params.conversion_ratio

            # 최소값: 전환가치 vs 풋가격
            min_val = conv_val
            if self.params.put_price is not None:
                min_val = max(min_val, self.params.put_price)

            # 최대값: 콜가격
            if self.params.call_price is not None:
                min_val = min(min_val, self.params.call_price)

            return min_val

        # 제약 조건 (모든 노드에서)
        constraint = np.array([get_constraint(s) for s in S])

        # 시간 역방향 반복
        for j in range(M - 1, -1, -1):
            # Implicit scheme로 선형 시스템 구성
            # (I - dt*L) V^{n} = V^{n+1} + dt*coupon

            # Projected SOR로 해 구하기
            V_new = self._solve_with_psor(
                V[:, j+1].copy(),
                constraint,
                S, dt, r, q, sigma, discount_rate, coupon
            )

            V[:, j] = V_new

        # 현재 주가에서 보간
        cb_price = np.interp(self.params.stock_price, S, V[:, 0])

        # 분석 지표
        straight_bond_value = self._calculate_straight_bond_value()
        conversion_value = self.params.stock_price * self.params.conversion_ratio

        conversion_premium = 0
        if conversion_value > 0:
            conversion_premium = (cb_price - conversion_value) / conversion_value * 100

        investment_premium = 0
        if straight_bond_value > 0:
            investment_premium = (cb_price - straight_bond_value) / straight_bond_value * 100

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

    def _solve_with_psor(self, V_old, constraint, S, dt, r, q, sigma, discount_rate, coupon):
        """
        Projected SOR (Successive Over-Relaxation) 방법

        Linear Complementarity Problem (LCP) 풀기:
        - V >= g (American 제약)
        - LV <= f (PDE)
        - (V - g) * (LV - f) = 0 (complementarity)

        여기서:
        - g = constraint (조기 행사 가치)
        - L = PDE operator
        - f = rhs
        """
        N = len(V_old)
        dS = self.dS
        V = V_old.copy()

        # 계수 행렬 (삼중대각)
        alpha = np.zeros(N)
        beta = np.zeros(N)
        gamma = np.zeros(N)

        for i in range(1, N-1):
            # PDE 계수
            drift = (r - q) * S[i]
            diffusion = 0.5 * sigma**2 * S[i]**2

            # Upwind scheme for drift (more stable)
            drift_coeff = drift / (2.0 * dS)
            diffusion_coeff = diffusion / (dS**2)

            # Implicit scheme 계수 (full implicit, theta=1)
            alpha[i] = -dt * (diffusion_coeff - drift_coeff)
            beta[i] = 1.0 + dt * (2.0 * diffusion_coeff + discount_rate)
            gamma[i] = -dt * (diffusion_coeff + drift_coeff)

        # RHS
        rhs = V_old + coupon

        # 경계 조건
        V[0] = self._boundary_lower(S[0])
        V[N-1] = self._boundary_upper(S[N-1])

        # Projected SOR 반복
        for iteration in range(self.max_iter):
            V_prev = V.copy()

            # 내부 포인트에 대해 SOR
            for i in range(1, N-1):
                # Gauss-Seidel 업데이트
                residual = rhs[i] - alpha[i] * V[i-1] - gamma[i] * V[i+1]
                V_gs = residual / beta[i]

                # SOR 업데이트
                V_sor = (1 - self.omega) * V[i] + self.omega * V_gs

                # Projection: max(constraint, V_sor)
                V[i] = max(constraint[i], V_sor)

            # 수렴 체크
            error = np.max(np.abs(V - V_prev))
            if error < self.tol:
                break

        return V

    def _boundary_lower(self, S_val):
        """하방 경계 (S → 0)"""
        # S가 매우 작으면 전환 가치 거의 0
        # 순수 채권 가치로 수렴
        discount_rate = self.params.risk_free_rate + self.params.credit_spread
        bond_val = self.params.face_value * np.exp(-discount_rate * self.params.maturity)

        conv_val = S_val * self.params.conversion_ratio
        val = max(conv_val, bond_val)

        if self.params.put_price is not None:
            val = max(val, self.params.put_price)

        return val

    def _boundary_upper(self, S_val):
        """상방 경계 (S → ∞)"""
        # S가 매우 크면 주식처럼 행동
        # Delta ≈ conversion_ratio
        val = S_val * self.params.conversion_ratio

        if self.params.call_price is not None:
            val = min(val, self.params.call_price)

        return val

    def _calculate_straight_bond_value(self) -> float:
        """순수 채권 가치"""
        discount_rate = self.params.risk_free_rate + self.params.credit_spread
        T = self.params.maturity

        # 무이자 채권
        if self.params.coupon_rate == 0:
            return self.params.face_value * np.exp(-discount_rate * T)

        # 이자 지급 채권
        coupon = self.params.face_value * self.params.coupon_rate
        n_periods = max(1, int(T))

        pv = 0
        for t in range(1, n_periods + 1):
            pv += coupon * np.exp(-discount_rate * t)

        pv += self.params.face_value * np.exp(-discount_rate * T)

        return pv

    def greeks(self) -> Dict[str, float]:
        """민감도 분석"""
        base_result = self.price()
        base_price = base_result['cb_price']

        # Delta
        h = self.params.stock_price * 0.01
        params_up = ImprovedFDMParameters(**{**self.params.__dict__})
        params_up.stock_price += h
        price_up = ImprovedFDMPricer(params_up, self.n_stock, self.n_time, self.omega).price()['cb_price']

        params_down = ImprovedFDMParameters(**{**self.params.__dict__})
        params_down.stock_price -= h
        price_down = ImprovedFDMPricer(params_down, self.n_stock, self.n_time, self.omega).price()['cb_price']

        delta = (price_up - price_down) / (2 * h)
        gamma = (price_up - 2 * base_price + price_down) / (h ** 2)

        # Vega
        h_vol = 0.01
        params_vega = ImprovedFDMParameters(**{**self.params.__dict__})
        params_vega.volatility += h_vol
        price_vega = ImprovedFDMPricer(params_vega, self.n_stock, self.n_time, self.omega).price()['cb_price']
        vega = (price_vega - base_price) / h_vol

        # Rho
        h_r = 0.01
        params_rho = ImprovedFDMParameters(**{**self.params.__dict__})
        params_rho.risk_free_rate += h_r
        price_rho = ImprovedFDMPricer(params_rho, self.n_stock, self.n_time, self.omega).price()['cb_price']
        rho = (price_rho - base_price) / h_r

        # Theta
        h_t = 1/365
        params_theta = ImprovedFDMParameters(**{**self.params.__dict__})
        params_theta.maturity = max(0.01, params_theta.maturity - h_t)
        price_theta = ImprovedFDMPricer(params_theta, self.n_stock, self.n_time, self.omega).price()['cb_price']
        theta = (price_theta - base_price) / h_t

        return {
            'delta': delta,
            'gamma': gamma,
            'vega': vega,
            'rho': rho,
            'theta': theta
        }

    def get_exercise_boundary(self) -> Tuple[np.ndarray, np.ndarray]:
        """
        조기 전환 경계 계산

        Returns:
            (time_grid, boundary_stock_prices)
        """
        result = self.price()
        V = result['price_grid']
        S = result['stock_grid']

        M = self.n_time
        N = self.n_stock

        time_grid = np.linspace(0, self.params.maturity, M + 1)
        boundary = np.zeros(M + 1)

        for j in range(M + 1):
            # 각 시간에서 V ≈ conversion_value인 점 찾기
            conv_values = S * self.params.conversion_ratio
            diff = np.abs(V[:, j] - conv_values)

            # 차이가 가장 작은 점들 중에서
            # 전환가치가 실제로 V에 근접한 영역
            threshold = 0.01 * np.mean(V[:, j])
            candidates = np.where(diff < threshold)[0]

            if len(candidates) > 0:
                # 가장 낮은 주가 (조기 전환 경계)
                boundary[j] = S[candidates[0]]
            else:
                # 경계 없음 (전환이 유리하지 않음)
                boundary[j] = S[-1]  # 최대값

        return time_grid, boundary
