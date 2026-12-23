# tests/test_caracter.py
from models import Personagem, Usuario, Atributos

PERSONAGEM_VALIDO = {"nome": "Aragorn", "classe": "Guerreiro", "arma": "Espada"}


def test_rota_padrao_de_personagens_com_token(client, token):
    resposta = client.get("/personagens/", headers=token)

    assert resposta.status_code == 200
    assert resposta.json() == {"mensagem": "Você acessou a rota de criação de personagem"}


def test_rota_padrao_de_personagens_sem_token_da_401(client):
    resposta = client.get("/personagens/")

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Not authenticated"}


def test_criar_personagem_com_sucesso(client, session, token):
    resposta = client.post("/personagens/personagem", json=PERSONAGEM_VALIDO, headers=token)

    assert resposta.status_code == 200
    personagem = session.query(Personagem).first()
    assert personagem is not None
    assert resposta.json() == {
        "mensagem": f"Personagem criado com sucesso. ID do personagem: {personagem.id}"
    }
    ana = session.query(Usuario).filter(Usuario.email == "ana@email.com").first()
    assert personagem.usuario_id == ana.id
    assert personagem.nome == "Aragorn"
    assert personagem.atributos.vida == 0
    assert personagem.atributos_totais == 0


def test_criar_personagem_sem_token_da_401(client, session):
    resposta = client.post("/personagens/personagem", json=PERSONAGEM_VALIDO)

    assert resposta.status_code == 401
    assert session.query(Personagem).count() == 0


def test_criar_personagem_com_dados_incompletos_da_422(client, token):
    resposta = client.post("/personagens/personagem", json={"nome": "Aragorn"}, headers=token)

    assert resposta.status_code == 422



def headers_de(client, nome, email):
    client.post("/auth/criar_conta", json={"nome": nome, "email": email, "senha": "123456"})
    resposta = client.post("/auth/login", json={"email": email, "senha": "123456"})
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


def criar_personagem(client, session, headers):
    client.post("/personagens/personagem", json=PERSONAGEM_VALIDO, headers=headers)
    return session.query(Personagem).order_by(Personagem.id.desc()).first()


def test_ver_personagem_do_proprio_usuario(client, session, token):
    p = criar_personagem(client, session, token)

    resposta = client.get(f"/personagens/ver_personagem/{p.id}", headers=token)

    assert resposta.status_code == 200
    assert resposta.json() == {
        "id": p.id, "nome": "Aragorn", "classe": "Guerreiro", "arma": "Espada",
        "atributos": {"vida": 0, "escudo": 0, "vigor": 0, "sorte": 0, "inteligencia": 0, "forca": 0},
        "atributos_totais": 0,
    }


def test_admin_ve_personagem_de_outro_usuario(client, session, token, token_admin):
    p = criar_personagem(client, session, token)

    resposta = client.get(f"/personagens/ver_personagem/{p.id}", headers=token_admin)

    assert resposta.status_code == 200


def test_ver_personagem_de_outro_usuario_da_401(client, session, token):
    p = criar_personagem(client, session, token)
    bia = headers_de(client, "Bia", "bia@email.com")

    resposta = client.get(f"/personagens/ver_personagem/{p.id}", headers=bia)

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Você não tem autoriação para ver este personagem"}


def test_ver_personagem_inexistente_da_400(client, token):
    resposta = client.get("/personagens/ver_personagem/9999", headers=token)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Personagem não encontrado"}


def test_listar_todos_como_admin(client, session, token, token_admin):
    criar_personagem(client, session, token)

    resposta = client.get("/personagens/listar", headers=token_admin)

    assert resposta.status_code == 200
    assert len(resposta.json()) == 1


def test_listar_todos_sem_ser_admin_da_401(client, token):
    resposta = client.get("/personagens/listar", headers=token)

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Você não tem autorização para realizar essa operação"}


def test_listar_personagens_do_usuario_traz_so_os_dele(client, session, token):
    criar_personagem(client, session, token)
    criar_personagem(client, session, token)
    bia = headers_de(client, "Bia", "bia@email.com")
    criar_personagem(client, session, bia)

    resposta = client.get("/personagens/listar/personagens-usuario", headers=token)

    assert resposta.status_code == 200
    assert len(resposta.json()) == 2


def test_editar_personagem_com_sucesso(client, session, token):
    p = criar_personagem(client, session, token)
    novos = {"nome": "Legolas", "classe": "Arqueiro", "arma": "Arco"}

    resposta = client.put(f"/personagens/editar_personagem/{p.id}", json=novos, headers=token)

    assert resposta.status_code == 200
    assert resposta.json() == {"mensagem": "Alteração realizada com sucesso"}
    session.refresh(p)
    assert (p.nome, p.classe, p.arma) == ("Legolas", "Arqueiro", "Arco")


def test_editar_personagem_inexistente_da_400(client, token):
    resposta = client.put("/personagens/editar_personagem/9999", json=PERSONAGEM_VALIDO, headers=token)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "personagem não encontrado"}


def test_editar_personagem_de_outro_usuario_da_400(client, session, token):
    p = criar_personagem(client, session, token)
    bia = headers_de(client, "Bia", "bia@email.com")

    resposta = client.put(f"/personagens/editar_personagem/{p.id}", json=PERSONAGEM_VALIDO, headers=bia)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Você não tem permissão para alterar este usuário"}

def test_excluir_personagem_com_sucesso(client, session, token):
    p = criar_personagem(client, session, token)
    id_p = p.id

    resposta = client.post(f"/personagens/personagem/excluir/{id_p}", headers=token)

    assert resposta.status_code == 200
    assert resposta.json()["mensagem"] == f"Personagem numero {id_p} excluido com sucesso"
    assert session.query(Personagem).count() == 0
    assert session.query(Atributos).count() == 0


def test_admin_exclui_personagem_de_outro_usuario(client, session, token, token_admin):
    p = criar_personagem(client, session, token)

    resposta = client.post(f"/personagens/personagem/excluir/{p.id}", headers=token_admin)

    assert resposta.status_code == 200
    assert session.query(Personagem).count() == 0


def test_excluir_personagem_de_outro_usuario_da_401(client, session, token):
    p = criar_personagem(client, session, token)
    bia = headers_de(client, "Bia", "bia@email.com")

    resposta = client.post(f"/personagens/personagem/excluir/{p.id}", headers=bia)

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Você não tem autoriação para fazer essa modificação"}
    assert session.query(Personagem).count() == 1


def test_excluir_personagem_inexistente_da_400(client, token):
    resposta = client.post("/personagens/personagem/excluir/9999", headers=token)

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "Personagem não encontrado"}


def test_editar_atributos_parcial_recalcula_total(client, session, token):
    p = criar_personagem(client, session, token)

    resposta = client.put(
        f"/personagens/editar_personagem/editar_atributos/{p.id}",
        json={"vida": 10, "forca": 5},
        headers=token,
    )

    assert resposta.status_code == 200
    assert resposta.json() == {
        "mensagem": f"os atributos do personagem {p.id} foram atualizados",
        "vida": 10, "escudo": 0, "vigor": 0, "forca": 5, "inteligencia": 0, "sorte": 0,
    }
    session.refresh(p)
    assert p.atributos_totais == 15


def test_admin_edita_atributos_de_outro_usuario(client, session, token, token_admin):
    p = criar_personagem(client, session, token)

    resposta = client.put(
        f"/personagens/editar_personagem/editar_atributos/{p.id}",
        json={"sorte": 7},
        headers=token_admin,
    )

    assert resposta.status_code == 200
    assert resposta.json()["sorte"] == 7


def test_editar_atributos_de_outro_usuario_da_401(client, session, token):
    p = criar_personagem(client, session, token)
    bia = headers_de(client, "Bia", "bia@email.com")

    resposta = client.put(
        f"/personagens/editar_personagem/editar_atributos/{p.id}",
        json={"vida": 99},
        headers=bia,
    )

    assert resposta.status_code == 401
    assert resposta.json() == {"detail": "Você não tem permissão para realizar essa alteração"}


def test_editar_atributos_de_personagem_inexistente_da_400(client, token):
    resposta = client.put(
        "/personagens/editar_personagem/editar_atributos/9999",
        json={"vida": 1},
        headers=token,
    )

    assert resposta.status_code == 400
    assert resposta.json() == {"detail": "personagem não encontrado"}

def test_deletar_usuario_apaga_personagens_e_atributos_em_cascata(client, session, token):
    criar_personagem(client, session, token)
    criar_personagem(client, session, token)
    ana = session.query(Usuario).filter(Usuario.email == "ana@email.com").first()
    id_ana = ana.id
    assert session.query(Personagem).count() == 2
    assert session.query(Atributos).count() == 2

    resposta = client.post(f"/auth/usuario/deletar/{id_ana}", headers=token)

    assert resposta.status_code == 200
    assert session.query(Usuario).filter(Usuario.id == id_ana).first() is None
    assert session.query(Personagem).count() == 0
    assert session.query(Atributos).count() == 0


def test_editar_todos_os_atributos_de_uma_vez(client, session, token):
    p = criar_personagem(client, session, token)
    novos = {"vida": 1, "escudo": 2, "vigor": 3, "sorte": 4, "inteligencia": 5, "forca": 6}

    resposta = client.put(
        f"/personagens/editar_personagem/editar_atributos/{p.id}",
        json=novos,
        headers=token,
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    for campo, valor in novos.items():
        assert corpo[campo] == valor
    session.refresh(p)
    assert p.atributos_totais == 21