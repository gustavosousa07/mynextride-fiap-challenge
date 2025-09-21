import pandas as pd
from faker import Faker
import random

# --- CONFIGURAÇÃO DA SIMULAÇÃO ---
NUMERO_DE_REGISTROS = 25000 
NUMERO_DE_CLIENTES_UNICOS = 4000

# --- ESTRUTURA DE CIDADES E ROTAS COM PESOS ---
# Definindo "personalidades" para as cidades
cidade_origem_principal = 'São Paulo, SP'
cidade_destino_principal = 'Rio de Janeiro, RJ'
hubs_importantes = ['Salvador, BA', 'Belo Horizonte, MG', 'Curitiba, PR', 'Fortaleza, CE']
destinos_turisticos = ['Florianópolis, SC', 'Porto Alegre, RS', 'Recife, PE']
outras_cidades = ['Campinas, SP', 'Goiânia, GO', 'Brasília, DF']
todas_cidades = list(set([cidade_origem_principal, cidade_destino_principal] + hubs_importantes + destinos_turisticos + outras_cidades))

# Definindo rotas super populares com pesos altos
rotas_populares = {
    (cidade_origem_principal, cidade_destino_principal): 20, # SP -> RIO
    (cidade_origem_principal, 'Curitiba, PR'): 10,
    (cidade_origem_principal, 'Belo Horizonte, MG'): 10,
    ('Fortaleza, CE', 'Salvador, BA'): 8,
    ('Porto Alegre, RS', 'Florianópolis, SC'): 5,
}

# --- LÓGICA DE GERAÇÃO DE DADOS ---
fake = Faker('pt_BR')
print("Gerando uma base de dados com padrões de viagem realistas...")
lista_de_clientes = [fake.uuid4() for _ in range(NUMERO_DE_CLIENTES_UNICOS)]

dados = []
for i in range(NUMERO_DE_REGISTROS):
    # Chance de 40% de usar uma das rotas super populares
    if random.random() < 0.4:
        rotas = list(rotas_populares.keys())
        pesos = list(rotas_populares.values())
        rota_escolhida = random.choices(rotas, weights=pesos, k=1)[0]
        origem, destino = rota_escolhida
    else:
        # Lógica de viagem semi-aleatória com pesos
        origem = random.choices(
            [cidade_origem_principal] + hubs_importantes + outras_cidades,
            weights=[15] + [5]*len(hubs_importantes) + [1]*len(outras_cidades), # SP tem peso 15 para ser origem
            k=1
        )[0]
        destino = random.choices(
            [cidade_destino_principal] + hubs_importantes + destinos_turisticos,
            weights=[15] + [5]*len(hubs_importantes) + [3]*len(destinos_turisticos), # RIO tem peso 15 para ser destino
            k=1
        )[0]

        # Garante que origem e destino não sejam iguais
        while origem == destino:
            destino = random.choice(todas_cidades)

    is_round_trip = random.random() < 0.3 # Apenas 30% são ida e volta
    data_compra = fake.date_between(start_date='-3y', end_date='today')

    if is_round_trip:
        origem_retorno, destino_retorno = destino, origem
    else:
        origem_retorno, destino_retorno = '0', '0'

    registro = {
        'nk_ota_localizer_id': fake.uuid4(),
        'fk_contact': random.choice(lista_de_clientes),
        'date_purchase': data_compra.strftime('%Y-%m-%d'),
        'time_purchase': fake.time(),
        'place_origin_departure': origem,
        'place_destination_departure': destino,
        'place_origin_return': origem_retorno,
        'place_destination_return': destino_retorno,
        'fk_departure_ota_bus_company': 'Viacao Exemplo',
        'fk_return_ota_bus_company': 'Viacao Exemplo' if is_round_trip else '1',
        'gmv_success': round(random.uniform(70.0, 600.0), 2),
        'total_tickets_quantity_success': random.randint(1, 4)
    }
    dados.append(registro)

df_viagens = pd.DataFrame(dados)
df_viagens.to_csv('viagens_clickbus.csv', index=False)
print(f"\nArquivo 'viagens_clickbus.csv' gerado com sucesso!")