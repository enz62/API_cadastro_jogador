# tests/test_auth.py
from main import bcrypt_context, ALGORITHM, SECRET_KEY
from models import Usuario
from jose import jwt
from datetime import timedelta
from auth_routes import criar_token

def test_criar_conta_com_sucesso(client, session):
    resposta = client.post(
        "/auth/criar_conta",
        json={"nome": "Ana", "email": "ana@email.com", "senha": "123456"},
    )

    assert resposta.status_code == 200
    assert resposta.json() == {
        "mensagem": "usuário cadastrado com sucesso ana@email.com"
    }

    usuario = session.query(Usuario).filter(Usuario.email == "ana@email.com").first()
    assert usuario is not None
    assert usuario.nome == "Ana"
    assert usuario.admin is False
    assert usuario.senha != "123456"
    assert bcrypt_context.verify("123456", usuario.senha)

def test_criar_conta_com_email_repetido_da_400(client):
    primeira = client.post(
        "/auth/criar_conta",
        json={"nome": "Ana", "email": "ana@email.com", "senha": "123456"},
    )
    assert primeira.status_code == 200

    segunda = client.post(
        "/auth/criar_conta",
        json={"nome": "Outra Ana", "email": "ana@email.com", "senha": "outrasenha"},
    )

    assert segunda.status_code == 400
    assert segunda.json() == {"detail": "E-mail de usuário ja cadastrado"}


def test_login_com_sucesso_retorna_token(client, session):
    cadastro = client.post(
        "/auth/criar_conta",
        json={"nome": "Ana", "email": "ana@email.com", "senha": "123456"},
    )
    assert cadastro.status_code == 200

    resposta = client.post(
        "/auth/login",
        json={"email": "ana@email.com", "senha": "123456"},
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["token_type"] == "Bearer"

    dados = jwt.decode(corpo["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
    usuario = session.query(Usuario).filter(Usuario.email == "ana@email.com").first()
    assert dados["sub"] == str(usuario.id)
    assert "exp" in dados

def test_login_com_senha_errada_da_400(client):
    cadastro = client.post(
        "/auth/criar_conta",
        json={"nome": "Ana", "email": "ana@email.com", "senha": "123456"},
    )
    assert cadastro.status_code == 200

    resposta = client.post(
        "/auth/login",
        json={"email": "ana@email.com", "senha": "senha-errada"},
    )

    assert resposta.status_code == 400
    assert resposta.json() == {
        "detail": "Usuario não encontrado ou credenciais inválidas"
    }

def test_login_com_email_inexistente_da_400(client):
    resposta = client.post(
        "/auth/login",
        json={"email": "ninguem@email.com", "senha": "123456"},
    )

    assert resposta.status_code == 400
    assert resposta.json() == {
        "detail": "Usuario não encontrado ou credenciais inválidas"
    }


def test_login_form_com_sucesso_retorna_token(client, session):
    cadastro = client.post(
        "/auth/criar_conta",
        json={"nome": "Ana", "email": "ana@email.com", "senha": "123456"},
    )
    assert cadastro.status_code == 200

    resposta = client.post(
        "/auth/login-form",
        data={"username": "ana@email.com", "password": "123456"},
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["token_type"] == "Bearer"

    dados = jwt.decode(corpo["access_token"], SECRET_KEY, algorithms=[ALGORITHM])
    usuario = session.query(Usuario).filter(Usuario.email == "ana@email.com").first()
    assert dados["sub"] == str(usuario.id)
    assert "exp" in dados

def test_promover_admin_com_sucesso(client, session, token_admin):
    client.post("/auth/criar_conta", json={"nome": "Bia", "email": "bia@email.com", "senha": "123456"})
    bia = session.query(Usuario).filter(Usuario.email == "bia@email.com").first()

    resposta = client.put(f"/auth/promover_admin/{bia.id}", headers=token_admin)

    assert resposta.status_code == 200
    assert resposta.json() == {"mensagem": f"Usuario {bia.id} promovido a administrador"}
    session.refresh(bia)
    assert bia.admin is True


def test_promover_admin_sem_ser_admin_da_401(client, session, token):
    client.post("/auth/criar_conta", json={"nome": "Bia", "email": "bia@email.com", "senha": "123456"})
    bia = session.query(Usuario).filter(Usuario.email == "bia@email.com").first()

    resposta = client.put(f"/auth/promover_admin/{bia.id}", headers=token)

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Apenas Administradores podem promover outros usuários"}
    session.refresh(bia)
    assert bia.admin is False


def test_promover_admin_usuario_inexistente_da_400(client, token_admin):
    resposta = client.put("/auth/promover_admin/9999", headers=token_admin)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Usuario selecionado não existe"}


def test_rota_protegida_com_token_invalido_da_401(client):
    resposta = client.put("/auth/promover_admin/1", headers={"Authorization": "Bearer token-falso"})

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Acesso negado"}


def test_rebaixar_admin_com_sucesso(client, session, token_admin):
    client.post("/auth/criar_conta", json={"nome": "Bia", "email": "bia@email.com", "senha": "123456"})
    bia = session.query(Usuario).filter(Usuario.email == "bia@email.com").first()
    bia.admin = True  # a Bia vira admin direto no banco, pra existir mais de um admin
    session.commit()

    resposta = client.put(f"/auth/usuario/rebaixar/{bia.id}", headers=token_admin)

    assert resposta.status_code == 200
    assert resposta.json() == {"mensagem": f"o usuario {bia.id} foi rebaixado para um usuário normal"}
    session.refresh(bia)
    assert bia.admin is False

def test_rebaixar_sem_ser_admin_da_401(client, session, token):
    client.post("/auth/criar_conta", json={"nome": "Bia", "email": "bia@email.com", "senha": "123456"})
    bia = session.query(Usuario).filter(Usuario.email == "bia@email.com").first()

    resposta = client.put(f"/auth/usuario/rebaixar/{bia.id}", headers=token)

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "você não tem permissão para realizar essa ação"}

def test_rebaixar_usuario_inexistente_da_400(client, token_admin):
    resposta = client.put("/auth/usuario/rebaixar/9999", headers=token_admin)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "O usuario selecionado não existe"}


def test_rebaixar_ultimo_admin_da_400(client, session, token_admin):
    admin = session.query(Usuario).filter(Usuario.email == "admin@email.com").first()

    resposta = client.put(f"/auth/usuario/rebaixar/{admin.id}", headers=token_admin)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Não é possível remover o último administrador do sistema"}
    session.refresh(admin)
    assert admin.admin is True

def test_usuario_comum_deleta_a_si_mesmo(client, session, token):
    ana = session.query(Usuario).filter(Usuario.email == "ana@email.com").first()

    resposta = client.post(f"/auth/usuario/deletar/{ana.id}", headers=token)

    assert resposta.status_code == 200
    assert resposta.json() == {"mensagem": f"usuario {ana.id} deletado com sucesso"}
    assert session.query(Usuario).filter(Usuario.email == "ana@email.com").first() is None


def test_admin_deleta_outro_usuario(client, session, token_admin):
    client.post("/auth/criar_conta", json={"nome": "Bia", "email": "bia@email.com", "senha": "123456"})
    bia = session.query(Usuario).filter(Usuario.email == "bia@email.com").first()

    resposta = client.post(f"/auth/usuario/deletar/{bia.id}", headers=token_admin)

    assert resposta.status_code == 200
    assert resposta.json() == {"mensagem": f"usuario {bia.id} deletado com sucesso"}
    assert session.query(Usuario).filter(Usuario.email == "bia@email.com").first() is None


def test_usuario_comum_deletar_outro_da_401(client, session, token):
    client.post("/auth/criar_conta", json={"nome": "Bia", "email": "bia@email.com", "senha": "123456"})
    bia = session.query(Usuario).filter(Usuario.email == "bia@email.com").first()

    resposta = client.post(f"/auth/usuario/deletar/{bia.id}", headers=token)

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Você não tem permissão para realizar essa ação"}
    assert session.query(Usuario).filter(Usuario.email == "bia@email.com").first() is not None


def test_deletar_usuario_inexistente_da_400(client, token_admin):
    resposta = client.post("/auth/usuario/deletar/9999", headers=token_admin)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "usuario não encontrado"}


def test_deletar_ultimo_admin_da_400(client, session, token_admin):
    admin = session.query(Usuario).filter(Usuario.email == "admin@email.com").first()

    resposta = client.post(f"/auth/usuario/deletar/{admin.id}", headers=token_admin)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Não é possível remover o último administrador do sistema"}
    assert session.query(Usuario).filter(Usuario.email == "admin@email.com").first() is not None


def test_rota_protegida_sem_token_da_401(client):
    resposta = client.put("/auth/promover_admin/1")

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Not authenticated"}


def test_token_valido_de_usuario_inexistente_da_401(client):
    token_fantasma = criar_token(9999)  # token assinado certo, mas o id 9999 não existe no banco

    resposta = client.put("/auth/promover_admin/1", headers={"Authorization": f"Bearer {token_fantasma}"})

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Acesso Inválido"}


def test_token_expirado_da_401(client):
    token_expirado = criar_token(1, timedelta(minutes=-1))  # duração negativa = já nasce vencido

    resposta = client.put("/auth/promover_admin/1", headers={"Authorization": f"Bearer {token_expirado}"})

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Acesso negado"}


def test_rota_padrao_de_auth(client):
    resposta = client.get("/auth/")

    assert resposta.status_code == 200
    assert resposta.json() == {
        "mensagem": "você acessou a rota padrão de autenticação",
        "autenticado": False,
    }

def test_login_form_com_senha_errada_da_400(client):
    client.post("/auth/criar_conta", json={"nome": "Ana", "email": "ana@email.com", "senha": "123456"})

    resposta = client.post(
        "/auth/login-form",
        data={"username": "ana@email.com", "password": "senha-errada"},
    )

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Usuario não encontrado ou credenciais inválidas"}


def test_login_form_com_email_inexistente_da_400(client):
    resposta = client.post(
        "/auth/login-form",
        data={"username": "ninguem@email.com", "password": "123456"},
    )

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Usuario não encontrado ou credenciais inválidas"}
