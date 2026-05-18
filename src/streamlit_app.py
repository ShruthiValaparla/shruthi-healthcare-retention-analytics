"""Streamlit dashboard for healthcare retention analytics.

Connects directly to the Postgres analytics schema produced by dbt.
Run:  streamlit run src/streamlit_app.py
"""
from __future__ import annotations

import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine, text

DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/healthdb",
)
SCHEMA = "public"

st.set_page_config(page_title="Healthcare Retention Analytics",
                   page_icon="🏥", layout="wide")


@st.cache_resource
def get_engine():
    return create_engine(DB_URL, future=True)


@st.cache_data(ttl=600)
def fetch(sql: str) -> pd.DataFrame:
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn)


def main() -> None:
    st.title("🏥 Healthcare Retention & Churn Analytics")
    st.caption("Powered by Postgres + dbt. Built with Streamlit.")

    # ---------------- KPI tiles ----------------
    st.subheader("Key metrics")
    kpi = fetch(f"""
        SELECT
            COUNT(DISTINCT patient_id)                                  AS patients,
            COUNT(*)                                                    AS appointments,
            ROUND(100.0 * SUM(is_attended)::numeric / COUNT(*), 1)      AS attendance_rate,
            ROUND(100.0 * SUM(is_churned)::numeric
                  / NULLIF(COUNT(DISTINCT patient_id), 0), 1)           AS churn_rate
        FROM {SCHEMA}.mart_patient_lifecycle
    """)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Patients", f"{kpi.patients[0]:,}")
    c2.metric("Appointments", f"{kpi.appointments[0]:,}")
    c3.metric("Attendance rate", f"{kpi.attendance_rate[0]}%")
    c4.metric("Churn rate (90d)", f"{kpi.churn_rate[0]}%", delta_color="inverse")

    st.divider()

    # ---------------- Cohort retention heatmap ----------------
    st.subheader("Cohort retention heatmap")
    st.caption("% of patients from each signup cohort who had an appointment N weeks later")
    cohort = fetch(f"SELECT * FROM {SCHEMA}.mart_cohort_retention ORDER BY cohort_month")
    pivot = cohort.pivot(index="cohort_month", columns="months_since_cohort",
                          values="retention_pct").fillna(0)
    fig = px.imshow(
        pivot, aspect="auto", color_continuous_scale="Blues",
        labels=dict(x="Weeks since signup", y="Cohort", color="% retained"),
        text_auto=".0f",
        title="Retention % by cohort"
    )
    fig.update_layout(height=520, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True)

    st.divider()

    # ---------------- Funnel waterfall ----------------
    st.subheader("Appointment funnel (all time)")
    st.caption("Conversion rates at each stage: Booked → Confirmed → Attended → Follow-up booked")
    funnel = fetch(f"""
        SELECT appt_month, booked, confirmed, attended, followed_up
        FROM {SCHEMA}.mart_funnel
        ORDER BY appt_month
    """)
    avg = funnel[["booked", "confirmed", "attended", "followed_up"]].mean()
    fig2 = go.Figure(go.Funnel(
        y=["Booked", "Confirmed", "Attended", "Follow-up booked"],
        x=avg.values,
        textinfo="value+percent initial",
        marker=dict(color=["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"])
    ))
    fig2.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig2, use_container_width=True)

    st.divider()

    # ---------------- Churn by segment ----------------
    st.subheader("Churn rate by patient segment")
    seg_col = st.selectbox("Segment by", ["age_band", "gender", "insurance_type"])
    seg = fetch(f"""
        SELECT {seg_col} AS segment,
               COUNT(DISTINCT patient_id)                            AS patients,
               ROUND(100.0 * SUM(is_churned)::numeric
                     / NULLIF(COUNT(DISTINCT patient_id), 0), 1)     AS churn_pct
        FROM {SCHEMA}.mart_patient_lifecycle
        GROUP BY {seg_col}
        ORDER BY churn_pct DESC
    """)
    fig3 = px.bar(seg, x="segment", y="churn_pct", color="churn_pct",
                  color_continuous_scale="Reds", text="churn_pct",
                  labels=dict(churn_pct="Churn %", segment=seg_col.replace('_', ' ').title()),
                  title=f"Churn % by {seg_col.replace('_', ' ')}")
    fig3.update_traces(textposition="outside")
    fig3.update_layout(height=420)
    st.plotly_chart(fig3, use_container_width=True)

    st.divider()

    # ---------------- High-risk patient detail ----------------
    with st.expander("🚨 High-risk patients (no visit in 90 days)"):
        risky = fetch(f"""
            SELECT patient_id, patient_name, age_band, insurance_type,
                   lifetime_visits, lifetime_attended, last_visit_date
            FROM {SCHEMA}.mart_patient_lifecycle
            WHERE is_churned = 1
            ORDER BY lifetime_visits DESC
            LIMIT 100
        """)
        st.dataframe(risky, use_container_width=True, hide_index=True)
        st.caption(f"Total high-risk patients: {len(risky)}")


if __name__ == "__main__":
    main()