"""
scripts/generate_fake_ventas.py
Genera un CSV sintético realista usando Faker para probar dashboards y pipelines.
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker


def generate_rows(
    n_rows: int,
    seed: int = 42,
    null_rate: float = 0.03,
    duplicate_rate: float = 0.015,
) -> list[dict[str, object]]:
    fake = Faker("es_CO")
    Faker.seed(seed)
    rng = random.Random(seed)

    sedes = ["Norte", "Sur", "Centro", "Occidente"]
    categorias = ["Servicios", "Insumos", "Equipos", "Soporte", "Licencias"]
    start_date = date(2026, 1, 1)
    end_date = date(2026, 11, 30)
    span_days = (end_date - start_date).days

    rows: list[dict[str, object]] = []

    for i in range(n_rows):
        tx_date = start_date + timedelta(days=rng.randint(0, span_days))
        sede = rng.choices(sedes, weights=[0.35, 0.28, 0.20, 0.17], k=1)[0]
        categoria = rng.choices(categorias, weights=[0.32, 0.25, 0.18, 0.15, 0.10], k=1)[0]

        # Ticket base según categoría + cola ocasional de tickets altos (outliers realistas)
        base_map = {
            "Servicios": (140_000, 520_000),
            "Insumos": (65_000, 260_000),
            "Equipos": (450_000, 1_800_000),
            "Soporte": (90_000, 340_000),
            "Licencias": (180_000, 750_000),
        }
        low, high = base_map[categoria]
        if rng.random() < 0.05:
            monto: float | str = round(rng.uniform(high * 1.4, high * 2.5), -2)
        else:
            monto = round(rng.uniform(low, high), -2)

        unidades = rng.choices([1, 2, 3, 4, 5, 8], weights=[0.35, 0.28, 0.16, 0.10, 0.07, 0.04], k=1)[0]
        vendedor = fake.first_name()

        if rng.random() < null_rate:
            monto = ""

        rows.append(
            {
                "id_orden": f"ORD-{10000 + i}",
                "fecha": tx_date.isoformat(),
                "sede": sede,
                "categoria": categoria,
                "vendedor": vendedor,
                "monto": monto,
                "unidades": unidades,
            }
        )

    # Inyectar duplicados exactos para probar alertas de calidad
    n_dupes = int(n_rows * duplicate_rate)
    if rows and n_dupes > 0:
        for _ in range(n_dupes):
            sample = dict(rng.choice(rows))
            rows.append(sample)
        rng.shuffle(rows)

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera datos sintéticos realistas con Faker.")
    parser.add_argument("-n", "--rows", type=int, default=250, help="Número de filas base")
    parser.add_argument("-o", "--output", default="examples/fake_ventas.csv", help="Ruta del CSV")
    parser.add_argument("--seed", type=int, default=42, help="Semilla aleatoria")
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = generate_rows(n_rows=args.rows, seed=args.seed)
    fieldnames = ["id_orden", "fecha", "sede", "categoria", "vendedor", "monto", "unidades"]

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generadas {len(rows)} filas en {out_path}")


if __name__ == "__main__":
    main()