#!/usr/bin/env python3
"""Descarrega os ficheiros quarto-horários do mercado diário OMIE Portugal
(marginalpdbcpt_YYYYMMDD.1) para um diretório local.

Usa apenas a biblioteca padrão de Python. Tenta o ZIP anual quando o intervalo
cobre um único ano (salvo se --skip-zip) e faz fallback automático para pedidos
diários em paralelo.
"""

import argparse
import io
import os
import sys
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta

ZIP_URL_FMT = "https://www.omie.es/es/file-download?parents%5B0%5D=marginalpdbcpt&filename=marginalpdbcpt_{year}.zip"
DAY_URL_FMT = "https://www.omie.es/es/file-download?parents%5B0%5D=marginalpdbcpt&filename=marginalpdbcpt_{ymd}.1"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "*/*",
}


def fetch_bytes(url: str, timeout: int = 20):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, resp.read()


def try_zip(year: int, out_dir: str, start_ymd: str, end_ymd: str) -> int:
    url = ZIP_URL_FMT.format(year=year)
    try:
        status, raw = fetch_bytes(url, timeout=30)
        if status == 200 and raw[:2] == b"PK":
            count = 0
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                for name in zf.namelist():
                    base = os.path.basename(name)
                    if base.startswith(f"marginalpdbcpt_{year}") and base.endswith(".1"):
                        ymd = base.replace("marginalpdbcpt_", "").replace(".1", "")
                        if not (start_ymd <= ymd <= end_ymd):
                            continue
                        data = zf.read(name)
                        if data.lstrip().startswith(b"MARGINALPDBCPT"):
                            with open(os.path.join(out_dir, base), "wb") as f:
                                f.write(data)
                            count += 1
            print(f"ZIP anual {year} extraído: {count} ficheiros no intervalo.")
            return count
        print(f"ZIP anual {year} indisponível (status={status}); a avançar para download diário.")
    except Exception as exc:
        print(f"ZIP anual {year} indisponível ({type(exc).__name__}: {exc}); a avançar para download diário.")
    return 0


def download_day(ymd: str, out_dir: str):
    fname = f"marginalpdbcpt_{ymd}.1"
    fpath = os.path.join(out_dir, fname)
    if os.path.exists(fpath) and os.path.getsize(fpath) > 50:
        return ymd, "exists", None
    url = DAY_URL_FMT.format(ymd=ymd)
    err = None
    for attempt in range(2):
        try:
            status, raw = fetch_bytes(url, timeout=15)
            if status == 200 and raw.lstrip().startswith(b"MARGINALPDBCPT"):
                with open(fpath, "wb") as f:
                    f.write(raw)
                return ymd, "ok", None
            err = f"HTTP {status} / header={raw[:40]!r}"
        except Exception as exc:
            err = f"{type(exc).__name__}: {exc}"
            if attempt == 0:
                time.sleep(0.6)
    return ymd, "fail", err


def parse_args():
    p = argparse.ArgumentParser(description="Descarregar preços quarto-horários OMIE Portugal (marginalpdbcpt).")
    p.add_argument("--start", required=True, help="Data inicial (YYYY-MM-DD)")
    p.add_argument("--end", required=True, help="Data final inclusive (YYYY-MM-DD)")
    p.add_argument("--out-dir", required=True, help="Diretório de destino dos ficheiros .1")
    p.add_argument("--workers", type=int, default=8, help="Número de threads paralelas (omissão: 8)")
    p.add_argument("--skip-zip", action="store_true", help="Ignorar tentativa inicial de ZIP anual")
    return p.parse_args()


def main():
    args = parse_args()
    start_d = datetime.strptime(args.start, "%Y-%m-%d").date()
    end_d = datetime.strptime(args.end, "%Y-%m-%d").date()
    if end_d < start_d:
        print("Erro: --end tem de ser >= --start", file=sys.stderr)
        sys.exit(2)

    os.makedirs(args.out_dir, exist_ok=True)
    start_ymd = start_d.strftime("%Y%m%d")
    end_ymd = end_d.strftime("%Y%m%d")

    if not args.skip_zip and start_d.year == end_d.year:
        try_zip(start_d.year, args.out_dir, start_ymd, end_ymd)

    days = []
    cur = start_d
    while cur <= end_d:
        days.append(cur.strftime("%Y%m%d"))
        cur += timedelta(days=1)

    missing = [
        ymd for ymd in days
        if not (
            os.path.exists(os.path.join(args.out_dir, f"marginalpdbcpt_{ymd}.1"))
            and os.path.getsize(os.path.join(args.out_dir, f"marginalpdbcpt_{ymd}.1")) > 50
        )
    ]
    print(f"Total dias alvo: {len(days)} | Em falta para download individual: {len(missing)}")

    ok_cnt = 0
    fails = []
    if missing:
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
            futs = [ex.submit(download_day, ymd, args.out_dir) for ymd in missing]
            for fut in as_completed(futs):
                ymd, st, err = fut.result()
                if st == "ok":
                    ok_cnt += 1
                elif st == "fail":
                    fails.append((ymd, err))

    present = [
        ymd for ymd in days
        if os.path.exists(os.path.join(args.out_dir, f"marginalpdbcpt_{ymd}.1"))
        and os.path.getsize(os.path.join(args.out_dir, f"marginalpdbcpt_{ymd}.1")) > 50
    ]
    print(f"Concluído: {len(present)}/{len(days)} ficheiros válidos (novos={ok_cnt}, falhas={len(fails)})")
    if fails:
        print("Primeiras falhas:", sorted(fails)[:5], file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
