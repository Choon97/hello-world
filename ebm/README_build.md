# EBM A/B PCB — 생성 방법과 설계 메모

`spec/`의 설계 패키지(EBM_A/B_design.json)를 원본으로, 스크립트가 KiCad 10 보드를 만들고
배치 → 자동 배선(Freerouting) → GND 채우기 → DRC → 제조 파일까지 출력합니다.

## 다시 만들기

```bash
# 저장된 자동 배선(routes/*.ses)을 그대로 다시 불러오기 (빠름)
REUSE_SES=1 bash tools/run.sh A
REUSE_SES=1 bash tools/run.sh B
# 배치를 바꿨다면 Freerouting으로 다시 배선
FREEROUTING_JAR=/path/freerouting-2.1.0.jar bash tools/run.sh A
# 거버/드릴/좌표/BOM/3D 이미지
bash tools/fab.sh A
bash tools/fab.sh B
```

| 파일 | 역할 |
|---|---|
| `tools/make_footprints.py` | 커스텀 풋프린트 4종(`EBM.pretty`) 생성 |
| `tools/build.py` | design.json → 보드(넷, 배치, 외곽, 슬롯, 구멍, 절연 띠, 넷 클래스) |
| `tools/ebm.kicad_dru` | 220 V ↔ 저전압 6.4 mm 간격 규칙 |
| `tools/route.py` | Specctra 내보내기 → Freerouting → 가져오기 |
| `tools/finish.py` | 저전압 영역 GND 채우기, A는 AGND 섬(NT1로만 연결) |
| `tools/fixups.py` | A: 자동 배선이 남긴 연결 3개 보완 |
| `tools/fab.sh` | 제조 파일 출력 → `fab/EBM_X/` |
| `tools/view.py` | 배치 미리보기 PNG |
| `tools/hvcheck.py` | 220 V ↔ 저전압, L ↔ N 구리 간격 독립 검사 |

## 배치 (70 × 100 mm, 2층)

위에서 아래로:
- 0–6 mm: 기판 가장자리 커넥터 (J5, B는 J3·J4·NT2)
- 6–36 mm: Pi Zero 2 W 영역 (J2 2×20). 아래에는 높이 6 mm 이하 부품만
- 36–45 mm: 저전압 띠 — PS1 +Vo 옆 C2·C1, 그다음 F2 → D1 → J2 5 V
- 45–51.4 mm: 절연 띠 (구리·배선 금지), PS1·T1 밑 밀링 슬롯 1.2 mm
- 51.4–100 mm: 220 V 영역. 2s2p 분압 저항(N 다리 왼쪽, L 다리 T1 P2 밑), CX1, RV1, F1, L1, J1(아래 가장자리, 전선 입구 아래쪽)

검증 결과 (A·B 모두): KiCad DRC 오류 0 / 미연결 0. 220 V 구리 ↔ 저전압 구리 최소 6.9 mm,
L ↔ N 최소 2.5 mm (J1 단자 자체 핀 간격 2.48 mm 제외). 남은 경고는 실크 겹침뿐입니다.

## 원 설계와 다른 점 / 확인 필요

- **KiCad 10 형식**입니다 (README는 KiCad 8 기준). KiCad 8에서는 열리지 않습니다. 거버는 버전과 무관합니다.
- **J2 소켓 풋프린트**: 패키지의 `PinSocket_2x20`을 그대로 윗면에 쓰면 위에서 봤을 때 Pi 핀 배열과
  좌우가 뒤집혀 1번(3.3 V)과 2번(5 V) 줄이 바뀝니다. 같은 구멍 배치의 `PinHeader_2x20` 패턴을 써서
  위에서 본 배열이 Pi와 같도록 했습니다 (2번이 기판 가장자리 쪽 줄, 1번이 안쪽 줄). 소켓 부품은 그대로 2×20 소켓.
- **J1**: KiCad 10에 `TerminalBlock_bornier-2_P5.08mm`가 없어 같은 5.08 mm 피치의
  `Phoenix MKDS-1,5-2-5.08` 풋프린트로 대체 (TE 282837-2와 구멍 간격 동일, 외형은 실물로 확인).
- **C_Rect_L13.0mm_W8.0mm_P10.00mm_FKS3_FKP3** → KiCad 10 이름 `..._FKS3_FKP3_MKS4` (같은 치수).
- **HLK-20M05**: 56 × 32 mm, 핀 간격 51 mm(길이) / AC 9 mm / DC 27 mm — 데이터시트 기준
  (rhydolabz HLK-20M05.pdf 15쪽). 제조사 공차 ±8%라 실물 확인 권장.
- **CMC UU10.5Y-10mH**: 핀 10 × 13 mm — Coilmaster UU10.5LF 데이터시트 치수. 실제 부품(Fenghua)으로 확인 필요.
- **ZMPT101B**: 핀 위치는 README 치수, 몸체 방향(16.7 × 19.2 mm)은 가정. 실물로 확인 필요.
- **Pi Zero 2 W 헤더/고정 구멍 위치**: 공식 기구 도면 수치(구멍 58 × 23 mm, 1번 핀 위치)를 썼습니다.
  주문 전 실물 Pi를 출력물(1:1)에 대보는 것을 권장합니다.
- **B 보드 J3**: 위쪽 가장자리, J5 바로 오른쪽 (1번 +5 V가 왼쪽). J4·NT2는 오른쪽 위 가장자리.
- **L1 위치**: B는 자동 배선을 위해 A보다 0.3 mm 위에 있습니다 (나머지 배치는 A·B 동일).
- **A의 수동 보완 배선** (`tools/fixups.py`): U3 DVDD→C7, PS1 +Vo→C1, NT1 GND→U3 4번 핀.
- BOM(`fab/*/EBM_X-bom.csv`)의 Footprint 열은 패키지 원래 이름입니다 (위 대체 사항 참고).
