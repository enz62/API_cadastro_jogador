def test_documentacao_abre(client):
    resposta = client.get("/docs")
    assert resposta.status_code == 200