import pandas as pd
import glob
from datetime import datetime
import os


# Caminhos absolutos baseados na localização deste script
base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
catalog_path = os.path.join(base_dir, 'applicationInformation.csv')
price_dir = os.path.join(base_dir, 'PriceHistory')
output_path = os.path.join(os.path.dirname(__file__), 'processed_application_info.csv')


# Leitura do catálogo de jogos com fallback de encoding
try:
    df_catalog = pd.read_csv(catalog_path, encoding='utf-8')
except UnicodeDecodeError:
    df_catalog = pd.read_csv(catalog_path, encoding='latin1')


# Leitura dos históricos de preço (um arquivo por jogo), ignorando arquivos sem colunas essenciais
price_files = glob.glob(os.path.join(price_dir, '*.csv'))
dfs = []
for f in price_files:
    try:
        df = pd.read_csv(f)
        # Renomeia colunas para o padrão interno (case-insensitive)
        col_map = {c.lower(): c for c in df.columns}
        expected = ['date', 'initialprice', 'finalprice', 'discount']
        if not all(e in col_map for e in expected):
            print(f"Aviso: {f} ignorado (colunas ausentes)")
            continue
        df = df.rename(columns={
            col_map['date']: 'date',
            col_map['finalprice']: 'final_price',
            col_map['discount']: 'discount_percent'
        })
        # (Initialprice não é usada, mas pode ser incluída se necessário)
        appid = int(os.path.basename(f).replace('.csv', ''))
        df['appid'] = appid
        dfs.append(df)
    except Exception as e:
        print(f"Erro ao ler {f}: {e}")
if not dfs:
    raise RuntimeError("Nenhum arquivo de preço válido encontrado!")
df_prices = pd.concat(dfs, ignore_index=True)

# Padronização de datas e remoção de registros inválidos
df_prices['date'] = pd.to_datetime(df_prices['date'], errors='coerce')
df_prices = df_prices.dropna(subset=['final_price', 'date'])

# Padronização do catálogo
df_catalog['release_date'] = pd.to_datetime(df_catalog['releasedate'], errors='coerce')
df_catalog['release_year'] = df_catalog['release_date'].dt.year
df_catalog['is_freetoplay'] = df_catalog['freetoplay'].fillna(0).astype(int)
df_catalog['years_since_release'] = (datetime.now() - df_catalog['release_date']).dt.days / 365

# Cálculo de estatísticas de preço
price_stats = df_prices.groupby('appid')['final_price'].agg(['mean', 'std']).reset_index()
price_stats.columns = ['appid', 'avg_final_price', 'std_final_price']

# Frequência de desconto
discount_freq = df_prices.groupby('appid')['discount_percent'].apply(lambda x: (x > 0).mean()).reset_index(name='discount_freq')

# Consolidação
df_final = df_catalog.merge(price_stats, on='appid', how='left').merge(discount_freq, on='appid', how='left')

# Seleção de colunas finais
df_final = df_final[['appid', 'name', 'release_year', 'is_freetoplay', 'avg_final_price', 'std_final_price', 'years_since_release', 'discount_freq']]

# Salva o resultado na pasta n2_ad
df_final.to_csv(output_path, index=False)
print(f"Arquivo processed_application_info.csv gerado em {output_path}")
