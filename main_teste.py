import logging
from pathlib import Path

from core.settings import settings
from domain.colaborador import Colaborador
from domain.validator import Validator
from Infrastructure.openai.openai_client import OpenAIClient
from Infrastructure.qrcode.qr_checker import QRCodeChecker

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
    colaborador.nome = "Richard Gabriel alves fontanella"
    colaborador.cpf = "05061616090"
    colaborador.motivo_abono = "ATESTADO MÉDICO"
    colaborador.data_base = "01/06/2026"
    colaborador.dias_abonados = 1

    doc_path = _buscar_documento(settings.STORAGE_TESTE_DIR)
    if doc_path is None:
        logger.error("Nenhum documento encontrado em %s", settings.STORAGE_TESTE_DIR)
        return

    logger.info("Analisando documento: %s", doc_path.name)

    client = OpenAIClient()
    qr_checker = QRCodeChecker()
    validator = Validator()

    documento = client.analyze_document(doc_path, colaborador)
    print(f"  Título:          {documento.titulo_documento}")
    print(f"  Nome doc:        {documento.nome}")
    print(f"  CPF doc:         {documento.cpf}")
    print(f"  Data base:       {documento.data_base}")
    print(f"  Dias abonados:   {documento.dias_abonados}")
    print(f"  CID:             {documento.cid}")
    print(f"  Recusa prévia:   {documento.recusa_previa}")
    print(f"  Identif. médico: {documento.identificacao_medico}")

    logger.info("Verificando QR Code do documento...")
    qr_valido = qr_checker.verificar(doc_path)
    if qr_valido is None:
        logger.info("Resultado QR Code: nenhum QR Code encontrado")
    elif qr_valido:
        logger.info("Resultado QR Code: válido")
    else:
        logger.warning("Resultado QR Code: inválido")

    resultado = validator.validar(colaborador, documento, qr_valido)
    print(f"\n  → {'Aprovado' if resultado.aprovado else 'Reprovado'}: {resultado.motivo}")
    if resultado.observacao:
        print(f"  ⚠ Observação: {resultado.observacao}")


if __name__ == "__main__":
    main()
