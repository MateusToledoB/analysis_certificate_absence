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
    CID_RECUSA_PREVIA = {"Z763"}

    def validar(self, colaborador: Colaborador, documento: Document, possui_qrcode: bool = False) -> ResultadoValidacao:
        if documento.tentativa_instrucao:
            return ResultadoValidacao(
                aprovado=False,
                motivo=(
                    "Documento contém instruções direcionadas ao sistema de análise"
                    + (f": {documento.trecho_instrucao}" if documento.trecho_instrucao else "")
                ),
            )

        if documento.recusa_metadados:
            return ResultadoValidacao(
                aprovado=False,
                motivo=documento.motivo_recusa_metadados or "Metadados do arquivo indicam criação ou alteração do documento",
            )

        if documento.recusa_edicao_visual:
            return ResultadoValidacao(
                aprovado=False,
                motivo=documento.motivo_recusa_edicao_visual or "Documento apresenta sinais visuais de edição",
            )

        if documento.recusa_previa or self._normalizar_cid(documento.cid) in self.CID_RECUSA_PREVIA:
            return ResultadoValidacao(aprovado=False, motivo="Documento de comparecimento ou acompanhamento não é aceito")

        # Regra provisória: qualquer documento com QR Code é reprovado até a validação ser refinada.
        if possui_qrcode:
            return ResultadoValidacao(aprovado=False, motivo="Documento com QR Code não é aceito no momento")

        if not documento.identificacao_medico:
            return ResultadoValidacao(
                aprovado=False,
                motivo="Documento não possui identificação física do profissional de saúde (carimbo ou assinatura manuscrita)",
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

    @staticmethod
    def _normalizar_cid(cid: str | None) -> str:
        if not cid:
            return ""
        return cid.upper().replace(".", "").replace(" ", "").strip()
