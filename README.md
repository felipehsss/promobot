# PromoBot 🔥

Bot de promoções automático para Telegram (e WhatsApp no futuro).  
Coleta, filtra e publica promoções de múltiplas fontes em grupos e canais.

---

## O que está incluído

| Fase | Funcionalidade | Status |
|------|---------------|--------|
| MVP  | Coletor Pelando (RSS) | ✅ Pronto |
| MVP  | Coletor Amazon (PA-API) | ✅ Pronto |
| MVP  | Webhook para fontes próprias | ✅ Pronto |
| MVP  | Motor de regras (filtragem) | ✅ Pronto |
| MVP  | Publisher Telegram | ✅ Pronto |
| MVP  | Deduplicação automática | ✅ Pronto |
| Fase 2 | Coletor Mercado Livre | ✅ Pronto |
| Fase 2 | Dashboard / API REST | ✅ Pronto |
| Fase 2 | Gestão de clientes SaaS | ✅ Pronto |
| Fase 3 | Publisher WhatsApp (Cloud API) | 🔲 Placeholder |
| Fase 3 | Coletor Shopee | 🔲 Placeholder |

---

## Pré-requisitos

- [Docker](https://docs.docker.com/get-docker/) e [Docker Compose](https://docs.docker.com/compose/)
- Conta no [Programa de Associados Amazon](https://associados.amazon.com.br) (opcional, para coletor Amazon)
- Um bot do Telegram criado via [@BotFather](https://t.me/botfather)

---

## Instalação e primeiro uso

### 1. Configure o ambiente

```bash
# Clone ou descompacte o projeto
cd promo-bot

# Crie o arquivo de configuração
cp .env.example .env
```

Abra o `.env` e preencha:

```bash
# Obrigatório
POSTGRES_PASSWORD=uma_senha_forte_aqui
WEBHOOK_SECRET=chave_aleatoria_para_webhook

# Para o Telegram
TELEGRAM_BOT_TOKEN=token_do_seu_bot

# Para criptografia dos tokens (gere uma vez e nunca mude)
# Execute: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
FERNET_KEY=sua_chave_fernet_aqui

# Para Amazon (opcional no MVP)
AMAZON_ACCESS_KEY=sua_access_key
AMAZON_SECRET_KEY=sua_secret_key
AMAZON_PARTNER_TAG=seutag-20
```

### 2. Suba o ambiente

```bash
docker-compose up --build
```

Na primeira execução, o Docker vai:
- Baixar as imagens (postgres, redis, python)
- Instalar as dependências Python
- Subir os 5 serviços

### 3. Crie as tabelas do banco

```bash
docker-compose exec api python -c "
from app.db.session import init_db
init_db()
print('Tabelas criadas!')
"
```

### 4. Crie seu primeiro cliente (você mesmo)

```bash
docker-compose exec api python -c "
from app.db.session import init_db, SessionLocal
from app.db.models import Client
init_db()
db = SessionLocal()
c = Client(name='Meu Canal', email='seu@email.com', plan='business', monthly_limit=99999)
db.add(c)
db.commit()
print(f'Cliente criado: {c.id}')
"
```

Anote o ID retornado — você vai precisar nos próximos passos.

### 5. Adicione seu canal do Telegram

```bash
docker-compose exec api python -c "
from app.db.session import init_db, SessionLocal
from app.db.models import ClientChannel
init_db()
db = SessionLocal()
ch = ClientChannel(
    client_id='COLE_O_ID_DO_CLIENTE_AQUI',
    platform='telegram',
    channel_id='-100XXXXXXXXXX',   # ID do seu grupo (negativo)
    bot_token='SEU_BOT_TOKEN_AQUI',
    active=True,
)
db.add(ch)
db.commit()
print(f'Canal adicionado: {ch.id}')
"
```

**Como obter o ID do grupo:**
1. Adicione `@userinfobot` ao seu grupo
2. Envie qualquer mensagem — o bot responde com o ID (número negativo)

### 6. Configure regras de filtragem

Sem regras = publica tudo. Para filtrar, use a API:

```bash
curl -X POST http://localhost:8000/dashboard/clients/SEU_CLIENT_ID/rules \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Só eletônicos com 30%+ off",
    "rules_json": "[{\"field\":\"discount_pct\",\"operator\":\">=\",\"value\":30},{\"field\":\"category\",\"operator\":\"in\",\"value\":[\"eletronicos\",\"amazon\"]}]",
    "logic": "AND"
  }'
```

### 7. Pronto! 🎉

O sistema já está:
- Coletando promoções do Pelando a cada 10 minutos
- Coletando da Amazon a cada 30 minutos
- Filtrando pelas suas regras
- Publicando automaticamente no seu canal do Telegram

---

## Enviando uma promoção via Webhook

Para enviar uma promoção de uma fonte própria ou parceiro:

```bash
curl -X POST http://localhost:8000/webhook/promotion \
  -H "Content-Type: application/json" \
  -H "X-Webhook-Secret: SUA_WEBHOOK_SECRET" \
  -d '{
    "title": "Tênis Nike Air Max 50% OFF",
    "url": "https://loja.com/produto/123",
    "image_url": "https://loja.com/img/tenis.jpg",
    "original_price": 599.90,
    "sale_price": 299.90,
    "discount_pct": 50.0,
    "category": "moda"
  }'
```

---

## API do Dashboard

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | `/health` | Status do sistema e tamanho da fila |
| POST | `/webhook/promotion` | Recebe promoção externa |
| GET | `/dashboard/clients` | Lista clientes |
| POST | `/dashboard/clients` | Cria cliente |
| GET | `/dashboard/clients/{id}` | Detalhes do cliente |
| POST | `/dashboard/clients/{id}/channels` | Adiciona canal |
| POST | `/dashboard/clients/{id}/rules` | Adiciona regra |
| GET | `/dashboard/stats` | Estatísticas gerais |
| POST | `/dashboard/usage/reset` | Reseta contadores mensais |

Documentação interativa (Swagger): http://localhost:8000/docs

---

## Operadores disponíveis para regras

| Operador | Tipo | Exemplo |
|----------|------|---------|
| `>=` | Numérico | `discount_pct >= 30` |
| `<=` | Numérico | `sale_price <= 500` |
| `>` | Numérico | `discount_pct > 20` |
| `<` | Numérico | `sale_price < 1000` |
| `==` | Texto | `category == eletronicos` |
| `!=` | Texto | `source_name != pelando` |
| `in` | Lista | `category in ["eletronicos", "games"]` |
| `not_in` | Lista | `source_name not_in ["shopee"]` |
| `contains_any` | Palavras-chave | `title contains_any ["Samsung", "Apple"]` |
| `contains_all` | Palavras-chave | `title contains_all ["Samsung", "128GB"]` |
| `not_contains` | Palavras-chave | `title not_contains ["usado", "seminovo"]` |

**Campos disponíveis:** `title`, `url`, `sale_price`, `original_price`, `discount_pct`, `category`, `source_name`

---

## Rodando os testes

```bash
# Instale as dependências localmente (ou rode dentro do container)
pip install -r requirements.txt

# Rode todos os testes
pytest tests/ -v

# Rode um arquivo específico
pytest tests/test_rule_engine.py -v
```

---

## Reset mensal do contador de uso

Configure um cron job no seu servidor para rodar todo dia 1:

```bash
# Adicione ao crontab: crontab -e
0 0 1 * * curl -X POST http://localhost:8000/dashboard/usage/reset
```

---

## Estrutura do projeto

```
promo-bot/
├── app/
│   ├── collectors/       ← coletores por fonte
│   │   ├── base.py       ← classe base abstrata
│   │   ├── pelando.py    ← RSS feed
│   │   ├── amazon.py     ← PA-API
│   │   ├── mercadolivre.py
│   │   └── shopee.py     ← placeholder Fase 3
│   ├── publishers/       ← publishers por plataforma
│   │   ├── base.py
│   │   ├── telegram.py
│   │   └── whatsapp.py   ← placeholder Fase 3
│   ├── engine/           ← lógica central
│   │   ├── rule_engine.py
│   │   ├── dedup.py
│   │   └── queue.py
│   ├── api/              ← FastAPI
│   │   ├── main.py
│   │   ├── webhook.py
│   │   └── dashboard.py
│   ├── db/               ← banco de dados
│   │   ├── models.py
│   │   └── session.py
│   ├── workers/          ← processos em background
│   │   ├── collector_worker.py
│   │   └── publisher_worker.py
│   └── config.py         ← variáveis de ambiente
├── tests/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Roadmap

**Fase 3 — SaaS completo**
- [ ] Implementar `publishers/whatsapp.py` (WhatsApp Cloud API)
- [ ] Implementar `collectors/shopee.py` (Playwright scraping)
- [ ] Adicionar autenticação JWT no dashboard
- [ ] Frontend React para o painel de controle
- [ ] Integração com gateway de pagamento (Stripe / PagSeguro)
- [ ] Relatórios de desempenho por canal

---

## Suporte

Dúvidas ou problemas? Verifique os logs:

```bash
# Todos os serviços
docker-compose logs -f

# Serviço específico
docker-compose logs -f publisher_worker
docker-compose logs -f collector_worker
docker-compose logs -f api
```
