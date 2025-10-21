## Antes e Depois do Pipeline ETL – Projeto Pryzor

### Antes do ETL (dados brutos)

**Exemplo de `applicationInformation.csv`:**
```csv
appid,type,name,releasedate,freetoplay
578080,game,PLAYERUNKNOWN'S BATTLEGROUNDS,21-Dec-17,0
570,game,Dota 2,9-Jul-13,1
622590,,PLAYERUNKNOWN'S BATTLEGROUNDS (Test Server),,
```

**Exemplo de `PriceHistory/578080.csv`:**
```csv
date,final_price,discount_percent
2021-01-01,5999,0
2021-02-01,2999,50
2021-03-01,2999,50
```
**Exemplo de `PriceHistory/10.csv`:**
```csv
Date,Initialprice,Finalprice,Discount
2019-04-07,9.99,9.99,0
2019-06-25,9.99,0.99,90
```

**Problemas comuns:**
- Datas em formatos variados ou ausentes
- Jogos free-to-play misturados com pagos
- Arquivos separados por jogo, difícil de consolidar
- Colunas com valores faltantes
- Nomes de colunas diferentes entre arquivos

---

### Depois do ETL (dados processados)

**Exemplo de `processed_application_info.csv`:**
```csv
appid,name,release_year,is_freetoplay,avg_final_price,std_final_price,years_since_release,discount_freq
578080,PLAYERUNKNOWN'S BATTLEGROUNDS,2017,0,3999.0,2121.3,8.8,0.66
570,Dota 2,2013,1,0,0,12.2,0.00
```

**Melhorias após o ETL:**
- Datas padronizadas e convertidas para ano de lançamento e tempo desde lançamento
- Jogos free-to-play identificados e tratados
- Preço médio, desvio padrão e frequência de desconto calculados por jogo
- Dados consolidados em um único arquivo, prontos para análise/modelagem

---

### Exemplo de código de transformação

```python
import pandas as pd
import glob
from datetime import datetime

# Extração
df_catalog = pd.read_csv('applicationInformation.csv')
price_files = glob.glob('PriceHistory/*.csv')
df_prices = pd.concat([pd.read_csv(f).assign(appid=int(f.split('/')[-1].replace('.csv',''))) for f in price_files], ignore_index=True)

# Transformação
df_prices['date'] = pd.to_datetime(df_prices['date'], errors='coerce')
df_prices = df_prices.dropna(subset=['final_price', 'date'])
df_catalog['release_date'] = pd.to_datetime(df_catalog['releasedate'], errors='coerce')
df_catalog['release_year'] = df_catalog['release_date'].dt.year
df_catalog['is_freetoplay'] = df_catalog['freetoplay'].fillna(0).astype(int)
df_catalog['years_since_release'] = (datetime.now() - df_catalog['release_date']).dt.days / 365

# Enriquecimento
price_stats = df_prices.groupby('appid')['final_price'].agg(['mean', 'std']).reset_index()
price_stats.columns = ['appid', 'avg_final_price', 'std_final_price']
discount_freq = df_prices.groupby('appid')['discount_percent'].apply(lambda x: (x > 0).mean()).reset_index(name='discount_freq')

# Consolidação
df_final = df_catalog.merge(price_stats, on='appid', how='left').merge(discount_freq, on='appid', how='left')

# Seleção de colunas finais
df_final = df_final[['appid','name','release_year','is_freetoplay','avg_final_price','std_final_price','years_since_release','discount_freq']]

# Carga
df_final.to_csv('processed_application_info.csv', index=False)
```
### Exemplo de código de transformação

```python
import pandas as pd
import glob
from datetime import datetime
import os

# Caminhos relativos à pasta n2_ad
catalog_path = os.path.join('n2_ad', 'applicationInformation.csv')
price_dir = os.path.join('n2_ad', 'PriceHistory')
output_path = os.path.join('n2_ad', 'processed_application_info.csv')

# Leitura do catálogo
df_catalog = pd.read_csv(catalog_path)

# Leitura dos históricos de preço, aceitando colunas com nomes variados
price_files = glob.glob(os.path.join(price_dir, '*.csv'))
dfs = []
for f in price_files:
	df = pd.read_csv(f)
	col_map = {c.lower(): c for c in df.columns}
	expected = ['date', 'initialprice', 'finalprice', 'discount']
	if not all(e in col_map for e in expected):
		continue
	df = df.rename(columns={
		col_map['date']: 'date',
		col_map['finalprice']: 'final_price',
		col_map['discount']: 'discount_percent'
	})
	appid = int(os.path.basename(f).replace('.csv', ''))
	df['appid'] = appid
	dfs.append(df)
df_prices = pd.concat(dfs, ignore_index=True)

# Transformação
df_prices['date'] = pd.to_datetime(df_prices['date'], errors='coerce')
df_prices = df_prices.dropna(subset=['final_price', 'date'])
df_catalog['release_date'] = pd.to_datetime(df_catalog['releasedate'], errors='coerce')
df_catalog['release_year'] = df_catalog['release_date'].dt.year
df_catalog['is_freetoplay'] = df_catalog['freetoplay'].fillna(0).astype(int)
df_catalog['years_since_release'] = (datetime.now() - df_catalog['release_date']).dt.days / 365

# Enriquecimento
price_stats = df_prices.groupby('appid')['final_price'].agg(['mean', 'std']).reset_index()
price_stats.columns = ['appid', 'avg_final_price', 'std_final_price']
discount_freq = df_prices.groupby('appid')['discount_percent'].apply(lambda x: (x > 0).mean()).reset_index(name='discount_freq')

# Consolidação
df_final = df_catalog.merge(price_stats, on='appid', how='left').merge(discount_freq, on='appid', how='left')

# Seleção de colunas finais
df_final = df_final[['appid','name','release_year','is_freetoplay','avg_final_price','std_final_price','years_since_release','discount_freq']]

# Carga
df_final.to_csv(output_path, index=False)
```

---

**Resumo:**
O pipeline ETL do Pryzor transforma dados brutos, espalhados e inconsistentes em um dataset limpo, padronizado e enriquecido, pronto para análise e machine learning.
