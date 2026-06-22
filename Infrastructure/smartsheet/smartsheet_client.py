import logging

import smartsheet

from core.settings import settings

log = logging.getLogger(__name__)

COLUNA_NOME = "Nome colaborador"
COLUNA_RESULTADO = "Resultado analise"
COLUNA_MOTIVO = "Motivo recusa"
COLUNA_DATA_BASE = "Data base"
COLUNA_OBSERVACAO = "Observação"


class SmartsheetClient:
    def __init__(self):
        self._client = smartsheet.Smartsheet(settings.SMARTSHEET_TOKEN)
        self._client.errors_as_exceptions(True)
        self._sheet_id = int(settings.BASE_SHEET_ID)
        self._column_map, self._registros_existentes = self._carregar_sheet()

    def _carregar_sheet(self) -> tuple[dict[str, int], set[tuple[str, str]]]:
        sheet = self._client.Sheets.get_sheet(self._sheet_id)
        column_map = {col.title: col.id for col in sheet.columns}

        col_nome_id = column_map.get(COLUNA_NOME)
        col_data_id = column_map.get(COLUNA_DATA_BASE)

        registros: set[tuple[str, str]] = set()
        for row in sheet.rows:
            nome_val = next((c.value for c in row.cells if c.column_id == col_nome_id), None)
            data_val = next((c.value for c in row.cells if c.column_id == col_data_id), None)
            if nome_val and data_val:
                registros.add((str(nome_val).strip().upper(), str(data_val).strip()))

        log.info("Smartsheet carregado: %d registros existentes.", len(registros))
        return column_map, registros

    def ja_existe(self, nome: str, data_base: str) -> bool:
        return (nome.strip().upper(), data_base.strip()) in self._registros_existentes

    def adicionar_linha(self, nome: str, resultado: str, motivo: str, data_base: str, observacao: str = "") -> None:
        linha = smartsheet.models.Row()
        linha.to_bottom = True
        celulas = [
            self._criar_celula(COLUNA_NOME, nome),
            self._criar_celula(COLUNA_RESULTADO, resultado),
            self._criar_celula(COLUNA_MOTIVO, motivo),
            self._criar_celula(COLUNA_DATA_BASE, data_base),
            self._criar_celula(COLUNA_OBSERVACAO, observacao),
        ]
        linha.cells = [c for c in celulas if c is not None]

        self._client.Sheets.add_rows(self._sheet_id, [linha])
        self._registros_existentes.add((nome.strip().upper(), data_base.strip()))
        log.info("Linha adicionada no Smartsheet: %s | %s | %s | %s | obs: %s", nome, resultado, motivo, data_base, observacao)

    def _criar_celula(self, nome_coluna: str, valor: str) -> smartsheet.models.Cell | None:
        if nome_coluna not in self._column_map:
            log.warning("Coluna '%s' não encontrada na planilha — ignorando.", nome_coluna)
            return None
        celula = smartsheet.models.Cell()
        celula.column_id = self._column_map[nome_coluna]
        celula.value = valor
        return celula
