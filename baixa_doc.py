import logging

from utils.file_utils import FileUtils

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)-8s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

# Cole aqui a URL assinada do documento a baixar
URL_DOCUMENTO = "https://storage.googleapis.com/gcp-gpsvc-01/prod/gpsvc/55490847832/1151/20260616150135077.jpg?X-Goog-Algorithm=GOOG4-RSA-SHA256&X-Goog-Credential=mobile-cloud-storage-no-inheri%40ged-mobile-251015.iam.gserviceaccount.com%2F20260623%2Fauto%2Fstorage%2Fgoog4_request&X-Goog-Date=20260623T124400Z&X-Goog-Expires=3600&X-Goog-SignedHeaders=host&X-Goog-Signature=abbde197c880309ba0106c976b3400df192bd6910666bb66324ce76e8b721b9dc5e0b230381423489addfc3405b31334b2f10577cbe475672be7aff3d629cfb3a64ace448aff016c4e56c7d6b699c40df16e60ad55c3b03e60f752dd63d50e504050710431b5a0a19797a9b174d9c41e9a568c76dc697fda95970bef6c7f0306a5e7fe39a96da4794ec912b99844f9b0bb187222878bb3fb9a1e30495b088f5b704f097c58ad52d6bf72b0eaf455127988c82f72870962c118380c10d9ba54d50549d2794ea5de50686263c827c3f40fcd35eb15f14d51f4c2605755cb0c22ae2f5b4513667088b95032aeb6aa53f31999bdd7ab13b00279a3e43bd4c63fe071"


def main():
    if not URL_DOCUMENTO:
        logger.error("Defina URL_DOCUMENTO antes de executar.")
        return

    caminho = FileUtils.baixar_documento_teste(URL_DOCUMENTO)
    logger.info("Documento salvo em: %s", caminho)


if __name__ == "__main__":
    main()
