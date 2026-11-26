import logging
from pathlib import Path

from core.settings import settings
from utils.file_utils import FileUtils

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)-8s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

_EXTENSOES_SUPORTADAS = (".pdf", ".png", ".jpg", ".jpeg")


_EXTENSOES_IMAGEM = (".png", ".jpg", ".jpeg")


def _buscar_documento(diretorio: Path) -> Path | None:
    if not diretorio.exists():
        return None
    for arquivo in sorted(diretorio.iterdir()):
        if arquivo.suffix.lower() in _EXTENSOES_SUPORTADAS and not arquivo.stem.endswith("_ela"):
            return arquivo
    return None


def main():
    doc_path = _buscar_documento(settings.STORAGE_TESTE_DIR)
    if doc_path is None:
        logger.error("Nenhum documento encontrado em %s", settings.STORAGE_TESTE_DIR)
        return

    logger.info("Extraindo metadados de: %s", doc_path.name)

    metadados = FileUtils.extrair_metadados(doc_path)

    print("\nMetadados do documento:")
    for chave, valor in metadados.items():
        if chave == "exif" and isinstance(valor, dict):
            print("  exif:")
            if not valor:
                print("    (nenhuma tag EXIF encontrada)")
            for tag, tag_valor in valor.items():
                print(f"    {tag}: {tag_valor}")
        else:
            print(f"  {chave}: {valor}")

    if doc_path.suffix.lower() in _EXTENSOES_IMAGEM:
        logger.info("Executando análise forense (ELA)...")
        ela = FileUtils.analise_ela(doc_path)
        print("\nAnálise forense (Error Level Analysis):")
        print(f"  erro_medio:    {ela['erro_medio']:.2f}")
        print(f"  erro_maximo:   {ela['erro_maximo']}")
        print(f"  desvio_padrao: {ela['desvio_padrao']:.2f}")
        print(f"  imagem_ela:    {ela['imagem_ela']}")


if __name__ == "__main__":
    main()
