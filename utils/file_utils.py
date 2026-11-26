import io
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import cv2
import fitz
import numpy as np
import requests
from PIL import ExifTags, Image, ImageChops, ImageEnhance

from core.settings import settings

_EXTENSOES_IMAGEM = (".png", ".jpg", ".jpeg")
_INFO_IMAGEM_BINARIA = {"exif", "icc_profile"}


class FileUtils:
    @staticmethod
    def clean_storage() -> None:
        storage = settings.STORAGE_DIR
        if storage.exists():
            shutil.rmtree(storage)
        storage.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def baixar_documento_teste(
        url: str, nome_arquivo: str | None = None, extensao_forcada: str | None = None
    ) -> Path:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()

        if extensao_forcada is not None:
            extensao = extensao_forcada
        else:
            content_type = resp.headers.get("Content-Type", "")
            extensao = ".pdf" if ("pdf" in content_type or resp.content[:4] == b"%PDF") else ".jpg"

        if nome_arquivo is None:
            nome_arquivo = Path(urlparse(url).path).stem + extensao
        else:
            nome_arquivo = Path(nome_arquivo).stem + extensao

        destino_dir = settings.STORAGE_TESTE_DIR
        destino_dir.mkdir(parents=True, exist_ok=True)
        caminho = destino_dir / nome_arquivo
        caminho.write_bytes(resp.content)

        return caminho

    @staticmethod
    def extrair_metadados(caminho: Path) -> dict[str, Any]:
        extensao = caminho.suffix.lower()
        stat = caminho.stat()
        metadados: dict[str, Any] = {
            "nome_arquivo": caminho.name,
            "extensao": extensao,
            "tamanho_bytes": stat.st_size,
        }

        if extensao == ".pdf":
            with fitz.open(caminho) as documento:
                metadados["paginas"] = documento.page_count
                metadados.update(documento.metadata or {})
                metadados["xmp"] = documento.get_xml_metadata()
        elif extensao in _EXTENSOES_IMAGEM:
            pixmap = fitz.Pixmap(str(caminho))
            metadados["largura"] = pixmap.width
            metadados["altura"] = pixmap.height
            metadados["canais"] = pixmap.n
            metadados["colorspace"] = pixmap.colorspace.name if pixmap.colorspace else None
            metadados["exif"] = FileUtils.extrair_exif(caminho)
            metadados["texto_embutido"] = FileUtils.extrair_texto_embutido(caminho)
        else:
            raise ValueError(f"Extensão não suportada para extração de metadados: {extensao}")

        return metadados

    @staticmethod
    def extrair_exif(caminho: Path) -> dict[str, Any]:
        with Image.open(caminho) as imagem:
            exif = imagem.getexif()
            if not exif:
                return {}

            # DateTimeOriginal e DateTimeDigitized ficam no sub-IFD Exif, fora de exif.items().
            tags = {**exif, **exif.get_ifd(ExifTags.IFD.Exif)}

            dados_exif: dict[str, Any] = {}
            for tag_id, valor in tags.items():
                tag = ExifTags.TAGS.get(tag_id, tag_id)
                if isinstance(valor, bytes):
                    valor = valor.decode(errors="replace")
                dados_exif[tag] = valor

            return dados_exif

    @staticmethod
    def extrair_texto_embutido(caminho: Path) -> dict[str, str]:
        """Lê os textos gravados na imagem fora do EXIF, como chunks de PNG, XMP e comentários."""
        with Image.open(caminho) as imagem:
            textos: dict[str, str] = {}
            for chave, valor in imagem.info.items():
                if chave in _INFO_IMAGEM_BINARIA:
                    continue
                if isinstance(valor, bytes):
                    valor = valor.decode(errors="replace")
                if isinstance(valor, str):
                    textos[chave] = valor

            return textos

    @staticmethod
    def analise_ela(caminho: Path, qualidade: int = 90) -> dict[str, Any]:
        imagem_original = Image.open(caminho).convert("RGB")

        buffer = io.BytesIO()
        imagem_original.save(buffer, "JPEG", quality=qualidade)
        buffer.seek(0)
        imagem_recomprimida = Image.open(buffer)

        diferenca = ImageChops.difference(imagem_original, imagem_recomprimida)
        arr = np.array(diferenca)

        max_diff = max(int(arr.max()), 1)
        imagem_ela = ImageEnhance.Brightness(diferenca).enhance(255.0 / max_diff)

        caminho_ela = caminho.with_name(f"{caminho.stem}_ela.jpg")
        imagem_ela.save(caminho_ela, "JPEG")

        return {
            "erro_medio": float(arr.mean()),
            "erro_maximo": int(arr.max()),
            "desvio_padrao": float(arr.std()),
            "imagem_ela": caminho_ela,
        }

