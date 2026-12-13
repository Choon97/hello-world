# EBM 전압측정 보드 — PCB 설계 패키지 (A / B)

Claude Code에 이 폴더를 주고 KiCad 8로 PCB를 설계하도록 할 때 쓰는 사양서입니다.
회로의 정답은 `EBM_A_design.json` / `EBM_B_design.json` 입니다. 회로도 PDF는 사람이 확인하는 용도입니다.

## 1. 파일

| 파일 | 내용 |
|---|---|
| `EBM_A.net`, `EBM_B.net` | KiCad 넷리스트 (Pcbnew → 파일 → 가져오기 → 넷리스트) |
| `EBM_A_design.json`, `EBM_B_design.json` | 부품·풋프린트·핀별 넷 전체 (단일 소스) |
| `EBM_A_BOM.csv`, `EBM_B_BOM.csv` | 부품목록 (같은 품번 묶음) |
| `EBM_A_netlist.csv`, `EBM_B_netlist.csv` | 넷 → (Ref, Pin) |
| `EBM_A_회로도.pdf`, `EBM_B_회로도.pdf` | 회로도 (2장씩) |
| `EBM_PCB_부품목록_넷리스트_AB.xlsx` | 위 내용을 엑셀로 |

## 2. 구성

- **공통**: AC 220 V → F1(T2A) → RV1·CX1 → L1(CMC) → PS1 HLK-20M05 → 5 V → F2(PTC)·D1(TVS) → Pi Zero 2 W(J2 2×20 소켓 2·4번 핀)
- **전압 측정**: L_F / AC_N → 56 kΩ 2s2p(다리당 4개, R1A~D / R2A~D) → T1 ZMPT101B 1차 (1.96 mA @ 220 V)
- **A**: T1 2차 → 부담저항 R3·R4(49.9 Ω×2, 중점 BIAS = 1.65 V) → R5·R6(1 kΩ) + C20(10 nF C0G) → U3 ADS1220 AIN0/AIN1 → SPI0 → Pi. 3.3 V는 R15(47 Ω)+C3 → U1 MCP1700 → +3V3, R16(47 Ω)+C5 → +3V3A
- **B**: T1 2차 → R3+R4 직렬 99.8 Ω, S1* = 기준(NT2로 GND) → J4 → ADS8688 모듈 AIN0. SPI는 J3(1×8)로 모듈에 연결

## 3. 기판 사양

- KiCad 8, 2층, FR-4 1.6 mm, 동박 1 oz, HASL 또는 ENIG
- 크기 목표: 100 × 70 mm 이하 (만능기판 시제품 92 × 67 mm 기준)
- 모서리 M3 장착 구멍 4개 (외곽에서 3.5 mm, 주변 Ø6.5 mm 동박 금지)
- **Pi Zero 2 W(65 × 30 mm)는 J2 소켓(높이 8.5 mm) 위에 꽂힘.** Pi 투영 영역 아래에는 높이 6 mm 이하 부품만 배치 (U3, 1206/0805 커패시터, 축형 저항 등). Pi M2.5 고정 구멍 위치·J2 위치는 Raspberry Pi Zero 2 W 공식 기구 도면 기준으로 정렬
- Pi의 SD 카드 슬롯 쪽 끝과 무선 안테나 쪽 끝은 기판 외곽 쪽으로 (가리지 않게)

## 4. 220 V 영역 규칙 (가장 중요)

- **220 V 넷**: `AC_L`, `AC_N`, `L_F`, `L_HLK`, `N_HLK`, `RN_M1`, `RN_M2`, `RL_M1`, `RL_M2`, `ZMPT_P1`, `ZMPT_P2`
- 220 V 넷 ↔ 그 밖의 모든 넷: **연면거리·공간거리 6.4 mm 이상**
- 220 V 넷끼리 (L ↔ N): 2.5 mm 이상
- T1(ZMPT101B)의 1차 핀(P1*, P2)과 2차 핀(S1*, S2) 사이, PS1(HLK-20M05)의 AC 핀과 DC 핀 사이에 **밀링 슬롯(폭 1.0 mm 이상)**
- 220 V 영역에는 GND 동박 채우기 금지, 비아 금지(필요 시 영역 내부에서만)
- 트랙 폭: `AC_L`, `AC_N`, `L_F`, `L_HLK`, `N_HLK` 1.0 mm 이상 / ZMPT 다리(`RN_*`, `RL_*`, `ZMPT_P*`) 0.5 mm
- 실크: 220 V 영역 외곽선과 "⚠ 220V" 표기
- 2s2p 저항(R1A~D, R2A~D)은 다리별로 모아서 배치. 각 저항 양단 전압은 약 55 Vrms

## 5. 저압부 규칙

- 넷 클래스
  - PWR: `+5V_RAW`, `+5V`, `GND` — 1.5 mm (Pi 최대 약 2.5 A)
  - P3V3: `+3V3`, `+3V3A`, `+5V_LDO`, `+3V3_PI` — 0.5 mm
  - SIG: 나머지 — 0.25 mm
- GND: 저압부 전체 하단층 GND 동박. **A는 AGND 영역을 U3·아날로그 입력부(R3~R8, C20, C21, C5, C6) 아래에 따로 두고 NT1로 U3 4·5번 핀 아래에서만 GND와 연결**
- C20(10 nF C0G)은 U3 10·11번 핀에서 2 mm 이내, C6(AVDD)·C7(DVDD)도 각 핀 2 mm 이내
- `ZMPT_S1`/`ZMPT_S2` → R5/R6 → `ADC_AIN0`/`ADC_AIN1`은 나란히 짧게 (차동 쌍처럼). SPI·DRDY 선과 교차·평행 금지
- 47 Ω 직렬저항(R9~R13, B는 R5~R8)은 신호를 내보내는 쪽 가까이 (Pi 출력은 J2 쪽, ADC 출력 DOUT·DRDY는 U3 쪽)
- C1(220 µF)·C2는 PS1 +Vo 바로 옆, F2·D1은 C1 다음, J2 5 V 핀 앞
- B: J3·J4는 기판 가장자리. J4 옆에 NT2

## 6. 커스텀 풋프린트 (EBM.pretty 라이브러리로 먼저 작성)

| 이름 | 부품 | 핀 정의 | 치수 |
|---|---|---|---|
| `EBM:ZMPT101B` | T1 | 1 P1*, 2 P2, 3 S1*, 4 S2 (P1*–S2 같은 행) | 본체 19.2×16.7×18.6 mm, 핀 Ø0.8 → 구멍 1.1 mm, P–S 열 10.0 mm, 행 12.7 mm |
| `EBM:HLK-20M05` | PS1 | 1·2 AC, 3 −Vo, 4 +Vo | 본체 56×32×22.5 mm, 핀 좌표는 데이터시트 외형도 |
| `EBM:CMC_UU10.5` | L1 | 1–2 권선A(L), 3–4 권선B(N) | 구매품 데이터시트 |
| `EBM:PTC_Radial_P5.10mm` | F2 | 1, 2 | 리드 간격 5.1 mm, 본체 약 7.4×3 mm |

치수를 모르는 핀 좌표는 추측하지 말고 TODO로 남겨 사람에게 확인 요청.

## 7. Raspberry Pi 핀 (J2)

| 핀 | 기능 | A | B |
|---|---|---|---|
| 2, 4 | 5V 입력 | +5V | +5V |
| 6, 9, 14, 20, 25, 30, 34, 39 | GND | GND | GND |
| 19 / 21 / 23 / 24 | SPI0 MOSI / MISO / SCLK / CE0 | ADS1220 | 모듈 |
| 22 | GPIO25 | ADS1220 DRDY | — |
| 18 | GPIO24 | — | 모듈 RST/PD |
| 1, 17 | 3V3 출력 | 미사용 | +3V3_PI (모듈 I/O·CS 풀업) |
| 8 / 10 | UART TXD / RXD | J5 (LTE 모뎀, 선택) | J5 |

## 8. 펌웨어 참고

- A: ADS1220 SPI 모드 1. RESET(0x06) → REG0 0x04 (AIN0−AIN1, 이득 4) · REG1 0xD4 (2000 SPS 터보, 연속) · REG2 0x00 (내부 2.048 V) · REG3 0x00 → START(0x08). 내부 발진기(±2 %)이므로 DRDY 하강마다 시각을 기록해 실제 샘플레이트를 실측·보정
- B: ADS8688 SPI 모드 1, 32비트 프레임. 채널 0 범위 레지스터(0x05) = 0x02(±2.56 V). 샘플 시점 = CS 하강 → Pi가 일정 간격으로 CS를 내려야 함

## 9. 열린 항목

- PS1·L1 핀 좌표 (데이터시트 외형도 필요)
- B: 모듈 I/O 전압. 5 V 고정이면 74HCT125 레벨 변환 + MISO 분압(2.2 kΩ/3.3 kΩ) 추가
- B: 모듈 칩이 ADS8688A면 ±0.64 V 범위 사용 가능
