import logging
from datetime import date
import time

from domain.validator import Validator
from Infrastructure.openai.openai_client import OpenAIClient
from Infrastructure.qrcode.qr_checker import QRCodeChecker
from Infrastructure.selenium.scraper import AtestadoScraper
from Infrastructure.smartsheet.smartsheet_client import SmartsheetClient
from utils.driver_factory import DriverFactory
from utils.excel_utils import ExcelUtils
from utils.file_utils import FileUtils

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)-8s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

log = logging.getLogger(__name__)

_MOTIVOS_ACEITOS = {"ATESTADO MÉDICO", "ATESTADO ODONTOLÓGICO"}


def main():
    driver = DriverFactory.get_driver()

    scraper = AtestadoScraper(driver)
    client = OpenAIClient()
    qr_checker = QRCodeChecker()
    validator = Validator()
    smartsheet = SmartsheetClient()
    mes = date.today().month

    try:
        scraper.login()
        scraper.navegar_para_aba(mes)

        df_pendentes = ExcelUtils.carregar_planilha_database()

        for _, linha in df_pendentes.iterrows():
            nome = linha["Colaborador"]
            data_jornada = linha["JornadaData"]

            if not nome or not data_jornada:
                continue

            if smartsheet.ja_existe(nome, data_jornada):
                continue

            log.info("Não encontrado no Smartsheet — Colaborador: %s | JornadaData: %s", nome, data_jornada)

            for colaborador, doc_path in scraper.get_colaboradores_teste(mes, smartsheet, nome, data_jornada):
                print(f"\n{'─' * 55}")
                print(f"  Colaborador: {colaborador}")

                motivo_upper = (colaborador.motivo_abono or "").upper().strip()
                if motivo_upper not in _MOTIVOS_ACEITOS:
                    print(f"  Motivo fora de escopo: {colaborador.motivo_abono!r} — pulando.")
                    scraper.fechar_modal()
                    smartsheet.adicionar_linha(
                        nome=colaborador.nome or "",
                        resultado="Reprovado",
                        motivo="Fora de escopo",
                        data_base=colaborador.data_base or "",
                    )
                    continue

                if doc_path is None:
                    print("  Sem documento — pulando.")
                    scraper.fechar_modal()
                    smartsheet.adicionar_linha(
                        nome=colaborador.nome or "",
                        resultado="Reprovado",
                        motivo="Documento não encontrado",
                        data_base=colaborador.data_base or "",
                    )
                    continue

                documento = client.analyze_document(doc_path, colaborador)
                qr_valido = qr_checker.verificar(doc_path)
                print(f"  Título:        {documento.titulo_documento}")
                print(f"  Nome doc:      {documento.nome}")
                print(f"  CPF doc:       {documento.cpf}")
                print(f"  Data base:     {documento.data_base}")
                print(f"  Dias abonados: {documento.dias_abonados}")
                print(f"  CID:           {documento.cid}")
                print(f"  Recusa prévia: {documento.recusa_previa}")
                print(f"  Identif. médico: {documento.identificacao_medico}")
                print(f"  QR Code:       {'não encontrado' if qr_valido is None else ('válido' if qr_valido else 'inválido')}")

                resultado = validator.validar(colaborador, documento, qr_valido)
                print(f"  → {'Aprovado' if resultado.aprovado else 'Reprovado'}: {resultado.motivo}")
                if resultado.observacao:
                    print(f"  ⚠ Observação: {resultado.observacao}")

                if resultado.aprovado:
                    scraper.aprovar_documento(documento.cid)
                else:
                    pass
                    # scraper.fechar_modal()

                smartsheet.adicionar_linha(
                    nome=colaborador.nome or "",
                    resultado="Aprovado" if resultado.aprovado else "Reprovado",
                    motivo="" if resultado.aprovado else resultado.motivo,
                    data_base=colaborador.data_base or "",
                    observacao=resultado.observacao,
                )
                FileUtils.clean_storage()

    finally:
        driver.quit()


if __name__ == "__main__":
    while True:
        try:
            main()
            time.sleep(60)
        except:
            pass
        
