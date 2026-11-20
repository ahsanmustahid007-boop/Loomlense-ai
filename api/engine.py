import io
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd


COLUMNS = ['date', 'line', 'fabric', 'planned_units', 'actual_units', 'planned_kg', 'issued_kg', 'waste_kg', 'received_kg', 'opening_kg', 'cost_bdt_kg']
NUMERIC = COLUMNS[3:]


def demo():
    rows = []
    fabrics = ['Cotton jersey', 'French terry', 'Rib knit', 'Interlock']
    stock = [14500, 9400, 7600, 8200]
    for day in range(30):
        for i, fabric in enumerate(fabrics):
            plan = 2600 + 220 * math.sin(day * .48) + day * 18 + i * 38
            units = round(plan * (.91 + .05 * math.sin(day * .61 + i)))
            issued = round(units * (.21 + i * .012), 1)
            if i == 2 and day == 24:
                issued = round(issued * 1.28, 1)
            rate = .052 + .011 * math.cos(day * .52 + i)
            if i == 1 and day in [19, 26, 28]:
                rate = .142 + day * .0003
            received = 2100 if day % 4 == 0 else 0
            rows.append(dict(zip(COLUMNS, [str(date(2026, 10, 1) + timedelta(days=day)), f'Line {i + 1:02}', fabric, round(plan), units, round(plan * (.205 + i * .011), 1), issued, round(rate * issued, 1), received, round(stock[i], 1), 395 + i * 38])))
            stock[i] += received - issued
    return rows


def parse(raw, filename):
    if filename.lower().endswith('.xlsx'):
        df = pd.read_excel(io.BytesIO(raw), engine='openpyxl')
    elif filename.lower().endswith('.csv'):
        df = pd.read_csv(io.BytesIO(raw), encoding='utf-8-sig')
    else:
        raise ValueError('Choose a CSV or XLSX workbook.')
    df.columns = [str(c).strip().lower() for c in df.columns]
    missing = set(COLUMNS) - set(df)
    if missing:
        raise ValueError('Missing columns: ' + ', '.join(sorted(missing)))
    if not 1 <= len(df) <= 50000:
        raise ValueError('Use between 1 and 50,000 records.')
    df = df[COLUMNS].copy()
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    for col in ['line', 'fabric']:
        df[col] = df[col].fillna('').astype(str).str.strip()
    df['date'] = pd.to_datetime(df.date, errors='coerce', format='mixed').dt.strftime('%Y-%m-%d')
    invalid = (df.isna().any(axis=1) | ~np.isfinite(df[NUMERIC]).all(axis=1) | (df[NUMERIC] < 0).any(axis=1)
               | (df.waste_kg > df.issued_kg) | (df.issued_kg > df.opening_kg + df.received_kg)
               | (df.planned_units % 1 != 0) | (df.actual_units % 1 != 0)
               | df.line.eq('') | df.fabric.eq('') | df.duplicated(['date', 'line', 'fabric'], keep=False))
    if invalid.any():
        raise ValueError(f'Check spreadsheet row {int(df.index[invalid][0]) + 2}. Use valid dates, whole unit counts, available stock, and one record per date, line and fabric.')
    return df.to_dict('records')


def analyze(rows, start=None, end=None, line=None):
    df = pd.DataFrame(rows).sort_values('date')
    if start:
        df = df[df.date >= start]
    if end:
        df = df[df.date <= end]
    if line:
        df = df[df.line == line]
    if df.empty:
        raise ValueError('No records match this period and line.')
    df = df.copy()
    df['loss'] = df.waste_kg * df.cost_bdt_kg
    df['closing'] = df.opening_kg + df.received_kg - df.issued_kg
    def stats(group):
        s = group[NUMERIC + ['loss']].sum()
        return dict(units=int(s.actual_units), plan=int(s.planned_units), issued=round(s.issued_kg, 1),
                    waste=round(s.waste_kg, 1), loss=round(s.loss), plannedKg=round(s.planned_kg, 1),
                    rate=round(100 * s.waste_kg / s.issued_kg, 2) if s.issued_kg else None,
                    attainment=round(100 * s.actual_units / s.planned_units, 1) if s.planned_units else None)
    flags = []
    consumption_flags = []
    for (line_name, fabric), group in df.groupby(['line', 'fabric']):
        history = []
        per_piece = []
        for r in group.itertuples():
            if not r.issued_kg:
                continue
            if r.actual_units:
                usage = r.issued_kg / r.actual_units
                if len(per_piece) >= 5:
                    ref = np.array(per_piece[-20:])
                    base = float(np.median(ref))
                    limit = base + max(base * .1, 3 * 1.4826 * float(np.median(abs(ref - base))))
                    if usage > limit:
                        consumption_flags.append(dict(date=r.date, line=line_name, fabric=fabric, actual=round(usage, 3), baseline=round(base, 3), excess=round((usage-base)*r.actual_units, 1)))
                per_piece.append(usage)
            rate = r.waste_kg / r.issued_kg
            if len(history) >= 5:
                ref = np.array(history[-20:])
                median = float(np.median(ref))
                threshold = median + max(.02, 3 * 1.4826 * float(np.median(abs(ref - median))))
                if rate > threshold:
                    flags.append(dict(date=r.date, line=line_name, fabric=fabric, rate=round(rate * 100, 1), baseline=round(median * 100, 1), excess=round((rate - median) * r.issued_kg, 1), impact=round((rate - median) * r.issued_kg * r.cost_bdt_kg)))
            history.append(rate)
    fabrics = []
    for name, g in df.groupby('fabric'):
        fabrics.append(dict(name=name, stock=round(g.groupby('line').tail(1).closing.sum(), 1), **stats(g)))
    return dict(totals=stats(df), trend=[dict(date=d, **stats(g)) for d, g in df.groupby('date')],
                fabrics=sorted(fabrics, key=lambda f: -f['issued']), lines=[dict(name=n, **stats(g)) for n, g in df.groupby('line')],
                consumptionAlerts=consumption_flags, alerts=sorted(flags, key=lambda a: a['date'], reverse=True), records=len(df), start=df.date.min(), end=df.date.max())

