import logging
from pathlib import Path

from core.settings import settings
from domain.colaborador import Colaborador
from domain.validator import Validator
from Infrastructure.openai.openai_client import OpenAIClient
from Infrastructure.qrcode.qr_checker import QRCodeChecker
from utils.file_utils import FileUtils

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)-8s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

_EXTENSOES_SUPORTADAS = (".pdf", ".png", ".jpg", ".jpeg")


def _buscar_documento(diretorio: Path) -> Path | None:
    if not diretorio.exists():
        return None
    for arquivo in sorted(diretorio.iterdir()):
        if arquivo.suffix.lower() in _EXTENSOES_SUPORTADAS:
            return arquivo
    return None


def main():
    # Defina aqui os dados do colaborador para o teste
    colaborador = Colaborador()
    colaborador.nome = "JUCIMARA ALVES FEITOSA DE PAUL"
    colaborador.cpf = "026110677082"
    colaborador.motivo_abono = "ATESTADO MÉDICO"
    colaborador.data_base = "06/11/2026"
    colaborador.dias_abonados = 1

    doc_path = _buscar_documento(settings.STORAGE_TESTE_DIR)
    if doc_path is None:
        logger.error("Nenhum documento encontrado em %s", settings.STORAGE_TESTE_DIR)
        return

    logger.info("Analisando documento: %s", doc_path.name)

    client = OpenAIClient()
    qr_checker = QRCodeChecker()
    validator = Validator()

    metadados = FileUtils.extrair_metadados(doc_path)
    documento = client.analyze_document(doc_path, colaborador, metadados)
    print(f"  Título:          {documento.titulo_documento}")
    print(f"  Nome doc:        {documento.nome}")
    print(f"  CPF doc:         {documento.cpf}")
    print(f"  Data base:       {documento.data_base}")
    print(f"  Dias abonados:   {documento.dias_abonados}")
    print(f"  CID:             {documento.cid}")
    print(f"  Recusa prévia:   {documento.recusa_previa}")
    print(f"  Identif. médico: {documento.identificacao_medico} ({documento.marca_fisica_profissional or 'sem marca física'})")
    print(f"  Conselho regional: {documento.conselho_regional}")
    print(f"  Recusa metadados: {documento.recusa_metadados} ({documento.motivo_recusa_metadados or 'sem motivo'})")
    print(f"  Recusa edição visual: {documento.recusa_edicao_visual} ({documento.motivo_recusa_edicao_visual or 'sem motivo'})")
    print(f"  Tentativa de instrução: {documento.tentativa_instrucao} ({documento.trecho_instrucao or 'sem trecho'})")

    logger.info("Verificando QR Code do documento...")
    possui_qrcode = qr_checker.possui_qrcode(doc_path)
    if possui_qrcode:
        logger.warning("Resultado QR Code: QR Code encontrado (documento será reprovado)")
    else:
        logger.info("Resultado QR Code: nenhum QR Code encontrado")

    resultado = validator.validar(colaborador, documento, possui_qrcode)
    print(f"\n  → {'Aprovado' if resultado.aprovado else 'Reprovado'}: {resultado.motivo}")
    if resultado.observacao:
        print(f"  ⚠ Observação: {resultado.observacao}")


if __name__ == "__main__":
    main()
