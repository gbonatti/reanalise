"""
Dashboard Interativo para Análise de Dados Meteorológicos
Reanálise ERA5, ICON-DREAM e Dados Observados (INMET)
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import os
from datetime import datetime

from src.data_loader import (
    get_available_years,
    get_available_stations,
    load_observed_data as _load_observed_data,
    load_era5_data as _load_era5_data,
    load_icon_data as _load_icon_data,
    merge_dataframes,
    filter_by_period,
    get_season_name,
    get_month_name,
    get_variable_columns,
    get_variable_unit,
    get_variable_label,
    compute_daily_statistics,
    compute_validation_metrics,
    compute_diurnal_cycle
)


# --- Cache de carregamento ---
@st.cache_data(show_spinner=False)
def load_observed_data(data_dir, year, station):
    return _load_observed_data(data_dir, year, station)

@st.cache_data(show_spinner=False)
def load_era5_data(data_dir, year, station):
    return _load_era5_data(data_dir, year, station)

@st.cache_data(show_spinner=False)
def load_icon_data(data_dir, year, station):
    return _load_icon_data(data_dir, year, station)


# --- Configuração da página ---
st.set_page_config(
    page_title="Dashboard Meteorológico",
    page_icon="🌤️",
    layout="wide",
    initial_sidebar_state="expanded"
)

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_BASE_DIR, "data")
GRAFICOS_DIR = os.path.join(_BASE_DIR, "graficos")
os.makedirs(GRAFICOS_DIR, exist_ok=True)

# --- Paleta de cores melhorada ---
COLORS = {
    'obs': '#2563eb',      # Azul forte
    'era5': '#dc2626',     # Vermelho
    'rea': '#16a34a'       # Verde
}

COLORS_FILL = {
    'obs': 'rgba(37,99,235,0.15)',
    'era5': 'rgba(220,38,38,0.15)',
    'rea': 'rgba(22,163,74,0.15)'
}

LABELS = {
    'obs': 'Observado (INMET)',
    'era5': 'ERA5 (ECMWF)',
    'rea': 'ICON-DREAM (DWD)'
}

# --- Estilo comum dos eixos ---
GRID_STYLE = dict(
    showgrid=True,
    gridwidth=0.5,
    gridcolor='rgba(200,200,200,0.4)',
    griddash='dot'
)


def _base_layout(title: str, height: int = 500) -> dict:
    """Retorna configuração base de layout para gráficos."""
    return dict(
        height=height,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode='x unified',
        template='plotly_white',
        title=dict(text=title, font=dict(size=15, family='Arial'), y=0.95, x=0.5, xanchor='center'),
        margin=dict(l=60, r=30, t=60, b=60)
    )


def _xaxis_config(period_type: str, chart_type: str = 'line', variable: str = '', stat_type: str = 'hourly') -> dict:
    """Retorna configuração do eixo X conforme o período."""
    config = dict(title_text="Data/Hora", tickangle=45, **GRID_STYLE)
    if period_type == 'month':
        config['tickformat'] = '%d/%m'
        config['dtick'] = 86400000
    elif period_type == 'season':
        config['tickformat'] = '%d/%m'
    else:
        config['tickformat'] = '%b/%Y'
        if (chart_type == 'bar' and variable == 'precipitacao') or stat_type != 'hourly':
            config['dtick'] = 'M1'
    return config


# ============================================================
#  GRÁFICOS
# ============================================================

def create_time_series_chart(df, variable, sources, title, chart_type='line',
                             accumulate_precip=False, stat_type='hourly',
                             period_type='year', show_range_slider=False):
    """Série temporal principal com fill-between e anotações de máx/mín."""
    columns = get_variable_columns(variable, sources)
    unit = get_variable_unit(variable)
    plot_df = df.copy()

    if variable == 'precipitacao':
        if chart_type == 'bar':
            cols_present = [col for col in columns.values() if col in plot_df.columns]
            plot_df['_mes'] = plot_df['datetime'].dt.to_period('M')
            monthly = plot_df.groupby('_mes')[cols_present].sum().reset_index()
            monthly['datetime'] = monthly['_mes'].apply(lambda m: pd.Timestamp(m.start_time))
            plot_df = monthly.drop(columns=['_mes']).sort_values('datetime')
            unit = 'mm'
        elif accumulate_precip:
            plot_df = plot_df.sort_values('datetime')
            for source, col in columns.items():
                if col in plot_df.columns:
                    plot_df[col] = plot_df[col].cumsum()
            unit = 'mm'

    fig = go.Figure()

    # Fill between quando há exatamente 2 reanálises (sem obs)
    rea_sources = [s for s in sources if s != 'obs']
    rea_cols = [columns.get(s) for s in rea_sources if s in columns]
    rea_cols = [c for c in rea_cols if c and c in plot_df.columns]
    if len(rea_cols) == 2 and chart_type != 'bar':
        fig.add_trace(go.Scatter(
            x=plot_df['datetime'], y=plot_df[rea_cols[0]],
            line=dict(width=0), showlegend=False, hoverinfo='skip'
        ))
        fig.add_trace(go.Scatter(
            x=plot_df['datetime'], y=plot_df[rea_cols[1]],
            line=dict(width=0), fill='tonexty',
            fillcolor='rgba(200,200,200,0.25)',
            name='Divergência reanálises', showlegend=True, hoverinfo='skip'
        ))

    # Traces principais
    for source, col in columns.items():
        if col not in plot_df.columns:
            continue
        if chart_type == 'bar' and variable == 'precipitacao':
            fig.add_trace(go.Bar(
                x=plot_df['datetime'], y=plot_df[col],
                name=LABELS[source], marker_color=COLORS[source], opacity=0.9,
                hovertemplate=(f'<b>{LABELS[source]}</b><br>Mês: %{{x|%b/%Y}}<br>'
                               f'Precipitação: %{{y:.2f}} {unit}<extra></extra>')
            ))
        else:
            fig.add_trace(go.Scatter(
                x=plot_df['datetime'], y=plot_df[col],
                name=LABELS[source], line=dict(color=COLORS[source], width=2), mode='lines',
                hovertemplate=(f'<b>{LABELS[source]}</b><br>Data: %{{x|%d/%m/%Y %H:%M}}<br>'
                               f'{get_variable_label(variable)}: %{{y:.2f}} {unit}<extra></extra>')
            ))

    # Anotações de máx/mín (apenas para 1 fonte e linha)
    if len(columns) == 1 and chart_type != 'bar':
        col = list(columns.values())[0]
        if col in plot_df.columns:
            valid = plot_df.dropna(subset=[col])
            if len(valid) > 0:
                idx_max = valid[col].idxmax()
                idx_min = valid[col].idxmin()
                for idx, label, color in [(idx_max, 'Máx', '#dc2626'), (idx_min, 'Mín', '#2563eb')]:
                    fig.add_annotation(
                        x=valid.loc[idx, 'datetime'], y=valid.loc[idx, col],
                        text=f"{label}: {valid.loc[idx, col]:.1f}", showarrow=True,
                        arrowhead=2, arrowsize=1, arrowcolor=color,
                        font=dict(size=10, color=color), bgcolor='white', bordercolor=color
                    )

    layout = _base_layout(title)
    layout['barmode'] = 'group'
    fig.update_layout(**layout)
    fig.update_xaxes(**_xaxis_config(period_type, chart_type, variable, stat_type))
    fig.update_yaxes(title_text=f"{get_variable_label(variable)} ({unit})", **GRID_STYLE)

    if show_range_slider and chart_type != 'bar':
        fig.update_xaxes(rangeslider_visible=True, rangeslider_thickness=0.06)

    return fig


def create_scatter_plot(df, variable, sources):
    """Scatter plot: Observado (X) vs Reanálise (Y) com linha 1:1."""
    columns = get_variable_columns(variable, sources)
    unit = get_variable_unit(variable)
    obs_col = columns.get('obs')
    if not obs_col or obs_col not in df.columns:
        return None

    rea_sources = [s for s in sources if s != 'obs' and s in columns and columns[s] in df.columns]
    if not rea_sources:
        return None

    fig = go.Figure()
    all_vals = []

    for src in rea_sources:
        src_col = columns[src]
        mask = df[obs_col].notna() & df[src_col].notna()
        obs = df.loc[mask, obs_col]
        mod = df.loc[mask, src_col]
        all_vals.extend(obs.tolist() + mod.tolist())

        fig.add_trace(go.Scatter(
            x=obs, y=mod, mode='markers',
            marker=dict(color=COLORS[src], size=3, opacity=0.4),
            name=LABELS[src],
            hovertemplate=f'Obs: %{{x:.2f}}<br>{LABELS[src]}: %{{y:.2f}}<extra></extra>'
        ))

    if all_vals:
        vmin = min(all_vals)
        vmax = max(all_vals)
        fig.add_trace(go.Scatter(
            x=[vmin, vmax], y=[vmin, vmax], mode='lines',
            line=dict(color='black', width=1, dash='dash'),
            name='Linha 1:1', showlegend=True
        ))

    layout = _base_layout(f"Dispersão - {get_variable_label(variable)} ({unit})")
    layout['hovermode'] = 'closest'
    fig.update_layout(**layout)
    fig.update_xaxes(title_text=f"Observado ({unit})", **GRID_STYLE)
    fig.update_yaxes(title_text=f"Reanálise ({unit})", scaleanchor="x", scaleratio=1, **GRID_STYLE)
    return fig


def create_box_plot(df, variable, sources):
    """Box plot mensal comparando fontes."""
    columns = get_variable_columns(variable, sources)
    unit = get_variable_unit(variable)

    df = df.copy()
    df['_month'] = df['datetime'].dt.month

    fig = go.Figure()
    month_names = {i: get_month_name(i)[:3] for i in range(1, 13)}
    months_present = sorted(df['_month'].unique())

    for source, col in columns.items():
        if col not in df.columns:
            continue
        for m in months_present:
            mdata = df.loc[df['_month'] == m, col].dropna()
            if len(mdata) == 0:
                continue
            fig.add_trace(go.Box(
                y=mdata, name=month_names.get(m, str(m)),
                marker_color=COLORS[source], legendgroup=source,
                legendgrouptitle_text=LABELS[source],
                showlegend=bool(m == months_present[0]),
                boxmean=True,
                hoverinfo='y'
            ))

    layout = _base_layout(f"Box Plot Mensal - {get_variable_label(variable)} ({unit})")
    layout['boxmode'] = 'group'
    fig.update_layout(**layout)
    fig.update_yaxes(title_text=f"{get_variable_label(variable)} ({unit})", **GRID_STYLE)
    return fig


def create_diurnal_cycle_chart(df, variable, sources, period_label):
    """Ciclo diurno médio (0h-23h)."""
    diurnal = compute_diurnal_cycle(df, variable, sources)
    if diurnal.empty:
        return None

    columns = get_variable_columns(variable, sources)
    unit = get_variable_unit(variable)
    fig = go.Figure()

    for source, col in columns.items():
        if col not in diurnal.columns:
            continue
        fig.add_trace(go.Scatter(
            x=diurnal['hora'], y=diurnal[col],
            name=LABELS[source], mode='lines+markers',
            line=dict(color=COLORS[source], width=2),
            marker=dict(size=5),
            hovertemplate=f'<b>{LABELS[source]}</b><br>Hora: %{{x}}h<br>Valor: %{{y:.2f}} {unit}<extra></extra>'
        ))

    layout = _base_layout(f"Ciclo Diurno Médio - {get_variable_label(variable)} - {period_label}")
    fig.update_layout(**layout)
    fig.update_xaxes(title_text="Hora (UTC)", dtick=1, range=[-0.5, 23.5], **GRID_STYLE)
    fig.update_yaxes(title_text=f"{get_variable_label(variable)} ({unit})", **GRID_STYLE)
    return fig


def create_precip_histogram(df, sources):
    """Histograma de frequência de intensidade de precipitação."""
    columns = get_variable_columns('precipitacao', sources)
    bins = [0, 0.1, 1, 5, 10, 20, 50, float('inf')]
    bin_labels = ['0-0.1', '0.1-1', '1-5', '5-10', '10-20', '20-50', '>50']

    fig = go.Figure()
    for source, col in columns.items():
        if col not in df.columns:
            continue
        data = df[col].dropna()
        data = data[data > 0]  # exclui zeros
        counts = pd.cut(data, bins=bins, labels=bin_labels, right=False).value_counts().reindex(bin_labels, fill_value=0)
        total = counts.sum()
        pct = (counts / total * 100) if total > 0 else counts

        fig.add_trace(go.Bar(
            x=bin_labels, y=pct,
            name=LABELS[source], marker_color=COLORS[source], opacity=0.85,
            hovertemplate=f'<b>{LABELS[source]}</b><br>Faixa: %{{x}} mm/h<br>Frequência: %{{y:.1f}}%<extra></extra>'
        ))

    layout = _base_layout("Distribuição de Intensidade de Precipitação (mm/h)")
    layout['barmode'] = 'group'
    fig.update_layout(**layout)
    fig.update_xaxes(title_text="Intensidade (mm/h)", **GRID_STYLE)
    fig.update_yaxes(title_text="Frequência (%)", **GRID_STYLE)
    return fig


def create_heatmap(data_dir, station, variable, sources):
    """Heatmap mensal multi-ano (meses x anos)."""
    years = get_available_years(data_dir)
    if not years:
        return None

    # Pega a primeira fonte selecionada
    target_source = sources[0] if sources else 'obs'
    columns = get_variable_columns(variable, [target_source])
    if not columns:
        return None
    col = list(columns.values())[0]

    unit = get_variable_unit(variable)
    all_data = []

    for year in years:
        obs = load_observed_data(data_dir, year, station) if target_source == 'obs' else None
        era5 = load_era5_data(data_dir, year, station) if target_source == 'era5' else None
        icon = load_icon_data(data_dir, year, station) if target_source == 'rea' else None
        merged = merge_dataframes(obs, era5, icon, [target_source])
        if merged is None or col not in merged.columns:
            continue
        merged['_month'] = merged['datetime'].dt.month
        if variable == 'precipitacao':
            monthly = merged.groupby('_month')[col].sum()
        else:
            monthly = merged.groupby('_month')[col].mean()
        for m, v in monthly.items():
            all_data.append({'ano': year, 'mes': m, 'valor': v})

    if not all_data:
        return None

    heat_df = pd.DataFrame(all_data)
    pivot = heat_df.pivot_table(index='mes', columns='ano', values='valor')
    pivot = pivot.reindex(range(1, 13))
    month_labels = [get_month_name(m)[:3] for m in range(1, 13)]

    agg_label = "Acumulado" if variable == 'precipitacao' else "Média"
    colorscale = 'Blues' if variable == 'precipitacao' else 'RdYlBu_r'

    fig = go.Figure(go.Heatmap(
        z=pivot.values,
        x=[str(y) for y in pivot.columns],
        y=month_labels,
        colorscale=colorscale,
        colorbar=dict(title=f'{unit}'),
        hovertemplate='Ano: %{x}<br>Mês: %{y}<br>Valor: %{z:.1f}<extra></extra>'
    ))

    layout = _base_layout(
        f"Heatmap - {agg_label} Mensal de {get_variable_label(variable)} - {LABELS.get(target_source, target_source)} ({unit})",
        height=450
    )
    layout['hovermode'] = 'closest'
    fig.update_layout(**layout)
    return fig


def create_multi_year_chart(data_dir, station, variable, source, years_list, month=None, season=None):
    """Comparação multi-ano: mesmo período em anos diferentes."""
    if not years_list or not source:
        return None

    columns = get_variable_columns(variable, [source])
    if not columns:
        return None
    col = list(columns.values())[0]
    unit = get_variable_unit(variable)

    fig = go.Figure()
    palette = px.colors.qualitative.Set2

    for i, year in enumerate(years_list):
        obs = load_observed_data(data_dir, year, station) if source == 'obs' else None
        era5 = load_era5_data(data_dir, year, station) if source == 'era5' else None
        icon = load_icon_data(data_dir, year, station) if source == 'rea' else None
        merged = merge_dataframes(obs, era5, icon, [source])
        if merged is None:
            continue
        filtered = filter_by_period(merged, month, season)
        if filtered.empty or col not in filtered.columns:
            continue

        # Normaliza para o mesmo ano (2000) para sobrepor no eixo X
        filtered = filtered.copy()
        filtered['_plot_dt'] = filtered['datetime'].apply(
            lambda dt: dt.replace(year=2000)
        )

        color = palette[i % len(palette)]
        fig.add_trace(go.Scatter(
            x=filtered['_plot_dt'], y=filtered[col],
            name=str(year), mode='lines',
            line=dict(color=color, width=1.5),
            hovertemplate=f'<b>{year}</b><br>%{{x|%d/%m %H:%M}}<br>Valor: %{{y:.2f}} {unit}<extra></extra>'
        ))

    if month:
        period_label = get_month_name(month)
    elif season:
        period_label = get_season_name(season)
    else:
        period_label = "Anual"

    layout = _base_layout(
        f"Comparação Multi-Ano - {get_variable_label(variable)} - {period_label} - {LABELS.get(source, source)}"
    )
    fig.update_layout(**layout)
    fig.update_xaxes(title_text="Data", tickformat='%d/%m', **GRID_STYLE)
    fig.update_yaxes(title_text=f"{get_variable_label(variable)} ({unit})", **GRID_STYLE)
    return fig


# ============================================================
#  FUNÇÕES AUXILIARES
# ============================================================

def generate_filename(station, year, month, season, variable):
    var_short = {'vento': 'vento', 'rajada': 'rajada', 'precipitacao': 'precip', 'temperatura': 'temp'}
    var_name = var_short.get(variable, variable)
    if month:
        period = f"{month:02d}"
    elif season:
        period = season
    else:
        period = "ano_completo"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"{station}_{period}_{var_name}_{year}_{timestamp}.png"


def save_chart(fig, station, year, month, season, variable, suffix_extra=''):
    filename = generate_filename(station, year, month, season, variable)
    if suffix_extra:
        filename = filename.replace('.png', f'_{suffix_extra}.png')
    filepath = os.path.join(GRAFICOS_DIR, filename)
    os.makedirs(GRAFICOS_DIR, exist_ok=True)
    fig.write_image(filepath, width=1200, height=600, scale=2, engine='kaleido')
    return filepath


def create_statistics_table(df, variable, sources):
    columns = get_variable_columns(variable, sources)
    unit = get_variable_unit(variable)
    stats = []
    for source, col in columns.items():
        if col in df.columns:
            data = df[col].dropna()
            stats.append({
                'Fonte': LABELS[source],
                'Média': f'{data.mean():.2f} {unit}',
                'Mínimo': f'{data.min():.2f} {unit}',
                'Máximo': f'{data.max():.2f} {unit}',
                'Desvio Padrão': f'{data.std():.2f} {unit}',
                'Dados': f'{len(data)}'
            })
    return pd.DataFrame(stats)


def _load_and_filter(params):
    """Carrega, merge e filtra dados conforme os parâmetros."""
    observed = load_observed_data(DATA_DIR, params['selected_year'], params['selected_station']) if 'obs' in params['selected_sources'] else None
    era5 = load_era5_data(DATA_DIR, params['selected_year'], params['selected_station']) if 'era5' in params['selected_sources'] else None
    icon = load_icon_data(DATA_DIR, params['selected_year'], params['selected_station']) if 'rea' in params['selected_sources'] else None
    merged_df = merge_dataframes(observed, era5, icon, params['selected_sources'])
    if merged_df is None:
        return pd.DataFrame()
    return filter_by_period(merged_df, params['selected_month'], params['selected_season'])


# ============================================================
#  MAIN
# ============================================================

def main():
    st.title("🌤️ Dashboard Meteorológico Interativo")
    st.markdown("**Análise comparativa de dados de reanálise (ERA5 e ICON-DREAM) com dados observados (INMET)**")
    st.divider()

    # --- Sidebar ---
    with st.sidebar:
        st.header("📋 Filtros")

        years = get_available_years(DATA_DIR)
        selected_year = st.selectbox("📅 Ano", options=years, index=len(years) - 1 if years else 0)
        stations = get_available_stations(DATA_DIR, selected_year)
        selected_station = st.selectbox("📍 Estação Meteorológica", options=stations)

        st.subheader("📆 Período")
        period_type = st.radio("Tipo de filtro", ["Mês", "Estação do Ano", "Ano Completo"], index=0)

        selected_month = None
        selected_season = None
        if period_type == "Mês":
            selected_month = st.selectbox("Mês", options=list(range(1, 13)), format_func=get_month_name)
        elif period_type == "Estação do Ano":
            selected_season = st.selectbox("Estação", options=['primavera', 'verao', 'outono', 'inverno'], format_func=get_season_name)

        st.subheader("📊 Fontes de Dados")
        sources = st.multiselect(
            "Selecione as fontes de dados",
            options=[('obs', 'Observado (INMET)'), ('era5', 'ERA5 (ECMWF)'), ('rea', 'ICON-DREAM (DWD)')],
            default=[('obs', 'Observado (INMET)')],
            format_func=lambda x: x[1]
        )
        selected_sources = [s[0] for s in sources] if sources else []

        st.subheader("🌡️ Variável Meteorológica")
        variable = st.selectbox("Variável", options=['vento', 'rajada', 'precipitacao', 'temperatura'], format_func=get_variable_label)

        chart_type = 'line'
        accumulate_precip = False
        if variable == 'precipitacao':
            chart_type = st.radio("Tipo de gráfico", options=['line', 'bar'], format_func=lambda x: 'Linha' if x == 'line' else 'Barras', horizontal=True)
            accumulate_precip = st.checkbox("Acumular precipitação", value=False)

        stat_type = 'hourly'
        if variable in ['vento', 'rajada', 'temperatura']:
            stat_type = st.radio("Tipo de estatística", options=['hourly', 'min', 'max', 'mean'],
                format_func=lambda x: {'hourly': 'Valor por hora', 'min': 'Mínimo diário', 'max': 'Máximo diário', 'mean': 'Médio diário'}[x])

        st.subheader("⚙️ Opções")
        show_range_slider = st.checkbox("Range slider (zoom temporal)", value=False)

        st.divider()
        plot_button = st.button("📈 Gerar Gráfico", type="primary", use_container_width=True)

    # --- Session State ---
    if 'chart_generated' not in st.session_state:
        st.session_state['chart_generated'] = False
    if 'chart_params' not in st.session_state:
        st.session_state['chart_params'] = None

    if plot_button:
        if selected_month:
            period_label = get_month_name(selected_month)
        elif selected_season:
            period_label = get_season_name(selected_season)
        else:
            period_label = "Anual"

        stat_label = ""
        if variable in ['vento', 'rajada', 'temperatura'] and stat_type != 'hourly':
            stat_label = {'min': 'Mínimo ', 'max': 'Máximo ', 'mean': 'Médio '}.get(stat_type, '')

        chart_title = f"{stat_label}{get_variable_label(variable)} - {period_label} ({selected_year}) - Estação {selected_station}"

        st.session_state['chart_generated'] = True
        st.session_state['chart_params'] = {
            'selected_sources': selected_sources,
            'selected_station': selected_station,
            'selected_year': selected_year,
            'selected_month': selected_month,
            'selected_season': selected_season,
            'variable': variable,
            'period_label': period_label,
            'chart_title': chart_title,
            'chart_type': chart_type,
            'accumulate_precip': accumulate_precip,
            'stat_type': stat_type,
            'period_type': 'month' if selected_month else ('season' if selected_season else 'year'),
            'show_range_slider': show_range_slider
        }

    # --- Área principal ---
    if not st.session_state['chart_generated'] or not st.session_state['chart_params']:
        st.info("👈 Utilize o menu lateral para selecionar os filtros e gerar o gráfico.")
        if years:
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Anos disponíveis:** {min(years)} a {max(years)}")
            with col2:
                st.write(f"**Estações em {selected_year}:** {len(get_available_stations(DATA_DIR, selected_year))}")
        return

    params = st.session_state['chart_params']
    raw_df = _load_and_filter(params)

    if raw_df.empty:
        st.warning("⚠️ Nenhum dado disponível para o período selecionado.")
        return

    # Dados para série temporal (pode ter stat diária)
    stat_type = params.get('stat_type', 'hourly')
    if params['variable'] in ['vento', 'rajada', 'temperatura'] and stat_type != 'hourly':
        filtered_df = compute_daily_statistics(raw_df, params['variable'], params['selected_sources'], stat_type)
    else:
        filtered_df = raw_df

    # --- Cards de resumo ---
    has_obs = 'obs' in params['selected_sources']
    rea_in_sources = [s for s in params['selected_sources'] if s != 'obs']
    metrics_df = pd.DataFrame()
    if has_obs and rea_in_sources:
        metrics_df = compute_validation_metrics(raw_df, params['variable'], 'obs', rea_in_sources)

    n_cols = 4 + (len(metrics_df) * 2 if not metrics_df.empty else 0)
    cols = st.columns(min(n_cols, 8))
    with cols[0]:
        st.metric("Período", params['period_label'])
    with cols[1]:
        st.metric("Ano", params['selected_year'])
    with cols[2]:
        st.metric("Estação", params['selected_station'])
    with cols[3]:
        unit_type = "dias" if stat_type != 'hourly' else "horas"
        st.metric("Registros", f"{len(filtered_df)} {unit_type}")

    if not metrics_df.empty:
        ci = 4
        for _, row in metrics_df.iterrows():
            if ci < len(cols):
                with cols[ci]:
                    st.metric(f"BIAS ({row['Reanálise']})", row['BIAS'])
                ci += 1
            if ci < len(cols):
                with cols[ci]:
                    st.metric(f"r ({row['Reanálise']})", row['Correlação (r)'])
                ci += 1

    st.divider()

    # === ABAS ===
    tab_names = ["📈 Série Temporal", "📊 Estatísticas"]
    if has_obs and rea_in_sources:
        tab_names.append("🎯 Validação")
    tab_names.append("🔄 Ciclo Diurno")
    if params['variable'] == 'precipitacao':
        tab_names.append("📊 Histograma Precip.")
    tab_names.append("🗺️ Heatmap Multi-Ano")
    tab_names.append("📅 Comparação Multi-Ano")

    tabs = st.tabs(tab_names)
    tab_idx = 0

    # --- TAB: Série Temporal ---
    with tabs[tab_idx]:
        fig_ts = create_time_series_chart(
            filtered_df, params['variable'], params['selected_sources'], params['chart_title'],
            chart_type=params.get('chart_type', 'line'),
            accumulate_precip=params.get('accumulate_precip', False),
            stat_type=params.get('stat_type', 'hourly'),
            period_type=params.get('period_type', 'year'),
            show_range_slider=params.get('show_range_slider', False)
        )
        st.plotly_chart(fig_ts, use_container_width=True, key="main_chart")

        col_save, col_dl = st.columns(2)
        with col_save:
            if st.button("💾 Salvar Gráfico", type="primary", use_container_width=True, key="save_ts"):
                try:
                    fp = save_chart(fig_ts, params['selected_station'], params['selected_year'],
                                    params['selected_month'], params['selected_season'], params['variable'], 'serie')
                    st.success(f"Salvo em: {fp}")
                    with open(fp, "rb") as f:
                        col_dl.download_button("📥 Download", data=f.read(), file_name=os.path.basename(fp), mime="image/png", key="dl_ts")
                except Exception as e:
                    st.error(f"Erro: {e}")

        with st.expander("📄 Dados brutos"):
            st.dataframe(filtered_df, use_container_width=True)
    tab_idx += 1

    # --- TAB: Estatísticas ---
    with tabs[tab_idx]:
        st.subheader("Estatísticas Descritivas")
        stats_df = create_statistics_table(raw_df, params['variable'], params['selected_sources'])
        st.dataframe(stats_df, use_container_width=True, hide_index=True)

        st.subheader("Box Plot Mensal")
        fig_box = create_box_plot(raw_df, params['variable'], params['selected_sources'])
        st.plotly_chart(fig_box, use_container_width=True, key="box_chart")
    tab_idx += 1

    # --- TAB: Validação ---
    if has_obs and rea_in_sources:
        with tabs[tab_idx]:
            st.subheader("Métricas de Validação (vs Observado)")
            if not metrics_df.empty:
                display_cols = ['Reanálise', 'BIAS', 'RMSE', 'MAE', 'Correlação (r)', 'N']
                st.dataframe(metrics_df[display_cols], use_container_width=True, hide_index=True)
            else:
                st.info("Dados insuficientes para calcular métricas.")

            st.subheader("Dispersão: Observado vs Reanálise")
            fig_scatter = create_scatter_plot(raw_df, params['variable'], params['selected_sources'])
            if fig_scatter:
                st.plotly_chart(fig_scatter, use_container_width=True, key="scatter_chart")
            else:
                st.info("Selecione ao menos Observado + uma reanálise para ver a dispersão.")
        tab_idx += 1

    # --- TAB: Ciclo Diurno ---
    with tabs[tab_idx]:
        st.subheader("Ciclo Diurno Médio (0h - 23h)")
        fig_diurnal = create_diurnal_cycle_chart(raw_df, params['variable'], params['selected_sources'], params['period_label'])
        if fig_diurnal:
            st.plotly_chart(fig_diurnal, use_container_width=True, key="diurnal_chart")
        else:
            st.info("Dados insuficientes.")
    tab_idx += 1

    # --- TAB: Histograma Precipitação ---
    if params['variable'] == 'precipitacao':
        with tabs[tab_idx]:
            st.subheader("Distribuição de Intensidade de Precipitação")
            fig_hist = create_precip_histogram(raw_df, params['selected_sources'])
            st.plotly_chart(fig_hist, use_container_width=True, key="precip_hist")
        tab_idx += 1

    # --- TAB: Heatmap ---
    with tabs[tab_idx]:
        st.subheader("Heatmap Mensal Multi-Ano")
        heat_source = st.selectbox("Fonte para heatmap", options=params['selected_sources'],
                                    format_func=lambda x: LABELS.get(x, x), key="heat_src")
        fig_heat = create_heatmap(DATA_DIR, params['selected_station'], params['variable'], [heat_source])
        if fig_heat:
            st.plotly_chart(fig_heat, use_container_width=True, key="heatmap_chart")
        else:
            st.info("Dados insuficientes para gerar heatmap.")
    tab_idx += 1

    # --- TAB: Multi-Ano ---
    with tabs[tab_idx]:
        st.subheader("Comparação Multi-Ano")
        multi_source = st.selectbox("Fonte", options=params['selected_sources'],
                                     format_func=lambda x: LABELS.get(x, x), key="multi_src")
        multi_years = st.multiselect("Anos para comparar", options=years, default=[params['selected_year']], key="multi_years")

        if multi_years:
            fig_multi = create_multi_year_chart(
                DATA_DIR, params['selected_station'], params['variable'],
                multi_source, multi_years,
                month=params['selected_month'], season=params['selected_season']
            )
            if fig_multi:
                st.plotly_chart(fig_multi, use_container_width=True, key="multi_year_chart")
            else:
                st.info("Dados insuficientes.")
        else:
            st.info("Selecione ao menos um ano.")


if __name__ == "__main__":
    main()
