from flask import Flask, jsonify, request
from flask_cors import CORS
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
import oracledb
import networkx as nx
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.cluster import KMeans
import joblib
from datetime import datetime

# --- Configuração do Backend ---
app = Flask(__name__)
CORS(app)

# --- Carregar os Modelos e Encoders ---
try:
    model_recompra = joblib.load('model_recompra.pkl')
    model_next_route = joblib.load('model_next_route.pkl')
    le_rota = joblib.load('encoder_rota.pkl')
    le_proxima_rota = joblib.load('encoder_proxima_rota.pkl')
    features_recompra_cols = joblib.load('features_recompra.pkl')
    print("Modelos de previsão carregados com sucesso.")
except FileNotFoundError:
    print("AVISO: Arquivos de modelo (.pkl) não encontrados. Execute '4_treinamento_modelos.py' primeiro.")
    model_recompra = None

# --- Conexão com o Oracle DB (VERSÃO LOCAL) ---
# ATENÇÃO: PREENCHA COM SUAS CREDENCIAIS AQUI
DB_USER = "rm566473"
DB_PASSWORD = "fiap25"
DB_DSN = "oracle.fiap.com.br:1521/orcl"
TABLE_NAME = 'viagens'

engine = None
try:
    engine = create_engine("oracle+oracledb://", creator=lambda: oracledb.connect(user=DB_USER, password=DB_PASSWORD, dsn=DB_DSN))
    connection_test = engine.connect()
    connection_test.close()
    print("Conexão com o Oracle DB estabelecida com sucesso pela API.")
except Exception as e:
    print(f"ERRO CRÍTICO ao criar a conexão da API com o Oracle: {e}")

def get_data_from_db():
    if engine is None:
        return pd.DataFrame()
    
    df = pd.read_sql_query(f"SELECT * FROM {TABLE_NAME}", engine)
    
    if not df.empty:
        df['date_purchase'] = pd.to_datetime(df['date_purchase'], errors='coerce')
        df['rota'] = df['place_origin_departure'] + ' -> ' + df['place_destination_departure']
    return df

# ==============================================================================
# --- Endpoints da API ---
# ==============================================================================

@app.route('/api/kpis', methods=['GET'])
def get_kpis():
    df = get_data_from_db()
    if df.empty: return jsonify({"error": "Não foi possível carregar os dados do banco."}), 500
    total_receita = df['gmv_success'].sum()
    total_passagens = df['total_tickets_quantity_success'].sum()
    total_clientes = df['fk_contact'].nunique()
    kpis = {"receita_total": total_receita, "passagens_total": int(total_passagens), "clientes_unicos": int(total_clientes)}
    return jsonify(kpis)

@app.route('/api/top-routes', methods=['GET'])
def get_top_routes():
    df = get_data_from_db()
    if df.empty: return jsonify([])
    top_rotas = df['rota'].value_counts().head(10).reset_index()
    top_rotas.columns = ['rota', 'quantidade']
    return top_rotas.to_json(orient='records')

@app.route('/api/seasonality', methods=['GET'])
def get_seasonality():
    df = get_data_from_db()
    if df.empty: return jsonify([])
    df['mes_ano'] = df['date_purchase'].dt.to_period('M').astype(str)
    vendas_mes = df.groupby('mes_ano')['gmv_success'].sum().reset_index()
    vendas_mes.columns = ['mes', 'receita']
    return vendas_mes.to_json(orient='records')

@app.route('/api/segment_distribution', methods=['GET'])
def get_segment_distribution():
    df = get_data_from_db()
    if df.empty: return jsonify([])
    perfil_cliente = df.groupby('fk_contact').agg(total_gasto=('gmv_success', 'sum'), total_viagens=('nk_ota_localizer_id', 'count'), destinos_unicos=('place_destination_departure', 'nunique')).reset_index()
    features = perfil_cliente[['total_gasto', 'total_viagens', 'destinos_unicos']]
    if len(features) < 4: return jsonify([])
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    kmeans = KMeans(n_clusters=4, random_state=42, n_init='auto')
    perfil_cliente['cluster'] = kmeans.fit_predict(features_scaled)
    cluster_analysis = perfil_cliente.groupby('cluster')[['total_gasto']].mean().reset_index()
    cluster_analysis_sorted = cluster_analysis.sort_values(by='total_gasto', ascending=False)
    nomes_segmentos = ['Cliente VIP', 'Cliente Fiel', 'Cliente Ocasional', 'Cliente Novo/Econômico']
    cluster_analysis_sorted['nome_segmento'] = nomes_segmentos
    perfil_cliente_com_nomes = pd.merge(perfil_cliente, cluster_analysis_sorted[['cluster', 'nome_segmento']], on='cluster')
    distribution = perfil_cliente_com_nomes['nome_segmento'].value_counts().reset_index()
    distribution.columns = ['segmento', 'contagem']
    return distribution.to_json(orient='records')

@app.route('/api/new_customers_over_time', methods=['GET'])
def get_new_customers():
    df = get_data_from_db()
    if df.empty: return jsonify([])
    perfil_cliente = df.groupby('fk_contact').agg(primeira_compra=('date_purchase', 'min')).reset_index()
    perfil_cliente['mes_aquisicao'] = perfil_cliente['primeira_compra'].dt.to_period('M').astype(str)
    novos_clientes_por_mes = perfil_cliente.groupby('mes_aquisicao').size().reset_index(name='quantidade')
    novos_clientes_por_mes = novos_clientes_por_mes.sort_values(by='mes_aquisicao')
    return novos_clientes_por_mes.to_json(orient='records')

@app.route('/api/hubs', methods=['GET'])
def get_hubs():
    df = get_data_from_db()
    if df.empty: return jsonify([])
    df_rotas = df[['place_origin_departure', 'place_destination_departure']].dropna().copy()
    G = nx.from_pandas_edgelist(df_rotas, source='place_origin_departure', target='place_destination_departure', create_using=nx.DiGraph())
    if not G.nodes: return jsonify([])
    degree_centrality = nx.degree_centrality(G)
    top_10_hubs = sorted(degree_centrality.items(), key=lambda item: item[1], reverse=True)[:10]
    hubs_json = [{"cidade": cidade, "centralidade": centralidade} for cidade, centralidade in top_10_hubs]
    return jsonify(hubs_json)

@app.route('/api/hub_details', methods=['GET'])
def get_hub_details():
    df = get_data_from_db()
    if df.empty: return jsonify([])
    df_rotas = df[['place_origin_departure', 'place_destination_departure']].dropna().copy()
    G = nx.from_pandas_edgelist(df_rotas, source='place_origin_departure', target='place_destination_departure', create_using=nx.DiGraph())
    if not G.nodes: return jsonify([])
    degree_centrality = nx.degree_centrality(G)
    top_10_hubs_nodes = [item[0] for item in sorted(degree_centrality.items(), key=lambda item: item[1], reverse=True)[:10]]
    in_degrees = G.in_degree(top_10_hubs_nodes)
    out_degrees = G.out_degree(top_10_hubs_nodes)
    hub_details = [{"cidade": hub_name, "chegadas": in_degrees[hub_name], "partidas": out_degrees[hub_name]} for hub_name in top_10_hubs_nodes]
    return jsonify(hub_details)

@app.route('/api/clusters', methods=['GET'])
def get_clusters():
    df = get_data_from_db()
    if df.empty: return jsonify([])
    perfil_cliente = df.groupby('fk_contact').agg(total_gasto=('gmv_success', 'sum'), total_viagens=('nk_ota_localizer_id', 'count'), destinos_unicos=('place_destination_departure', 'nunique')).reset_index()
    features = perfil_cliente[['total_gasto', 'total_viagens', 'destinos_unicos']]
    if len(features) < 4: return jsonify([])
    scaler = StandardScaler()
    features_scaled = scaler.fit_transform(features)
    kmeans = KMeans(n_clusters=4, random_state=42, n_init='auto')
    perfil_cliente['cluster'] = kmeans.fit_predict(features_scaled)
    cluster_analysis = perfil_cliente.groupby('cluster')[['total_gasto', 'total_viagens', 'destinos_unicos']].mean().reset_index()
    cluster_analysis_sorted = cluster_analysis.sort_values(by='total_gasto', ascending=False)
    nomes_segmentos = ['Cliente VIP', 'Cliente Fiel', 'Cliente Ocasional', 'Cliente Novo/Econômico']
    cluster_analysis_sorted['nome_segmento'] = nomes_segmentos
    return cluster_analysis_sorted.to_json(orient='records')

@app.route('/api/predict/<customer_id>', methods=['GET'])
def predict_for_customer(customer_id):
    if not model_recompra:
        return jsonify({"error": "Modelos de previsão não estão disponíveis."}), 503
    
    df = get_data_from_db()
    customer_data = df[df['fk_contact'] == customer_id].sort_values(by='date_purchase', ascending=False)
    if customer_data.empty:
        return jsonify({"error": "Cliente não encontrado."}), 404

    # Previsão de Recompra (com features avançadas)
    perfil_cliente = pd.DataFrame([{
        'total_gasto': customer_data['gmv_success'].sum(),
        'total_viagens': len(customer_data),
        'destinos_unicos': customer_data['place_destination_departure'].nunique(),
        'ultima_compra': customer_data['date_purchase'].max()
    }])
    perfil_cliente['dias_desde_ultima_compra'] = (datetime.now() - perfil_cliente['ultima_compra']).dt.days
    if len(customer_data) > 1:
        diferencas_tempo = customer_data.sort_values(by='date_purchase')['date_purchase'].diff().dt.days
        perfil_cliente['dias_medios_entre_compras'] = diferencas_tempo.mean()
    else:
        perfil_cliente['dias_medios_entre_compras'] = 999
    perfil_cliente['gasto_medio_por_viagem'] = perfil_cliente['total_gasto'] / perfil_cliente['total_viagens']
    
    features_recompra_live = perfil_cliente[features_recompra_cols]
    prob_recompra = model_recompra.predict_proba(features_recompra_live)[0][1]
    
    # Previsão de Próxima Rota
    ultima_viagem = customer_data.iloc[0]
    rota_atual = ultima_viagem['rota']
    mes_atual = ultima_viagem['date_purchase'].month
    try:
        rota_atual_encoded = le_rota.transform([rota_atual])[0]
        features_proxima_rota = [[rota_atual_encoded, mes_atual]]
        top_3_indices = model_next_route.predict_proba(features_proxima_rota).argsort()[0][-3:][::-1]
        top_3_rotas = le_proxima_rota.inverse_transform(top_3_indices)
        top_3_probs = np.sort(model_next_route.predict_proba(features_proxima_rota)[0])[-3:][::-1]
        proxima_rota_predicao = [{"rota": r, "prob": f"{p:.1%}"} for r, p in zip(top_3_rotas, top_3_probs)]
    except (ValueError, IndexError):
        proxima_rota_predicao = [{"rota": "Dados insuficientes para prever.", "prob": ""}]
        
    predictions = {
        "recompra": {"probabilidade": f"{prob_recompra:.1%}", "descricao": "Probabilidade de comprar novamente nos próximos 30 dias."},
        "proxima_rota": {"predicao": proxima_rota_predicao, "descricao": "As 3 rotas mais prováveis para a próxima viagem."}
    }
    return jsonify(predictions)


if __name__ == '__main__':
    app.run(debug=True, port=5001)