
import zipfile
import hashlib

from pathlib import Path
from datetime import date, datetime

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from fastapi.responses import FileResponse

from sqlalchemy.orm import Session
from sqlalchemy import func

from pydantic import BaseModel, Field

from app.database import get_db
from app.dependencies import get_current_user

from app.services.relatorio_3044 import buscar_operacoes_3044

from app.services.gerador_3044 import (
    gerar_json_3044,
    gerar_linhas_excel_3044,
    exportar_json_3044,
    exportar_excel_3044
)

from app.modelos.relatorio_3044 import (
    Lote3044,
    Lote3044Operacao,
    Evento3044
)


router = APIRouter(
    prefix="/relatorio-3044",
    tags=["Relatório CADOC 3044"]
)


# ============================================================
# DIRETÓRIO
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent

EXPORT_DIR = BASE_DIR / "exports" / "3044"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# SCHEMAS
# ============================================================

class ConfirmarEnvio3044(BaseModel):

    protocolo_bacen: str = Field(
        min_length=1,
        max_length=150
    )


# ============================================================
# SERIALIZAÇÃO
# ============================================================

def serializar_lote_3044(lote):

    return {
        "id": lote.id,

        "data_inicio": lote.data_inicio.isoformat(),
        "data_fim": lote.data_fim.isoformat(),

        "usuario_id": lote.usuario_id,
        "usuario_nome": lote.usuario_nome,

        "gerado": lote.gerado,

        "gerado_em": (
            lote.gerado_em.isoformat()
            if lote.gerado_em else None
        ),

        "enviado": lote.enviado,

        "protocolo_bacen": lote.protocolo_bacen,

        "enviado_em": (
            lote.enviado_em.isoformat()
            if lote.enviado_em else None
        ),

        "usuario_envio_id": lote.usuario_envio_id,
        "usuario_envio_nome": lote.usuario_envio_nome,

        "status": lote.status,

        "arquivo_json": lote.arquivo_json,
        "arquivo_excel": lote.arquivo_excel,
        "arquivo_zip": lote.arquivo_zip,

        "download": (
            f"/relatorio-3044/download/{lote.arquivo_zip}"
            if lote.arquivo_zip else None
        ),

        "lote_substituido_por_id": (
            lote.lote_substituido_por_id
        ),

        "motivo_substituicao": (
            lote.motivo_substituicao
        )
    }


# ============================================================
# EVENTOS
# ============================================================

def extrair_eventos(operacoes):

    eventos = []

    for operacao in operacoes:

        dados = operacao.get("dados", {})

        operacao_id = str(
            operacao.get("operacao_id")
        )

        if operacao.get("tem_concessao"):

            data_evento = operacao.get(
                "data_solicitacao"
            )

            valor = dados.get("SOLICITADO")

            eventos.append({
                "operacao_id": operacao_id,
                "tipo_evento": "CONCESSAO",
                "data_evento": data_evento,
                "valor": valor,

                "dados_snapshot": {
                    "operacao_id": operacao_id,
                    "data_evento": str(data_evento),
                    "valor": str(valor)
                }
            })

        if operacao.get("tem_cessao"):

            data_evento = operacao.get(
                "data_cessao"
            )

            valor = dados.get("VLR_CESSAO")

            eventos.append({
                "operacao_id": operacao_id,
                "tipo_evento": "CESSAO",
                "data_evento": data_evento,
                "valor": valor,

                "dados_snapshot": {
                    "operacao_id": operacao_id,
                    "data_evento": str(data_evento),
                    "valor": str(valor)
                }
            })

    return eventos


def criar_chave_evento(evento):

    conteudo = "|".join([
        evento["operacao_id"],
        evento["tipo_evento"],
        str(evento["data_evento"]),
        str(evento["valor"])
    ])

    return hashlib.sha256(
        conteudo.encode("utf-8")
    ).hexdigest()


# ============================================================
# PROTEÇÃO CONTRA EVENTOS DUPLICADOS
# ============================================================

def verificar_eventos_existentes(db, eventos):

    bloqueados = []

    for evento in eventos:

        chave = criar_chave_evento(evento)

        existente = (
            db.query(Evento3044, Lote3044)
            .join(
                Lote3044Operacao,
                Evento3044.lote_operacao_id
                == Lote3044Operacao.id
            )
            .join(
                Lote3044,
                Lote3044Operacao.lote_id
                == Lote3044.id
            )
            .filter(
                Evento3044.chave_evento == chave,
                Evento3044.status.in_([
                    "PENDENTE",
                    "ENVIADO"
                ]),
                Lote3044.status == "ATIVO"
            )
            .first()
        )

        if existente:

            registro_evento, lote = existente

            bloqueados.append({
                "operacao_id": evento["operacao_id"],
                "tipo_evento": evento["tipo_evento"],
                "data_evento": str(evento["data_evento"]),

                "status": registro_evento.status,

                "lote_id": lote.id,

                "lote_periodo": (
                    f"{lote.data_inicio.isoformat()} "
                    f"a {lote.data_fim.isoformat()}"
                ),

                "lote_enviado": lote.enviado,

                "mensagem": (
                    "Evento já registrado em outro lote."
                )
            })

    return bloqueados


# ============================================================
# FILTRAR OPERAÇÕES LIBERADAS
# ============================================================

def filtrar_operacoes(operacoes, eventos_liberados):

    permitidos = {
        (
            evento["operacao_id"],
            evento["tipo_evento"]
        )
        for evento in eventos_liberados
    }

    resultado = []

    for operacao in operacoes:

        operacao_id = str(
            operacao.get("operacao_id")
        )

        tem_concessao = (
            operacao.get("tem_concessao")
            and (
                operacao_id,
                "CONCESSAO"
            ) in permitidos
        )

        tem_cessao = (
            operacao.get("tem_cessao")
            and (
                operacao_id,
                "CESSAO"
            ) in permitidos
        )

        if not tem_concessao and not tem_cessao:
            continue

        copia = dict(operacao)

        copia["tem_concessao"] = bool(
            tem_concessao
        )

        copia["tem_cessao"] = bool(
            tem_cessao
        )

        resultado.append(copia)

    return resultado


# ============================================================
# SALVAR OPERAÇÕES E EVENTOS DO LOTE
# ============================================================

def salvar_itens_lote(
    db,
    lote,
    operacoes,
    eventos
):

    eventos_por_operacao = {}

    for evento in eventos:

        eventos_por_operacao.setdefault(
            evento["operacao_id"], []
        ).append(evento)

    for operacao in operacoes:

        operacao_id = str(
            operacao.get("operacao_id")
        )

        eventos_operacao = eventos_por_operacao.get(
            operacao_id, []
        )

        if not eventos_operacao:
            continue

        dados_snapshot = operacao.get(
            "dados", {}
        )

        item = Lote3044Operacao(
            lote_id=lote.id,

            operacao_id=operacao_id,

            chave_origem=str(
                operacao.get("chave", "")
            ),

            ipoc=str(
                dados_snapshot.get("IPOC", "")
            ),

            dados_snapshot=dados_snapshot
        )

        db.add(item)
        db.flush()

        for evento in eventos_operacao:

            registro = Evento3044(
                lote_operacao_id=item.id,

                tipo_evento=evento["tipo_evento"],

                chave_evento=criar_chave_evento(
                    evento
                ),

                data_evento=evento["data_evento"],

                valor=evento["valor"],

                status="PENDENTE",

                dados_snapshot=evento["dados_snapshot"]
            )

            db.add(registro)


# ============================================================
# GERAR RELATÓRIO CADOC 3044
# ============================================================

@router.post("/gerar")
def gerar_relatorio_3044(

    data_inicio: date,
    data_fim: date,

    db: Session = Depends(get_db),

    current_user=Depends(get_current_user)
):

    if data_inicio > data_fim:

        raise HTTPException(
            status_code=400,
            detail=(
                "A data inicial não pode ser posterior "
                "à data final."
            )
        )

    arquivos_criados = []

    try:

        # ----------------------------------------------------
        # 1. BUSCAR OPERAÇÕES
        # ----------------------------------------------------

        operacoes_originais = buscar_operacoes_3044(
            db,
            data_inicio,
            data_fim
        )

        if not operacoes_originais:

            raise HTTPException(
                status_code=404,
                detail=(
                    "Nenhuma operação encontrada no período."
                )
            )

        # ----------------------------------------------------
        # 2. EXTRAIR EVENTOS
        # ----------------------------------------------------

        eventos = extrair_eventos(
            operacoes_originais
        )

        if not eventos:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Nenhum evento de concessão ou cessão "
                    "encontrado no período."
                )
            )

        # ----------------------------------------------------
        # 3. VERIFICAR DUPLICIDADES
        # ----------------------------------------------------

        bloqueados = verificar_eventos_existentes(
            db,
            eventos
        )

        if bloqueados:

            lotes_conflitantes = {}

            for item in bloqueados:

                lote_id = item["lote_id"]

                if lote_id not in lotes_conflitantes:

                    lotes_conflitantes[lote_id] = {
                        "lote_id": lote_id,
                        "periodo": item["lote_periodo"],
                        "enviado": item["lote_enviado"],
                        "total_eventos": 0
                    }

                lotes_conflitantes[lote_id][
                    "total_eventos"
                ] += 1

            raise HTTPException(
                status_code=409,
                detail={
                    "mensagem": (
                        "Foram encontrados eventos que já "
                        "constam em outros lotes ativos. "
                        "A geração foi bloqueada para evitar "
                        "duplicidade."
                    ),

                    "total_bloqueados": len(bloqueados),

                    "lotes_conflitantes": list(
                        lotes_conflitantes.values()
                    ),

                    "eventos_bloqueados": bloqueados
                }
            )

        # ----------------------------------------------------
        # 4. PREPARAR OPERAÇÕES
        # ----------------------------------------------------

        eventos_liberados = eventos

        operacoes = filtrar_operacoes(
            operacoes_originais,
            eventos_liberados
        )

        if not operacoes:

            raise HTTPException(
                status_code=400,
                detail=(
                    "Nenhuma operação disponível para geração."
                )
            )

        # ----------------------------------------------------
        # 5. GERAR CONTEÚDO
        # ----------------------------------------------------

        data_relatorio = data_fim

        dados_json, erros_json = gerar_json_3044(
            operacoes,
            data_relatorio
        )

        linhas_excel, erros_excel = gerar_linhas_excel_3044(
            operacoes,
            data_relatorio
        )

        # ----------------------------------------------------
        # 6. RESERVAR ID DO LOTE
        # ----------------------------------------------------

        agora = datetime.now()

        lote = Lote3044(

            data_inicio=data_inicio,

            data_fim=data_fim,

            usuario_id=current_user.id,

            usuario_nome=current_user.nome,

            gerado=True,

            gerado_em=agora,

            enviado=False,

            status="ATIVO"
        )

        db.add(lote)
        db.flush()

        # ----------------------------------------------------
        # 7. MONTAR NOMES DOS ARQUIVOS
        # ----------------------------------------------------

        serie = f"{lote.id:03d}"

        data_inicio_nome = data_inicio.strftime(
            "%Y%m%d"
        )

        data_fim_nome = data_fim.strftime(
            "%Y%m%d"
        )

        data_hora_geracao = agora.strftime(
            "%Y%m%d%H%M%S%f"
        )

        identificador = (
            f"CADOC3044{serie}_"
            f"{data_inicio_nome}_"
            f"{data_fim_nome}_"
            f"{data_hora_geracao}"
        )

        nome_json = f"{identificador}.json"

        nome_excel = f"{identificador}.xlsx"

        nome_zip = f"{identificador}.zip"

        caminho_json = EXPORT_DIR / nome_json

        caminho_excel = EXPORT_DIR / nome_excel

        caminho_zip = EXPORT_DIR / nome_zip

        # ----------------------------------------------------
        # 8. EXPORTAR JSON E EXCEL
        # ----------------------------------------------------

        exportar_json_3044(
            dados_json,
            caminho_json
        )

        arquivos_criados.append(caminho_json)

        exportar_excel_3044(
            linhas_excel,
            caminho_excel
        )

        arquivos_criados.append(caminho_excel)

        # ----------------------------------------------------
        # 9. CRIAR PACOTE ZIP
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
                caminho_excel,
                arcname=nome_excel
            )

        arquivos_criados.append(caminho_zip)

        # ----------------------------------------------------
        # 10. VINCULAR ARQUIVOS AO LOTE
        # ----------------------------------------------------

        lote.arquivo_json = nome_json

        lote.arquivo_excel = nome_excel

        lote.arquivo_zip = nome_zip

        # Hashes permanecem sem preenchimento.
        # Não são calculados nesta versão.

        # ----------------------------------------------------
        # 11. SALVAR OPERAÇÕES E EVENTOS
        # ----------------------------------------------------

        salvar_itens_lote(
            db,
            lote,
            operacoes,
            eventos_liberados
        )

        # ----------------------------------------------------
        # 12. CONFIRMAR TRANSAÇÃO
        # ----------------------------------------------------

        db.commit()

        db.refresh(lote)

        # ----------------------------------------------------
        # 13. RETORNO
        # ----------------------------------------------------

        return {

            "sucesso": True,

            "mensagem": (
                "Relatório CADOC 3044 gerado com sucesso."
            ),

            "lote": serializar_lote_3044(lote),

            "periodo": {
                "inicio": data_inicio.isoformat(),
                "fim": data_fim.isoformat()
            },

            "total_encontradas": len(
                operacoes_originais
            ),

            "total_geradas": len(operacoes),

            "total_json": len(
                dados_json["operacoes"]
            ),

            "total_excel": len(
                linhas_excel
            ),

            "total_erros": (
                len(erros_json) + len(erros_excel)
            ),

            "erros_json": erros_json,

            "erros_excel": erros_excel,

            "eventos_bloqueados": [],

            "arquivo_json": nome_json,

            "arquivo_excel": nome_excel,

            "arquivo_zip": nome_zip,

            "download": (
                f"/relatorio-3044/download/{nome_zip}"
            )
        }

    except HTTPException:

        db.rollback()

        for caminho in arquivos_criados:

            if caminho.exists():
                caminho.unlink()

        raise

    except Exception as erro:

        db.rollback()

        for caminho in arquivos_criados:

            if caminho.exists():
                caminho.unlink()

        raise HTTPException(
            status_code=500,
            detail=(
                f"Erro ao gerar relatório: {str(erro)}"
            )
        )


# ============================================================
# HISTÓRICO DE LOTES
# ============================================================

@router.get("/historico")
def historico_lotes_3044(

    db: Session = Depends(get_db),

    current_user=Depends(get_current_user)

):

    lotes = (
        db.query(Lote3044)
        .order_by(
            Lote3044.gerado_em.desc()
        )
        .all()
    )

    return {

        "total": len(lotes),

        "lotes": [
            serializar_lote_3044(lote)
            for lote in lotes
        ]
    }


# ============================================================
# DETALHES DO LOTE
# ============================================================

@router.get("/historico/{lote_id}")
def detalhes_lote_3044(

    lote_id: int,

    db: Session = Depends(get_db),

    current_user=Depends(get_current_user)

):

    lote = (
        db.query(Lote3044)
        .filter(
            Lote3044.id == lote_id
        )
        .first()
    )

    if not lote:

        raise HTTPException(
            status_code=404,
            detail="Lote não encontrado."
        )

    # --------------------------------------------------------
    # CONTAGEM DE OPERAÇÕES
    # --------------------------------------------------------

    total_operacoes = (
        db.query(
            func.count(Lote3044Operacao.id)
        )
        .filter(
            Lote3044Operacao.lote_id == lote_id
        )
        .scalar()
    ) or 0

    # --------------------------------------------------------
    # CONTAGEM DE EVENTOS POR STATUS
    # --------------------------------------------------------

    resultado_status = (
        db.query(
            Evento3044.status,
            func.count(Evento3044.id)
        )
        .join(
            Lote3044Operacao,
            Evento3044.lote_operacao_id
            == Lote3044Operacao.id
        )
        .filter(
            Lote3044Operacao.lote_id == lote_id
        )
        .group_by(
            Evento3044.status
        )
        .all()
    )

    eventos_por_status = {
        "PENDENTE": 0,
        "ENVIADO": 0,
        "SUBSTITUIDO": 0
    }

    total_eventos = 0

    for status, quantidade in resultado_status:

        eventos_por_status[status] = quantidade

        total_eventos += quantidade

    # --------------------------------------------------------
    # RETORNO RESUMIDO
    # --------------------------------------------------------

    return {

        "lote": serializar_lote_3044(lote),

        "total_operacoes": total_operacoes,

        "total_eventos": total_eventos,

        "eventos_por_status": eventos_por_status,

        "download": (
            f"/relatorio-3044/download/{lote.arquivo_zip}"
            if lote.arquivo_zip else None
        )
    }



# ============================================================
# EXCLUIR LOTE NÃO ENVIADO
# ============================================================

@router.delete("/historico/{lote_id}")
def excluir_lote_3044(

    lote_id: int,

    db: Session = Depends(get_db),

    current_user=Depends(get_current_user)

):

    arquivos = []

    try:

        # ----------------------------------------------------
        # 1. LOCALIZAR LOTE
        # ----------------------------------------------------

        lote = (
            db.query(Lote3044)
            .filter(
                Lote3044.id == lote_id
            )
            .with_for_update()
            .first()
        )

        if not lote:

            raise HTTPException(
                status_code=404,
                detail="Lote não encontrado."
            )

        # ----------------------------------------------------
        # 2. VALIDAR SE PODE EXCLUIR
        # ----------------------------------------------------

        if lote.enviado:

            raise HTTPException(
                status_code=409,
                detail=(
                    "Não é possível excluir um lote "
                    "que já foi enviado ao BACEN."
                )
            )

        if lote.status != "ATIVO":

            raise HTTPException(
                status_code=409,
                detail=(
                    "Não é possível excluir um lote "
                    "que foi substituído ou está inativo."
                )
            )

        # ----------------------------------------------------
        # 3. LOCALIZAR ARQUIVOS
        # ----------------------------------------------------

        nomes_arquivos = [
            lote.arquivo_json,
            lote.arquivo_excel,
            lote.arquivo_zip
        ]

        for nome in nomes_arquivos:

            if nome:

                # Proteção contra caminhos inválidos
                if Path(nome).name != nome:

                    raise HTTPException(
                        status_code=400,
                        detail="Nome de arquivo inválido."
                    )

                caminho = EXPORT_DIR / nome

                if caminho.exists() and caminho.is_file():

                    arquivos.append(caminho)

        # ----------------------------------------------------
        # 4. LOCALIZAR OPERAÇÕES DO LOTE
        # ----------------------------------------------------

        operacoes = (
            db.query(Lote3044Operacao)
            .filter(
                Lote3044Operacao.lote_id == lote_id
            )
            .all()
        )

        operacoes_ids = [
            operacao.id
            for operacao in operacoes
        ]

        # ----------------------------------------------------
        # 5. EXCLUIR EVENTOS
        # ----------------------------------------------------

        if operacoes_ids:

            db.query(Evento3044).filter(
                Evento3044.lote_operacao_id.in_(
                    operacoes_ids
                )
            ).delete(
                synchronize_session=False
            )

        # ----------------------------------------------------
        # 6. EXCLUIR OPERAÇÕES
        # ----------------------------------------------------

        db.query(Lote3044Operacao).filter(
            Lote3044Operacao.lote_id == lote_id
        ).delete(
            synchronize_session=False
        )

        # ----------------------------------------------------
        # 7. EXCLUIR LOTE
        # ----------------------------------------------------

        db.delete(lote)

        db.flush()

        # ----------------------------------------------------
        # 8. CONFIRMAR TRANSAÇÃO
        # ----------------------------------------------------

        db.commit()

        # ----------------------------------------------------
        # 9. EXCLUIR ARQUIVOS FÍSICOS
        # ----------------------------------------------------

        erros_arquivos = []

        for caminho in arquivos:

            try:

                if caminho.exists():

                    caminho.unlink()

            except OSError:

                erros_arquivos.append(caminho.name)

        # ----------------------------------------------------
        # 10. RETORNO
        # ----------------------------------------------------

        return {

            "sucesso": True,

            "mensagem": (
                "Lote excluído com sucesso. "
                "Os eventos estão liberados para nova geração."
            ),

            "lote_id": lote_id,

            "arquivos_excluidos": [
                caminho.name
                for caminho in arquivos
                if not caminho.exists()
            ],

            "erros_arquivos": erros_arquivos

        }

    except HTTPException:

        db.rollback()

        raise

    except Exception as erro:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Erro ao excluir lote: {str(erro)}"
        )


# ============================================================
# CONFIRMAR ENVIO AO BACEN
# ============================================================

@router.post("/historico/{lote_id}/enviar")
def confirmar_envio_lote_3044(

    lote_id: int,

    dados: ConfirmarEnvio3044,

    db: Session = Depends(get_db),

    current_user=Depends(get_current_user)

):

    protocolo = dados.protocolo_bacen.strip()

    if not protocolo:

        raise HTTPException(
            status_code=400,
            detail="O protocolo BACEN é obrigatório."
        )

    try:

        # ----------------------------------------------------
        # 1. LOCALIZAR LOTE
        # ----------------------------------------------------

        lote = (
            db.query(Lote3044)
            .filter(
                Lote3044.id == lote_id
            )
            .with_for_update()
            .first()
        )

        if not lote:

            raise HTTPException(
                status_code=404,
                detail="Lote não encontrado."
            )

        # ----------------------------------------------------
        # 2. VALIDAR SITUAÇÃO
        # ----------------------------------------------------

        if lote.status != "ATIVO":

            raise HTTPException(
                status_code=400,
                detail=(
                    "Não é possível enviar um lote substituído."
                )
            )

        if lote.enviado:

            raise HTTPException(
                status_code=409,
                detail=(
                    "Este lote já foi confirmado como enviado."
                )
            )

        # ----------------------------------------------------
        # 3. BUSCAR EVENTOS DO LOTE
        # ----------------------------------------------------

        eventos = (
            db.query(Evento3044)
            .join(
                Lote3044Operacao,
                Evento3044.lote_operacao_id
                == Lote3044Operacao.id
            )
            .filter(
                Lote3044Operacao.lote_id == lote_id
            )
            .all()
        )

        if not eventos:

            raise HTTPException(
                status_code=400,
                detail=(
                    "O lote não possui eventos registrados."
                )
            )

        # ----------------------------------------------------
        # 4. VALIDAR SE ALGUM EVENTO JÁ FOI ENVIADO
        #    EM OUTRO LOTE
        # ----------------------------------------------------

        for evento in eventos:

            existente = (
                db.query(Evento3044)
                .join(
                    Lote3044Operacao,
                    Evento3044.lote_operacao_id
                    == Lote3044Operacao.id
                )
                .join(
                    Lote3044,
                    Lote3044Operacao.lote_id
                    == Lote3044.id
                )
                .filter(
                    Evento3044.chave_evento
                    == evento.chave_evento,

                    Evento3044.status == "ENVIADO",

                    Lote3044Operacao.lote_id != lote_id,

                    Lote3044.status == "ATIVO"
                )
                .first()
            )

            if existente:

                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"O evento {evento.tipo_evento} "
                        f"da operação já consta como enviado "
                        f"em outro lote."
                    )
                )

        # ----------------------------------------------------
        # 5. REGISTRAR ENVIO
        # ----------------------------------------------------

        agora = datetime.utcnow()

        for evento in eventos:

            evento.status = "ENVIADO"

            evento.protocolo_bacen = protocolo

            evento.enviado_em = agora

        lote.enviado = True

        lote.protocolo_bacen = protocolo

        lote.enviado_em = agora

        lote.usuario_envio_id = current_user.id

        lote.usuario_envio_nome = current_user.nome

        # ----------------------------------------------------
        # 6. CONFIRMAR TRANSAÇÃO
        # ----------------------------------------------------

        db.commit()

        db.refresh(lote)

        return {

            "sucesso": True,

            "mensagem": (
                "Envio ao BACEN registrado com sucesso."
            ),

            "lote": serializar_lote_3044(lote)

        }

    except HTTPException:

        db.rollback()

        raise

    except Exception as erro:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=(
                f"Erro ao confirmar envio: {str(erro)}"
            )
        )


# ============================================================
# DOWNLOAD DO PACOTE ZIP
# ============================================================

@router.get("/download/{nome_arquivo}")
def download_relatorio_3044(

    nome_arquivo: str,

    db: Session = Depends(get_db),

    current_user=Depends(get_current_user)

):

    # --------------------------------------------------------
    # 1. VALIDAR NOME DO ARQUIVO
    # --------------------------------------------------------

    if Path(nome_arquivo).name != nome_arquivo:

        raise HTTPException(
            status_code=400,
            detail="Nome de arquivo inválido."
        )

    # --------------------------------------------------------
    # 2. LOCALIZAR LOTE
    # --------------------------------------------------------

    lote = (
        db.query(Lote3044)
        .filter(
            Lote3044.arquivo_zip == nome_arquivo
        )
        .first()
    )

    if not lote:

        raise HTTPException(
            status_code=404,
            detail=(
                "Arquivo não encontrado no histórico."
            )
        )

    # --------------------------------------------------------
    # 3. VERIFICAR ARQUIVO NO SERVIDOR
    # --------------------------------------------------------

    caminho = EXPORT_DIR / nome_arquivo

    if not caminho.exists() or not caminho.is_file():

        raise HTTPException(
            status_code=404,
            detail=(
                "Arquivo não encontrado no servidor."
            )
        )

    # --------------------------------------------------------
    # 4. DISPONIBILIZAR DOWNLOAD
    # --------------------------------------------------------

    return FileResponse(

        path=caminho,

        filename=nome_arquivo,

        media_type="application/zip"

    )
