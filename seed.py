from models import db, Usuario
from sqlalchemy.orm import sessionmaker
from main import bcrypt_context
from dotenv import load_dotenv
import os

load_dotenv()

EMAIL_ADMIN = os.getenv("EMAIL_ADMIN")
SENHA_ADMIN = os.getenv("SENHA_ADMIN")

if not EMAIL_ADMIN or not SENHA_ADMIN:
    raise SystemExit("Defina EMAIL_ADMIN e SENHA_ADMIN no .env")

email_padrao = EMAIL_ADMIN
senha_padrao = SENHA_ADMIN

Session = sessionmaker(bind=db)
session = Session()

usuario = session.query(Usuario).filter(Usuario.admin.is_(True)).first()
if usuario:
    print("ja existe uma conta admin")
else:
    senha_criptograda = bcrypt_context.hash(senha_padrao)
    novo_admin = Usuario("admin",email_padrao,senha_criptograda,ativo = True , admin = True)
    session.add(novo_admin)
    session.commit()
    session.close()
    print("O usuário admin foi criado com sucesso")


