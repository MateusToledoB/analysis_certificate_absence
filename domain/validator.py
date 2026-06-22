from dataclasses import dataclass

from rapidfuzz import fuzz

from domain.colaborador import Colaborador
from domain.document import Document


@dataclass
class ResultadoValidacao:
    aprovado: bool
    motivo: str
    observacao: str = ""


class Validator:
    CPF_THRESHOLD = 85
    NOME_THRESHOLD = 80

    def validar(self, colaborador: Colaborador, documento: Document, qr_valido: bool | None = None) -> ResultadoValidacao:
        if documento.recusa_previa:
            return ResultadoValidacao(aprovado=False, motivo="Documento de comparecimento ou acompanhamento não é aceito")

        if qr_valido is False:
            return ResultadoValidacao(aprovado=False, motivo="QR Code do documento não é válido ou não está acessível")

        if not documento.identificacao_medico:
            return ResultadoValidacao(
                aprovado=False,
                motivo="Documento não possui identificação do profissional de saúde (nome, CRM/CRO, carimbo ou assinatura)",
            )

        identidade_confirmada = False

        if documento.cpf and colaborador.cpf:
            similaridade_cpf = fuzz.ratio(
                self._normalizar(documento.cpf),
                self._normalizar(colaborador.cpf),
            )
            if similaridade_cpf >= self.CPF_THRESHOLD:
                identidade_confirmada = True

        if not identidade_confirmada and documento.nome and colaborador.nome:
            similaridade_nome = fuzz.WRatio(
                self._normalizar(documento.nome),
                self._normalizar(colaborador.nome),
            )
            if similaridade_nome >= self.NOME_THRESHOLD:
                identidade_confirmada = True
            else:
                return ResultadoValidacao(aprovado=False, motivo=f"Nome não confere (similaridade: {similaridade_nome:.0f}%)")

        if not identidade_confirmada:
            return ResultadoValidacao(aprovado=False, motivo="Documento sem CPF e sem nome para validar")

        return self._validar_data_e_dias(colaborador, documento)

    def _validar_data_e_dias(self, colaborador: Colaborador, documento: Document) -> ResultadoValidacao:
        if not documento.data_base:
            return ResultadoValidacao(aprovado=False, motivo="Data base não informada no documento")

        if documento.dias_abonados is None:
            return ResultadoValidacao(aprovado=False, motivo="Dias abonados não informados no documento")

        if colaborador.data_base and self._normalizar(documento.data_base) != self._normalizar(colaborador.data_base):
            return ResultadoValidacao(
                aprovado=False,
                motivo=f"Data não confere (documento: {documento.data_base} | colaborador: {colaborador.data_base})",
            )

        if colaborador.dias_abonados is not None and documento.dias_abonados != colaborador.dias_abonados:
            return ResultadoValidacao(
                aprovado=False,
                motivo=f"Dias abonados não conferem (documento: {documento.dias_abonados} | colaborador: {colaborador.dias_abonados})",
            )

        if colaborador.dias_abonados is not None and colaborador.dias_abonados > 10:
            return ResultadoValidacao(
                aprovado=False,
                motivo=f"Dias abonados excedem o limite de 10 dias ({colaborador.dias_abonados} dias)",
            )

        observacao = ""
        if colaborador.motivo_abono and documento.titulo_documento:
            titulo_norm = self._normalizar(documento.titulo_documento)
            motivo_norm = self._normalizar(colaborador.motivo_abono)
            if titulo_norm != motivo_norm:
                observacao = (
                    f"Título do documento ('{documento.titulo_documento}') "
                    f"difere do motivo de abono ('{colaborador.motivo_abono}')"
                )

        return ResultadoValidacao(aprovado=True, motivo="Documento validado", observacao=observacao)

    @staticmethod
    def _normalizar(valor: str) -> str:
        return valor.upper().strip()
