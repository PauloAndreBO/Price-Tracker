# Price Tracker

Fiz este projeto para praticar Python do jeito que se trabalha de verdade: código separado em camadas, testes automatizados e scraping que respeita as regras de cada site. 

Ele acompanha o preço de produtos, guarda o histórico e me avisa no Telegram quando chega no valor que defini.

Projeto de portfólio desenvolvido por **Paulo André (Pea)** para praticar Python com uma arquitetura em camadas, testes automatizados e boas práticas de scraping.

<!-- Espaço para um print ou GIF do terminal (ex.: docs/demo.gif):
![Demonstração](docs/demo.gif) -->

## O que faz

- Cadastra produtos com um preço-alvo.
- Consulta o preço atual de cada produto e grava no histórico.
- Envia um alerta no Telegram quando o preço fica **menor ou igual** ao alvo.
- Não repete o aviso: só notifica de novo se o preço cair ainda mais, ou se voltar acima do alvo e depois cair outra vez.
- Roda uma verificação única ou monitora em intervalos regulares, com log no terminal e em arquivo.
- Um produto com erro (página fora do ar, loja sem suporte) não interrompe a verificação dos demais.

## Tecnologias

Python, `requests`, BeautifulSoup, SQLite (`sqlite3`), Telegram Bot API (via `requests`), `schedule`, `python-dotenv`, `pytest`.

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

O `.env` nunca vai para o Git. Sem o token e o chat id, o programa funciona normalmente, mas os alertas falham e aparecem no log.

### Como criar o bot do Telegram

1. No Telegram, abra uma conversa com o **@BotFather** e envie `/newbot`. Siga as instruções e copie o token.
2. Coloque o token em `TELEGRAM_BOT_TOKEN` no `.env`.
3. Abra uma conversa com o seu bot e envie qualquer mensagem (ex.: `oi`).
4. Rode o utilitário que descobre o seu chat id e copie o valor para `TELEGRAM_CHAT_ID`:

```powershell
python -m scripts.get_chat_id
```

Se aparecer `ConnectTimeout`, a sua rede (ex.: computador corporativo) pode estar bloqueando `api.telegram.org`. Tente em outra rede.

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

Por enquanto, apenas o **books.toscrape.com**, um site criado para treino de scraping. Ele permite desenvolver e testar todo o fluxo sem depender de uma loja real.

O projeto respeita os termos de uso das lojas e **não** contorna CAPTCHA, autenticação ou proteções anti-bot. Por isso a Amazon ficou fora do escopo. A loja real prevista é o Mercado Livre, por meio da API oficial.

## Arquitetura

Cada camada tem uma responsabilidade, e `scraper`, `database` e `notifications` não conhecem uns aos outros. Quem une tudo é a camada de serviços.

```
price-tracker/
├── src/
│   ├── main.py              # linha de comando (argparse)
│   ├── scheduler.py         # repete as verificações no intervalo configurado
│   ├── config/              # settings (.env) e logging
│   ├── database/            # conexão SQLite e criação das tabelas
│   ├── scraper/             # base abstrata, scraper da loja e registry por domínio
│   ├── notifications/       # envio de mensagens pelo Telegram
│   └── services/            # regras de negócio (produtos e verificação de preços)
├── scripts/                 # utilitários (descobrir o chat id)
├── tests/                   # testes automatizados
└── data/                    # banco e logs (fora do Git)
```

Decisões de projeto:

- **Registry de scrapers**: o domínio da URL escolhe o scraper. Adicionar uma loja é criar uma classe e registrar uma linha.
- **Regra anti-repetição**: o último preço notificado fica no banco. Se o envio falha, o produto não é marcado como notificado e a próxima verificação tenta de novo.
- **Dois tipos de falha**: falha de consulta (sem preço) e falha de notificação (com preço, mas o Telegram não enviou) são contadas separadamente no resumo de cada ciclo.
- **Datas em UTC**: o histórico usa `CURRENT_TIMESTAMP` do SQLite.
- **Log com rotação**: o arquivo de log é limitado a cerca de 1 MB, com 3 arquivos de backup.

## Testes

```powershell
python -m pytest -q
```

Os 74 testes rodam sem internet e sem tocar no seu banco real: o banco é temporário e o envio ao Telegram é sempre simulado.

## Limitações conhecidas

- O preço é guardado como `REAL`. Em um sistema financeiro o ideal seria usar centavos inteiros, para evitar erros de arredondamento.
- A moeda é ignorada na comparação.
- O monitoramento depende de o terminal ficar aberto. Não há serviço em segundo plano.
- Só há suporte a uma loja (a de treino).
- Falhas de consulta ficam no log, não em uma tabela.

## Próximos passos

- Scraper do Mercado Livre via API oficial (exige cadastro de aplicativo e OAuth).
- Armazenar preços em centavos inteiros.
- Executar o monitoramento como serviço ou tarefa agendada do sistema.