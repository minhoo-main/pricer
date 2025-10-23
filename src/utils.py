"""
유틸리티 함수들
"""

import numpy as np
from typing import List, Tuple


def black_scholes_call(S: float, K: float, T: float, r: float, sigma: float, q: float = 0.0) -> float:
    """
    Black-Scholes 콜옵션 가격 계산

    Args:
        S: 현재 주가
        K: 행사가격
        T: 만기까지 시간
        r: 무위험 이자율
        sigma: 변동성
        q: 배당수익률

    Returns:
        콜옵션 가격
    """
    from scipy.stats import norm

    if T <= 0:
        return max(S - K, 0)

    d1 = (np.log(S / K) + (r - q + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)

    call_price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)

    return call_price


def calculate_conversion_parity(stock_price: float, conversion_ratio: float) -> float:
    """
    전환 패리티 가격 계산

    Args:
        stock_price: 현재 주가
        conversion_ratio: 전환비율

    Returns:
        전환 패리티 가격
    """
    return stock_price * conversion_ratio


def calculate_break_even_price(cb_price: float, conversion_ratio: float) -> float:
    """
    손익분기 주가 계산

    Args:
        cb_price: 전환사채 가격
        conversion_ratio: 전환비율

    Returns:
        손익분기 주가
    """
    return cb_price / conversion_ratio


def calculate_yield_to_maturity(
    face_value: float,
    coupon_rate: float,
    current_price: float,
    maturity: float,
    periods_per_year: int = 1
) -> float:
    """
    만기수익률(YTM) 계산 (Newton-Raphson 방법)

    Args:
        face_value: 액면가
        coupon_rate: 표면이자율
        current_price: 현재가격
        maturity: 만기(년)
        periods_per_year: 연간 지급 횟수

    Returns:
        만기수익률
    """
    coupon = face_value * coupon_rate / periods_per_year
    n = int(maturity * periods_per_year)

    # 초기값 추정
    ytm = coupon_rate

    # Newton-Raphson 반복
    for _ in range(100):
        pv = sum([coupon / ((1 + ytm / periods_per_year) ** t) for t in range(1, n + 1)])
        pv += face_value / ((1 + ytm / periods_per_year) ** n)

        diff = pv - current_price

        if abs(diff) < 0.01:
            break

        # 미분값 계산
        dpv = sum([-t * coupon / ((1 + ytm / periods_per_year) ** (t + 1)) / periods_per_year
                   for t in range(1, n + 1)])
        dpv += -n * face_value / ((1 + ytm / periods_per_year) ** (n + 1)) / periods_per_year

        ytm = ytm - diff / dpv

    return ytm


def calculate_duration(
    face_value: float,
    coupon_rate: float,
    ytm: float,
    maturity: float,
    periods_per_year: int = 1
) -> Tuple[float, float]:
    """
    듀레이션(Duration)과 수정듀레이션(Modified Duration) 계산

    Args:
        face_value: 액면가
        coupon_rate: 표면이자율
        ytm: 만기수익률
        maturity: 만기(년)
        periods_per_year: 연간 지급 횟수

    Returns:
        (Macaulay Duration, Modified Duration)
    """
    coupon = face_value * coupon_rate / periods_per_year
    n = int(maturity * periods_per_year)
    y = ytm / periods_per_year

    # 현재가치 계산
    pv = sum([coupon / ((1 + y) ** t) for t in range(1, n + 1)])
    pv += face_value / ((1 + y) ** n)

    # Macaulay Duration 계산
    duration = sum([t * coupon / ((1 + y) ** t) for t in range(1, n + 1)])
    duration += n * face_value / ((1 + y) ** n)
    duration = duration / pv / periods_per_year

    # Modified Duration 계산
    modified_duration = duration / (1 + ytm / periods_per_year)

    return duration, modified_duration


def calculate_convexity(
    face_value: float,
    coupon_rate: float,
    ytm: float,
    maturity: float,
    periods_per_year: int = 1
) -> float:
    """
    컨벡시티(Convexity) 계산

    Args:
        face_value: 액면가
        coupon_rate: 표면이자율
        ytm: 만기수익률
        maturity: 만기(년)
        periods_per_year: 연간 지급 횟수

    Returns:
        Convexity
    """
    coupon = face_value * coupon_rate / periods_per_year
    n = int(maturity * periods_per_year)
    y = ytm / periods_per_year

    # 현재가치 계산
    pv = sum([coupon / ((1 + y) ** t) for t in range(1, n + 1)])
    pv += face_value / ((1 + y) ** n)

    # Convexity 계산
    convexity = sum([t * (t + 1) * coupon / ((1 + y) ** (t + 2)) for t in range(1, n + 1)])
    convexity += n * (n + 1) * face_value / ((1 + y) ** (n + 2))
    convexity = convexity / pv / (periods_per_year ** 2)

    return convexity


def simulate_stock_paths(
    S0: float,
    mu: float,
    sigma: float,
    T: float,
    steps: int,
    n_paths: int,
    seed: int = None
) -> np.ndarray:
    """
    주가 경로 시뮬레이션 (Geometric Brownian Motion)

    Args:
        S0: 초기 주가
        mu: 드리프트
        sigma: 변동성
        T: 시간
        steps: 스텝 수
        n_paths: 경로 수
        seed: 랜덤 시드

    Returns:
        주가 경로 배열 (n_paths, steps+1)
    """
    if seed is not None:
        np.random.seed(seed)

    dt = T / steps
    paths = np.zeros((n_paths, steps + 1))
    paths[:, 0] = S0

    for t in range(1, steps + 1):
        z = np.random.standard_normal(n_paths)
        paths[:, t] = paths[:, t-1] * np.exp((mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * z)

    return paths
