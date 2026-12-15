# Price Tracker

![Demonstração do Price Tracker](docs/demo.gif)

Fiz este projeto para praticar Python do jeito que se trabalha de verdade: código separado em camadas, testes automatizados e scraping que respeita as regras de cada site. Ele acompanha o preço de produtos, guarda o histórico e me avisa no Telegram quando chega no valor que defini.

Desenvolvido por **Paulo André (Pea)**.

## O que faz

- Cadastra produtos com um preço-alvo.
- Consulta o preço atual de cada produto e grava no histórico (SQLite).
- Envia um alerta no Telegram quando o preço fica **menor ou igual** ao alvo.
- Não repete o aviso: só notifica de novo se o preço cair ainda mais, ou se voltar acima do alvo e depois cair outra vez.
- Roda uma verificação única ou monitora em intervalos regulares, com log no terminal e em arquivo.
- Um produto com erro (página fora do ar, link inválido, token vencido) não interrompe a verificação dos demais.
- Suporta uma loja de treino (HTML) e o Mercado Livre (API oficial).

## Tecnologias

Python, `requests`, BeautifulSoup, SQLite (`sqlite3`), Telegram Bot API (via `requests`), API oficial do Mercado Livre (OAuth 2.0), `schedule`, `python-dotenv`, `pytest`.

## Instalação

Requer Python 3.10 ou superior.

```powershell
git clone https://github.com/PauloAndreBO/price-tracker.git
cd price-tracker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

No Linux ou macOS, a ativação do ambiente virtual é `source .venv/bin/activate`.

Se o PowerShell bloquear a ativação (erro de política de execução), rode antes `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

## Configuração

Copie o arquivo de exemplo e preencha os valores:

```powershell
Copy-Item .env.example .env
```

| Variável | Para que serve | Padrão |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Token do seu bot | (vazio) |
| `TELEGRAM_CHAT_ID` | Conversa que recebe os alertas | (vazio) |
| `CHECK_INTERVAL_MINUTES` | Intervalo do monitoramento, em minutos | `60` |
| `DATABASE_PATH` | Caminho do banco SQLite | `data/price_tracker.db` |
| `LOG_PATH` | Caminho do arquivo de log | `data/logs/price_tracker.log` |
| `ML_CLIENT_ID` | App ID da aplicação no Mercado Livre | (vazio) |
| `ML_CLIENT_SECRET` | Secret Key da aplicação | (vazio) |
| `ML_REDIRECT_URI` | URL de redirecionamento cadastrada no app | (vazio) |
| `ML_TOKEN_PATH` | Onde os tokens do Mercado Livre são guardados | `data/ml_tokens.json` |

O `.env` e a pasta `data/` nunca vão para o Git. Sem o token e o chat id do Telegram, o programa funciona normalmente, mas os alertas falham e aparecem no log. As variáveis do Mercado Livre só são necessárias para essa loja.

### Como criar o bot do Telegram

1. No Telegram, abra uma conversa com o **@BotFather** e envie `/newbot`. Siga as instruções e copie o token.
2. Coloque o token em `TELEGRAM_BOT_TOKEN` no `.env`.
3. Abra uma conversa com o seu bot e envie qualquer mensagem (ex.: `oi`).
4. Rode o utilitário que descobre o seu chat id e copie o valor para `TELEGRAM_CHAT_ID`:

```powershell
python -m scripts.get_chat_id
```

Se aparecer `ConnectTimeout`, a sua rede (ex.: computador corporativo) pode estar bloqueando `api.telegram.org`. Tente em outra rede.

## Mercado Livre (API oficial)

> **Status:** a integração está implementada e coberta por testes com respostas simuladas. O teste real contra a API ainda não foi feito, porque a aplicação no portal de desenvolvedores aguarda liberação.

O scraper não lê HTML: ele extrai o código do anúncio (`MLB...`) da URL, obtém um token e consulta o endpoint `/items/{id}/sale_price`, o que a documentação do Mercado Livre indica para ler preços.

Para usar:

1. Crie uma aplicação em `developers.mercadolivre.com.br`, com permissão de **leitura** e **acesso offline**. O portal exige uma URL de redirecionamento HTTPS e não aceitou `localhost` no cadastro. Qualquer URL HTTPS serve, e o valor em `ML_REDIRECT_URI` deve ser **idêntico** ao cadastrado.
2. Preencha `ML_CLIENT_ID`, `ML_CLIENT_SECRET` e `ML_REDIRECT_URI` no `.env`.
3. Autorize o app uma única vez:

```powershell
python -m scripts.get_ml_tokens
```

O script mostra um endereço para abrir no navegador. Depois de autorizar, copie a URL completa da barra de endereço e cole no terminal. Os tokens ficam em `data/ml_tokens.json`.

4. Cadastre o link de um **anúncio** (contém `MLB-` e números):

```powershell
python -m src.main cadastrar "Nome" "https://produto.mercadolivre.com.br/MLB-1234567890-exemplo-_JM" 300
```

Pontos de atenção:

- Links de catálogo (`/p/MLB...`) não são anúncios e são recusados no cadastro, com uma mensagem explicando.
- O access token é renovado sozinho. O **refresh token é de uso único**: cada renovação gera um novo, e o antigo deixa de valer. Por isso o arquivo de tokens é gravado de forma atômica.
- **Não copie o `ml_tokens.json` entre máquinas** e rode o monitoramento em **uma máquina e um processo por vez**. Dois processos renovando ao mesmo tempo gastam o mesmo refresh token, e o segundo recebe `invalid_grant`.
- Se a autorização for perdida (ex.: o secret foi renovado), rode `python -m scripts.get_ml_tokens` de novo.
- Só o site brasileiro (`MLB`) é suportado.

## Uso

Todos os comandos rodam a partir da raiz do projeto, com o ambiente virtual ativo:

```powershell
python -m src.main <comando>
```

| Comando | O que faz |
|---|---|
| `cadastrar "nome" url alvo` | Cadastra um produto (aceita `99.90` ou `99,90`) |
| `listar [--all]` | Lista os produtos ativos (`--all` inclui os pausados) |
| `historico id` | Mostra o histórico de preços do produto |
| `pausar id` / `ativar id` | Pausa ou reativa o monitoramento |
| `alvo id novo_alvo` | Altera o preço-alvo |
| `verificar` | Faz uma verificação agora e termina |
| `monitorar [--interval minutos]` | Verifica em intervalos regulares até você apertar Ctrl+C |

Exemplo:

```powershell
python -m src.main cadastrar "A Light in the Attic" "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html" 60
python -m src.main monitorar --interval 30
```

Exemplo de log de um ciclo:

```
2026-12-02 11:14:14 | INFO    | src.services.price_monitor | Alvo atingido: 'Livro A' está a 51.77 (alvo 60.00)
2026-12-02 11:14:15 | INFO    | src.scheduler | Ciclo concluído: 4 verificado(s), 2 alvo(s) atingido(s), 0 notificado(s), 1 erro(s), 2 falha(s) de notificação
```

## Lojas suportadas

| Loja | Como consulta | Situação |
|---|---|---|
| books.toscrape.com | HTML (BeautifulSoup) | Funcionando. É um site criado para treino de scraping |
| Mercado Livre (Brasil) | API oficial | Implementado e testado com respostas simuladas; teste real pendente |

O projeto respeita os termos de uso das lojas e **não** contorna CAPTCHA, autenticação ou proteções anti-bot. Por isso a Amazon ficou fora do escopo: não há API aberta de preços e o acesso automatizado é bloqueado.

## Arquitetura

Cada camada tem uma responsabilidade, e `scraper`, `database` e `notifications` não conhecem uns aos outros. Quem une tudo é a camada de serviços.

```
price-tracker/
├── src/
│   ├── main.py              # linha de comando (argparse)
│   ├── scheduler.py         # repete as verificações no intervalo configurado
│   ├── config/              # settings (.env) e logging
│   ├── database/            # conexão SQLite e criação das tabelas
│   ├── scraper/             # scrapers por loja, tokens do Mercado Livre e registry por domínio
│   ├── notifications/       # envio de mensagens pelo Telegram
│   └── services/            # regras de negócio (produtos e verificação de preços)
├── scripts/                 # utilitários (chat id do Telegram, tokens do Mercado Livre)
├── tests/                   # testes automatizados
└── data/                    # banco, logs e tokens (fora do Git)
```

Decisões de projeto:

- **Registry de scrapers**: o domínio da URL escolhe o scraper. Adicionar uma loja é criar uma classe e registrar uma linha.
- **`validate_url` nos scrapers**: cada scraper pode recusar links que não sabe consultar (como links de catálogo do Mercado Livre) já no cadastro, sem a CLI conhecer detalhes de cada loja.
- **Regra anti-repetição**: o último preço notificado fica no banco. Se o envio falha, o produto não é marcado como notificado e a próxima verificação tenta de novo.
- **Dois tipos de falha**: falha de consulta (sem preço) e falha de notificação (com preço, mas o Telegram não enviou) são contadas separadamente no resumo de cada ciclo.
- **Erros de token herdam de `ScraperError`**: uma falha de autenticação no Mercado Livre afeta só os produtos dessa loja naquele ciclo.
- **Datas em UTC**: o histórico usa `CURRENT_TIMESTAMP` do SQLite.
- **Log com rotação**: o arquivo de log é limitado a cerca de 1 MB, com 3 arquivos de backup.

## Testes

```powershell
python -m pytest -q
```

Os 120 testes rodam sem internet e sem tocar no seu banco real: o banco é temporário, o envio ao Telegram e as chamadas ao Mercado Livre são sempre simulados.

## Limitações conhecidas

- O preço é guardado como `REAL`. Em um sistema financeiro o ideal seria usar centavos inteiros, para evitar erros de arredondamento.
- A moeda é ignorada na comparação.
- O monitoramento depende de o terminal ficar aberto. Não há serviço em segundo plano.
- A integração com o Mercado Livre ainda não foi validada contra a API real.
- Dois processos renovando o token do Mercado Livre ao mesmo tempo podem invalidar a autorização.
- Falhas de consulta ficam no log, não em uma tabela.

## Próximos passos

- Validar a integração com o Mercado Livre contra a API real, assim que a aplicação for liberada.
- Armazenar preços em centavos inteiros.
- Executar o monitoramento como serviço ou tarefa agendada do sistema.
- Impedir renovações simultâneas do token com um arquivo de trava.

## Licença

Distribuído sob a licença MIT. Veja o arquivo `LICENSE`.