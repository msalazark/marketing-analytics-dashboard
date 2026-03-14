"""
live_simulator.py
─────────────────
Simula un feed de datos en tiempo real agregando filas a un CSV cada 5 segundos.
Ejecutar en una terminal aparte mientras corre el dashboard:

    python live_simulator.py

El dashboard lee el mismo CSV y se refresca automáticamente.
"""
import pandas as pd
import numpy as np
import time
import os
from datetime import datetime

OUTPUT_CSV = os.path.join(os.path.dirname(__file__), "data", "live_feed.csv")
os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)

CANALES = ["Google Ads", "Meta Ads", "Email", "SEO Orgánico", "Display", "TikTok Ads"]
DISPOSITIVOS = ["Mobile", "Desktop", "Tablet"]
REGIONES = ["Lima", "Arequipa", "Trujillo", "Cusco", "Piura"]

BASES = {
    "Google Ads":   {"imp": 800, "ctr": 0.035, "cpc": 1.2, "cvr": 0.028},
    "Meta Ads":     {"imp": 1500,"ctr": 0.018, "cpc": 0.85,"cvr": 0.015},
    "Email":        {"imp": 500, "ctr": 0.22,  "cpc": 0.05,"cvr": 0.08},
    "SEO Orgánico": {"imp": 1200,"ctr": 0.042, "cpc": 0.0, "cvr": 0.032},
    "Display":      {"imp": 2500,"ctr": 0.004, "cpc": 0.35,"cvr": 0.008},
    "TikTok Ads":   {"imp": 2000,"ctr": 0.012, "cpc": 0.65,"cvr": 0.010},
}

def generate_row(canal: str) -> dict:
    b   = BASES[canal]
    imp = max(10, int(np.random.normal(b["imp"], b["imp"] * 0.2)))
    cli = max(0, int(imp * np.random.normal(b["ctr"], b["ctr"] * 0.15)))
    ses = int(cli * np.random.uniform(0.85, 0.98))
    cvr = max(0, int(ses * np.random.normal(b["cvr"], b["cvr"] * 0.2)))
    ing = round(cvr * np.random.normal(185, 45), 2)
    cos = round(cli * b["cpc"] * np.random.uniform(0.9, 1.1), 2)
    return {
        "timestamp":       datetime.now().isoformat(timespec="seconds"),
        "canal":           canal,
        "dispositivo":     np.random.choice(DISPOSITIVOS, p=[0.55, 0.35, 0.10]),
        "region":          np.random.choice(REGIONES, p=[0.55,0.15,0.12,0.10,0.08]),
        "impresiones":     imp,
        "clics":           cli,
        "sesiones":        ses,
        "conversiones":    cvr,
        "ingresos_soles":  ing,
        "costo_soles":     cos,
        "roas":            round(ing / cos, 2) if cos > 0 else 0,
        "ctr":             round(cli / imp * 100, 3) if imp > 0 else 0,
        "cvr":             round(cvr / ses * 100, 3) if ses > 0 else 0,
        "cpa":             round(cos / cvr, 2) if cvr > 0 else 0,
    }

def main():
    # Crear CSV con header si no existe
    if not os.path.exists(OUTPUT_CSV):
        pd.DataFrame(columns=list(generate_row("Google Ads").keys())).to_csv(OUTPUT_CSV, index=False)
        print(f"✅ CSV creado en {OUTPUT_CSV}")

    print("🚀 Simulador live iniciado. Ctrl+C para detener.")
    print(f"   Escribiendo en: {OUTPUT_CSV}")
    print(f"   Frecuencia: 1 fila por canal cada 5 segundos\n")

    tick = 0
    while True:
        rows = [generate_row(c) for c in CANALES]
        batch = pd.DataFrame(rows)

        # Leer CSV existente, agregar nuevas filas, mantener últimas 2000
        if os.path.exists(OUTPUT_CSV):
            existing = pd.read_csv(OUTPUT_CSV)
            updated = pd.concat([existing, batch], ignore_index=True).tail(2000)
        else:
            updated = batch

        updated.to_csv(OUTPUT_CSV, index=False)
        tick += 1

        # Log cada 6 ticks (~30s)
        total_ing = batch["ingresos_soles"].sum()
        total_con = batch["conversiones"].sum()
        print(f"[tick {tick:04d}] {datetime.now().strftime('%H:%M:%S')} · "
              f"+{len(rows)} filas · S/. {total_ing:,.0f} · {total_con} conversiones")

        time.sleep(5)

if __name__ == "__main__":
    main()
