# Convertible Bond Pricing (전환사채 프라이싱)

전환사채(CB) 및 교환사채(EB) 프라이싱 라이브러리

이항 트리 모델과 유한차분법(FDM)을 사용하여 American 옵션 특성을 정확히 반영합니다.

## ✨ 주요 기능

- **이항 트리 모델 (Binomial Tree)** - Cox-Ross-Rubinstein (CRR) 모델, American 옵션 지원, 빠른 계산 속도
- **유한차분법 (FDM)** - Improved Implicit FDM with Projected SOR, 이항 트리와 0.3% 이내 일치
- **금리 기간 구조 (Term Structure)** - 부트스트래핑으로 제로 쿠폰 수익률 곡선 생성, Cubic Spline 보간
- **민감도 분석 (Greeks)** - Delta, Gamma, Vega, Rho, Theta
- **실제 사례 분석** - 종근당 EB, 키움증권 RCPS

## 설치 방법

### 필수 패키지

```bash
pip install numpy scipy
```

### 선택 패키지 (시각화용)

```bash
pip install matplotlib
```

## 빠른 시작

### 기본 사용법

```python
from src.convertible_bond import ConvertibleBondParameters, ConvertibleBondPricer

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

# 프라이서 생성 및 가격 계산
pricer = ConvertibleBondPricer(params, steps=100)
result = pricer.price()

print(f"전환사채 가격: {result['cb_price']:,.2f}원")
print(f"전환 프리미엄: {result['conversion_premium_pct']:.2f}%")
```

### 콜/풋 옵션이 포함된 전환사채

```python
params = ConvertibleBondParameters(
    face_value=10000,
    coupon_rate=0.02,
    maturity=3.0,
    conversion_ratio=100,
    stock_price=95,
    volatility=0.30,
    risk_free_rate=0.03,
    call_price=11000,  # 콜옵션 행사가격
    put_price=9500     # 풋옵션 행사가격
)

pricer = ConvertibleBondPricer(params, steps=100)
result = pricer.price()
```

### 민감도 분석 (Greeks)

```python
# Delta, Gamma, Vega, Rho, Theta 계산
greeks = pricer.greeks()

print(f"Delta: {greeks['delta']:.4f}")
print(f"Gamma: {greeks['gamma']:.6f}")
print(f"Vega: {greeks['vega']:.2f}")
print(f"Rho: {greeks['rho']:.2f}")
print(f"Theta: {greeks['theta']:.2f}")
```

## 예제 실행

### 기본 예제

```bash
cd examples
python basic_example.py
```

### 고급 예제 (시나리오 분석)

```bash
cd examples
python advanced_example.py
```

## 📁 프로젝트 구조

```
convertible_bond_pricing/
├── src/                          # 핵심 모듈
│   ├── convertible_bond.py       # 이항 트리 프라이서
│   ├── fdm_improved.py           # 개선된 FDM 프라이서
│   ├── term_structure.py         # 금리 기간 구조
│   └── utils.py                  # 유틸리티 함수
├── examples/                     # 실행 예제
│   ├── basic_example.py          # 기본 사용법
│   ├── advanced_example.py       # 고급 기능
│   ├── chongkundang_eb.py        # 종근당 EB 프라이싱
│   ├── chongkundang_fdm_final.py # FDM 프라이싱
│   ├── chongkundang_with_term_structure.py  # 금리 커브 적용
│   ├── kiwoom_rcps.py            # 키움증권 RCPS
│   └── validation_test.py        # 검증 테스트
├── tests/                        # 테스트 코드
├── *.md                          # 상세 문서
│   ├── FDM_개선_보고서.md
│   ├── 금리_기간_구조_구현_보고서.md
│   └── 종근당_교환사채_파라미터_요약.md
└── README.md
```

## API 문서

### ConvertibleBondParameters

전환사채의 파라미터를 정의하는 데이터 클래스입니다.

**필수 파라미터:**
- `face_value`: 액면가
- `coupon_rate`: 표면이자율 (연율)
- `maturity`: 만기 (년)
- `conversion_ratio`: 전환비율 (주식수/사채액면가)
- `stock_price`: 현재 주가
- `volatility`: 주가 변동성
- `risk_free_rate`: 무위험 이자율

**선택 파라미터:**
- `dividend_yield`: 배당수익률 (기본값: 0.0)
- `call_price`: 콜옵션 행사가격 (기본값: None)
- `put_price`: 풋옵션 행사가격 (기본값: None)
- `credit_spread`: 신용 스프레드 (기본값: 0.0)

### ConvertibleBondPricer

전환사채의 가격을 계산하는 클래스입니다.

**메서드:**

#### `price() -> Dict[str, float]`

전환사채의 가격을 계산합니다.

**반환값:**
- `cb_price`: 전환사채 가격
- `straight_bond_value`: 순수 채권 가치
- `conversion_value`: 전환 가치
- `conversion_premium_pct`: 전환 프리미엄 (%)
- `investment_premium_pct`: 투자 프리미엄 (%)
- `option_value`: 옵션 가치

#### `greeks() -> Dict[str, float]`

민감도 지표를 계산합니다.

**반환값:**
- `delta`: 주가 변화에 대한 민감도
- `gamma`: Delta의 변화율
- `vega`: 변동성에 대한 민감도
- `rho`: 금리에 대한 민감도
- `theta`: 시간에 대한 민감도

## 유틸리티 함수

`src/utils.py` 모듈은 다양한 채권 계산 유틸리티를 제공합니다:

- `black_scholes_call()`: Black-Scholes 콜옵션 가격 계산
- `calculate_conversion_parity()`: 전환 패리티 가격 계산
- `calculate_break_even_price()`: 손익분기 주가 계산
- `calculate_yield_to_maturity()`: 만기수익률(YTM) 계산
- `calculate_duration()`: 듀레이션 계산
- `calculate_convexity()`: 컨벡시티 계산
- `simulate_stock_paths()`: 주가 경로 시뮬레이션

## 모델 설명

### 이항 트리 모델 (Binomial Tree Model)

이 라이브러리는 Cox-Ross-Rubinstein(CRR) 이항 트리 모델을 사용하여 전환사채를 평가합니다.

**주요 특징:**
1. 주가는 이항 트리를 따라 상승(u) 또는 하락(d)합니다.
2. 각 시점에서 보유자는 채권을 계속 보유하거나 주식으로 전환할 수 있습니다.
3. 콜옵션이 있는 경우, 발행자는 조기상환할 수 있습니다.
4. 풋옵션이 있는 경우, 보유자는 조기상환을 청구할 수 있습니다.
5. 후진 귀납법(Backward Induction)으로 현재 가치를 계산합니다.

### 평가 공식

**상승/하락 팩터:**
```
u = exp(σ√Δt)
d = 1/u
```

**무위험 확률:**
```
p = (exp((r-q)Δt) - d) / (u - d)
```

**각 노드에서의 가치:**
```
V = max(전환가치, 계속보유가치)
```

여기서:
- σ: 변동성
- Δt: 시간 간격
- r: 무위험이자율
- q: 배당수익률

## 제한 사항

- 표면이자율은 단순 연율로 가정합니다.
- 이항 트리 스텝 수가 많을수록 정확하지만 계산 시간이 증가합니다.
- 조기전환(Early Conversion)은 최적화되어 있지만, 실제 시장에서는 여러 요인이 영향을 미칠 수 있습니다.

## 향후 개발 계획

- Monte Carlo 시뮬레이션 방법 추가
- 리셋 조항이 있는 전환사채 지원
- 신주인수권부사채(BW) 프라이싱 모듈
- 웹 인터페이스 개발
- 성능 최적화 (Cython, Numba)

## 라이센스

MIT License

## 기여

버그 리포트나 기능 제안은 이슈를 통해 제출해 주세요.

## 참고 자료

1. Hull, J. C. (2018). Options, Futures, and Other Derivatives (10th ed.)
2. Wilmott, P. (2006). Paul Wilmott on Quantitative Finance
3. Tsiveriotis, K., & Fernandes, C. (1998). Valuing Convertible Bonds with Credit Risk
