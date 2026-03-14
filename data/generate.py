"""
Generador de datos de marketing analytics.
Simula métricas reales de campañas digitales para clientes peruanos.
Basado en el tipo de datos que Miguel maneja en Crisol, Movistar, ICPNA.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(123)

CANALES = ["Google Ads", "Meta Ads", "Email", "SEO Orgánico", "Display", "TikTok Ads"]
CAMPANAS = {
    "Google Ads":    ["Search Brand", "Search Non-Brand", "Shopping", "YouTube"],
    "Meta Ads":      ["Prospecting", "Retargeting", "Lookalike", "Stories"],
    "Email":         ["Newsletter", "Abandoned Cart", "Win-back", "Promo Flash"],
    "SEO Orgánico":  ["Blog", "Landing Pages", "Producto", "Categoría"],
    "Display":       ["Awareness", "Retargeting Display", "Programática"],
    "TikTok Ads":    ["TopView", "In-Feed", "Branded Hashtag"],
}
DISPOSITIVOS = ["Mobile", "Desktop", "Tablet"]
REGIONES     = ["Lima", "Arequipa", "Trujillo", "Cusco", "Piura"]

def generate_campaign_data(days=90):
    """Genera datos diarios de campañas."""
    rows = []
    start = datetime(2024, 10, 1)

    for d in range(days):
        fecha = start + timedelta(days=d)
        dia_semana = fecha.weekday()  # 0=lun, 6=dom
        es_finde = dia_semana >= 5
        es_promo  = d in range(25, 35) or d in range(60, 68)  # períodos de promo

        for canal in CANALES:
            for campana in CAMPANAS[canal]:
                for dispositivo in DISPOSITIVOS:
                    # Factores de estacionalidad
                    base_mult = 1.3 if es_promo else (0.8 if es_finde else 1.0)
                    mob_mult  = 1.4 if dispositivo == "Mobile" else (0.9 if dispositivo == "Desktop" else 0.5)

                    # Métricas base por canal
                    bases = {
                        "Google Ads":   {"imp": 8000, "ctr": 0.035, "cpc": 1.2, "cvr": 0.028},
                        "Meta Ads":     {"imp": 15000, "ctr": 0.018, "cpc": 0.85, "cvr": 0.015},
                        "Email":        {"imp": 5000, "ctr": 0.22, "cpc": 0.05, "cvr": 0.08},
                        "SEO Orgánico": {"imp": 12000, "ctr": 0.042, "cpc": 0.0, "cvr": 0.032},
                        "Display":      {"imp": 25000, "ctr": 0.004, "cpc": 0.35, "cvr": 0.008},
                        "TikTok Ads":   {"imp": 20000, "ctr": 0.012, "cpc": 0.65, "cvr": 0.010},
                    }
                    b = bases[canal]

                    impresiones = int(np.random.normal(b["imp"] * base_mult * mob_mult, b["imp"] * 0.2))
                    impresiones = max(100, impresiones)
                    clics       = int(impresiones * np.random.normal(b["ctr"], b["ctr"] * 0.15))
                    clics       = max(0, min(clics, impresiones))
                    sesiones    = int(clics * np.random.uniform(0.85, 0.98))
                    conversiones= int(sesiones * np.random.normal(b["cvr"], b["cvr"] * 0.2))
                    conversiones= max(0, conversiones)
                    ticket_prom = np.random.normal(185, 45)
                    ingresos    = round(conversiones * ticket_prom, 2)
                    costo       = round(clics * b["cpc"] * np.random.uniform(0.9, 1.1), 2) if b["cpc"] > 0 else 0.0
                    roas        = round(ingresos / costo, 2) if costo > 0 else 0.0

                    rows.append({
                        "fecha": fecha.date(),
                        "canal": canal,
                        "campana": campana,
                        "dispositivo": dispositivo,
                        "region": np.random.choice(REGIONES, p=[0.55, 0.15, 0.12, 0.10, 0.08]),
                        "impresiones": impresiones,
                        "clics": clics,
                        "sesiones": sesiones,
                        "conversiones": conversiones,
                        "ingresos_soles": ingresos,
                        "costo_soles": costo,
                        "roas": roas,
                        "ctr": round(clics / impresiones * 100, 3) if impresiones > 0 else 0,
                        "cvr": round(conversiones / sesiones * 100, 3) if sesiones > 0 else 0,
                        "cpa": round(costo / conversiones, 2) if conversiones > 0 else 0,
                        "ticket_promedio": round(ingresos / conversiones, 2) if conversiones > 0 else 0,
                    })

    return pd.DataFrame(rows)

def generate_funnel_data():
    """Genera datos del embudo de conversión."""
    etapas = ["Impresiones", "Clics", "Sesiones", "Añadir al carrito", "Checkout", "Compra"]
    valores = [180000, 4500, 3800, 950, 480, 280]
    return pd.DataFrame({"etapa": etapas, "usuarios": valores})

def generate_cohort_data():
    """Genera datos de retención de cohortes mensual."""
    meses = ["Oct", "Nov", "Dic", "Ene", "Feb"]
    data = {}
    for i, mes in enumerate(meses):
        cohorte = [1000 - i*80]  # cohorte inicial
        for j in range(1, len(meses) - i):
            ret = cohorte[-1] * np.random.uniform(0.55, 0.72)
            cohorte.append(int(ret))
        cohorte += [None] * (len(meses) - len(cohorte))
        data[mes] = cohorte
    return pd.DataFrame(data, index=meses[:len(meses)])

if __name__ == "__main__":
    import os
    os.makedirs("data", exist_ok=True)
    df = generate_campaign_data(90)
    df.to_csv("data/campaign_data.csv", index=False)
    print(f"Filas generadas: {len(df)}")
    print(df.groupby("canal")[["ingresos_soles","costo_soles","conversiones"]].sum().round(0))
