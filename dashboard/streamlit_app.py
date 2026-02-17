import json
from pathlib import Path
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]

@st.cache_data
def load_latest_run():
    master_dir = ROOT / 'data' / 'processed' / 'master'
    master_files = sorted(master_dir.glob('*_master_dataset.csv'), key=lambda p: p.stat().st_mtime, reverse=True)
    if not master_files:
        return None, None, None
    master_path = master_files[0]
    run_id = master_path.name.replace('_master_dataset.csv', '')
    master_df = pd.read_csv(master_path)
    return run_id, master_path, master_df

@st.cache_data
def load_optional(run_id: str):
    insights_path = ROOT / 'data' / 'processed' / 'insights' / f'{run_id}_insights.json'
    fc_dir = ROOT / 'data' / 'processed' / 'forecasts'
    prob_dir = ROOT / 'data' / 'processed' / 'prob_forecasts'
    cf_dir = ROOT / 'data' / 'processed' / 'counterfactual'

    insights = None
    if insights_path.exists():
        insights = json.loads(insights_path.read_text(encoding='utf-8'))

    fc1 = pd.read_csv(fc_dir / f'{run_id}_forecast_1y.csv') if (fc_dir / f'{run_id}_forecast_1y.csv').exists() else pd.DataFrame()
    prob = pd.read_csv(prob_dir / f'{run_id}_prob_forecasts.csv') if (prob_dir / f'{run_id}_prob_forecasts.csv').exists() else pd.DataFrame()

    cf_files = sorted(cf_dir.glob(f'{run_id}_counterfactual_*.csv'), key=lambda p: p.stat().st_mtime, reverse=True)
    cf = pd.read_csv(cf_files[0]) if cf_files else pd.DataFrame()

    return insights, fc1, prob, cf

st.set_page_config(page_title='Trendbooks AI Dashboard', layout='wide')

run_id, master_path, master_df = load_latest_run()
if master_df is None:
    st.error('Master dataset not found. Run 06_merge_features.ipynb first.')
    st.stop()

insights, fc1_df, prob_df, cf_df = load_optional(run_id)

master_df['event_date'] = pd.to_datetime(master_df['event_date'], errors='coerce')
master_df = master_df.dropna(subset=['event_date'])
master_df['theme'] = master_df['theme'].fillna('general').replace('', 'general')
master_df['source_type'] = master_df['source_type'].fillna('unknown').replace('', 'unknown')
master_df['region'] = master_df['region'].fillna('').replace('', None)

st.title('TRENDBOOKS AI — Dashboard')
st.caption(f'RUN_ID: {run_id} | master: {master_path.name}')

# Sidebar filters
st.sidebar.header('Фильтры')
all_themes = sorted(master_df['theme'].unique().tolist())
all_sources = sorted(master_df['source_type'].unique().tolist())

sel_themes = st.sidebar.multiselect('Темы', all_themes, default=all_themes[:5])
sel_sources = st.sidebar.multiselect('Источники', all_sources, default=all_sources)

min_date = master_df['event_date'].min().date()
max_date = master_df['event_date'].max().date()
sel_dates = st.sidebar.date_input('Диапазон дат', [min_date, max_date])

if len(sel_dates) == 2:
    start_date, end_date = sel_dates
else:
    start_date, end_date = min_date, max_date

filt = master_df[
    master_df['theme'].isin(sel_themes)
    & master_df['source_type'].isin(sel_sources)
    & (master_df['event_date'].dt.date >= start_date)
    & (master_df['event_date'].dt.date <= end_date)
]

# KPI row
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.metric('Всего событий', len(filt))
with c2:
    st.metric('Темы', filt['theme'].nunique())
with c3:
    st.metric('Источники', filt['source_type'].nunique())
with c4:
    st.metric('Период', f"{start_date} → {end_date}")

# Top themes
st.subheader('Топ тем')
theme_counts = filt.groupby('theme').size().sort_values(ascending=False).head(15).reset_index(name='count')
fig1 = px.bar(theme_counts, x='theme', y='count', title='Top Themes')
st.plotly_chart(fig1, use_container_width=True)

# Timeline
st.subheader('Таймлайн событий')
trend = filt.groupby([pd.Grouper(key='event_date', freq='ME'), 'theme']).size().reset_index(name='count')
fig2 = px.line(trend, x='event_date', y='count', color='theme', title='Theme Trends (monthly)')
st.plotly_chart(fig2, use_container_width=True)

# Map (if regions available)
st.subheader('Карта (страны)')
if filt['region'].notna().any():
    region_counts = filt.groupby('region').size().reset_index(name='count')
    fig3 = px.choropleth(region_counts, locations='region', locationmode='country names', color='count',
                         title='Events by Country')
    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info('Нет данных по регионам для карты.')

# Forecasts
st.subheader('Прогнозы (линейные)')
if not fc1_df.empty:
    fc1_df['date'] = pd.to_datetime(fc1_df['date'])
    theme_choice = st.selectbox('Тема для прогноза', sorted(fc1_df['theme'].unique().tolist()))
    fc_plot = fc1_df[fc1_df['theme'] == theme_choice]
    fig4 = px.line(fc_plot, x='date', y='forecast', color='theme', title='Linear Forecast (1y)')
    st.plotly_chart(fig4, use_container_width=True)
else:
    st.info('Нет линейных прогнозов.')

# Probabilistic
st.subheader('Вероятностный прогноз (p10/p50/p90)')
if not prob_df.empty and {'p10','p90','forecast'}.issubset(set(prob_df.columns)):
    prob_df['date'] = pd.to_datetime(prob_df['date'])
    theme_choice_p = st.selectbox('Тема для вероятностного прогноза', sorted(prob_df['theme'].unique().tolist()))
    p = prob_df[prob_df['theme'] == theme_choice_p]

    fig5 = go.Figure()
    fig5.add_trace(go.Scatter(x=p['date'], y=p['forecast'], name='p50'))
    fig5.add_trace(go.Scatter(x=p['date'], y=p['p10'], name='p10', line=dict(dash='dot')))
    fig5.add_trace(go.Scatter(x=p['date'], y=p['p90'], name='p90', line=dict(dash='dot')))
    fig5.update_layout(title=f'Probabilistic Forecast for {theme_choice_p}')
    st.plotly_chart(fig5, use_container_width=True)
else:
    st.info('Нет вероятностных прогнозов.')

# Counterfactual
st.subheader('Контрфактуал')
if not cf_df.empty and {'date','y','y_cf'}.issubset(set(cf_df.columns)):
    cf_df['date'] = pd.to_datetime(cf_df['date'])
    fig6 = go.Figure()
    fig6.add_trace(go.Scatter(x=cf_df['date'], y=cf_df['y'], name='actual'))
    fig6.add_trace(go.Scatter(x=cf_df['date'], y=cf_df['y_cf'], name='counterfactual'))
    st.plotly_chart(fig6, use_container_width=True)
else:
    st.info('Нет данных контрфактуала.')

# Insights
st.subheader('LLM Выводы')
if insights:
    st.markdown(f"**Summary:** {insights.get('executive_summary','')}")
    st.markdown('**Key findings:**')
    for k in insights.get('key_findings', []):
        st.write('- ', k)
    st.markdown('**Risks:**')
    for r in insights.get('risks', []):
        st.write('- ', r)
    st.markdown('**Recommendations:**')
    for rec in insights.get('recommendations', []):
        st.write('- ', rec)
else:
    st.info('Нет JSON‑выводов от LLM.')


# Report download
st.subheader('Скачать отчет')
report_html = ROOT / 'reports' / f'{run_id}_report.html'
report_pdf = ROOT / 'reports' / f'{run_id}_report.pdf'

if st.button('Сформировать отчет (HTML/PDF)'):
    try:
        import subprocess, sys
        subprocess.run([sys.executable, str(ROOT / 'reports' / 'generate_report.py')], check=True)
        st.success('Отчет сформирован')
    except Exception as e:
        st.error(f'Ошибка генерации отчета: {e}')

if report_pdf.exists():
    st.download_button('Download PDF', data=report_pdf.read_bytes(), file_name=report_pdf.name, mime='application/pdf')
elif report_html.exists():
    st.download_button('Download HTML', data=report_html.read_text(encoding='utf-8'), file_name=report_html.name, mime='text/html')
else:
    st.info('Отчет ещё не сформирован.')

# Table
st.subheader('Сырые события (sample)')
st.dataframe(filt.head(200))
