# Bot de Horóscopo Diário para Telegram

Bot em Python que envia horóscopo diário (trabalho, bem-estar, amor, sorte e
cor do dia) no horário escolhido por cada usuário, para o signo escolhido
por cada usuário.

## Como funciona

- `/start` — dá boas-vindas e mostra os botões para escolher o signo.
- `/signo` — troca o signo a qualquer momento.
- `/horario` — define o horário diário de notificação (formato `HH:MM`,
  fuso de Brasília).
- `/hoje` — mostra o horóscopo de hoje na hora, sem esperar a notificação.
- `/parar` — pausa as notificações diárias.
- `/ajuda` — lista os comandos.

Os textos são gerados automaticamente por um conjunto de frases rotativas
(sem depender de nenhuma API externa nem de scraping). A combinação
signo + categoria + data gera sempre o mesmo texto naquele dia — ou seja,
o conteúdo muda todos os dias e varia entre os signos, mas não muda toda
vez que a pessoa pedir `/hoje` no mesmo dia.

Um agendador (APScheduler) roda a cada minuto e verifica quais usuários
devem receber a mensagem naquele horário.

## Passo 1 — Criar o bot no Telegram

1. Abra o Telegram e converse com **@BotFather**.
2. Envie `/newbot`, escolha um nome e um username (precisa terminar em `bot`).
3. O BotFather vai te dar um **token** parecido com:
   `123456789:AAExemploDeTokenAquiXXXXXXXXXXXXX`
4. Guarde esse token — ele será usado na variável `BOT_TOKEN`.

## Passo 2 — Rodar localmente (opcional, para testar)

```bash
git clone <seu-repositorio>  # ou copie os arquivos
cd horoscopo_bot
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edite o .env e coloque seu BOT_TOKEN
export $(cat .env | xargs)    # Linux/Mac; no Windows use outra forma de exportar
python bot.py
```

## Passo 3 — Deploy na nuvem

### Opção A — Railway

1. Crie uma conta em https://railway.app
2. Clique em **New Project → Deploy from GitHub repo** (suba estes arquivos
   para um repositório no GitHub primeiro) ou use o **Railway CLI**:
   ```bash
   npm i -g @railway/cli
   railway login
   railway init
   railway up
   ```
3. Em **Variables**, adicione `BOT_TOKEN` com o valor do seu token.
4. O Railway detecta o `Procfile` e sobe o processo `worker` automaticamente.
5. Como o bot usa `run_polling` (não precisa de porta HTTP), configure o
   serviço como **Worker**, não como **Web** (na Railway isso é automático
   pelo Procfile usar `worker:`).

### Opção B — Render

1. Crie uma conta em https://render.com
2. **New → Background Worker**
3. Conecte seu repositório GitHub.
4. Build command: `pip install -r requirements.txt`
5. Start command: `python bot.py`
6. Em **Environment**, adicione `BOT_TOKEN`.

### Opção C — VPS (Ubuntu, por exemplo)

```bash
sudo apt update && sudo apt install python3-venv -y
git clone <seu-repositorio>
cd horoscopo_bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export BOT_TOKEN="seu_token_aqui"
nohup python bot.py &
```
Para manter rodando após reiniciar o servidor, considere usar `systemd`
ou `pm2` (com o comando `pm2 start bot.py --interpreter python3`).

## Observações importantes

- O banco de dados é um arquivo SQLite (`horoscopo_bot.db`) criado
  automaticamente na primeira execução. Em serviços como Railway/Render,
  o disco pode ser efêmero (apagado a cada novo deploy) — se quiser
  persistência garantida entre deploys, use um volume persistente
  (Railway oferece "Volumes") ou migre para um banco externo (ex:
  PostgreSQL) no futuro.
- O fuso horário usado é `America/Sao_Paulo`.
- Para adicionar mais categorias (ex: saúde, dinheiro) ou ajustar as
  frases, edite o arquivo `content.py` — todas as frases ficam em listas
  simples de fácil edição.
- Para trocar os textos por algo gerado com IA (em vez das frases fixas),
  o ponto de entrada é a função `gerar_horoscopo()` em `content.py`.

## Estrutura dos arquivos

```
horoscopo_bot/
├── bot.py              # Handlers do Telegram + agendador
├── content.py          # Geração dos textos do horóscopo
├── database.py         # Persistência em SQLite
├── requirements.txt
├── Procfile             # Para Railway/Render
├── .env.example
└── README.md
```
