import pandas as pd

df = pd.read_csv('viagens_clickbus.csv')
contagem_viagens = df['fk_contact'].value_counts()
clientes_recorrentes = contagem_viagens[contagem_viagens > 1]

print("--- IDs de Clientes Válidos para Teste (Clientes com >1 Viagem) ---")
print("Copie qualquer um dos IDs abaixo (sem as aspas) e cole no dashboard:")
print("-" * 70)
print(clientes_recorrentes.head(5).index.to_list())