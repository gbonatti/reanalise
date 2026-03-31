"""
Script para pré-processar dados de precipitação.
Gera arquivos com precipitação acumulada por mês e estação.
"""
import os
import pandas as pd
from pathlib import Path

from src.data_loader import _format_hour

# Caminhos
BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / 'data'
PRECIP_DIR = DATA_DIR / 'precipitacao'

# Cria diretório de precipitação se não existir
PRECIP_DIR.mkdir(exist_ok=True)

# Mapeamento de estações
SEASONS = {
    'verao': [12, 1, 2],
    'outono': [3, 4, 5],
    'inverno': [6, 7, 8],
    'primavera': [9, 10, 11]
}

def get_season(month):
    """Retorna a estação do ano para um determinado mês."""
    for season, months in SEASONS.items():
        if month in months:
            return season
    return None


def process_year(year_dir):
    """Processa todos os arquivos de um ano."""
    year = int(year_dir.name)
    print(f"Processando ano {year}...")
    
    # Encontra todas as estações neste ano
    station_files = list(year_dir.glob('dados_A*.csv'))
    
    for station_file in station_files:
        station_code = station_file.stem.replace('dados_', '')
        print(f"  Processando estação {station_code}...")
        
        # Carrega dados observados
        try:
            df_obs = pd.read_csv(station_file, sep=';')
            # Formata a hora corretamente
            df_obs['hora_fmt'] = df_obs['hora'].apply(_format_hour)
            df_obs['datetime'] = pd.to_datetime(
                df_obs['data'] + ' ' + df_obs['hora_fmt'],
                format='%Y-%m-%d %H%M'
            )
        except Exception as e:
            print(f"    Erro ao carregar dados observados: {e}")
            continue
        
        # Carrega dados ERA5 se existir
        era5_file = year_dir / f'era5_{station_code}_{year}.csv'
        df_era5 = None
        if era5_file.exists():
            try:
                df_era5 = pd.read_csv(era5_file, sep=';')
                df_era5['hora_fmt'] = df_era5['hora'].apply(_format_hour)
                df_era5['datetime'] = pd.to_datetime(
                    df_era5['data'] + ' ' + df_era5['hora_fmt'],
                    format='%Y-%m-%d %H%M'
                )
            except Exception as e:
                print(f"    Erro ao carregar ERA5: {e}")
        
        # Carrega dados ICON-DREAM se existir
        icon_file = year_dir / f'rea_{station_code}_{year}.csv'
        df_icon = None
        if icon_file.exists():
            try:
                df_icon = pd.read_csv(icon_file, sep=';')
                df_icon['hora_fmt'] = df_icon['hora'].apply(_format_hour)
                df_icon['datetime'] = pd.to_datetime(
                    df_icon['data'] + ' ' + df_icon['hora_fmt'],
                    format='%Y-%m-%d %H%M'
                )
            except Exception as e:
                print(f"    Erro ao carregar ICON-DREAM: {e}")
        
        # Processa dados observados
        df_processed = process_station_data(df_obs, 'obs', year, station_code)
        
        # Adiciona dados ERA5 se existir
        if df_era5 is not None:
            df_era5_processed = process_station_data(df_era5, 'era5', year, station_code)
            df_processed = df_processed.merge(
                df_era5_processed[['datetime', 'tot_prec_mes_era5', 'tot_prec_acum_era5', 
                                   'tot_prec_estacao_era5', 'tot_prec_ano_era5']],
                on='datetime',
                how='outer'
            )
        
        # Adiciona dados ICON-DREAM se existir
        if df_icon is not None:
            df_icon_processed = process_station_data(df_icon, 'rea', year, station_code)
            df_processed = df_processed.merge(
                df_icon_processed[['datetime', 'tot_prec_mes_rea', 'tot_prec_acum_rea',
                                   'tot_prec_estacao_rea', 'tot_prec_ano_rea']],
                on='datetime',
                how='outer'
            )
        
        # Salva arquivo processado
        output_file = PRECIP_DIR / f'precip_{station_code}_{year}.csv'
        df_processed.to_csv(output_file, sep=';', index=False, float_format='%.2f')
        print(f"    Salvo em: {output_file}")


def process_station_data(df, source, year, station_code):
    """
    Processa dados de uma estação e retorna dataframe com acumulados.
    
    Colunas de saída:
    - datetime: data e hora
    - tot_prec_{source}: precipitação original (mm/h)
    - tot_prec_acum_{source}: acumulado contínuo (hora a hora)
    - tot_prec_mes_{source}: acumulado do mês
    - tot_prec_estacao_{source}: acumulado da estação
    - tot_prec_ano_{source}: acumulado do ano
    """
    df = df.copy()
    df = df.sort_values('datetime').reset_index(drop=True)
    
    # Coluna original
    col_name = 'tot_prec'
    df[f'tot_prec_{source}'] = df[col_name]
    
    # Acumulado contínuo (hora a hora)
    df[f'tot_prec_acum_{source}'] = df[f'tot_prec_{source}'].cumsum()
    
    # Acumulado por mês
    df['mes'] = df['datetime'].dt.to_period('M')
    df[f'tot_prec_mes_{source}'] = df.groupby('mes')[f'tot_prec_{source}'].transform('cumsum')
    
    # Acumulado por estação do ano
    df['estacao'] = df['datetime'].dt.month.apply(get_season)
    df['ano_estacao'] = df['datetime'].dt.year.astype(str) + '_' + df['estacao'].astype(str)
    df[f'tot_prec_estacao_{source}'] = df.groupby('ano_estacao')[f'tot_prec_{source}'].transform('cumsum')
    
    # Acumulado por ano
    df['ano'] = df['datetime'].dt.year
    df[f'tot_prec_ano_{source}'] = df.groupby('ano')[f'tot_prec_{source}'].transform('cumsum')
    
    # Limpa colunas temporárias
    df = df.drop(columns=['mes', 'estacao', 'ano_estacao', 'ano'])
    
    return df[['datetime', f'tot_prec_{source}', f'tot_prec_acum_{source}',
               f'tot_prec_mes_{source}', f'tot_prec_estacao_{source}', f'tot_prec_ano_{source}']]


def main():
    print("=" * 60)
    print("PRÉ-PROCESSAMENTO DE DADOS DE PRECIPITAÇÃO")
    print("=" * 60)
    
    # Encontra todos os anos
    years = sorted([d for d in DATA_DIR.iterdir() if d.is_dir() and d.name.isdigit()])
    
    if not years:
        print("Nenhum ano encontrado!")
        return
    
    print(f"Anos encontrados: {[y.name for y in years]}")
    print()
    
    # Processa cada ano
    for year_dir in years:
        process_year(year_dir)
        print()
    
    print("=" * 60)
    print("PROCESSAMENTO CONCLUÍDO!")
    print(f"Arquivos salvos em: {PRECIP_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()
