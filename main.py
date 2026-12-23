
from pathlib import Path

from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse

from sqlalchemy.orm import Session

from app.database import engine, Base, get_db
from app.dependencies import get_current_user, require_admin
from app.models import User

# Importar models antes de criar as tabelas
from app import models
from app.modelos import relatorio_3044

# Routers
from app.routers import auth, titulos, importacao, cessoes, iof, cancelamentos, relatorio_3044, admin
from app.services.historico import criar_tabela_historico

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="OP-Funnel",
    version="v1.0.0"
)

@app.on_event("startup")
def iniciar_importacao():
    criar_tabela_historico()


# =========================================
# BANCO DE DADOS
# =========================================

Base.metadata.create_all(bind=engine)


# =========================================
# ARQUIVOS ESTÁTICOS
# =========================================

STATIC_DIR = BASE_DIR / "static"

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


# =========================================
# TEMPLATES
# =========================================

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)


# =========================================
# ROTAS
# =========================================

app.include_router(auth.router)
app.include_router(titulos.router)
app.include_router(importacao.router)
app.include_router(cessoes.router)
app.include_router(iof.router)
app.include_router(cancelamentos.router)
app.include_router(relatorio_3044.router)
app.include_router(admin.router)

# =========================================
# LOGIN
# =========================================

@app.get("/")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "titulo": "Entrar",
            "versao": "1.0.0"
        }
    )


# =========================================
# CADASTRO
# =========================================

@app.get("/register")
async def register_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="auth/register.html",
        context={
            "titulo": "Criar conta",
            "versao": "1.0.0"
        }
    )


# =========================================
# RECUPERAÇÃO DE SENHA
# =========================================

@app.get("/forgot-password")
async def forgot_password_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="auth/forgot_password.html",
        context={
            "titulo": "Recuperar senha",
            "versao": "1.0.0"
        }
    )


# =========================================
# DASHBOARD PROTEGIDO
# =========================================

@app.get("/home")
def home_page(
    request: Request,
    db: Session = Depends(get_db)
):

    try:

        current_user = get_current_user(
            request=request,
            db=db
        )

    except HTTPException:

        return RedirectResponse(
            url="/",
            status_code=303
        )

    return templates.TemplateResponse(
        request=request,
        name="home.html",
        context={
            "titulo": "Dashboard",
            "versao": "1.0.0",
            "usuario": current_user
        }
    )




@app.get("/setup-2fa")
async def setup_2fa_page(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="auth/setup_2fa.html",
        context={
            "titulo": "Configurar autenticador",
            "versao": "1.0.0"
        }
    )



#
# PENDENCIAS
#

# Saiu de pendencia 15.12
@app.get("/cessoes")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="cessoes.html",
        context={
            "titulo": "Visualizar por Cessão",
            "versao": "1.0.0"
        }
    )


# Saiu de pendencia 18.12

@app.get("/iof")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="iof.html",
        context={
            "titulo": "Exportador de IOF",
            "versao": "1.0.0"
        }
    )


@app.get("/cancelamentos-page")
async def cancelamentos(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="cancelamentos.html",
        context={
            "titulo": "Cancelamentos",
            "versao": "1.0.1"
        }
    )

# Saiu de pendencia 1x.12

@app.get("/input")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="input.html",
        context={
            "titulo": "Importação",
            "versao": "1.0.0"
        }
    )

@app.get("/cadoc-44")
async def cadoc3044(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="relatorio_3044.html",
        context={
            "titulo": "Geração CADOC 3044",
            "versao": "1.0.0"
        }
    )


@app.get("/fechamento")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="yup.html",
        context={
            "titulo": "Entrar",
            "versao": "1.0.0"
        }
    )


@app.get("/consolidado")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="yup.html",
        context={
            "titulo": "Entrar",
            "versao": "1.0.0"
        }
    )


@app.get("/configuracoes")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="yup.html",
        context={
            "titulo": "Entrar",
            "versao": "1.0.0"
        }
    )



@app.get("/admin")
def admin_page(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "titulo": "Administração",
            "versao": "1.0.0",
            "usuario": current_user
        }
    )

@app.get("/logs")
async def homepage(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="yup.html",
        context={
            "titulo": "Entrar",
            "versao": "1.0.0"
        }
    )
