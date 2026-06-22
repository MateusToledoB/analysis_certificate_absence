import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

_MESES_PT = {
    "janeiro": "01", "fevereiro": "02", "março": "03", "marco": "03",
    "abril": "04", "maio": "05", "junho": "06", "julho": "07",
    "agosto": "08", "setembro": "09", "outubro": "10",
    "novembro": "11", "dezembro": "12",
}

_FORMATOS = ["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d/%m/%y", "%d.%m.%Y"]


def _normalizar_data(valor: str) -> str:
    valor = valor.strip()

    # "26 de Maio de 2026" ou "26 de maio 2026"
    match = re.match(r"(\d{1,2})\s+de\s+(\w+)\s+(?:de\s+)?(\d{4})", valor, re.IGNORECASE)
    if match:
        dia, mes_str, ano = match.groups()
        mes = _MESES_PT.get(mes_str.lower())
        if mes:
            return f"{int(dia):02d}/{mes}/{ano}"

    for fmt in _FORMATOS:
        try:
            return datetime.strptime(valor, fmt).strftime("%d/%m/%Y")
        except ValueError:
            continue

    return valor


class Document(BaseModel):
    nome: str | None
    cpf: str | None
    titulo_documento: str = Field(
        description=(
            "Tipo do documento identificado. Use exatamente um dos valores padronizados quando aplicável: "
            "'ATESTADO MÉDICO' para atestados de saúde/medicina, "
            "'ATESTADO ODONTOLÓGICO' para atestados de dentista/odontologia. "
            "Para outros tipos (ex: comprovante de comparecimento, declaração), descreva o tipo real do documento."
        )
    )
    data_base: str | None = Field(
        description="Data em que o colaborador foi à consulta ou data de emissão do documento"
    )
    dias_abonados: int | None = Field(
        description=(
            "Quantidade de dias de afastamento, folga ou repouso mencionados no documento. "
            "Considere tanto valores numéricos quanto por extenso (ex.: 02 (dois), 10 (dez), quinze dias). "
            "Caso o documento não informe explicitamente a quantidade de dias, mas contenha expressões "
            "que indiquem afastamento, dispensa ou repouso apenas no dia da emissão ou no dia atual, "
            "considere a quantidade como 1 (um) dia. "
            "Exemplos: 'repouso hoje', 'repouso no dia de hoje', 'inapto para o trabalho hoje', "
            "'afastado hoje', 'dispensado das atividades hoje', 'necessita de repouso hoje', "
            "'recomenda-se repouso no dia de hoje' ou expressões equivalentes."
        )
    )
    cid: str | None = Field(
        description=(
            "Código CID (Classificação Internacional de Doenças) encontrado no documento. "
            "Preencha SOMENTE se o código CID estiver explicitamente escrito no documento e você tiver 100% de certeza do valor. "
            "Em qualquer dúvida, se o código estiver ilegível, parcialmente visível ou ausente, retorne null."
        )
    )
    recusa_previa: bool = Field(
        description=(
            "True SOMENTE se o documento afirmar explicitamente que o colaborador foi ACOMPANHAR outra pessoa "
            "ou se o título/conteúdo indicar claramente que é um comprovante de COMPARECIMENTO a algum local. "
            "Em qualquer outro caso, inclusive quando há dúvida, defina como false."
        )
    )
    identificacao_medico: bool = Field(
        description=(
            "True se o documento apresenta alguma identificação do profissional de saúde responsável, "
            "como nome do médico/dentista, número de CRM ou CRO, carimbo ou assinatura. "
            "False se nenhuma dessas informações estiver presente no documento."
        )
    )

    @field_validator("data_base", mode="before")
    @classmethod
    def formatar_data(cls, v):
        if v is None:
            return None
        return _normalizar_data(str(v))
