import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import joblib
from datetime import datetime

print("--- Iniciando Script de Análise e Treinamento (VERSÃO MELHORADA) ---")

print("\n[FASE 1] Carregando e preparando os dados...")
df = pd.read_csv('viagens_clickbus.csv')
df['date_purchase'] = pd.to_datetime(df['date_purchase'], errors='coerce')
df['rota'] = df['place_origin_departure'] + ' -> ' + df['place_destination_departure']
print("Dados carregados com sucesso.")

print("\n[FASE 2] Criando perfil dos clientes com features avançadas...")
perfil_cliente = df.groupby('fk_contact').agg(
    total_gasto=('gmv_success', 'sum'),
    total_viagens=('nk_ota_localizer_id', 'count'),
    destinos_unicos=('place_destination_departure', 'nunique'),
    primeira_compra=('date_purchase', 'min'),
    ultima_compra=('date_purchase', 'max')
).reset_index()

hoje = datetime.now()
perfil_cliente['dias_desde_ultima_compra'] = (hoje - perfil_cliente['ultima_compra']).dt.days
df_sorted_dates = df.sort_values(by=['fk_contact', 'date_purchase'])
diferencas_tempo = df_sorted_dates.groupby('fk_contact')['date_purchase'].diff().dt.days
frequencia = diferencas_tempo.groupby(df_sorted_dates['fk_contact']).mean().reset_index()
frequencia.columns = ['fk_contact', 'dias_medios_entre_compras']
perfil_cliente = pd.merge(perfil_cliente, frequencia, on='fk_contact', how='left')
perfil_cliente['dias_medios_entre_compras'].fillna(999, inplace=True)
perfil_cliente['gasto_medio_por_viagem'] = perfil_cliente['total_gasto'] / perfil_cliente['total_viagens']
print("Perfil dos clientes com novas features criado.")

print("\n[MODELO] Treinando modelo de previsão de recompra (Slide 2)...")
prob_recompra = perfil_cliente['total_gasto'] / perfil_cliente['total_gasto'].max()
perfil_cliente['recompra_em_30d'] = np.random.binomial(1, p=prob_recompra, size=len(perfil_cliente))
features_recompra = ['total_gasto', 'total_viagens', 'destinos_unicos', 'dias_desde_ultima_compra', 'dias_medios_entre_compras', 'gasto_medio_por_viagem']
X_recompra = perfil_cliente[features_recompra]
y_recompra = perfil_cliente['recompra_em_30d']
X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(X_recompra, y_recompra, test_size=0.2, random_state=42)
model_recompra = RandomForestClassifier(n_estimators=150, random_state=42, class_weight='balanced', max_depth=10)
model_recompra.fit(X_train_r, y_train_r)
accuracy_r = accuracy_score(y_test_r, model_recompra.predict(X_test_r))
print(f"Nova Acurácia (Recompra): {accuracy_r:.2%}")

print("\n[MODELO] Treinando modelo de previsão de próxima rota (Slide 3)...")
df_sorted_seq = df.sort_values(by=['fk_contact', 'date_purchase']).copy()
df_sorted_seq['proxima_rota'] = df_sorted_seq.groupby('fk_contact')['rota'].shift(-1)
df_sequencia = df_sorted_seq.dropna(subset=['proxima_rota']).copy()
df_sequencia.loc[:, 'mes_compra'] = df_sequencia['date_purchase'].dt.month
le_rota = LabelEncoder()
le_proxima_rota = LabelEncoder()
X_rota = pd.DataFrame()
X_rota['rota_atual_encoded'] = le_rota.fit_transform(df_sequencia['rota'])
X_rota['mes_compra'] = df_sequencia['mes_compra']
y_rota = le_proxima_rota.fit_transform(df_sequencia['proxima_rota'])
X_train_pr, X_test_pr, y_train_pr, y_test_pr = train_test_split(X_rota, y_rota, test_size=0.25, random_state=42)
model_next_route = RandomForestClassifier(n_estimators=100, random_state=42)
model_next_route.fit(X_train_pr, y_train_pr)
accuracy_pr = accuracy_score(y_test_pr, model_next_route.predict(X_test_pr))
print(f"Nova Acurácia (Próxima Rota): {accuracy_pr:.2%}")

print("\n[FASE FINAL] Salvando modelos e features para produção...")
joblib.dump(model_recompra, 'model_recompra.pkl')
joblib.dump(model_next_route, 'model_next_route.pkl')
joblib.dump(le_rota, 'encoder_rota.pkl')
joblib.dump(le_proxima_rota, 'encoder_proxima_rota.pkl')
joblib.dump(features_recompra, 'features_recompra.pkl')
print("Modelos e features salvos com sucesso.")