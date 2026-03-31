# 🌤️ Dashboard Meteorológico Interativo

Dashboard interativo para análise comparativa de dados de reanálise (ERA5 e ICON-DREAM) com dados observados (INMET) de estações meteorológicas.

---

## 📊 Visão Geral

Este dashboard permite a análise comparativa de dados meteorológicos horários de múltiplas fontes:

- **Dados Observados (INMET)**: Dados reais coletados por estações meteorológicas automáticas
- **ERA5 (ECMWF)**: Reanálise global do Centro Europeu de Previsões Meteorológicas
- **ICON-DREAM (DWD)**: Reanálise do modelo global alemão

---

## 🚀 Instalação e Execução

### Pré-requisitos

- Python 3.8+
- pip

### Passo a passo

```bash
cd C:\Users\gbona\Downloads\reanalise
pip install -r requirements.txt
streamlit run app.py
```

Acesse no navegador: `http://localhost:8501`

---

## 📁 Estrutura de Arquivos

```
reanalise/
├── app.py                      # Dashboard principal (Streamlit)
├── requirements.txt            # Dependências Python
├── README.md                   # Documentação
├── data/                       # Dados meteorológicos
│   ├── 2010/                   # Ano
│   │   ├── dados_A*.csv        # Dados INMET
│   │   ├── era5_A*_2010.csv    # Reanálise ERA5
│   │   └── rea_A*_2010.csv     # Reanálise ICON-DREAM
│   ├── 2011/
│   └── ...
├── graficos/                   # Gráficos salvos (gerado automaticamente)
└── src/
    ├── __init__.py
    ├── data_loader.py          # Carregamento e processamento de dados
    └── process_precip.py       # Pré-processamento de precipitação (legado)
```

---

## 📁 Dados

### Formato dos Arquivos

#### Dados Observados (INMET) — `dados_{ESTACAO}.csv`

```
data;hora;prmsl;vento;rajada;tot_prec;t_2m;td_2m;rh_2m
2017-01-01;0000;969.4;1.1;4.0;0.0;23.6;20.3;82
```

#### Reanálise ERA5 — `era5_{ESTACAO}_{ANO}.csv`

```
data;hora;vento;rajada;tot_prec;t_2m
2017-01-01;0000;0.6;0.9;0.0;26.5
```

#### Reanálise ICON-DREAM — `rea_{ESTACAO}_{ANO}.csv`

```
data;hora;vento;rajada;tot_prec;t_2m
2017-01-01;0000;1.0;5.5;0.0;25.6
```

### Variáveis Meteorológicas

| Variável   | Descrição                    | Unidade |
|------------|------------------------------|---------|
| `vento`    | Velocidade do vento          | m/s     |
| `rajada`   | Rajada máxima de vento       | m/s     |
| `tot_prec` | Precipitação acumulada em 1h | mm/h    |
| `t_2m`     | Temperatura a 2m             | °C      |

### Estações Meteorológicas

As estações são identificadas por códigos no formato `A###` (ex: A701, A734, A762). O dashboard detecta automaticamente quais estações estão disponíveis para cada ano.

---

## 📋 Filtros (Barra Lateral)

| Filtro                 | Opções                                                                                   |
|------------------------|------------------------------------------------------------------------------------------|
| **Ano**                | 2010 a 2026 (detecção automática)                                                        |
| **Estação**            | Código da estação (ex: A734)                                                             |
| **Período**            | Mês específico, Estação do Ano ou Ano Completo                                           |
| **Fontes de dados**    | Observado (INMET), ERA5 (ECMWF), ICON-DREAM (DWD) — seleção individual ou combinada     |
| **Variável**           | Vento, Rajada de Vento, Precipitação, Temperatura                                        |
| **Tipo de estatística**| Valor por hora, Mínimo diário, Máximo diário, Médio diário (para vento/rajada/temp.)     |
| **Tipo de gráfico**    | Linha ou Barras (somente para precipitação)                                              |
| **Acumular precip.**   | Soma contínua dos valores de precipitação no período                                     |
| **Range slider**       | Habilita barra de zoom temporal abaixo do gráfico                                        |

### Estações do Ano (Hemisfério Sul)

| Estação    | Meses                     |
|------------|---------------------------|
| Primavera  | Setembro, Outubro, Novembro |
| Verão      | Dezembro, Janeiro, Fevereiro |
| Outono     | Março, Abril, Maio          |
| Inverno    | Junho, Julho, Agosto        |

---

## 📈 Abas do Dashboard

### 1. Série Temporal

Gráfico principal de série temporal interativo.

- **Gráfico de linha**: Série hora a hora ou estatísticas diárias (mín/máx/média)
- **Gráfico de barras**: Precipitação acumulada mensal
- **Precipitação acumulada**: Soma contínua ao longo do período
- **Fill-between**: Quando duas reanálises estão selecionadas, a área entre elas é sombreada para visualizar divergência
- **Anotações automáticas**: Quando uma única fonte está selecionada, os pontos de máximo e mínimo são marcados no gráfico
- **Range slider**: Barra de zoom temporal na parte inferior do gráfico
- **Eixo X dinâmico**: Mostra dias quando o período é um mês, dia/mês para estações do ano, e mês/ano para o ano completo
- **Salvar/Download**: Exporta o gráfico em PNG de alta resolução (1200x600, 2x)
- **Dados brutos**: Expanda para ver a tabela completa dos dados

### 2. Estatísticas

- **Tabela descritiva**: Média, Mínimo, Máximo, Desvio Padrão e quantidade de dados para cada fonte
- **Box Plot mensal**: Distribuição da variável selecionada por mês, agrupada por fonte de dados, com indicação da média

### 3. Validação

Disponível quando Observado + pelo menos uma reanálise estão selecionados.

- **Métricas de validação**: Tabela com BIAS, RMSE, MAE e Correlação de Pearson entre observado e cada reanálise
  - **BIAS**: Viés médio (reanálise - observado). Valores positivos indicam superestimativa
  - **RMSE**: Raiz do Erro Quadrático Médio. Penaliza erros grandes
  - **MAE**: Erro Absoluto Médio. Erro típico em cada observação
  - **Correlação (r)**: Correlação de Pearson. Mede a associação linear (1 = perfeito)
- **Scatter plot**: Dispersão Observado (eixo X) vs Reanálise (eixo Y) com linha 1:1 de referência. Pontos sobre a linha indicam concordância perfeita; desvios sistemáticos indicam viés

### 4. Ciclo Diurno

Média horária (0h a 23h UTC) da variável selecionada no período filtrado. Mostra como cada fonte captura o padrão diurno — especialmente relevante para temperatura (aquecimento/resfriamento) e vento (brisa).

### 5. Histograma de Precipitação

Disponível quando a variável selecionada é Precipitação.

Distribuição de frequência da intensidade de chuva em faixas:
- 0–0.1, 0.1–1, 1–5, 5–10, 10–20, 20–50, >50 mm/h

Permite avaliar se a reanálise reproduz corretamente a frequência de chuvas fracas e eventos extremos. Valores nulos (0 mm) são excluídos.

### 6. Heatmap Multi-Ano

Matriz de calor com meses (linhas) e anos (colunas) para todos os anos disponíveis na estação selecionada. Mostra:
- **Precipitação**: Acumulado mensal (mm)
- **Demais variáveis**: Média mensal

Permite identificar padrões sazonais, anos anômalos e tendências de longo prazo. A fonte de dados é selecionável dentro da aba.

### 7. Comparação Multi-Ano

Sobrepõe o mesmo período (mês, estação ou ano) em anos diferentes no mesmo gráfico. Útil para comparar como uma variável se comportou em anos distintos. Cada ano recebe uma cor diferente. A fonte de dados e os anos são selecionáveis dentro da aba.

---

## 🎨 Design dos Gráficos

- **Paleta de cores**: Azul (#2563eb) para Observado, Vermelho (#dc2626) para ERA5, Verde (#16a34a) para ICON-DREAM
- **Grades**: Pontilhadas e semitransparentes para não poluir a visualização
- **Hover**: Informações detalhadas ao passar o mouse sobre os pontos
- **Legenda**: Posicionada horizontalmente acima do gráfico

---

## 🛠️ Tecnologias

| Tecnologia   | Versão | Uso                        |
|-------------- |--------|----------------------------|
| Python       | 3.12+  | Linguagem principal        |
| Streamlit    | 1.32.0 | Framework do dashboard     |
| Plotly       | 5.19.0 | Gráficos interativos       |
| Pandas       | 2.2.1  | Manipulação de dados       |
| NumPy        | 1.26.4 | Cálculos numéricos         |
| Kaleido      | 0.2.1  | Exportação de imagens      |

---

## 📂 Módulos

### `app.py`

Dashboard principal Streamlit. Contém:
- Sidebar de filtros
- Funções de criação de todos os gráficos (série temporal, scatter, box plot, ciclo diurno, histograma, heatmap, multi-ano)
- Funções de salvamento/exportação
- Cache de dados com `@st.cache_data`
- Layout com abas (`st.tabs`)

### `src/data_loader.py`

Módulo de carregamento e processamento de dados. Contém:
- `get_available_years()` / `get_available_stations()` — Detecta anos e estações disponíveis
- `load_observed_data()` / `load_era5_data()` / `load_icon_data()` — Carregam CSVs de cada fonte
- `merge_dataframes()` — Merge externo por datetime entre fontes selecionadas
- `filter_by_period()` — Filtra por mês, estação do ano ou retorna ano completo
- `compute_daily_statistics()` — Calcula mínimo, máximo ou média diária via `groupby`
- `compute_validation_metrics()` — Calcula BIAS, RMSE, MAE e correlação entre observado e reanálises
- `compute_diurnal_cycle()` — Calcula média horária (0h–23h) para ciclo diurno

### `src/process_precip.py`

Script legado de pré-processamento de precipitação. Não é mais necessário para o funcionamento do dashboard — os cálculos de precipitação acumulada são feitos em tempo real a partir dos dados originais.

---

## 📄 Licença

Este projeto é para uso acadêmico e de pesquisa.
