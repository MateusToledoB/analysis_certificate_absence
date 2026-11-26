import time
import logging

from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.settings import settings

log = logging.getLogger(__name__)

_PAUSA_TESTE_MOTIVO = 15


class SeleniumUtils:
    
    MOTIVOS_LANCAR = ["ATESTADO ODONTOLÓGICO", "ATESTADO MÉDICO"]

    @staticmethod
    def login(driver) -> None:
        driver.get(settings.PORTAL_URL)

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "txtUsername-inputEl"))
        ).send_keys(settings.USERNAME_PORTAL)

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "txtPassword-inputEl"))
        ).send_keys(settings.PASSWORD_PORTAL)

        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//*[text()='Entrar']"))
        ).click()

        try:
            driver.find_element(By.XPATH, "//*[@id='cienteClick-btnInnerEl']").click()
        except Exception:
            pass

    @staticmethod
    def iframe_acess(driver, xpath_iframe) -> None:
        try:
            WebDriverWait(driver, 10).until(
                EC.frame_to_be_available_and_switch_to_it((By.XPATH, xpath_iframe))
            )
            return
        except Exception:
            pass

        for iframe in driver.find_elements("tag name", "iframe"):
            driver.switch_to.default_content()
            driver.switch_to.frame(iframe)
            try:
                WebDriverWait(driver, 5).until(
                    EC.frame_to_be_available_and_switch_to_it((By.XPATH, xpath_iframe))
                )
                return
            except Exception:
                pass

        raise Exception("Iframe não encontrado com o xpath informado")

    @staticmethod
    def esperar_carregamento(wait: WebDriverWait) -> None:
        try:
            wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, "div.x-mask")))
            time.sleep(0.5)
        except TimeoutException:
            pass

    @staticmethod
    def get_cell_text(row, col_fragment: str) -> str:
        try:
            cel = row.find_element(By.CSS_SELECTOR, f"td[data-columnid*='{col_fragment}']")
            return (cel.get_attribute("data-qtip") or cel.text or "").strip()
        except NoSuchElementException:
            return ""

    @staticmethod
    def get_element_xpath(driver, element) -> str:
        try:
            return driver.execute_script(
                """
                function absoluteXPath(el) {
                    if (!el || el.nodeType !== Node.ELEMENT_NODE) return "";
                    var parts = [];
                    while (el && el.nodeType === Node.ELEMENT_NODE) {
                        var index = 1;
                        var sibling = el.previousElementSibling;
                        while (sibling) {
                            if (sibling.nodeName === el.nodeName) index++;
                            sibling = sibling.previousElementSibling;
                        }
                        parts.unshift(el.nodeName.toLowerCase() + "[" + index + "]");
                        el = el.parentElement;
                    }
                    return "/" + parts.join("/");
                }
                return absoluteXPath(arguments[0]);
                """,
                element,
            )
        except Exception:
            return ""

    @staticmethod
    def get_field_text(driver, element_id: str) -> str:
        try:
            el = driver.find_element(By.ID, element_id)
            return (el.get_attribute("textContent") or el.text or "").strip()
        except NoSuchElementException:
            return ""

    @staticmethod
    def get_field_value(driver, element_id: str) -> str:
        try:
            el = driver.find_element(By.ID, element_id)
            return (el.get_attribute("value") or "").strip()
        except NoSuchElementException:
            return ""

    @staticmethod
    def fechar_modal(driver, wait: WebDriverWait) -> None:
        try:
            wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "div.x-tool-close"))).click()
        except Exception:
            try:
                el = driver.find_element(By.CSS_SELECTOR, "div.x-tool-close")
                driver.execute_script("arguments[0].click();", el)
            except Exception:
                log.warning("fechar_modal: não foi possível fechar.")

        try:
            wait.until(EC.invisibility_of_element_located((By.ID, "wndMarcacoes")))
            SeleniumUtils.esperar_carregamento(wait)
    
        except TimeoutException:
            pass

    @staticmethod
    def ir_proxima_pagina(driver, wait: WebDriverWait) -> bool:
        pagina_atual = SeleniumUtils._pagina_atual(driver)
        log.info("========== AVANCANDO PARA A PROXIMA PAGINA (pagina atual: %s) ==========", pagina_atual)
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "(//span[@data-ref='btnWrap' and @class='x-btn-wrap x-btn-wrap-default-toolbar-small '])[3]"))
        ).click()

        time.sleep(settings.GRID_RELOAD_WAIT)
        return True

    @staticmethod
    def _pagina_atual(driver) -> int | None:
        try:
            inp = driver.find_element(By.CSS_SELECTOR, "input.x-form-field[role='spinbutton']")
            val = inp.get_attribute("value") or inp.get_attribute("aria-valuenow")
            return int(val) if val and val.isdigit() else None
        except Exception:
            return None

    def close_modal_document(driver):
        driver.implicitly_wait(0)
        try:
            try:
                botao_fechar_detalhes_solicitacao = WebDriverWait(driver, 1).until(
                    EC.visibility_of_element_located(
                        (By.XPATH, "//div[@data-qtip='Close dialog']")
                    )
                )
                botao_fechar_detalhes_solicitacao.click()
            except:

                botao_fechar_detalhes_solicitacao = WebDriverWait(driver, 1).until(
                        EC.visibility_of_element_located(
                            (By.XPATH, "(//div[@data-qtip='Close dialog'])[2]")
                        )
                )
                botao_fechar_detalhes_solicitacao.click()
        except Exception as e:
            pass
        finally:
            driver.implicitly_wait(10)

    @staticmethod
    def _avisar_alteracao_motivo(motivo_atual, novo_motivo) -> None:
        # TESTE: pausa para acompanhar a alteração na tela. Remover depois de validar.
        log.warning("=" * 70)
        log.warning(">>>>>>>>>> ATENÇÃO: O MOTIVO DO ANALISTA SERÁ ALTERADO <<<<<<<<<<")
        log.warning("DE: %r | PARA: %r", motivo_atual, novo_motivo)
        log.warning("Pausando %d segundos antes de alterar...", _PAUSA_TESTE_MOTIVO)
        log.warning("=" * 70)
        time.sleep(_PAUSA_TESTE_MOTIVO)

    @staticmethod
    def validacao_motivo(driver, motivo_lancar, conselho_regional):
        
        if conselho_regional == None:
            log.info("validacao_motivo: conselho regional não identificado — motivo mantido.")
        else:
            motivo_analista = WebDriverWait(driver, 10).until(
                EC.visibility_of_element_located(
                    (By.ID, "ComboBoxMotivoSolicitanteId-inputEl")
                )
            ).get_attribute("value")
            log.info(
                "validacao_motivo: conselho regional=%s | motivo lido em ComboBoxMotivoSolicitanteId=%r",
                conselho_regional,
                motivo_analista,
            )

            if conselho_regional == "medico" and motivo_analista != "ATESTADO MÉDICO":
                SeleniumUtils._avisar_alteracao_motivo(motivo_analista, "ATESTADO MÉDICO")

                WebDriverWait(driver, 1).until(
                        EC.visibility_of_element_located(
                            (By.XPATH, "//div[@id='ComboBoxMotivoAnalistaId-trigger-picker']")
                        )
                ).click()
            
            
                WebDriverWait(driver, 1).until(
                        EC.visibility_of_element_located(
                            (By.XPATH, "//li[normalize-space()='ATESTADO MÉDICO']")
                        )
                ).click()
                log.info("validacao_motivo: clique em 'ATESTADO MÉDICO' realizado.")

            if conselho_regional == "odontologico" and motivo_analista != "ATESTADO ODONTOLÓGICO":
                SeleniumUtils._avisar_alteracao_motivo(motivo_analista, "ATESTADO ODONTOLÓGICO")

                WebDriverWait(driver, 1).until(
                        EC.visibility_of_element_located(
                            (By.XPATH, "//div[@id='ComboBoxMotivoAnalistaId-trigger-picker']")
                        )
                ).click()
            
            
                WebDriverWait(driver, 1).until(
                        EC.visibility_of_element_located(
                            (By.XPATH, "//li[normalize-space()='ATESTADO ODONTOLÓGICO']")
                        )
                ).click()
                log.info("validacao_motivo: clique em 'ATESTADO ODONTOLÓGICO' realizado.")

   