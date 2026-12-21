# API REST - Controle de Estacionamento

**Grupo:** Equipe 06  
**Tema:** Controle de Entrada e Saída de Veículos (Estacionamento)  

**Integrantes:**
* wenderson arthur dutra oliveira
* luan carlos marques cutrim
* john deyvid oliveira siqueira
* victor alves ribeiro

---

## Descrição do Problema

Estacionamentos rotativos precisam registrar com precisão o fluxo de entrada e saída de veículos para evitar falhas no controle de vagas e erros na cobrança. Esta API REST resolve esse problema automatizando o cadastro de veículos no pátio com vínculo a vagas, clientes e tarifas, validando formatos de placa (Mercosul e antigo), CPF e impedindo registros duplicados de veículos que ainda não saíram. Além disso, o sistema calcula automaticamente o valor a pagar na saída com base na tolerância e no valor por hora da tarifa vinculada, fornece um resumo financeiro em tempo real e protege tarifas em uso contra exclusão.

---

## Tecnologias usadas no projeto

* Python 3: linguagem de programação.
* Django 5.2: framework para desenvolvimento web.
* Django REST Framework: criação da API REST.
* MySQL 8.0: banco de dados relacional.
* Docker e Docker Compose: execução isolada do container do banco de dados (`mysql-desafio`).
* `mysqlclient` e `python-dotenv`: conector MySQL e leitura de variáveis de ambiente.
* DBeaver: inspeção das tabelas e geração do diagrama ER.
* Git e GitHub: controle de versão e colaboração.
* Postman / Insomnia / Thunder Client: testes dos endpoints.

---

## Como Instalar e Rodar o Projeto

Siga os passos abaixo no terminal para executar a aplicação localmente (certifique-se de que o **Docker Desktop** esteja aberto e em execução):

1. **Clone o repositório e acesse a pasta do projeto:**
   ```bash
   git clone [https://github.com/luancarlosoficial01/projeto_estacionamento_equipe_6.git](https://github.com/luancarlosoficial01/projeto_estacionamento_equipe_6.git)
   cd projeto_estacionamento_equipe_6
   ```

2. **Configure as variáveis de ambiente:**
   Copie o arquivo `.env.example` para `.env` e preencha os valores locais do banco de dados (`MYSQL_ROOT_PASSWORD`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, etc.). **Nunca envie o arquivo `.env` para o Git.**

3. **Suba o banco de dados MySQL com Docker:**
   ```bash
   docker compose up -d
   docker ps
   ```
   Aguarde até que o container `mysql-desafio` apareça com o status `(healthy)`.

4. **Crie e ative o ambiente virtual (`venv`):**
   ```bash
   python -m venv venv

   # No Windows (PowerShell):
   .\venv\Scripts\Activate.ps1

   # No Windows (CMD):
   venv\Scripts\activate

   # No Linux/Mac:
   source venv/bin/activate
   ```

5. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

6. **Aplique as migrations no banco de dados:**
   ```bash
   python manage.py migrate
   ```

7. **Crie um superusuário (para acesso ao Django Admin):**
   ```bash
   python manage.py createsuperuser
   ```

8. **Libere permissão do banco de testes (apenas na primeira execução do volume):**
   O Django cria a base temporária `test_desafio_db` para rodar os testes automatizados. Acesse o MySQL como `root` no container (informando a senha `MYSQL_ROOT_PASSWORD` definida no seu `.env`):
   ```bash
   docker exec -it mysql-desafio mysql -u root -p
   ```
   Dentro do prompt `mysql>`, execute:
   ```sql
   GRANT ALL PRIVILEGES ON `test_desafio_db`.* TO 'desafio_user'@'%';
   FLUSH PRIVILEGES;
   EXIT;
   ```
   *(Ajuste `test_desafio_db` e `desafio_user` caso tenha usado outros nomes no seu `.env`.)*

9. **Execute os testes automatizados:**
   ```bash
   python manage.py test
   ```

10. **Inicie o servidor de desenvolvimento:**
    ```bash
    python manage.py runserver
    ```
    * API: `http://127.0.0.1:8000/api/`
    * Django Admin: `http://127.0.0.1:8000/admin/`

*(Para encerrar o container do banco depois, execute `docker compose down`.)*

---

## Modelagem do Banco de Dados

### Diagrama ER

```mermaid
erDiagram
    VAGA |o--o{ VEICULO : "recebe"
    CLIENTE |o--o{ VEICULO : "possui"
    TARIFA ||--o{ VEICULO : "define o preço"

    VAGA {
        int id PK
        string numero UK
        string setor
        string tipo "comum, coberta, preferencial"
        boolean ocupada
    }
    CLIENTE {
        int id PK
        string nome
        string cpf UK "11 dígitos"
        string telefone
        boolean mensalista
    }
    TARIFA {
        int id PK
        string tipo_veiculo UK "carro, moto, caminhonete"
        decimal valor_hora
        int tolerancia_min
        boolean ativa
    }
    VEICULO {
        int id PK
        string placa
        string modelo
        string cor
        string tipo
        int vaga_id FK "pode ser nulo"
        int cliente_id FK "pode ser nulo"
        int tarifa_id FK "obrigatório"
        datetime hora_entrada
        datetime hora_saida
        decimal valor_pago
    }
```

### Entidades e Relacionamentos

| Entidade | Campos principais | Relacionamento | on_delete | Motivo |
| :--- | :--- | :--- | :--- | :--- |
| **Vaga** | `numero` (único), `setor`, `tipo` (comum/coberta/preferencial), `ocupada` | 1 vaga → N veículos (`related_name='veiculos'`) | `SET_NULL` | Se uma vaga for removida (ex.: reforma), o histórico dos veículos continua salvo, só fica sem vaga. |
| **Cliente** | `nome`, `cpf` (único, 11 dígitos), `telefone`, `mensalista` | 1 cliente → N veículos (`related_name='veiculos'`) | `SET_NULL` | Apagar um cliente não pode apagar entradas e valores já pagos. Veículo avulso também pode não ter cliente. |
| **Tarifa** | `tipo_veiculo` (único), `valor_hora`, `tolerancia_min`, `ativa` | 1 tarifa → N veículos (`related_name='veiculos'`) | `PROTECT` | O `valor_pago` foi calculado com a tarifa. Apagar quebraria o histórico, então a API responde `409 Conflict`. Para parar de usar, coloque `ativa=false`. |
| **Veiculo** | `placa`, `modelo`, `cor`, `tipo`, `hora_entrada`, `hora_saida`, `valor_pago` | Tem FK para `vaga` (opcional), `cliente` (opcional) e `tarifa` (obrigatória) | — | Entidade principal. Registra a entrada e a saída do pátio. |

> **Por que não usamos `CASCADE`?** Porque apagar uma vaga, um cliente ou uma tarifa apagaria junto os registros de veículos e o faturamento do estacionamento.

## Tabela de Endpoints

| Verbo | Rota | Descrição | Status de Sucesso / Erro |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/veiculos/` | Lista todos os veículos (aceita filtros `?tipo=`, `?no_patio=`, `?vaga=`, `?cliente=` e `?tarifa=`) | `200 OK` |
| `POST` | `/api/veiculos/` | Registra a entrada de um novo veículo no pátio | `201 Created` / `400 Bad Request` |
| `GET` | `/api/veiculos/{id}/` | Exibe os detalhes de um veículo específico | `200 OK` / `404 Not Found` |
| `PUT` | `/api/veiculos/{id}/` | Atualiza todos os dados editáveis de um veículo | `200 OK` / `400 Bad Request` / `404 Not Found` |
| `PATCH` | `/api/veiculos/{id}/` | Atualiza parcialmente os dados de um veículo | `200 OK` / `400 Bad Request` / `404 Not Found` |
| `DELETE` | `/api/veiculos/{id}/` | Remove o registro de um veículo | `204 No Content` / `404 Not Found` |
| `POST` | `/api/veiculos/{id}/saida/` | Registra a saída do veículo e calcula o valor a pagar conforme a tarifa | `200 OK` / `404 Not Found` / `409 Conflict` |
| `GET` | `/api/veiculos/resumo/` | Retorna total de registros, veículos no pátio, finalizados e faturamento total | `200 OK` |
| `GET` / `POST` | `/api/vagas/` | Lista ou cadastra vagas do estacionamento | `200 OK` / `201 Created` / `400 Bad Request` |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/vagas/{id}/` | Detalha, atualiza ou remove uma vaga | `200 OK` / `204 No Content` / `400` / `404` |
| `GET` / `POST` | `/api/clientes/` | Lista ou cadastra clientes (com validação de CPF) | `200 OK` / `201 Created` / `400 Bad Request` |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/clientes/{id}/` | Detalha, atualiza ou remove um cliente | `200 OK` / `204 No Content` / `400` / `404` |
| `GET` / `POST` | `/api/tarifas/` | Lista ou cadastra tarifas | `200 OK` / `201 Created` / `400 Bad Request` |
| `GET` / `PUT` / `PATCH` / `DELETE` | `/api/tarifas/{id}/` | Detalha, atualiza ou remove uma tarifa (`409` se houver veículos vinculados) | `200 OK` / `204 No Content` / `400` / `404` / `409 Conflict` |

---

## Exemplos de Requisição e Resposta (JSON)

*(Nos exemplos de veículo, certifique-se de que os IDs de `vaga`, `cliente` e `tarifa` já existam cadastrados no banco.)*

### 1. Criar Registro de Entrada (`POST /api/veiculos/`)

**Requisição:**
```json
{
    "placa": "ABC1D23",
    "modelo": "Onix",
    "cor": "Prata",
    "tipo": "carro",
    "vaga": 1,
    "cliente": 1,
    "tarifa": 1
}
```

**Resposta (`201 Created`):**
```json
{
    "id": 1,
    "placa": "ABC1D23",
    "modelo": "Onix",
    "cor": "Prata",
    "tipo": "carro",
    "vaga": 1,
    "cliente": 1,
    "tarifa": 1,
    "hora_entrada": "2026-12-03T14:10:00-03:00",
    "hora_saida": null,
    "valor_pago": null
}
```

---

### 2. Listar Veículos (`GET /api/veiculos/?no_patio=true`)

**Requisição:**  
Sem corpo (Body vazio).

**Resposta (`200 OK`):**
```json
[
    {
        "id": 1,
        "placa": "ABC1D23",
        "modelo": "Onix",
        "cor": "Prata",
        "tipo": "carro",
        "vaga": 1,
        "cliente": 1,
        "tarifa": 1,
        "hora_entrada": "2026-12-03T14:10:00-03:00",
        "hora_saida": null,
        "valor_pago": null
    }
]
```

---

### 3. Detalhar Veículo (`GET /api/veiculos/1/`)

**Requisição:**  
Sem corpo (Body vazio).

**Resposta (`200 OK`):**
```json
{
    "id": 1,
    "placa": "ABC1D23",
    "modelo": "Onix",
    "cor": "Prata",
    "tipo": "carro",
    "vaga": 1,
    "cliente": 1,
    "tarifa": 1,
    "hora_entrada": "2026-12-03T14:10:00-03:00",
    "hora_saida": null,
    "valor_pago": null
}
```

---

### 4. Substituir Dados Completos (`PUT /api/veiculos/1/`)

**Requisição:**
```json
{
    "placa": "ABC1D23",
    "modelo": "Onix Plus",
    "cor": "Branco",
    "tipo": "carro",
    "vaga": 1,
    "cliente": 1,
    "tarifa": 1
}
```

**Resposta (`200 OK`):**
```json
{
    "id": 1,
    "placa": "ABC1D23",
    "modelo": "Onix Plus",
    "cor": "Branco",
    "tipo": "carro",
    "vaga": 1,
    "cliente": 1,
    "tarifa": 1,
    "hora_entrada": "2026-12-03T14:10:00-03:00",
    "hora_saida": null,
    "valor_pago": null
}
```

---

### 5. Atualizar Parcialmente (`PATCH /api/veiculos/1/`)

**Requisição:**
```json
{
    "cor": "Preto"
}
```

**Resposta (`200 OK`):**
```json
{
    "id": 1,
    "placa": "ABC1D23",
    "modelo": "Onix Plus",
    "cor": "Preto",
    "tipo": "carro",
    "vaga": 1,
    "cliente": 1,
    "tarifa": 1,
    "hora_entrada": "2026-12-03T14:10:00-03:00",
    "hora_saida": null,
    "valor_pago": null
}
```

---

### 6. Registrar Saída - Ação Extra (`POST /api/veiculos/1/saida/`)

**Requisição:**  
Sem corpo (Body vazio).

**Resposta (`200 OK`):**
```json
{
    "id": 1,
    "placa": "ABC1D23",
    "modelo": "Onix Plus",
    "cor": "Preto",
    "tipo": "carro",
    "vaga": 1,
    "cliente": 1,
    "tarifa": 1,
    "hora_entrada": "2026-12-03T14:10:00-03:00",
    "hora_saida": "2026-12-03T15:35:00-03:00",
    "valor_pago": "10.00"
}
```

**Resposta em caso de saída repetida (`409 Conflict`):**
```json
{
    "detail": "Saída já registrada para este veículo."
}
```

---

### 7. Remover Veículo (`DELETE /api/veiculos/1/`)

**Requisição:**  
Sem corpo (Body vazio).

**Resposta (`204 No Content`):**  
Sem conteúdo retornado no corpo da resposta.

---

### 8. Resumo do Estacionamento (`GET /api/veiculos/resumo/`)

**Resposta (`200 OK`):**
```json
{
    "total_registros": 1,
    "no_patio": 0,
    "finalizados": 1,
    "faturamento_total": "10.00"
}
```

---

### 9. Exclusão de Tarifa em Uso (`DELETE /api/tarifas/1/`)

**Resposta (`409 Conflict`):**
```json
{
    "detail": "Não é possível excluir esta tarifa pois existem veículos vinculados a ela."
}
```

---

### 10. Cadastrar Vaga (`POST /api/vagas/`)

**Requisição:**
```json
{
    "numero": "A01",
    "setor": "Térreo",
    "tipo": "coberta",
    "ocupada": false
}
```

**Resposta (`201 Created`):**
```json
{
    "id": 1,
    "numero": "A01",
    "setor": "Térreo",
    "tipo": "coberta",
    "ocupada": false
}
```

---

### 11. Cadastrar Cliente (`POST /api/clientes/`)

**Requisição:**
```json
{
    "nome": "Maria Souza",
    "cpf": "12345678901",
    "telefone": "98999998888",
    "mensalista": true
}
```

**Resposta (`201 Created`):**
```json
{
    "id": 1,
    "nome": "Maria Souza",
    "cpf": "12345678901",
    "telefone": "98999998888",
    "mensalista": true
}
```

**Resposta com CPF inválido (`400 Bad Request`):**
```json
{
    "cpf": ["O CPF deve conter exatamente 11 dígitos numéricos."]
}
```

---

### 12. Cadastrar Tarifa (`POST /api/tarifas/`)

**Requisição:**
```json
{
    "tipo_veiculo": "carro",
    "valor_hora": "10.00",
    "tolerancia_min": 15,
    "ativa": true
}
```

**Resposta (`201 Created`):**
```json
{
    "id": 1,
    "tipo_veiculo": "carro",
    "valor_hora": "10.00",
    "tolerancia_min": 15,
    "ativa": true
}
```

## Evidências de Testes

Capturas de tela dos testes dos endpoints (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `saida`, `resumo` e erro `409`), execução dos testes automatizados, tabelas no DBeaver e diagrama ER:  
👉 **[prints dos testes](./prints/)**
