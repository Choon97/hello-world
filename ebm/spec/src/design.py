# -*- coding: utf-8 -*-
"""EBM 전압측정 보드 — PCB용 단일 소스 (부품·풋프린트·핀별 넷)
A: ZMPT101B + ADS1220 (본기판 실장)
B: ZMPT101B + ADS8688 완제품 모듈 (헤더로 연결)
공통: HLK-20M05 + Raspberry Pi Zero 2 W (2x20 소켓)
"""

FP_R = 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal'
FP_R_RN60 = 'Resistor_THT:R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal'
FP_C1206 = 'Capacitor_SMD:C_1206_3216Metric'
FP_C0805 = 'Capacitor_SMD:C_0805_2012Metric'

# 공통 부품 정의 ----------------------------------------------------------------
# p(ref, value, desc, mpn, dm_code, footprint, pins{num:(name, net)}, note, dnp, custom_fp)


def P(ref, value, desc, mpn, dm, fp, pins, note='', dnp=False, custom=False, group=''):
    return dict(ref=ref, value=value, desc=desc, mpn=mpn, dm=dm, fp=fp, pins=pins, note=note, dnp=dnp, custom=custom, group=group)


def R56(ref, a, b, grp):
    return P(ref, '56k 0.1%', '저항 56 kΩ 1/4 W B급(±0.1 %) 금속피막', 'MFR0623BACV5602 (Viking)', '39029', FP_R,
             {1: ('1', a), 2: ('2', b)}, '2s2p 구성 (다리당 4개). 개당 약 0.054 W', group=grp)


def common_parts():
    g1, g2, g3 = '① AC 입력·보호 (220 V)', '② ZMPT 1차 전류제한 (220 V)', '③ 5 V 출력·Pi 보호'
    parts = [
        P('J1', 'AC IN', 'AC 입력 단자대 2P 5.08 mm', '282837-2 (TE)', '10538696', 'TerminalBlock:TerminalBlock_bornier-2_P5.08mm',
          {1: ('L', 'AC_L'), 2: ('N', 'AC_N')}, '구매품 도면으로 핀 간격·외형 확인', group=g1),
        P('F1', 'T2A', '퓨즈 2 A 250 VAC 지연형 TR5', '37212000411 (Littelfuse 372)', '16208611', 'Fuse:Fuse_Littelfuse_372_D8.50mm',
          {1: ('1', 'AC_L'), 2: ('2', 'L_F')}, 'HLK-20M05 데이터시트 권장 2A/250Vac 지연형', group=g1),
        P('RV1', '10D561K', '바리스터 560 V Ø10', 'MOV-10D561K', '15989491', 'Varistor:RV_Disc_D12mm_W4.2mm_P7.5mm',
          {1: ('1', 'L_F'), 2: ('2', 'AC_N')}, '', group=g1),
        P('CX1', '220nF X2', 'X2 커패시터 0.22 µF 275 VAC', '890324023028CS (Würth)', '7510940', 'Capacitor_THT:C_Rect_L13.0mm_W8.0mm_P10.00mm_FKS3_FKP3',
          {1: ('1', 'L_F'), 2: ('2', 'AC_N')}, 'EMC용 (HLK 데이터시트 권장)', group=g1),
        P('L1', '10mH CMC', '공통모드 초크 10 mH', 'UU10.5Y-10mH', '16133607', 'EBM:CMC_UU10.5',
          {1: ('A1', 'L_F'), 2: ('A2', 'L_HLK'), 3: ('B1', 'AC_N'), 4: ('B2', 'N_HLK')},
          '커스텀 풋프린트: 구매품 데이터시트의 핀 배치로 작성. 1-2 / 3-4가 각 권선, 점(•) 방향 동일하게', custom=True, group=g1),
        P('PS1', 'HLK-20M05', 'AC-DC 모듈 5 V 4 A 20 W', 'HLK-20M05 (Hi-Link)', '15333457', 'EBM:HLK-20M05',
          {1: ('AC', 'L_HLK'), 2: ('AC', 'N_HLK'), 3: ('-Vo', 'GND'), 4: ('+Vo', '+5V_RAW')},
          '커스텀 풋프린트: 본체 56×32×22.5 mm, 핀 위치는 데이터시트 외형도로 작성', custom=True, group=g1),
        P('T1', 'ZMPT101B', '전류형 전압변압기 2 mA:2 mA', 'ZMPT101B', '15037503', 'EBM:ZMPT101B',
          {1: ('P1*', 'ZMPT_P1'), 2: ('P2', 'ZMPT_P2'), 3: ('S1*', 'ZMPT_S1'), 4: ('S2', 'ZMPT_S2')},
          '커스텀 풋프린트: 본체 19.2×16.7 mm, 핀 Ø0.8 (구멍 1.1 mm), 1차(P)–2차(S) 열 간격 10.0 mm, '
          'P1*–P2 행 간격 12.7 mm. P1*와 S2가 같은 행, P2와 S1*가 같은 행', custom=True, group=g2),
        # N 다리 2s2p
        R56('R1A', 'AC_N', 'RN_M1', g2), R56('R1B', 'RN_M1', 'ZMPT_P1', g2),
        R56('R1C', 'AC_N', 'RN_M2', g2), R56('R1D', 'RN_M2', 'ZMPT_P1', g2),
        # L 다리 2s2p
        R56('R2A', 'L_F', 'RL_M1', g2), R56('R2B', 'RL_M1', 'ZMPT_P2', g2),
        R56('R2C', 'L_F', 'RL_M2', g2), R56('R2D', 'RL_M2', 'ZMPT_P2', g2),
        # 5 V
        P('C1', '220uF 16V', '전해 220 µF 16 V 저ESR', 'EEU-FR1C221 (Panasonic)', '16139756', 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm',
          {1: ('+', '+5V_RAW'), 2: ('-', 'GND')}, 'HLK 출력 바로 옆', group=g3),
        P('C2', '10uF', 'MLCC 10 µF 25 V X7R 1206', 'CL31B106KAHNFNE (Samsung)', '15972909', FP_C1206,
          {1: ('1', '+5V_RAW'), 2: ('2', 'GND')}, '', group=g3),
        P('F2', 'RXEF250', 'PTC 리셋퓨즈 2.5 A 유지', 'RXEF250 (Littelfuse)', '16074196', 'EBM:PTC_Radial_P5.10mm',
          {1: ('1', '+5V_RAW'), 2: ('2', '+5V')}, '커스텀(또는 동일 리드간격 라이브러리): 리드간격 5.1 mm, 본체 약 7.4×3 mm', custom=True, group=g3),
        P('D1', 'P6KE6.8A', 'TVS 단방향 6.8 V', 'P6KE6.8A', '15983878', 'Diode_THT:D_DO-15_P12.70mm_Horizontal',
          {1: ('K', '+5V'), 2: ('A', 'GND')}, '띠(캐소드) = +5V', group=g3),
    ]
    return parts


PI_GND = [6, 9, 14, 20, 25, 30, 34, 39]


def pi_header(cfg):
    pins = {}
    for n in range(1, 41):
        pins[n] = ('', None)
    names = {1: '3V3', 17: '3V3', 2: '5V', 4: '5V', 19: 'GPIO10_MOSI', 21: 'GPIO9_MISO', 23: 'GPIO11_SCLK', 24: 'GPIO8_CE0',
             22: 'GPIO25', 18: 'GPIO24', 8: 'GPIO14_TXD', 10: 'GPIO15_RXD'}
    for g in PI_GND:
        names[g] = 'GND'
    for n, nm in names.items():
        pins[n] = (nm, None)
    nets = {2: '+5V', 4: '+5V', 19: 'SPI_MOSI', 21: 'SPI_MISO', 23: 'SPI_SCLK', 24: 'SPI_CE0', 8: 'PI_TXD', 10: 'PI_RXD'}
    for g in PI_GND:
        nets[g] = 'GND'
    if cfg == 'A':
        nets[22] = 'PI_GPIO25'
    else:
        nets[18] = 'PI_GPIO24'
        nets[1] = '+3V3_PI'
        nets[17] = '+3V3_PI'
    for n, net in nets.items():
        pins[n] = (pins[n][0], net)
    g = '⑥ Raspberry Pi · 커넥터'
    return [
        P('J2', 'Pi 40P', '2×20 암 소켓 2.54 mm (높이 8.5 mm)', '2×20 핀소켓', '-', 'Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical',
          pins, 'Pi Zero 2 W를 위에 꽂음. Pi 쪽에는 2×20 수 헤더를 아래로 납땜', group=g),
        P('J5', 'LTE', '1×4 핀헤더 (LTE 모뎀 UART, 선택)', '1×40 핀헤더에서 절단', '-', 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
          {1: ('5V', '+5V'), 2: ('GND', 'GND'), 3: ('TXD', 'PI_TXD'), 4: ('RXD', 'PI_RXD')}, '선택 (DNP 가능). 모뎀 TX↔Pi RX 교차 연결은 케이블에서', dnp=True, group=g),
    ]


def parts_A():
    g4, g5, g6 = '④ 3.3 V 전원 (ADC 전용)', '⑤ 아날로그 입력부', '⑦ ADC · 디지털'
    R = lambda ref, val, a, b, note, grp, mpn='1/4W 1% 축형', dm='', fp=FP_R: P(ref, val, f'저항 {val} 1/4 W ±1 %', mpn, dm, fp, {1: ('1', a), 2: ('2', b)}, note, group=grp)
    a = common_parts() + pi_header('A') + [
        R('R15', '47', '+5V', '+5V_LDO', 'RC 필터 (페라이트 비드 대체)', g4, dm='1988'),
        P('C3', '10uF', 'MLCC 10 µF 25 V X7R 1206', 'CL31B106KAHNFNE', '15972909', FP_C1206, {1: ('1', '+5V_LDO'), 2: ('2', 'GND')}, 'LDO 입력', group=g4),
        P('U1', 'MCP1700-3302E/TO', 'LDO 3.3 V 250 mA', 'MCP1700-3302E/TO (Microchip)', '6908155', 'Package_TO_SOT_THT:TO-92_Inline',
          {1: ('GND', 'GND'), 2: ('VIN', '+5V_LDO'), 3: ('VOUT', '+3V3')}, 'TO-92 핀: 1 GND, 2 VIN, 3 VOUT (데이터시트로 확인)', group=g4),
        P('C4', '1uF', 'MLCC 1 µF 16 V X7R 0805', 'AC0805KKX7R7BB105 (Yageo)', '16110239', FP_C0805, {1: ('1', '+3V3'), 2: ('2', 'GND')}, 'LDO 출력 (안정성 필수)', group=g4),
        R('R16', '47', '+3V3', '+3V3A', 'RC 필터 (페라이트 비드 대체). AVDD 약 0.7 mA → 강하 약 33 mV', g4, dm='1988'),
        P('C5', '10uF', 'MLCC 10 µF 25 V X7R 1206', 'CL31B106KAHNFNE', '15972909', FP_C1206, {1: ('1', '+3V3A'), 2: ('2', 'AGND')}, '', group=g4),
        P('C6', '100nF', 'MLCC 0.1 µF 50 V X7R 1206', '12065C104JAT2A (AVX)', '16117855', FP_C1206, {1: ('1', '+3V3A'), 2: ('2', 'AGND')}, 'U3 12–5번 핀 바로 옆', group=g4),
        P('C7', '100nF', 'MLCC 0.1 µF 50 V X7R 1206', '12065C104JAT2A (AVX)', '16117855', FP_C1206, {1: ('1', '+3V3'), 2: ('2', 'GND')}, 'U3 13–4번 핀 바로 옆', group=g4),
        P('R3', '49.9', '부담저항 49.9 Ω 1 % 50 ppm', 'RN60C49R9FB14 (Vishay Dale)', '16213910', FP_R_RN60, {1: ('1', 'ZMPT_S2'), 2: ('2', 'BIAS')}, '합 99.8 Ω (ZMPT101B 정확도 기준 100 Ω)', group=g5),
        P('R4', '49.9', '부담저항 49.9 Ω 1 % 50 ppm', 'RN60C49R9FB14 (Vishay Dale)', '16213910', FP_R_RN60, {1: ('1', 'ZMPT_S1'), 2: ('2', 'BIAS')}, '', group=g5),
        R('R5', '1k', 'ZMPT_S2', 'ADC_AIN0', '입력 필터', g5, dm='2014'),
        R('R6', '1k', 'ZMPT_S1', 'ADC_AIN1', '입력 필터', g5, dm='2014'),
        P('C20', '10nF C0G', 'MLCC 10 nF 50 V C0G 방사형', 'FG18C0G1H103JNT00 (TDK)', '16213925', 'Capacitor_THT:C_Disc_D3.8mm_W2.6mm_P2.50mm',
          {1: ('1', 'ADC_AIN0'), 2: ('2', 'ADC_AIN1')}, 'U3 11–10번 핀 바로 옆. 반드시 C0G', group=g5),
        R('R7', '10k', '+3V3A', 'BIAS', '바이어스 분압 → 1.65 V', g5, dm='2034'),
        R('R8', '10k', 'BIAS', 'AGND', '바이어스 분압', g5, dm='2034'),
        P('C21', '10uF', 'MLCC 10 µF 25 V X7R 1206', 'CL31B106KAHNFNE', '15972909', FP_C1206, {1: ('1', 'BIAS'), 2: ('2', 'AGND')}, '', group=g5),
        P('U3', 'ADS1220IPWR', '24비트 ADC, 내부 발진기·기준전압', 'ADS1220IPWR (TI)', '16137991', 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm',
          {1: ('SCLK', 'ADC_SCLK'), 2: ('CS', 'ADC_CS'), 3: ('CLK', 'GND'), 4: ('DGND', 'GND'), 5: ('AVSS', 'AGND'),
           6: ('AIN3/REFN1', None), 7: ('AIN2', None), 8: ('REFN0', None), 9: ('REFP0', None),
           10: ('AIN1', 'ADC_AIN1'), 11: ('AIN0', 'ADC_AIN0'), 12: ('AVDD', '+3V3A'), 13: ('DVDD', '+3V3'),
           14: ('DRDY', 'ADC_DRDY'), 15: ('DOUT/DRDY', 'ADC_DOUT'), 16: ('DIN', 'ADC_DIN')},
          'CLK(3)=DGND → 내부 발진기. 6~9번 미연결(반드시 띄움). PCB에 직접 실장 → 변환기판 불필요', group=g6),
        R('R9', '47', 'SPI_SCLK', 'ADC_SCLK', 'SPI 직렬', g6, dm='1988'),
        R('R10', '47', 'SPI_CE0', 'ADC_CS', 'SPI 직렬', g6, dm='1988'),
        R('R11', '47', 'SPI_MOSI', 'ADC_DIN', 'SPI 직렬', g6, dm='1988'),
        R('R12', '47', 'ADC_DOUT', 'SPI_MISO', 'SPI 직렬', g6, dm='1988'),
        R('R13', '47', 'ADC_DRDY', 'PI_GPIO25', 'DRDY 직렬', g6, dm='1988'),
        R('R14', '10k', 'ADC_CS', '+3V3', 'CS 풀업 (Pi 부팅 중 비선택)', g6, dm='2034'),
        P('NT1', 'NetTie', 'AGND–GND 1점 연결', '-', '-', 'NetTie:NetTie-2_SMD_Pad0.5mm', {1: ('1', 'AGND'), 2: ('2', 'GND')},
          'U3 4·5번 핀 아래에 배치', group=g6),
    ]
    return a


def parts_B():
    g5, g6 = '⑤ 아날로그 입력부', '⑦ ADS8688 모듈 연결'
    R = lambda ref, val, a, b, note, grp, dm='': P(ref, val, f'저항 {val} 1/4 W ±1 %', '1/4W 1% 축형', dm, FP_R, {1: ('1', a), 2: ('2', b)}, note, group=grp)
    b = common_parts() + pi_header('B') + [
        P('R3', '49.9', '부담저항 49.9 Ω 1 % 50 ppm', 'RN60C49R9FB14 (Vishay Dale)', '16213910', FP_R_RN60, {1: ('1', 'ZMPT_S2'), 2: ('2', 'BURDEN_MID')}, '직렬 합 99.8 Ω', group=g5),
        P('R4', '49.9', '부담저항 49.9 Ω 1 % 50 ppm', 'RN60C49R9FB14 (Vishay Dale)', '16213910', FP_R_RN60, {1: ('1', 'BURDEN_MID'), 2: ('2', 'ZMPT_S1')}, '', group=g5),
        P('NT2', 'NetTie', 'ZMPT_S1(신호 기준)–GND 1점 연결', '-', '-', 'NetTie:NetTie-2_SMD_Pad0.5mm', {1: ('1', 'ZMPT_S1'), 2: ('2', 'GND')},
          'J4 2번 핀 옆에 배치 (단일 입력의 기준점)', group=g5),
        P('J4', 'AIN', '1×2 핀헤더 (모듈 AIN0 단자대로)', '1×40 핀헤더에서 절단', '-', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
          {1: ('AIN', 'ZMPT_S2'), 2: ('AGND', 'ZMPT_S1')}, '꼬임선으로 모듈 AIN0 / AGND 단자', group=g5),
        P('J3', 'MOD', '1×8 핀헤더 (ADS8688 모듈)', '1×40 핀헤더에서 절단', '-', 'Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical',
          {1: ('5V', '+5V'), 2: ('GND', 'GND'), 3: ('SCLK', 'MOD_SCLK'), 4: ('SDI', 'MOD_SDI'), 5: ('SDO', 'MOD_SDO'),
           6: ('CS', 'MOD_CS'), 7: ('RST/PD', 'PI_GPIO24'), 8: ('3V3', '+3V3_PI')},
          '모듈 실물 핀 이름과 대조. 8번 3.3 V는 모듈에 I/O 전원 핀이 있을 때만 연결', group=g6),
        P('C3', '10uF', 'MLCC 10 µF 25 V X7R 1206', 'CL31B106KAHNFNE', '15972909', FP_C1206, {1: ('1', '+5V'), 2: ('2', 'GND')}, 'J3 1–2번 옆', group=g6),
        R('R5', '47', 'SPI_SCLK', 'MOD_SCLK', 'SPI 직렬', g6, '1988'),
        R('R6', '47', 'SPI_MOSI', 'MOD_SDI', 'SPI 직렬', g6, '1988'),
        R('R7', '47', 'MOD_SDO', 'SPI_MISO', 'SPI 직렬 (모듈 I/O 5 V면 분압으로 교체)', g6, '1988'),
        R('R8', '47', 'SPI_CE0', 'MOD_CS', 'SPI 직렬', g6, '1988'),
        R('R9', '10k', 'MOD_CS', '+3V3_PI', 'CS 풀업', g6, '2034'),
    ]
    return b


CFG = {'A': parts_A, 'B': parts_B}


def nets_of(parts):
    nets = {}
    for p in parts:
        for num, (nm, net) in p['pins'].items():
            if net:
                nets.setdefault(net, []).append((p['ref'], num, nm))
    return nets


def check(parts):
    refs = [p['ref'] for p in parts]
    assert len(refs) == len(set(refs)), 'duplicate ref'
    nets = nets_of(parts)
    bad = {n: v for n, v in nets.items() if len(v) < 2}
    return nets, bad


if __name__ == '__main__':
    for k, f in CFG.items():
        nets, bad = check(f())
        print(k, len(f()), 'parts', len(nets), 'nets', 'single-pin nets:', bad)
