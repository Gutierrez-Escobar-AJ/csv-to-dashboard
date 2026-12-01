"""
scripts/generate_fake_salud.py
Genera un CSV sintético realista de atenciones en un sistema de salud ficticio (enero–noviembre 2026).
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

MESES_ES = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
}

SEDES = [
    "Clínica Central",
    "Sede Norte",
    "Sede Sur",
    "Unidad Occidente",
    "Centro Especializado Oriente",
]

ESPECIALIDADES = [
    "Medicina General",
    "Pediatría",
    "Cardiología",
    "Ortopedia",
    "Ginecología",
    "Dermatología",
]


def generate_rows(
    n_rows: int = 600,
    seed: int = 42,
    null_rate: float = 0.02,
    duplicate_rate: float = 0.01,
) -> list[dict[str, object]]:
    fake = Faker("es_CO")
    Faker.seed(seed)
    rng = random.Random(seed)

    start_date = date(2026, 1, 1)
    end_date = date(2026, 11, 30)
    span_days = (end_date - start_date).days

    # Pesos mensuales con ligero pico a mitad de año y octubre
    month_weights = {
        1: 0.85,
        2: 0.90,
        3: 1.00,
        4: 0.95,
        5: 1.15,
        6: 1.10,
        7: 1.00,
        8: 1.05,
        9: 0.95,
        10: 1.20,
        11: 0.85,
    }

    rows: list[dict[str, object]] = []

    while len(rows) < n_rows:
        fecha_atencion = start_date + timedelta(days=rng.randint(0, span_days))
        if rng.random() > (month_weights[fecha_atencion.month] / 1.20):
            continue

        mes = MESES_ES[fecha_atencion.month]
        genero = rng.choices(["Femenino", "Masculino", "No binario"], weights=[0.56, 0.42, 0.02], k=1)[0]
        sede = rng.choices(SEDES, weights=[0.30, 0.24, 0.20, 0.15, 0.11], k=1)[0]
        especialidad = rng.choices(
            ESPECIALIDADES, weights=[0.34, 0.18, 0.16, 0.13, 0.11, 0.08], k=1
        )[0]

        edad = int(min(95, max(1, round(rng.gauss(41, 19)))))
        dias_espera = max(0, int(round(rng.expovariate(1 / 9))))
        if rng.random() < 0.04:
            dias_espera = rng.randint(35, 65)  # Cola realista de espera

        # Mayor probabilidad de inasistencia si hay más días de espera
        p_noshow = 0.08 if dias_espera <= 2 else (0.19 if dias_espera <= 14 else 0.31)
        estado_cita = rng.choices(
            ["Atendida", "No asistió", "Cancelada"],
            weights=[max(0.50, 0.90 - p_noshow), p_noshow, 0.10],
            k=1,
        )[0]

        copago_base = {
            "Medicina General": 4_500,
            "Pediatría": 4_500,
            "Cardiología": 18_500,
            "Ortopedia": 16_000,
            "Ginecología": 14_000,
            "Dermatología": 15_500,
        }[especialidad]
        copago_cop: int | str = 0 if rng.random() < 0.22 else copago_base
        if rng.random() < null_rate:
            copago_cop = ""

        rows.append(
            {
                "id_atencion": f"ATN-{200000 + len(rows)}",
                "fecha_atencion": fecha_atencion.isoformat(),
                "mes": mes,
                "genero": genero,
                "sede": sede,
                "especialidad": especialidad,
                "edad": edad,
                "dias_espera": dias_espera,
                "copago_cop": copago_cop,
                "estado_cita": estado_cita,
            }
        )

    n_dupes = int(n_rows * duplicate_rate)
    if rows and n_dupes > 0:
        for _ in range(n_dupes):
            rows.append(dict(rng.choice(rows)))
        rng.shuffle(rows)

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera datos ficticios de salud (enero–noviembre 2026).")
    parser.add_argument("-n", "--rows", type=int, default=600, help="Número de registros base")
    parser.add_argument("-o", "--output", default="examples/salud_2026.csv", help="Ruta del CSV")
    parser.add_argument("--seed", type=int, default=42, help="Semilla aleatoria")
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = generate_rows(n_rows=args.rows, seed=args.seed)
    fieldnames = [
        "id_atencion",
        "fecha_atencion",
        "mes",
        "genero",
        "sede",
        "especialidad",
        "edad",
        "dias_espera",
        "copago_cop",
        "estado_cita",
    ]

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generadas {len(rows)} filas en {out_path}")


if __name__ == "__main__":
    main()