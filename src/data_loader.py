"""
Módulo para carregamento e processamento dos dados meteorológicos.
"""
import os
import glob
import numpy as np
import pandas as pd
from typing import List, Dict, Optional, Tuple


def get_available_years(data_dir: str) -> List[int]:
    """Retorna os anos disponíveis no diretório de dados."""
    years = []
    for item in os.listdir(data_dir):
        item_path = os.path.join(data_dir, item)
        if os.path.isdir(item_path) and item.isdigit():
            years.append(int(item))
    return sorted(years)


def get_available_stations(data_dir: str, year: int) -> List[str]:
    """Retorna as estações disponíveis para um determinado ano."""
    year_dir = os.path.join(data_dir, str(year))
    if not os.path.exists(year_dir):
        return []
    
    stations = set()
    for filename in os.listdir(year_dir):
        if filename.startswith('dados_') and filename.endswith('.csv'):
            # Extrai o código da estação (ex: dados_A734.csv -> A734)
            station_code = filename.replace('dados_', '').replace('.csv', '')
            stations.add(station_code)
    
    return sorted(list(stations))


def _format_hour(hour_val) -> str:
    """Formata a hora para ter 4 dígitos (HHMM)."""
    if pd.isna(hour_val):
        return "0000"
    
    # Converte para string e remove sufixos como ' UTC', 'Z', etc.
    hour_str = str(hour_val).strip()
    
    # Remove tudo que não for dígito no final (ex: '0000 UTC' -> '0000')
    hour_clean = ''
    for char in hour_str:
        if char.isdigit():
            hour_clean += char
        elif hour_clean:  # Se já temos dígitos e encontramos não-dígito, paramos
            break
    
    # Se não encontrou dígitos, retorna 0000
    if not hour_clean:
        return "0000"
    
    # Completa com zeros à esquerda se necessário
    return hour_clean.zfill(4)


def _load_source_data(file_path: str, suffix: str) -> Optional[pd.DataFrame]:
    """
    Carrega e padroniza dados de qualquer fonte meteorológica.

    Args:
        file_path: Caminho do arquivo CSV.
        suffix: Sufixo para renomear colunas (ex: 'obs', 'era5', 'rea').
    """
    if not os.path.exists(file_path):
        return None

    df = pd.read_csv(file_path, sep=';', parse_dates=False)

    # Valida colunas obrigatórias
    required = {'data', 'hora', 'vento', 'rajada', 'tot_prec', 't_2m'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Colunas ausentes em {file_path}: {missing}")

    df['hora_fmt'] = df['hora'].apply(_format_hour)
    df['datetime'] = pd.to_datetime(df['data'] + ' ' + df['hora_fmt'], format='%Y-%m-%d %H%M')
    df = df[['datetime', 'vento', 'rajada', 'tot_prec', 't_2m']]
    df = df.rename(columns={
        'vento': f'vento_{suffix}',
        'rajada': f'rajada_{suffix}',
        'tot_prec': f'prec_{suffix}',
        't_2m': f'temp_{suffix}'
    })
    return df


def load_observed_data(data_dir: str, year: int, station: str) -> Optional[pd.DataFrame]:
    """Carrega os dados observados da estação meteorológica."""
    file_path = os.path.join(data_dir, str(year), f'dados_{station}.csv')
    return _load_source_data(file_path, 'obs')


def load_era5_data(data_dir: str, year: int, station: str) -> Optional[pd.DataFrame]:
    """Carrega os dados de reanálise ERA5."""
    file_path = os.path.join(data_dir, str(year), f'era5_{station}_{year}.csv')
    return _load_source_data(file_path, 'era5')


def load_icon_data(data_dir: str, year: int, station: str) -> Optional[pd.DataFrame]:
    """Carrega os dados de reanálise ICON-DREAM."""
    file_path = os.path.join(data_dir, str(year), f'rea_{station}_{year}.csv')
    return _load_source_data(file_path, 'rea')


def merge_dataframes(
    observed: Optional[pd.DataFrame],
    era5: Optional[pd.DataFrame],
    icon: Optional[pd.DataFrame],
    sources: List[str]
) -> Optional[pd.DataFrame]:
    """
    Faz o merge dos dataframes selecionados.
    sources: lista contendo 'obs', 'era5', 'rea'
    """
    dfs = []
    
    if 'obs' in sources and observed is not None:
        dfs.append(observed)
    if 'era5' in sources and era5 is not None:
        dfs.append(era5)
    if 'rea' in sources and icon is not None:
        dfs.append(icon)
    
    if not dfs:
        return None
    
    # Merge externo baseado no datetime
    result = dfs[0]
    for df in dfs[1:]:
        result = pd.merge(result, df, on='datetime', how='outer')
    
    result = result.sort_values('datetime').reset_index(drop=True)
    return result


def filter_by_period(
    df: pd.DataFrame,
    month: Optional[int] = None,
    season: Optional[str] = None
) -> pd.DataFrame:
    """
    Filtra o dataframe por mês ou estação do ano.
    
    Estações (Hemisfério Sul):
    - Primavera: setembro, outubro, novembro
    - Verão: dezembro, janeiro, fevereiro
    - Outono: março, abril, maio
    - Inverno: junho, julho, agosto
    """
    if month is not None:
        return df[df['datetime'].dt.month == month].copy()
    
    if season is not None:
        season_months = {
            'primavera': [9, 10, 11],
            'verao': [12, 1, 2],
            'outono': [3, 4, 5],
            'inverno': [6, 7, 8]
        }
        months = season_months.get(season, [])
        if months:
            return df[df['datetime'].dt.month.isin(months)].copy()
    
    return df.copy()


def get_season_name(season: str) -> str:
    """Retorna o nome formatado da estação do ano."""
    names = {
        'primavera': 'Primavera',
        'verao': 'Verão',
        'outono': 'Outono',
        'inverno': 'Inverno'
    }
    return names.get(season, season.capitalize())


def get_month_name(month: int) -> str:
    """Retorna o nome do mês."""
    months = {
        1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
        5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
        9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
    }
    return months.get(month, '')


def get_variable_columns(variable: str, sources: List[str]) -> Dict[str, str]:
    """
    Retorna as colunas correspondentes à variável para cada fonte de dados.
    """
    var_map = {
        'vento': {'obs': 'vento_obs', 'era5': 'vento_era5', 'rea': 'vento_rea'},
        'rajada': {'obs': 'rajada_obs', 'era5': 'rajada_era5', 'rea': 'rajada_rea'},
        'precipitacao': {'obs': 'prec_obs', 'era5': 'prec_era5', 'rea': 'prec_rea'},
        'temperatura': {'obs': 'temp_obs', 'era5': 'temp_era5', 'rea': 'temp_rea'}
    }
    
    result = {}
    for source in sources:
        if source in var_map.get(variable, {}):
            result[source] = var_map[variable][source]
    
    return result


def get_variable_unit(variable: str) -> str:
    """Retorna a unidade da variável."""
    units = {
        'vento': 'm/s',
        'rajada': 'm/s',
        'precipitacao': 'mm/h',
        'temperatura': '°C'
    }
    return units.get(variable, '')


def get_variable_label(variable: str) -> str:
    """Retorna o label formatado da variável."""
    labels = {
        'vento': 'Vento',
        'rajada': 'Rajada de Vento',
        'precipitacao': 'Precipitação',
        'temperatura': 'Temperatura'
    }
    return labels.get(variable, variable.capitalize())



def compute_daily_statistics(df: pd.DataFrame, variable: str, sources: list, stat_type: str) -> pd.DataFrame:
    """
    Calcula estatísticas diárias para vento, rajada e temperatura.

    Args:
        df: DataFrame com os dados horários
        variable: Variável meteorológica
        sources: Fontes de dados selecionadas
        stat_type: Tipo de estatística ('min', 'max', 'mean')

    Returns:
        DataFrame com as estatísticas diárias
    """
    if stat_type == 'hourly':
        return df.copy()

    columns = get_variable_columns(variable, sources)
    cols_present = [col for col in columns.values() if col in df.columns]

    if not cols_present:
        return df.copy()

    df = df.copy()
    df['_date'] = df['datetime'].dt.date

    # Usa groupby + agg em vez de loop Python
    agg_func = {'min': 'min', 'max': 'max', 'mean': 'mean'}[stat_type]
    result_df = df.groupby('_date')[cols_present].agg(agg_func).reset_index()

    # Cria datetime no meio-dia para plotar
    result_df['datetime'] = pd.to_datetime(result_df['_date']) + pd.Timedelta(hours=12)
    result_df = result_df.drop(columns=['_date'])

    return result_df


def compute_validation_metrics(df: pd.DataFrame, variable: str, obs_source: str = 'obs', rea_sources: list = None) -> pd.DataFrame:
    """
    Calcula métricas de validação (BIAS, RMSE, MAE, correlação) entre observado e reanálises.
    """
    if rea_sources is None:
        rea_sources = ['era5', 'rea']

    var_map = {
        'vento': {'obs': 'vento_obs', 'era5': 'vento_era5', 'rea': 'vento_rea'},
        'rajada': {'obs': 'rajada_obs', 'era5': 'rajada_era5', 'rea': 'rajada_rea'},
        'precipitacao': {'obs': 'prec_obs', 'era5': 'prec_era5', 'rea': 'prec_rea'},
        'temperatura': {'obs': 'temp_obs', 'era5': 'temp_era5', 'rea': 'temp_rea'}
    }

    obs_col = var_map.get(variable, {}).get(obs_source)
    if obs_col is None or obs_col not in df.columns:
        return pd.DataFrame()

    unit = get_variable_unit(variable)
    results = []

    for src in rea_sources:
        src_col = var_map.get(variable, {}).get(src)
        if src_col is None or src_col not in df.columns:
            continue

        mask = df[obs_col].notna() & df[src_col].notna()
        obs = df.loc[mask, obs_col].values
        mod = df.loc[mask, src_col].values

        if len(obs) < 2:
            continue

        diff = mod - obs
        bias = np.mean(diff)
        rmse = np.sqrt(np.mean(diff ** 2))
        mae = np.mean(np.abs(diff))
        corr = np.corrcoef(obs, mod)[0, 1]
        n = len(obs)

        labels = {'era5': 'ERA5', 'rea': 'ICON-DREAM'}
        results.append({
            'Reanálise': labels.get(src, src),
            'BIAS': f'{bias:+.3f} {unit}',
            'RMSE': f'{rmse:.3f} {unit}',
            'MAE': f'{mae:.3f} {unit}',
            'Correlação (r)': f'{corr:.4f}',
            'N': n,
            '_bias': bias,
            '_rmse': rmse,
            '_mae': mae,
            '_corr': corr
        })

    return pd.DataFrame(results)


def compute_diurnal_cycle(df: pd.DataFrame, variable: str, sources: list) -> pd.DataFrame:
    """
    Calcula o ciclo diurno médio (média por hora 0-23).
    """
    columns = get_variable_columns(variable, sources)
    cols_present = [col for col in columns.values() if col in df.columns]
    if not cols_present:
        return pd.DataFrame()

    df = df.copy()
    df['_hour'] = df['datetime'].dt.hour
    result = df.groupby('_hour')[cols_present].mean().reset_index()
    result = result.rename(columns={'_hour': 'hora'})
    return result
