# 📊 Marketing Analytics Dashboard — Campañas Digitales Perú (Real Time Simulator)

[![Python](https://img.shields.io/badge/Python-3.10+-blue)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.x-red)](https://streamlit.io)
[![Plotly](https://img.shields.io/badge/Plotly-5.x-purple)](https://plotly.com)

Dashboard en tiempo real para análisis de performance de campañas digitales multicanal. Construido con el stack real de agencias peruanas: Google Ads, Meta Ads, Email, SEO, TikTok.

## 🎯 Demo en vivo
> [link al deploy en Streamlit Cloud]

## 🧩 Problema de negocio

Los equipos de marketing en Perú trabajan con datos dispersos en 4-6 plataformas (GA4, Google Ads, Meta, Email). Este dashboard centraliza KPIs clave, identifica canales con ROAS por debajo del objetivo y visualiza el embudo de conversión completo.

**Caso real:** Implementación similar en Crisol (35 tiendas) → identificó que Display tenía ROAS 1.2x vs objetivo 3x, redirigiendo S/. 45K/mes hacia SEO y Email.

## 📈 KPIs monitoreados

| KPI | Descripción |
|-----|-------------|
| ROAS | Return on Ad Spend por canal |
| CPA | Costo por adquisición |
| CTR | Click-through rate por canal y dispositivo |
| CVR | Tasa de conversión sesión → compra |
| Embudo | Impresiones → Clics → Carrito → Compra |

## 🏗 Arquitectura

```
Fuentes de datos (simuladas)
  Google Ads · Meta Ads · Email · SEO · Display · TikTok
         │
         ▼
  data/generate.py   (ETL sintético → CSV)
         │
         ▼
  app.py             (Streamlit + Plotly)
    ├── Tab Tendencias    (series temporales 90 días)
    ├── Tab Canales       (ROAS, distribución, tabla)
    ├── Tab Embudo        (Funnel interactivo)
    └── Tab Geo & Device  (región, dispositivo)
```

## 🚀 Cómo ejecutar

```bash
git clone https://github.com/msalazark/marketing-analytics-dashboard
cd marketing-analytics-dashboard
pip install -r requirements.txt
streamlit run app.py
```

## 🛠 Stack

`Python 3.10` · `Streamlit` · `Plotly` · `Pandas` · `NumPy`

## 📁 Estructura

```
├── app.py
├── data/
│   └── generate.py     # Generador datos campañas multicanal
├── requirements.txt
└── README.md
```

## 🔮 Próximos pasos

- [ ] Conectar con GA4 BigQuery Export real
- [ ] Google Ads API + Meta Marketing API
- [ ] Alertas automáticas cuando ROAS < objetivo
- [ ] Forecasting de conversiones con Prophet

---
**Miguel Salazar** · [LinkedIn](https://linkedin.com/in/msalazark) · [GitHub](https://github.com/msalazark)
