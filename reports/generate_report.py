from pathlib import Path
import json
import sys

try:
    from jinja2 import Environment, FileSystemLoader
except Exception:
    print('Jinja2 not installed. Run: pip install Jinja2')
    sys.exit(1)

ROOT = Path(__file__).resolve().parents[1]

# find latest run_id from insights or master
ins_dir = ROOT / 'data' / 'processed' / 'insights'
master_dir = ROOT / 'data' / 'processed' / 'master'

ins_files = sorted(ins_dir.glob('*_insights.json'), key=lambda p: p.stat().st_mtime, reverse=True)
if ins_files:
    run_id = ins_files[0].name.replace('_insights.json', '')
else:
    master_files = sorted(master_dir.glob('*_master_dataset.csv'), key=lambda p: p.stat().st_mtime, reverse=True)
    if not master_files:
        print('No insights or master files found')
        sys.exit(1)
    run_id = master_files[0].name.replace('_master_dataset.csv', '')

insights_path = ins_dir / f'{run_id}_insights.json'
if not insights_path.exists():
    print('Insights not found:', insights_path)
    sys.exit(1)

insights = json.loads(insights_path.read_text(encoding='utf-8'))

# date range from master
date_range = {'start': None, 'end': None}
master_path = master_dir / f'{run_id}_master_dataset.csv'
if master_path.exists():
    import pandas as pd
    master_df = pd.read_csv(master_path)
    master_df['event_date'] = pd.to_datetime(master_df['event_date'], errors='coerce')
    master_df = master_df.dropna(subset=['event_date'])
    if not master_df.empty:
        date_range = {
            'start': master_df['event_date'].min().date().isoformat(),
            'end': master_df['event_date'].max().date().isoformat()
        }

# collect charts
reports_dir = ROOT / 'reports'
charts = []
for name, title in [
    (f'{run_id}_top_themes.html', 'Top Themes'),
    (f'{run_id}_theme_trends.html', 'Theme Trends'),
    (f'{run_id}_forecast_1y.html', 'Linear Forecast (1y)'),
    (f'{run_id}_prob_forecast.html', 'Probabilistic Forecast')
]:
    p = reports_dir / name
    if p.exists():
        charts.append({'title': title, 'path': name})

# render
env = Environment(loader=FileSystemLoader(str((ROOT / 'reports' / 'templates').resolve())))
template = env.get_template('report.html')

html = template.render(
    run_id=run_id,
    date_range=date_range,
    executive_summary=insights.get('executive_summary',''),
    key_findings=insights.get('key_findings',[]),
    risks=insights.get('risks',[]),
    recommendations=insights.get('recommendations',[]),
    charts=charts
)

out_html = reports_dir / f'{run_id}_report.html'
out_html.write_text(html, encoding='utf-8')
print('Saved HTML:', out_html)

# optional PDF via WeasyPrint
try:
    from weasyprint import HTML
    out_pdf = reports_dir / f'{run_id}_report.pdf'
    HTML(out_html.as_posix()).write_pdf(out_pdf.as_posix())
    print('Saved PDF:', out_pdf)
except Exception as e:
    print('PDF not generated (WeasyPrint not available):', e)
