import logging
import re
import time
from pathlib import Path
from typing import Generator

import requests
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    TimeoutException,
)
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.settings import settings
from domain.colaborador import Colaborador
from utils.driver_factory import DriverFactory
from utils.excel_utils import ExcelUtils
from utils.selenium_utils import SeleniumUtils

log = logging.getLogger(__name__)


class AtestadoScraper:
    def __init__(self, driver):
        self._driver = driver
        self._wait = WebDriverWait(driver, settings.MASK_TIMEOUT)
        self._short_wait = WebDriverWait(driver, settings.SHORT_WAIT_TIMEOUT)

    def login(self) -> None:
        SeleniumUtils.login(self._driver)

    def navegar_para_aba(self, mes: int) -> None:
        self._driver.get(settings.APONTAMENTO_URL)
        SeleniumUtils.esperar_carregamento(self._wait)

        campo_busca = self._wait.until(EC.element_to_be_clickable((By.ID, "ComboBoxCampo-inputEl")))
        campo_busca.send_keys(settings.CAMPO_BUSCA)
        time.sleep(0.5)
        ActionChains(self._driver).send_keys(Keys.ENTER).perform()

        query_busca = self._wait.until(EC.element_to_be_clickable((By.ID, "ComboBoxQuery-inputEl")))
        query_busca.send_keys(settings.NOME_FUNCIONARIO)
        ActionChains(self._driver).send_keys(Keys.ENTER).perform()
        time.sleep(1)

        self._wait.until(EC.element_to_be_clickable((By.ID, "checkbox-1014-displayEl"))).click()
        SeleniumUtils.esperar_carregamento(self._wait)

        campo_mes = self._wait.until(EC.presence_of_element_located((By.ID, "NumberFieldMes-inputEl")))
        campo_mes.click()
        time.sleep(0.2)
        campo_mes.send_keys(Keys.CONTROL + "a")
        time.sleep(0.2)
        campo_mes.send_keys(str(mes))
        campo_mes.send_keys(Keys.TAB)
        time.sleep(2)

        self._wait.until(EC.element_to_be_clickable((By.ID, "ButtonBuscar-btnIconEl"))).click()
        SeleniumUtils.esperar_carregamento(self._wait)
        log.info("Filtros aplicados — mês %d.", mes)
        time.sleep(10)
        campo_motivo = self._wait.until(EC.presence_of_element_located((By.XPATH, "(//input[@data-ref='inputEl'])[17]")))
        campo_motivo.send_keys("ATESTADO")

        campo_status = self._wait.until(EC.presence_of_element_located((By.XPATH, "(//input[@data-ref='inputEl'])[10]")))
        campo_status.send_keys("AGUARDANDO ANÁLISE")

        for e in range(2):
            self._wait.until(EC.element_to_be_clickable((By.XPATH, "//span[text()='Data']"))).click()

        time.sleep(2)
        DriverFactory.change_download_directory(self._driver, Path(settings.PROJECT_DIR) / "database")
        self._wait.until(EC.element_to_be_clickable((By.XPATH, "//span[text()='Exportar']"))).click()

        time.sleep(2)

    def get_colaboradores_teste(self, mes: int, smartsheet, nome, data_jornada) -> Generator[tuple[Colaborador, Path | None], None, None]:
        try:
            SeleniumUtils.close_modal_document(self._driver)

            campo_nome = self._wait.until(EC.presence_of_element_located((By.XPATH, "(//input[@data-ref='inputEl'])[13]")))
            campo_nome.clear()
            campo_nome.send_keys(nome)

            campo_data_jornada = self._wait.until(EC.presence_of_element_located((By.XPATH, "(//input[@data-ref='inputEl'])[11]")))
            campo_data_jornada.clear()
            campo_data_jornada.send_keys(data_jornada)

            time.sleep(2)
            colaborador = self._scrape_linha(1)

            log.debug("_scrape_linha retornou %r.", colaborador)

            print('indo detalhar')
            self._wait.until(EC.element_to_be_clickable((By.XPATH, f"(//span[@data-ref='btnEl' and @role='presentation' and @class='x-btn-button x-btn-button-default-toolbar-small  x-btn-no-text x-btn-icon x-btn-icon-left x-btn-button-center '])[{1}]"))).click()
            time.sleep(2)

            self._wait.until(EC.presence_of_element_located((By.XPATH, "//span[text()='Detalhar']")))
            for item in self._driver.find_elements(By.XPATH, "//span[text()='Detalhar']"):
                if item.is_displayed():
                    item.click()
                    break
            time.sleep(2)

            self._wait.until(EC.visibility_of_element_located((By.ID, "wndMarcacoes")))
            time.sleep(2)

            log.debug("Modal aberto, enriquecendo dados.")

            self._enriquecer_modal(colaborador)
            log.debug("Modal enriquecido, baixando documento.")

            doc_path = self._baixar_documento(colaborador, 1)

            yield colaborador, doc_path
        except Exception as exc:
            print(f"Erro inesperado: {exc}")

    def aprovar_documento(self, cid, motivo_lancar, conselho_regional) -> bool:
        try:
            self._wait.until(EC.visibility_of_element_located((By.ID, "wndMarcacoes")))
        except TimeoutException:
            log.warning("aprovar_documento: modal não está visível.")
            return False

        # Sem o motivo correto o documento não pode ser aprovado.
        try:
            SeleniumUtils.validacao_motivo(self._driver, motivo_lancar, conselho_regional)
        except (TimeoutException, ElementClickInterceptedException) as exc:
            log.warning("aprovar_documento: não foi possível ajustar o motivo: %s", exc)
            return False

        try:
            if cid is not None:
                campo_obs = self._wait.until(EC.presence_of_element_located((By.XPATH, "//textarea[@id='TextAreaObsAnalista-inputEl']")))
                campo_obs.send_keys(f"CID: {cid}")
            botao = self._wait.until(EC.presence_of_element_located((By.ID, "ButtonAprovar")))
            self._driver.execute_script("arguments[0].click();", botao)

            self._short_wait.until(EC.element_to_be_clickable((By.XPATH, "//span[text()='Sim']"))).click()
            self._short_wait.until(EC.element_to_be_clickable((By.XPATH, "//span[text()='OK']"))).click()
            time.sleep(settings.POST_ACTION_SLEEP)
            time.sleep(5)
            return True
            
        except TimeoutException:
            log.warning("aprovar_documento: botões Sim/OK não encontrados.")
            return False

    def fechar_modal(self) -> None:
        try:
            SeleniumUtils.fechar_modal(self._driver, self._wait)
        except Exception as exc:
            log.warning("fechar_modal falhou: %s", exc)
            time.sleep(200)
        

    # ------------------------------------------------------------------
    # Métodos privados
    # ------------------------------------------------------------------

    def _scrape_linha(self, line) -> Colaborador | None:

        elemento_nome = self._driver.find_element(
            By.XPATH,f"(((//div[@class='x-grid-item-container'])[1]//table)[{line}]//td//div)[10]"
        )

        nome = re.sub(r'^\d+\s*-\s*', '', elemento_nome.text)

        elemento_cr = self._driver.find_element(
            By.XPATH,f"(((//div[@class='x-grid-item-container'])[2]//table)[{line}]//td//div)[2]"
        )

        elemento_motivo_abono = self._driver.find_element(
            By.XPATH,f"(((//div[@class='x-grid-item-container'])[2]//table)[{line}]//td//div)[3]"
        )

        elemento_observacao = self._driver.find_element(
            By.XPATH,f"(((//div[@class='x-grid-item-container'])[2]//table)[{line}]//td//div)[4]"
        )

        elemento_data_base = self._driver.find_element(
            By.XPATH,f"(((//div[@class='x-grid-item-container'])[1]//table)[{line}]//td//div)[8]"
        )

        colaborador = Colaborador()
        colaborador.nome = nome
        colaborador.cr = elemento_cr.text
        colaborador.motivo_abono = elemento_motivo_abono.text or None
        colaborador.observacao = elemento_observacao.text or None
        colaborador.data_base = elemento_data_base.text or None

        dias_str = self._driver.find_element(
            By.XPATH,f"(((//div[@class='x-grid-item-container'])[2]//table)[{line}]//td//div)[12]"
        )
        try:
            colaborador.dias_abonados = int(dias_str.text) if dias_str.text else None
        except ValueError:
            colaborador.dias_abonados = None

        return colaborador

    def _abrir_detalhar(self, locked_row) -> bool:
        SeleniumUtils.esperar_carregamento(self._wait)
        time.sleep(1)
        try:
            botao_acoes = locked_row.find_element(By.CSS_SELECTOR, "a.x-btn")
            try:
                self._wait.until(EC.element_to_be_clickable(botao_acoes)).click()
            except (ElementClickInterceptedException, TimeoutException):
                SeleniumUtils.esperar_carregamento(self._wait)
                time.sleep(2)
                self._driver.execute_script("arguments[0].click();", botao_acoes)

            time.sleep(3)

            for item in self._driver.find_elements(By.XPATH, "//span[text()='Detalhar']"):
                if item.is_displayed():
                    item.click()
                    return True

            return False
        except Exception as exc:
            log.warning("_abrir_detalhar falhou: %s", exc)
            return False

    def _enriquecer_modal(self, colaborador: Colaborador) -> None:
        colaborador.nome = SeleniumUtils.get_field_text(self._driver, "Registro_Colaborador-inputEl") or colaborador.nome
        colaborador.matricula = SeleniumUtils.get_field_text(self._driver, "Registro_Matricula-inputEl") or colaborador.matricula
        colaborador.filial = SeleniumUtils.get_field_text(self._driver, "Registro_Filial-inputEl") or colaborador.filial
        colaborador.cr = SeleniumUtils.get_field_text(self._driver, "Registro_CrComDescricao-inputEl") or colaborador.cr
        colaborador.data_base = SeleniumUtils.get_field_value(self._driver, "DateFieldDataJornada-inputEl") or colaborador.data_base
        colaborador.motivo_abono = SeleniumUtils.get_field_value(self._driver, "ComboBoxMotivoSolicitanteId-inputEl") or colaborador.motivo_abono
        colaborador.horas_abono = SeleniumUtils.get_field_value(self._driver, "TimeFieldHorasSolicitadas-inputEl") or colaborador.horas_abono
        colaborador.observacao = SeleniumUtils.get_field_value(self._driver, "TextAreaObs-inputEl") or colaborador.observacao

        if colaborador.nome and colaborador.cr:
            colaborador.cpf = ExcelUtils.buscar_cpf(colaborador.nome, colaborador.cr)

    def _baixar_documento(self, colaborador: Colaborador, indice: int) -> Path | None:
        try:
            self._short_wait.until(EC.presence_of_element_located((By.ID, "IframeDocumento")))
            url = self._driver.find_element(By.ID, "IframeDocumento").get_attribute("src")
            if not url:
                log.warning("Iframe sem src — sem documento.")
                return None

            session = requests.Session()
            for cookie in self._driver.get_cookies():
                session.cookies.set(cookie["name"], cookie["value"])

            resp = session.get(url, timeout=30)
            resp.raise_for_status()

            content_type = resp.headers.get("Content-Type", "")
            ext = ".pdf" if ("pdf" in content_type or resp.content[:4] == b"%PDF") else ".jpg"

            settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
            nome_arquivo = f"{indice:03d}_{(colaborador.nome or 'sem_nome').replace(' ', '_')}{ext}"
            caminho = settings.STORAGE_DIR / nome_arquivo
            caminho.write_bytes(resp.content)

            log.info("Documento salvo: %s", caminho)
            return caminho

        except Exception as exc:
            log.warning("Falha ao baixar documento: %s", exc)
            return None
