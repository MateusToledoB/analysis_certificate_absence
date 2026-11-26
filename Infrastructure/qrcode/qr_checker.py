import logging
from pathlib import Path

import cv2
import fitz  # pymupdf
import numpy as np
import requests

logger = logging.getLogger(__name__)


class QRCodeChecker:
    TIMEOUT = 20
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
    }

    def possui_qrcode(self, document_path: Path) -> bool:
        """Retorna True se o documento contiver ao menos um QR Code legível.
        Não acessa os links: serve apenas para detectar a presença do QR Code."""
        return bool(self._extrair_conteudos(document_path))

    def verificar(self, document_path: Path) -> bool | None:
        """Retorna None se não houver QR Code, True se todos os QR Codes encontrados
        forem links que respondem com status 200, ou False caso contrário.
        Hoje não é usado no fluxo; fica para quando a validação de QR Code for refinada."""
        conteudos = self._extrair_conteudos(document_path)
        if not conteudos:
            return None
        return all(self._conteudo_valido(conteudo) for conteudo in conteudos)

    def _extrair_conteudos(self, document_path: Path) -> list[str]:
        imagem = self._carregar_imagem(document_path)
        if imagem is None:
            logger.warning("Não foi possível carregar a imagem do documento: %s", document_path)
            return []

        detector = cv2.QRCodeDetector()
        ok, decoded_infos, _, _ = detector.detectAndDecodeMulti(imagem)

        conteudos = [info for info in decoded_infos if info] if ok else []
        if conteudos:
            logger.info("Encontrado(s) %d QR Code(s) no documento: %s", len(conteudos), document_path.name)
        else:
            logger.info("Nenhum QR Code encontrado no documento: %s", document_path.name)
        return conteudos

    def _conteudo_valido(self, conteudo: str) -> bool:
        if not conteudo.lower().startswith(("http://", "https://")):
            logger.warning("QR Code com conteúdo não-URL, considerado inválido: %s", conteudo)
            return False

        logger.info("Verificando acessibilidade do QR Code: %s", conteudo)
        try:
            resposta = requests.get(conteudo, timeout=self.TIMEOUT, allow_redirects=True, headers=self.HEADERS)
            valido = resposta.status_code == 200
            logger.info(
                "QR Code respondeu (status %s), considerado %s: %s",
                resposta.status_code,
                "válido" if valido else "inválido",
                conteudo,
            )
            return valido
        except requests.RequestException as exc:
            logger.warning("QR Code inacessível (%s): %s", exc, conteudo)
            return False

    def _carregar_imagem(self, document_path: Path) -> np.ndarray | None:
        suffix = document_path.suffix.lstrip(".").lower()
        if suffix == "pdf":
            doc = fitz.open(str(document_path))
            pix = doc[0].get_pixmap(dpi=200)
            doc.close()
            imagem = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            if pix.n == 4:
                return cv2.cvtColor(imagem, cv2.COLOR_RGBA2BGR)
            return cv2.cvtColor(imagem, cv2.COLOR_RGB2BGR)

        return cv2.imread(str(document_path))
