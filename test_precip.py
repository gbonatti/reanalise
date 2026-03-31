import pandas as pd

df = pd.read_csv(r'C:\Users\gbona\Downloads\reanalise\data\precipitacao\precip_A701_2010.csv', sep=';')
df['datetime'] = pd.to_datetime(df['datetime'])
df['mes'] = df['datetime'].dt.to_period('M')

print("Acumulado final de cada mês (obs):")
for mes in df['mes'].unique()[:12]:
    val = df[df['mes']==mes]['tot_prec_mes_obs'].dropna()
    print(f'{mes}: {val.iloc[-1] if len(val)>0 else 0:.1f}mm')

print("\n\nTotal anual (soma dos meses):")
total = 0
for mes in df['mes'].unique():
    val = df[df['mes']==mes]['tot_prec_mes_obs'].dropna()
    if len(val) > 0:
        total += val.iloc[-1]
print(f'Total: {total:.1f}mm')

print("\n\nVerificando dados originais (dados_A701.csv):")
df_orig = pd.read_csv(r'C:\Users\gbona\Downloads\reanalise\data\2010\dados_A701.csv', sep=';')
df_orig['hora_fmt'] = df_orig['hora'].astype(str).str.zfill(4)
df_orig['datetime'] = pd.to_datetime(df_orig['data'] + ' ' + df_orig['hora_fmt'], format='%Y-%m-%d %H%M')
df_orig['mes'] = df_orig['datetime'].dt.to_period('M')

print("Soma de precipitação por mês (dados originais):")
for mes in df_orig['mes'].unique()[:5]:
    soma = df_orig[df_orig['mes']==mes]['tot_prec'].sum()
    print(f'{mes}: {soma:.1f}mm')
