# API de Cadastro de Personagens

![CI](https://github.com/enz62/API_cadastro_jogador/actions/workflows/ci.yml/badge.svg)

API REST desenvolvida com **FastAPI**, **SQLAlchemy** e **PostgreSQL**, com autenticação via JWT, controle de acesso por usuário/administrador, migrations com Alembic, execução com **Docker Compose**, testes automatizados com **pytest** e integração contínua com **GitHub Actions**.

Cada usuário pode cadastrar, visualizar, editar e excluir seus próprios personagens de RPG (mago, guerreiro, lutador etc.), com atributos individuais (vida, força, sorte etc.). Administradores têm acesso a todos os registros e à gestão de usuários.

## Documentação (Swagger)

### Autenticação
![Rotas de autenticação](docs/rotas_auth.jpg)

### Personagens
![Rotas de personagens](docs/rotas_personagens.jpg)

## Tecnologias utilizadas

- FastAPI e Pydantic (validação de dados)
- SQLAlchemy (ORM) e Alembic (migrations)
- PostgreSQL
- Passlib (bcrypt) para hash de senhas
- python-jose para tokens JWT
- Docker e Docker Compose
- pytest, pytest-cov, Ruff e GitHub Actions

## Funcionalidades

- Cadastro e login de usuários, com autenticação via JWT (Bearer Token)
- Login integrado ao Swagger (OAuth2PasswordRequestForm)
- CRUD completo de personagens
- Atributos por personagem (vida, escudo, vigor, sorte, inteligência, força), com edição parcial e cálculo do total
- Gestão de usuários: promoção, rebaixamento e exclusão de contas
- Controle de permissão: cada usuário acessa seus próprios dados; administradores acessam todos

## Estrutura do projeto

```
├── .github/workflows/ci.yml  # Pipeline de CI (Ruff + pytest)
├── main.py                   # Inicialização da aplicação e configurações globais
├── models.py                 # Modelos SQLAlchemy (Usuario, Personagem, Atributos)
├── schemas.py                # Schemas Pydantic de entrada/saída
├── dependencies.py           # Sessão de banco e verificação do token JWT
├── auth_routes.py            # Rotas de autenticação e gestão de usuários
├── caracter_routes.py        # Rotas de personagens e atributos
├── seed.py                   # Cria o primeiro administrador
├── alembic/                  # Migrations do banco de dados
├── docs/                     # Imagens do Swagger usadas no README
├── tests/                    # Testes automatizados
├── pyproject.toml            # Configuração do pytest, coverage e Ruff
├── requirements.txt          # Dependências da aplicação
├── requirements-dev.txt      # Dependências de desenvolvimento
├── Dockerfile                # Receita da imagem da API
├── docker-compose.yml        # Orquestração da API e do banco
└── .env.example              # Modelo das variáveis de ambiente
```

## Rotas principais

### Autenticação e usuários (`/auth`)

| Método | Rota | Descrição |
|---|---|---|
| POST | `/auth/criar_conta` | Cria um usuário (sempre não-admin) |
| POST | `/auth/login` | Login via JSON, retorna o token JWT |
| POST | `/auth/login-form` | Login via formulário (usado pelo Swagger) |
| PUT | `/auth/promover_admin/{id}` | Promove um usuário (somente admin) |
| PUT | `/auth/usuario/rebaixar/{id}` | Rebaixa um administrador (somente admin) |
| POST | `/auth/usuario/deletar/{id}` | Exclui um usuário (o próprio, ou qualquer um se for admin) |

### Personagens (`/personagens`), requer autenticação

| Método | Rota | Descrição |
|---|---|---|
| POST | `/personagens/personagem` | Cria um personagem (atributos zerados) |
| GET | `/personagens/ver_personagem/{id}` | Visualiza um personagem (dono ou admin) |
| GET | `/personagens/listar` | Lista todos os personagens (somente admin) |
| GET | `/personagens/listar/personagens-usuario` | Lista os personagens do usuário logado |
| PUT | `/personagens/editar_personagem/{id}` | Edita nome, classe e arma (dono ou admin) |
| PUT | `/personagens/editar_personagem/editar_atributos/{id}` | Edita atributos, inclusive parcialmente |
| POST | `/personagens/personagem/excluir/{id}` | Exclui um personagem (dono ou admin) |

## Regras de negócio

- Um usuário sempre é criado como não-admin; só um administrador pode promover outro
- Rebaixar ou excluir o último administrador é bloqueado
- Excluir um usuário exclui também seus personagens (cascade)
- Excluir um personagem exclui também seus atributos (cascade)
- Todo personagem é criado com atributos zerados, na mesma operação

## Como rodar com Docker (recomendado)

Pré-requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado e em execução.

1. Clone o repositório:

```bash
git clone <link-do-repositorio>
cd API_cadastro_jogador
```

2. Crie o `.env` a partir do modelo e preencha os valores:

```bash
cp .env.example .env          # Linux/macOS
Copy-Item .env.example .env   # Windows (PowerShell)
```

Para gerar uma `SECRET_KEY` segura:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

3. Suba a aplicação (as migrations rodam automaticamente ao iniciar) e crie o primeiro administrador:

```bash
docker compose up -d --build
docker compose exec api python seed.py
```

O `seed.py` cria o admin com `EMAIL_ADMIN` e `SENHA_ADMIN` do `.env`, se ainda não existir nenhum administrador.

4. Acesse o Swagger em http://localhost:8000/docs

### Comandos úteis

```bash
docker compose logs api    # mostra os logs da API
docker compose stop        # para os containers
docker compose down        # remove os containers (mantém os volumes)
docker compose down -v     # remove também os volumes: APAGA o banco
```

## Como rodar localmente (sem Docker para a API)

Sem a variável `DATABASE_URL`, a aplicação usa um banco **SQLite** em `data/banco.db`, sem precisar do PostgreSQL. Crie o `.env` a partir do `.env.example` (as variáveis `POSTGRES_*` só são usadas pelo Docker).

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/macOS (use só a linha do seu sistema)
pip install -r requirements.txt
mkdir data                      # o SQLite não cria a pasta sozinho
alembic upgrade head
python seed.py
uvicorn main:app --reload
```

## Testes e qualidade de código

Os testes usam um banco **SQLite em memória**, então não precisam do PostgreSQL nem alteram seus dados.

```bash
pip install -r requirements-dev.txt
ruff check .          # análise estática
pytest -v --cov=.     # testes e cobertura
```

## Integração contínua

A cada push ou pull request, o GitHub Actions instala as dependências em uma máquina Linux limpa, roda o Ruff e executa os testes. O resultado aparece na aba **Actions** e no selo no topo deste README.

## Próximos passos

- Avaliar a implementação de refresh token