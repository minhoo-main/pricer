"""
금리 기간 구조 (Term Structure) 모듈
부트스트래핑을 통한 제로 쿠폰 수익률 곡선 생성
"""

import numpy as np
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
from scipy.interpolate import CubicSpline, interp1d
from scipy.optimize import brentq


@dataclass
class BondQuote:
    """채권 시장 호가 정보"""
    maturity: float          # 만기 (년)
    coupon_rate: float       # 표면이자율 (연율)
    price: float             # 시장 가격 (액면 100 기준)
    frequency: int = 2       # 이자 지급 횟수 (연 2회)


class TermStructure:
    """
    금리 기간 구조 클래스
    - 부트스트래핑으로 제로 쿠폰 수익률 추출
    - 보간법으로 임의 만기의 금리 계산
    """

    def __init__(self, maturities: List[float], zero_rates: List[float],
                 method: str = 'cubic'):
        """
        Args:
            maturities: 만기 리스트 (년 단위)
            zero_rates: 제로 쿠폰 금리 리스트 (연율, 소수)
            method: 보간 방법 ('linear', 'cubic', 'log_linear')
        """
        self.maturities = np.array(maturities)
        self.zero_rates = np.array(zero_rates)
        self.method = method

        # 정렬
        idx = np.argsort(self.maturities)
        self.maturities = self.maturities[idx]
        self.zero_rates = self.zero_rates[idx]

        self._setup_interpolator()

    def _setup_interpolator(self):
        """보간기 설정"""
        if self.method == 'linear':
            self.interpolator = interp1d(
                self.maturities, self.zero_rates,
                kind='linear', fill_value='extrapolate'
            )
        elif self.method == 'cubic':
            self.interpolator = CubicSpline(
                self.maturities, self.zero_rates,
                bc_type='natural'
            )
        elif self.method == 'log_linear':
            # Log-linear in discount factors
            discount_factors = np.exp(-self.zero_rates * self.maturities)
            log_df = np.log(discount_factors)
            self._log_df_interpolator = interp1d(
                self.maturities, log_df,
                kind='linear', fill_value='extrapolate'
            )
        else:
            raise ValueError(f"Unknown method: {self.method}")

    def zero_rate(self, maturity: float) -> float:
        """
        특정 만기의 제로 쿠폰 금리 반환

        Args:
            maturity: 만기 (년)

        Returns:
            제로 쿠폰 금리 (연율)
        """
        if maturity <= 0:
            return self.zero_rates[0]

        if self.method == 'log_linear':
            log_df = self._log_df_interpolator(maturity)
            df = np.exp(log_df)
            return -np.log(df) / maturity
        else:
            return float(self.interpolator(maturity))

    def forward_rate(self, t1: float, t2: float) -> float:
        """
        선도 금리 (Forward Rate) 계산

        Args:
            t1: 시작 시점 (년)
            t2: 종료 시점 (년)

        Returns:
            [t1, t2] 구간의 선도 금리
        """
        if t1 >= t2:
            return self.zero_rate(t1)

        r1 = self.zero_rate(t1)
        r2 = self.zero_rate(t2)

        # Forward rate: (r2*t2 - r1*t1) / (t2 - t1)
        return (r2 * t2 - r1 * t1) / (t2 - t1)

    def discount_factor(self, maturity: float) -> float:
        """
        할인 인자 계산

        Args:
            maturity: 만기 (년)

        Returns:
            할인 인자 exp(-r*T)
        """
        r = self.zero_rate(maturity)
        return np.exp(-r * maturity)

    def instantaneous_forward(self, maturity: float, dt: float = 0.001) -> float:
        """
        순간 선도 금리 (Instantaneous Forward Rate)

        Args:
            maturity: 만기 (년)
            dt: 미소 시간 간격

        Returns:
            순간 선도 금리
        """
        if maturity < dt:
            return self.zero_rate(0)

        return self.forward_rate(maturity - dt, maturity + dt)

    def par_rate(self, maturity: float, frequency: int = 2) -> float:
        """
        Par rate (만기 T인 채권의 표면이자율)

        Args:
            maturity: 만기 (년)
            frequency: 연간 이자 지급 횟수

        Returns:
            Par rate (연율)
        """
        if maturity <= 0:
            return self.zero_rate(0)

        dt = 1.0 / frequency
        n_payments = int(maturity * frequency)

        if n_payments == 0:
            return self.zero_rate(maturity)

        # PV of annuity
        pv_annuity = 0
        for i in range(1, n_payments + 1):
            t = i * dt
            pv_annuity += self.discount_factor(t)

        # Par rate: (1 - DF(T)) / (sum of DF)
        df_T = self.discount_factor(maturity)
        par_rate = (1 - df_T) / (pv_annuity * dt)

        return par_rate


class BootstrapBuilder:
    """
    부트스트래핑으로 제로 쿠폰 수익률 곡선 구축
    """

    @staticmethod
    def bootstrap_from_bonds(bond_quotes: List[BondQuote]) -> TermStructure:
        """
        채권 시장 가격으로부터 제로 쿠폰 수익률 곡선 부트스트래핑

        Args:
            bond_quotes: 채권 호가 리스트 (만기 순 정렬 필요)

        Returns:
            TermStructure 객체
        """
        # 만기 순 정렬
        bonds = sorted(bond_quotes, key=lambda x: x.maturity)

        maturities = []
        zero_rates = []

        for bond in bonds:
            T = bond.maturity
            C = bond.coupon_rate
            P = bond.price
            freq = bond.frequency

            if T <= 0:
                continue

            # 쿠폰 지급 시점
            dt = 1.0 / freq
            n_payments = int(T * freq)
            payment_times = [dt * i for i in range(1, n_payments + 1)]

            # 마지막 쿠폰 시점이 만기와 다를 수 있음
            if len(payment_times) > 0 and abs(payment_times[-1] - T) > 1e-6:
                payment_times.append(T)
            elif len(payment_times) == 0:
                payment_times.append(T)

            # Zero-coupon bond (쿠폰 0%)
            if C == 0 or n_payments == 0:
                # P = 100 * exp(-r*T)
                # r = -ln(P/100) / T
                r = -np.log(P / 100.0) / T
                maturities.append(T)
                zero_rates.append(r)
                continue

            # Coupon bond: 부트스트래핑
            # P = sum(C/freq * DF(t_i)) + 100 * DF(T)
            # 이미 구한 DF를 사용하여 미지수 DF(T) 계산

            coupon_pv = 0.0
            temp_curve = TermStructure(maturities, zero_rates, method='linear') if maturities else None

            for t in payment_times[:-1]:
                if temp_curve and t < T:
                    # 이미 구한 제로 금리로 할인
                    df_t = temp_curve.discount_factor(t)
                    coupon_pv += (C / freq) * 100 * df_t

            # 마지막 현금흐름: 쿠폰 + 원금
            final_cf = (C / freq) * 100 + 100

            # P = coupon_pv + final_cf * DF(T)
            # DF(T) = (P - coupon_pv) / final_cf
            df_T = (P - coupon_pv) / final_cf

            if df_T <= 0:
                # 가격이 비정상적 -> 이전 금리 사용
                if zero_rates:
                    r = zero_rates[-1]
                else:
                    r = 0.025
            else:
                r = -np.log(df_T) / T

            maturities.append(T)
            zero_rates.append(r)

        return TermStructure(maturities, zero_rates, method='cubic')

    @staticmethod
    def create_korean_government_curve(reference_date: str = "2025-10-23") -> TermStructure:
        """
        현실적인 한국 국고채 수익률 곡선 생성 (샘플 데이터)

        Args:
            reference_date: 기준일 (사용하지 않음, 향후 확장용)

        Returns:
            TermStructure 객체
        """
        # 한국 국고채 시장 호가 (2025년 10월 가정)
        # 액면 100원 기준

        bond_quotes = [
            # 단기: 3개월, 6개월, 9개월
            BondQuote(maturity=0.25, coupon_rate=0.00, price=99.375, frequency=2),   # 3M: 2.50%
            BondQuote(maturity=0.5,  coupon_rate=0.00, price=98.725, frequency=2),   # 6M: 2.55%
            BondQuote(maturity=0.75, coupon_rate=0.00, price=98.050, frequency=2),   # 9M: 2.60%

            # 1년물
            BondQuote(maturity=1.0,  coupon_rate=2.70, price=100.00, frequency=2),   # 1Y: 2.70%

            # 2년물
            BondQuote(maturity=2.0,  coupon_rate=2.80, price=99.90, frequency=2),    # 2Y: 2.85%

            # 3년물
            BondQuote(maturity=3.0,  coupon_rate=2.90, price=99.80, frequency=2),    # 3Y: 2.95%

            # 5년물 (종근당 EB 만기 근처)
            BondQuote(maturity=5.0,  coupon_rate=3.00, price=99.50, frequency=2),    # 5Y: 3.10%

            # 7년물
            BondQuote(maturity=7.0,  coupon_rate=3.10, price=99.20, frequency=2),    # 7Y: 3.20%

            # 10년물
            BondQuote(maturity=10.0, coupon_rate=3.20, price=98.80, frequency=2),    # 10Y: 3.30%

            # 20년물
            BondQuote(maturity=20.0, coupon_rate=3.30, price=97.50, frequency=2),    # 20Y: 3.45%

            # 30년물
            BondQuote(maturity=30.0, coupon_rate=3.35, price=96.50, frequency=2),    # 30Y: 3.55%
        ]

        return BootstrapBuilder.bootstrap_from_bonds(bond_quotes)

    @staticmethod
    def create_flat_curve(rate: float, max_maturity: float = 30.0) -> TermStructure:
        """
        평탄한 금리 곡선 (비교용)

        Args:
            rate: 금리 (연율)
            max_maturity: 최대 만기

        Returns:
            TermStructure 객체
        """
        maturities = [0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0]
        maturities = [m for m in maturities if m <= max_maturity]
        zero_rates = [rate] * len(maturities)

        return TermStructure(maturities, zero_rates, method='linear')


def create_credit_spread_curve(base_curve: TermStructure,
                                 flat_spread: float) -> TermStructure:
    """
    신용 스프레드를 추가한 수익률 곡선 생성

    Args:
        base_curve: 무위험 금리 곡선
        flat_spread: 신용 스프레드 (연율, flat)

    Returns:
        신용 스프레드가 추가된 TermStructure
    """
    # 기존 만기 포인트에 스프레드 추가
    maturities = base_curve.maturities
    risky_rates = base_curve.zero_rates + flat_spread

    return TermStructure(maturities.tolist(), risky_rates.tolist(),
                        method=base_curve.method)


if __name__ == "__main__":
    print("=" * 80)
    print("금리 기간 구조 모듈 테스트")
    print("=" * 80)

    # 1. 한국 국고채 수익률 곡선 생성
    print("\n[1] 한국 국고채 수익률 곡선 부트스트래핑")
    curve = BootstrapBuilder.create_korean_government_curve()

    print(f"\n{'만기':>8} {'제로금리':>10} {'할인인자':>12} {'선도금리':>12}")
    print("-" * 50)

    test_maturities = [0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 20.0, 30.0]
    for T in test_maturities:
        zero_r = curve.zero_rate(T)
        df = curve.discount_factor(T)

        # 1년 선도 금리
        if T >= 1.0:
            fwd_r = curve.forward_rate(T-1, T)
        else:
            fwd_r = zero_r

        print(f"{T:>8.2f} {zero_r*100:>9.2f}% {df:>12.6f} {fwd_r*100:>11.2f}%")

    # 2. 종근당 만기 (4.97년) 금리
    print(f"\n[2] 종근당 EB 만기 금리")
    maturity_eb = 4.97
    zero_r_eb = curve.zero_rate(maturity_eb)
    print(f"만기: {maturity_eb:.2f}년")
    print(f"제로 금리 (보간): {zero_r_eb*100:.4f}%")

    # 3. 신용 스프레드 추가
    print(f"\n[3] 신용 스프레드 곡선 (무위험 + 1.00%)")
    credit_curve = create_credit_spread_curve(curve, 0.01)

    print(f"\n{'만기':>8} {'무위험':>10} {'신용곡선':>12} {'스프레드':>12}")
    print("-" * 50)
    for T in [0.5, 1.0, 2.0, 3.0, 5.0, 10.0]:
        rf = curve.zero_rate(T)
        risky = credit_curve.zero_rate(T)
        spread = risky - rf
        print(f"{T:>8.2f} {rf*100:>9.2f}% {risky*100:>11.2f}% {spread*100:>11.2f}%")

    # 4. Flat curve와 비교
    print(f"\n[4] 수익률 곡선 비교")
    flat_curve = BootstrapBuilder.create_flat_curve(0.025)

    print(f"\n{'만기':>8} {'곡선금리':>12} {'평탄금리':>12} {'차이':>10}")
    print("-" * 50)
    for T in [0.5, 1.0, 2.0, 3.0, 5.0, 10.0]:
        curved = curve.zero_rate(T)
        flat = flat_curve.zero_rate(T)
        diff = curved - flat
        print(f"{T:>8.2f} {curved*100:>11.2f}% {flat*100:>11.2f}% {diff*100:>9.2f}%")

    print("\n" + "=" * 80)
    print("테스트 완료")
    print("=" * 80)
