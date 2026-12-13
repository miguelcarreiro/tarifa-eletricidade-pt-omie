#!/usr/bin/env python3
"""Valida e consolida ficheiros diários OMIE Portugal (marginalpdbcpt_*.1).

Verifica a contagem de períodos por dia (96 normais, 92 mudança de hora verão,
100 mudança de hora inverno), preços negativos/zero, estatísticas mensais e,
opcionalmente, exporta um JSON sequencial pronto a mapear em UTC.
"""

import argparse
import json
import os
import sys
from collections import Counter, defaultdict

MONTH_NAMES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def parse_args():
    p = argparse.ArgumentParser(description="Validar e consolidar ficheiros OMIE Portugal (marginalpdbcpt_*.1).")
    p.add_argument("--omie-dir", required=True, help="Diretório com ficheiros marginalpdbcpt_*.1")
    p.add_argument("--out-json", help="Caminho opcional do ficheiro JSON consolidado")
    p.add_argument("--year", type=int, help="Filtrar opcionalmente por ano (ex.: 2026)")
    return p.parse_args()


def main():
    args = parse_args()
    if not os.path.isdir(args.omie_dir):
        print(f"Erro: diretório não encontrado: {args.omie_dir}", file=sys.stderr)
        sys.exit(2)

    prefix = f"marginalpdbcpt_{args.year}" if args.year else "marginalpdbcpt_"
    files = sorted(f for f in os.listdir(args.omie_dir) if f.startswith(prefix) and f.endswith(".1"))
    print(f"Total ficheiros OMIE encontrados: {len(files)}")
    if not files:
        sys.exit(1)

    periods_per_day = {}
    records = []
    monthly_prices = defaultdict(list)
    neg_count = 0
    zero_count = 0
    unexpected_days = []

    for fname in files:
        fpath = os.path.join(args.omie_dir, fname)
        day_rows = []
        with open(fpath, "r", encoding="latin-1") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("MARGINALPDBCPT") or s == "*":
                    continue
                parts = [p for p in s.split(";") if p != ""]
                if len(parts) >= 5 and parts[0].isdigit():
                    yr, mo, dy, per = int(parts[0]), int(parts[1]), int(parts[2]), int(parts[3])
                    p_pt = float(parts[4].replace(",", "."))
                    day_rows.append((yr, mo, dy, per, p_pt))

        if not day_rows:
            unexpected_days.append((fname, 0))
            continue

        key = f"{day_rows[0][0]:04d}-{day_rows[0][1]:02d}-{day_rows[0][2]:02d}"
        periods_per_day[key] = len(day_rows)
        if len(day_rows) not in (96, 92, 100):
            unexpected_days.append((key, len(day_rows)))

        for yr, mo, dy, per, p_pt in day_rows:
            if p_pt < 0:
                neg_count += 1
            elif p_pt == 0:
                zero_count += 1
            records.append([yr, mo, dy, per, p_pt])
            monthly_prices[mo].append(p_pt)

    p_dist = Counter(periods_per_day.values())
    all_p = [r[4] for r in records]
    print(f"Total registos carregados: {len(records)} | Dias: {len(periods_per_day)}")
    print(f"Distribuição de períodos por dia: {dict(p_dist)}")
    print(f"Preços negativos: {neg_count} | Preços zero: {zero_count}")
    print(f"Acumulado: média={sum(all_p)/len(all_p):.2f} €/MWh | min={min(all_p):.2f} | max={max(all_p):.2f}")

    if unexpected_days:
        print(f"Aviso: dias com número de períodos atípico: {unexpected_days[:5]}", file=sys.stderr)

    monthly_summary = []
    print("\nMês | Registos | Média (€/MWh) | Mín (€/MWh) | Máx (€/MWh)")
    for m in range(1, 13):
        vals = monthly_prices[m]
        if vals:
            avg = sum(vals) / len(vals)
            mn, mx = min(vals), max(vals)
            monthly_summary.append({
                "mes_num": m,
                "mes": MONTH_NAMES[m - 1],
                "n_registos": len(vals),
                "media_eur_mwh": round(avg, 2),
                "min_eur_mwh": round(mn, 2),
                "max_eur_mwh": round(mx, 2),
            })
            print(f"{MONTH_NAMES[m - 1]:3s} | {len(vals):8d} | {avg:13.2f} | {mn:11.2f} | {mx:11.2f}")

    if args.out_json:
        out = {
            "total_ficheiros": len(files),
            "total_registos": len(records),
            "distribuicao_periodos_dia": dict(p_dist),
            "anual_media_eur_mwh": round(sum(all_p) / len(all_p), 2),
            "anual_min_eur_mwh": round(min(all_p), 2),
            "anual_max_eur_mwh": round(max(all_p), 2),
            "precos_negativos": neg_count,
            "precos_zero": zero_count,
            "mensal": monthly_summary,
            "records": records,
        }
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(out, f)
        print(f"\nGuardado em {args.out_json}")


if __name__ == "__main__":
    main()
