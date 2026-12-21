
import json
import tempfile
import zipfile

from pathlib import Path
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db_historico

from app.services.relatorio_3044 import buscar_operacoes_3044

from app.services.gerador_3044 import (
    gerar_json_3044,
    gerar_csv_3044,
    exportar_json_3044,
    exportar_csv_3044
)


router = APIRouter(
    prefix="/relatorio-3044",
    tags=["Relatório CADOC 3044"]
)


# ============================================================
# DIRETÓRIO DOS ARQUIVOS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent

EXPORT_DIR = BASE_DIR / "exports" / "3044"

EXPORT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# GERAR RELATÓRIO
# ============================================================

@router.post("/gerar")
def gerar_relatorio_3044(
    data_inicio: date,
    data_fim: date,
    db: Session = Depends(get_db_historico)
):

    if data_inicio > data_fim:
        raise HTTPException(
            status_code=400,
            detail="A data inicial não pode ser posterior à data final."
        )

    try:

        # ----------------------------------------------------
        # BUSCA DAS OPERAÇÕES
        # ----------------------------------------------------

        operacoes = buscar_operacoes_3044(
            db,
            data_inicio,
            data_fim
        )

        data_relatorio = data_fim

        # ----------------------------------------------------
        # GERAÇÃO JSON
        # ----------------------------------------------------

        dados_json, erros_json = gerar_json_3044(
            operacoes,
            data_relatorio
        )

        # ----------------------------------------------------
        # GERAÇÃO CSV
        # ----------------------------------------------------

        linhas_csv, erros_csv = gerar_csv_3044(
            operacoes,
            data_relatorio
        )

        # ----------------------------------------------------
        # IDENTIFICAÇÃO DOS ARQUIVOS
        # ----------------------------------------------------

        identificador = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        nome_json = f"CADOC_3044_{identificador}.json"
        nome_csv = f"CADOC_3044_{identificador}.csv"
        nome_zip = f"CADOC_3044_{identificador}.zip"

        caminho_json = EXPORT_DIR / nome_json
        caminho_csv = EXPORT_DIR / nome_csv
        caminho_zip = EXPORT_DIR / nome_zip

        # ----------------------------------------------------
        # EXPORTAÇÃO
        # ----------------------------------------------------

        exportar_json_3044(
            dados_json,
            caminho_json
        )

        exportar_csv_3044(
            linhas_csv,
            caminho_csv
        )

        # ----------------------------------------------------
        # COMPACTAÇÃO
        # ----------------------------------------------------

        with zipfile.ZipFile(
            caminho_zip,
            "w",
            compression=zipfile.ZIP_DEFLATED
        ) as arquivo_zip:

            arquivo_zip.write(
                caminho_json,
                arcname=nome_json
            )

            arquivo_zip.write(
                caminho_csv,
                arcname=nome_csv
            )

        # ----------------------------------------------------
        # RESPOSTA
        # ----------------------------------------------------

        return {
            "sucesso": True,
            "mensagem": "Relatório CADOC 3044 gerado.",
            "periodo": {
                "inicio": data_inicio.isoformat(),
                "fim": data_fim.isoformat()
            },
            "total_encontradas": len(operacoes),
            "total_json": len(dados_json["operacoes"]),
            "total_csv": len(linhas_csv),
            "erros_json": erros_json,
            "erros_csv": erros_csv,
            "arquivo_json": nome_json,
            "arquivo_csv": nome_csv,
            "arquivo_zip": nome_zip,
            "download": f"/relatorio-3044/download/{nome_zip}"
        }

    except HTTPException:
        raise

    except Exception as erro:

        raise HTTPException(
            status_code=500,
            detail=f"Erro ao gerar relatório: {str(erro)}"
        )


# ============================================================
# DOWNLOAD
# ============================================================

@router.get("/download/{nome_arquivo}")
def download_relatorio_3044(nome_arquivo: str):

    if Path(nome_arquivo).name != nome_arquivo:
        raise HTTPException(
            status_code=400,
            detail="Nome de arquivo inválido."
        )

    caminho = EXPORT_DIR / nome_arquivo

    if not caminho.exists() or not caminho.is_file():
        raise HTTPException(
            status_code=404,
            detail="Arquivo não encontrado."
        )

    return FileResponse(
        path=caminho,
        filename=nome_arquivo,
        media_type="application/zip"
    )
