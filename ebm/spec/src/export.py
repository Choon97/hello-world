# -*- coding: utf-8 -*-
"""design.py → 부품목록(xlsx/csv), 넷리스트(csv/json), KiCad 넷리스트(.net)"""
import csv, json, os, datetime
from collections import OrderedDict
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from design import CFG, nets_of, check

OUT = '/home/claude/pcb/out/'
os.makedirs(OUT, exist_ok=True)
FONT = 'Arial'
thin = Side(style='thin', color='999999')
BRD = Border(left=thin, right=thin, top=thin, bottom=thin)
HFILL = PatternFill('solid', fgColor='1F3864')
SFILL = PatternFill('solid', fgColor='D9E2F3')
HVFILL = PatternFill('solid', fgColor='FCE4D6')
DNPFILL = PatternFill('solid', fgColor='F2F2F2')


def natural(ref):
    import re
    m = re.match(r'([A-Z]+)(\d+)([A-Z]?)', ref)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (ref, 0, '')


def bom_rows(parts):
    """같은 MPN·값·풋프린트끼리 묶은 BOM"""
    groups = OrderedDict()
    for p in parts:
        key = (p['group'], p['mpn'], p['value'], p['fp'], p['dnp'])
        groups.setdefault(key, []).append(p)
    rows = []
    for (grp, mpn, val, fp, dnp), ps in groups.items():
        refs = sorted([p['ref'] for p in ps], key=natural)
        rows.append(dict(group=grp, refs=', '.join(refs), qty=len(ps), value=val, desc=ps[0]['desc'], mpn=mpn, dm=ps[0]['dm'],
                         fp=fp, custom=ps[0]['custom'], dnp=dnp, note=ps[0]['note']))
    return rows


def hdr(ws, row, cols, widths):
    for i, (c, w) in enumerate(zip(cols, widths), 1):
        cell = ws.cell(row=row, column=i, value=c)
        cell.font = Font(name=FONT, bold=True, color='FFFFFF', size=10)
        cell.fill = HFILL
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = BRD
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = 28


def write_bom_sheet(ws, cfg, parts):
    ws['A1'] = f'구성 {cfg} — PCB 부품목록 (1대)'
    ws['A1'].font = Font(name=FONT, bold=True, size=14, color='1F3864')
    ws['A2'] = '주황 = 220 V 회로 · 회색 = DNP(선택) · 커스텀 풋프린트 = KiCad 기본 라이브러리에 없어 직접 작성 필요 · 디바이스마트 코드는 현재 장바구니 기준'
    ws['A2'].font = Font(name=FONT, size=9, color='595959')
    cols = ['구분', 'Ref', '수량', '값', '설명', '제조사 품번', '디바이스마트 코드', 'KiCad 풋프린트', '커스텀', 'DNP', '비고']
    widths = [24, 26, 6, 16, 32, 30, 12, 58, 8, 6, 50]
    hdr(ws, 4, cols, widths)
    r = 5
    first = r
    for row in bom_rows(parts):
        vals = [row['group'], row['refs'], row['qty'], row['value'], row['desc'], row['mpn'], row['dm'], row['fp'],
                '예' if row['custom'] else '', '예' if row['dnp'] else '', row['note']]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = Font(name=FONT, size=9.5, color='0000FF' if c == 3 else '000000')
            cell.border = BRD
            cell.alignment = Alignment(vertical='center', wrap_text=True, horizontal='center' if c in (3, 7, 9, 10) else 'left')
            if row['dnp']:
                cell.fill = DNPFILL
            elif '220 V' in row['group']:
                cell.fill = HVFILL
        ws.row_dimensions[r].height = 30
        r += 1
    ws.cell(row=r, column=2, value='합계 (부품 수)').font = Font(name=FONT, bold=True)
    c = ws.cell(row=r, column=3, value=f'=SUM(C{first}:C{r - 1})')
    c.font = Font(name=FONT, bold=True); c.alignment = Alignment(horizontal='center'); c.number_format = '0'
    ws.freeze_panes = 'A5'
    return r


def write_net_sheet(ws, cfg, parts):
    ws['A1'] = f'구성 {cfg} — 넷리스트 (넷 → 핀)'
    ws['A1'].font = Font(name=FONT, bold=True, size=14, color='1F3864')
    hdr(ws, 3, ['넷', 'Ref', '핀', '핀 이름', '부품'], [18, 8, 6, 16, 40])
    val = {p['ref']: f"{p['value']} ({p['mpn']})" for p in parts}
    nets = nets_of(parts)
    r = 4
    for net in sorted(nets, key=lambda n: (not n.startswith(('AC', 'L_', 'N_', 'RN', 'RL', 'ZMPT_P')), n)):
        for ref, num, nm in sorted(nets[net], key=lambda t: (natural(t[0]), t[1])):
            for c, v in enumerate([net, ref, num, nm, val[ref]], 1):
                cell = ws.cell(row=r, column=c, value=v)
                cell.font = Font(name=FONT, size=9.5, bold=(c == 1))
                cell.border = BRD
                if net in ('AC_L', 'AC_N', 'L_F', 'L_HLK', 'N_HLK', 'RN_M1', 'RN_M2', 'RL_M1', 'RL_M2', 'ZMPT_P1', 'ZMPT_P2'):
                    cell.fill = HVFILL
            r += 1
    ws.freeze_panes = 'A4'


def kicad_net(cfg, parts, path):
    """KiCad 6~8 Pcbnew에서 읽을 수 있는 넷리스트 (S-expression, version E)"""
    q = lambda s: '"' + str(s).replace('"', "'") + '"'
    L = ['(export (version "E")',
         f'  (design (source "EBM_{cfg}") (date "{datetime.date.today()}") (tool "EBM design.py"))',
         '  (components']
    for p in sorted(parts, key=lambda p: natural(p['ref'])):
        L.append(f'    (comp (ref {q(p["ref"])}) (value {q(p["value"])}) (footprint {q(p["fp"])})'
                 f' (fields (field (name "MPN") {q(p["mpn"])}) (field (name "Devicemart") {q(p["dm"])})'
                 f' (field (name "DNP") {q("1" if p["dnp"] else "")}))'
                 f' (libsource (lib "EBM") (part {q(p["ref"].rstrip("0123456789ABCD") or p["ref"])}) (description {q(p["desc"])}))'
                 f' (tstamps {q(p["ref"])}))')
    L.append('  )')
    L.append('  (nets')
    nets = nets_of(parts)
    for i, (net, nodes) in enumerate(sorted(nets.items()), 1):
        L.append(f'    (net (code "{i}") (name {q(net)})')
        for ref, num, nm in nodes:
            L.append(f'      (node (ref {q(ref)}) (pin {q(num)}) (pinfunction {q(nm)}))')
        L.append('    )')
    L.append('  )')
    L.append(')')
    open(path, 'w', encoding='utf-8').write('\n'.join(L))


def main():
    wb = Workbook()
    wb.remove(wb.active)
    summary = []
    for cfg, f in CFG.items():
        parts = f()
        nets, bad = check(parts)
        assert not bad, bad
        ws = wb.create_sheet(f'{cfg}_부품목록')
        write_bom_sheet(ws, cfg, parts)
        ws2 = wb.create_sheet(f'{cfg}_넷리스트')
        write_net_sheet(ws2, cfg, parts)
        # CSV
        with open(OUT + f'EBM_{cfg}_BOM.csv', 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh)
            w.writerow(['Group', 'Refs', 'Qty', 'Value', 'Description', 'MPN', 'Devicemart', 'Footprint', 'CustomFootprint', 'DNP', 'Note'])
            for r in bom_rows(parts):
                w.writerow([r['group'], r['refs'], r['qty'], r['value'], r['desc'], r['mpn'], r['dm'], r['fp'], int(r['custom']), int(r['dnp']), r['note']])
        with open(OUT + f'EBM_{cfg}_netlist.csv', 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh)
            w.writerow(['Net', 'Ref', 'Pin', 'PinName'])
            for net in sorted(nets):
                for ref, num, nm in nets[net]:
                    w.writerow([net, ref, num, nm])
        data = dict(config=cfg, parts=[dict(ref=p['ref'], value=p['value'], description=p['desc'], mpn=p['mpn'], devicemart=p['dm'],
                                            footprint=p['fp'], custom_footprint=p['custom'], dnp=p['dnp'], note=p['note'], group=p['group'],
                                            pins={str(k): dict(name=v[0], net=v[1]) for k, v in p['pins'].items()}) for p in parts],
                    nets={n: [dict(ref=r, pin=k, name=m) for r, k, m in v] for n, v in sorted(nets.items())})
        json.dump(data, open(OUT + f'EBM_{cfg}_design.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        kicad_net(cfg, parts, OUT + f'EBM_{cfg}.net')
        summary.append((cfg, len(parts), sum(1 for p in parts if not p['dnp']), len(nets)))
    # 풋프린트 메모 시트
    ws = wb.create_sheet('커스텀_풋프린트', 0)
    ws['A1'] = 'KiCad 기본 라이브러리에 없어 직접 만들어야 하는 풋프린트 (A·B 공통)'
    ws['A1'].font = Font(name=FONT, bold=True, size=13, color='1F3864')
    hdr(ws, 3, ['풋프린트 이름', '부품', '핀 번호 정의', '치수 근거', '확인할 것'], [22, 18, 46, 46, 40])
    rows = [
        ('EBM:ZMPT101B', 'T1 ZMPT101B', '1 = P1*, 2 = P2, 3 = S1*, 4 = S2. P1*–S2 같은 행, P2–S1* 같은 행',
         '승인서: 본체 19.2×16.7×18.6 mm, 핀 Ø0.8, P–S 열 간격 10.0 mm, P1*–P2 행 간격 12.7 mm', '구멍 1.1 mm, 패드 2.0 mm. 1차 2핀과 2차 2핀 사이 슬롯(폭 1 mm 이상) 권장'),
        ('EBM:HLK-20M05', 'PS1 HLK-20M05', '1, 2 = AC / 3 = −Vo / 4 = +Vo', '데이터시트: 본체 56×32×22.5 mm (핀 위치는 외형도 참조)', '실물 또는 데이터시트 외형도로 핀 좌표 확정. AC 쪽–DC 쪽 사이 슬롯 권장'),
        ('EBM:CMC_UU10.5', 'L1 UU10.5Y-10mH', '1–2 = 권선 A (L 라인), 3–4 = 권선 B (N 라인)', '구매품 데이터시트', '핀 간격·권선 방향(점) 확인'),
        ('EBM:PTC_Radial_P5.10mm', 'F2 RXEF250', '1, 2', 'RXEF 데이터시트: 리드 간격 5.1 mm, 본체 약 7.4×3 mm', '라이브러리의 리드간격 5.08 mm 방사형 풋프린트로 대체 가능'),
    ]
    for i, row in enumerate(rows, 4):
        for c, v in enumerate(row, 1):
            cell = ws.cell(row=i, column=c, value=v)
            cell.font = Font(name=FONT, size=9.5)
            cell.border = BRD
            cell.alignment = Alignment(wrap_text=True, vertical='center')
        ws.row_dimensions[i].height = 44
    ws = wb.create_sheet('요약', 0)
    ws['A1'] = 'EBM 전압측정 보드 — PCB 설계용 부품목록 · 넷리스트 (A: ADS1220 / B: ADS8688 모듈)'
    ws['A1'].font = Font(name=FONT, bold=True, size=13, color='1F3864')
    hdr(ws, 3, ['구성', '부품 수 (전체)', '실장 부품 (DNP 제외)', '넷 수'], [12, 16, 20, 10])
    for i, (cfg, n, nf, nn) in enumerate(summary, 4):
        for c, v in enumerate([cfg, n, nf, nn], 1):
            cell = ws.cell(row=i, column=c, value=v)
            cell.font = Font(name=FONT, size=10)
            cell.border = BRD
            cell.alignment = Alignment(horizontal='center')
    notes = ['시트: A_부품목록 · A_넷리스트 · B_부품목록 · B_넷리스트 · 커스텀_풋프린트',
             '같은 내용이 CSV·JSON·KiCad 넷리스트(.net)로도 들어 있음 (설계 패키지 zip)',
             '반영된 결정: 56 kΩ = 1/4 W B급 2s2p(다리당 4개) · 페라이트 비드 → 47 Ω RC 필터 · 커패시터는 장바구니의 SMD(1206/0805) 품번',
             'A: ADS1220을 PCB에 직접 실장 → TSSOP 변환기판(LCQT-TSSOP16) 불필요',
             'B: 모듈 I/O 전압이 5 V 고정이면 레벨 변환(74HCT125 + MISO 분압) 추가 필요 — 모듈 확인 후 결정']
    for i, t in enumerate(notes, 8):
        ws.cell(row=i, column=1, value='• ' + t).font = Font(name=FONT, size=10)
    for w in wb.worksheets:
        w.sheet_view.showGridLines = False
    wb.save(OUT + 'EBM_PCB_부품목록_넷리스트_AB.xlsx')
    print(summary)


if __name__ == '__main__':
    main()
