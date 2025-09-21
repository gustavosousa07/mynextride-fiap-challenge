# MyNextRide - BI & Machine Learning Dashboard

## 1. Descrição do Projeto

O **MyNextRide** é uma solução completa de Business Intelligence e Machine Learning desenvolvida para o Desafio ClickBus. A aplicação analisa um conjunto de dados de viagens para decodificar o comportamento dos clientes, utilizando um backend em Python (Flask) para processar os dados e servir uma API, e um frontend moderno e interativo para visualizar os insights.

O objetivo é transformar dados brutos em inteligência acionável e preditiva, permitindo que a ClickBus otimize suas estratégias de marketing, personalize ofertas e melhore a retenção de clientes.

### Principais Funcionalidades
* **Dashboard Interativo:** Uma "Visão Geral" com KPIs (Key Performance Indicators) e gráficos sobre a saúde do negócio.
* **Análise de Hubs de Viagem:** Identificação das cidades mais centrais e análise do fluxo de chegadas e partidas, utilizando Teoria dos Grafos.
* **Segmentação de Clientes:** Agrupamento automático de clientes em 4 personas distintas (ex: Cliente VIP, Cliente Novo) com base no histórico de compras, utilizando o algoritmo K-Means.
* **Página de Previsões em Tempo Real:** Uma interface para consultar previsões de dois modelos de Machine Learning para qualquer cliente:
    1.  **Previsão de Recompra:** Um modelo de classificação binária que calcula a probabilidade de um cliente fazer uma nova compra.
    2.  **Previsão de Próxima Rota:** Um modelo de recomendação (classificação multi-classe) que sugere as 3 rotas mais prováveis para a próxima viagem de um cliente.
* **Páginas de "Sobre" e "Fale Conosco"** para apresentar o projeto, a equipe e permitir a interação do usuário.

---
## 2. Tecnologias Utilizadas

* **Backend:** Python, Flask, Pandas, Scikit-learn, NetworkX, SQLAlchemy, Oracledb
* **Frontend:** HTML5, CSS3, JavaScript, Chart.js, Bootstrap
* **Banco de Dados:** Oracle DB
* **Análise:** Jupyter Notebook

---
## 3. Pré-requisitos

Antes de começar, garanta que você tem o seguinte instalado e configurado na sua máquina:

* Python 3.8 ou superior
* `pip` (gerenciador de pacotes do Python)
* Acesso a um Banco de Dados Oracle e as devidas credenciais (usuário, senha, DSN).

---
## 4. Guia de Instalação e Execução

Siga as etapas abaixo **na ordem correta** para configurar e rodar o projeto localmente.

### Passo 1: Preparar o Ambiente

1.  Abra um terminal e navegue até a pasta raiz do projeto.
2.  **Crie o ambiente virtual:**
    ```bash
    python -m venv venv
    ```
3.  **Ative o ambiente virtual:**
    * No **Windows**:
        ```bash
        .\venv\Scripts\activate
        ```
    * No **macOS / Linux**:
        ```bash
        source venv/bin/activate
        ```
    * _Você deverá ver `(venv)` no início do seu prompt de comando._

4.  **Instale todas as bibliotecas necessárias:**
    ```bash
    pip install -r requirements.txt
    ```

### Passo 2: Configurar as Credenciais do Banco de Dados

⚠️ **Este é o passo manual mais importante.**

1.  Abra o arquivo `2_persistencia_oracle.py` e preencha as variáveis `DB_USER`, `DB_PASSWORD`, e `DB_DSN` com suas credenciais.
2.  Abra o arquivo `api.py` e preencha as mesmas variáveis.

### Passo 3: Preparar os Dados e Treinar os Modelos

Com o `(venv)` ativo, execute os seguintes scripts na ordem:

1.  **Gere os dados sintéticos:**
    ```bash
    python 1_geracao_dados.py
    ```
2.  **Envie os dados para o banco Oracle:**
    ```bash
    python 2_persistencia_oracle.py
    ```
3.  **Treine e salve os modelos de Machine Learning (Obrigatório):**
    ```bash
    python 4_treinamento_modelos.py
    ```

### Passo 4: Iniciar a Aplicação (Dois Terminais)

A aplicação requer que o backend e o frontend rodem simultaneamente em dois terminais diferentes.

**No Terminal 1 (Backend):**
1.  Garanta que o `(venv)` está ativo.
2.  Inicie a API:
    ```bash
    python api.py
    ```
3.  _Deixe este terminal aberto e rodando._

**No Terminal 2 (Frontend):**
1.  Abra uma **nova janela de terminal**.
2.  Navegue até a pasta do projeto e **ative o ambiente virtual** (`.\venv\Scripts\activate`).
3.  Entre na pasta `frontend`:
    ```bash
    cd frontend
    ```
4.  Inicie o servidor web:
    ```bash
    python -m http.server
    ```
5.  _Deixe este segundo terminal aberto também._

### Passo 5: Acessar o Dashboard
Abra seu navegador e acesse a URL: **http://localhost:8000**

---
## 5. Descrição dos Scripts

* `1_geracao_dados.py`: Cria um arquivo `viagens_clickbus.csv` com dados sintéticos realistas.
* `2_persistencia_oracle.py`: Lê o arquivo `.csv` e o insere no banco de dados Oracle.
* `4_treinamento_modelos.py`: Usa os dados do `.csv` para treinar os modelos de Machine Learning e salva os artefatos (`.pkl`) para serem usados pela API.
* `api.py`: O servidor Flask que serve a API RESTful com todos os endpoints de análise e previsão.
* `encontrar_ids.py`: Script auxiliar para encontrar IDs de clientes válidos para testar a página de previsões.