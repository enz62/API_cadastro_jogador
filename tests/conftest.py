# tests/conftest.py
import os

# 1) Variáveis falsas, definidas ANTES de importar o main (ele as lê no import).
os.environ["SECRET_KEY"] = "X0vPAJWjlKWT5E/4/8EiSuDALRJmDdBfCusW8Js05G0="
os.environ["ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from dependencies import pegar_sessao
from models import Base, Usuario

# 2) Banco de teste em memória (nunca toca no data/banco.db).
engine_teste = create_engine(
    "sqlite://",                                  # sem arquivo = memória
    connect_args={"check_same_thread": False},    # permite uso por outra thread
    poolclass=StaticPool,                         # mantém uma única conexão
)

# 3) Fábrica de sessões ligada ao banco de teste.
SessaoTeste = sessionmaker(bind=engine_teste)


@pytest.fixture()
def session():
    Base.metadata.create_all(bind=engine_teste)   # cria as tabelas
    sessao = SessaoTeste()
    try:
        yield sessao                              # entrega ao teste e pausa
    finally:
        sessao.close()                            # depois do teste: fecha
        Base.metadata.drop_all(bind=engine_teste) # e apaga as tabelas


@pytest.fixture()
def client(session):
    def sessao_de_teste():
        yield session

    # troca a sessão real pela de teste
    app.dependency_overrides[pegar_sessao] = sessao_de_teste
    with TestClient(app) as c:
        yield c                                   # entrega ao teste e pausa
    app.dependency_overrides.clear()              # desfaz a troca


@pytest.fixture()
def token(client):
    client.post("/auth/criar_conta", json={"nome": "Ana", "email": "ana@email.com", "senha": "123456"})
    resposta = client.post("/auth/login", json={"email": "ana@email.com", "senha": "123456"})
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


@pytest.fixture()
def token_admin(client, session):
    client.post("/auth/criar_conta", json={"nome": "Admin", "email": "admin@email.com", "senha": "123456"})
    admin = session.query(Usuario).filter(Usuario.email == "admin@email.com").first()
    admin.admin = True  # só aqui o usuário vira admin
    session.commit()
    resposta = client.post("/auth/login", json={"email": "admin@email.com", "senha": "123456"})
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}