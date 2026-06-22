import base64
from pathlib import Path

import fitz  # pymupdf
from openai import OpenAI

from core.settings import settings
from domain.colaborador import Colaborador
from domain.document import Document


class OpenAIClient:
    def __init__(self):
        self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self._model = settings.OPENAI_MODEL

    def _prepare_image(self, image_path: Path) -> tuple[str, str]:
        suffix = image_path.suffix.lstrip(".").lower()
        if suffix == "pdf":
            doc = fitz.open(str(image_path))
            pix = doc[0].get_pixmap(dpi=200)
            doc.close()
            return base64.b64encode(pix.tobytes("jpeg")).decode("utf-8"), "jpeg"
        media_type = "jpeg" if suffix in ("jpg", "jpeg") else suffix
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8"), media_type

    def analyze_document(self, image_path: Path, colaborador: Colaborador) -> Document:
        b64, media_type = self._prepare_image(image_path)

        response = self._client.beta.chat.completions.parse(
            model=self._model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": self._montar_prompt(colaborador),
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{media_type};base64,{b64}",
                                "detail": "high",
                            },
                        },
                    ],
                }
            ],
            response_format=Document,
        )

        return response.choices[0].message.parsed

    def _montar_prompt(self, colaborador: Colaborador) -> str:
        return (
            "Analise este documento extraia as informações solicitadas.\n\n"
            "Contexto do colaborador esperado:\n"
            f"  - Nome: {colaborador.nome or 'não informado'}\n"
            f"  - CPF:  {colaborador.cpf or 'não informado'}\n\n"
            "Para os campos 'nome' e 'cpf': procure no documento o valor que mais se aproxima "
            "do nome e CPF do colaborador informados acima. Retorne o valor exatamente como está no documento.\n\n"
            "Use null para campos não encontrados no documento.\n\n"
            "O titulo do documento deve ser analisado conforme o contetxo, pode ser médico ou odontológico\n"
            "Para 'cid': extraia o código CID SOMENTE se ele estiver explicitamente escrito no documento e você tiver "
            "100% de certeza do valor completo. Se houver qualquer dúvida, ilegibilidade ou o campo não existir, retorne null.\n\n"
            "Para 'recusa_previa': defina como true SOMENTE se o documento afirmar explicitamente "
            "que o colaborador compareceu a um local (ex: 'Comprovante de Comparecimento') "
            "ou que foi acompanhar outra pessoa. "
            "Em caso de dúvida, defina como false e siga a análise normalmente.\n\n"
            "Para 'identificacao_medico': defina como true se houver no documento qualquer identificação "
            "do profissional de saúde responsável (nome do médico/dentista, CRM, CRO, carimbo ou assinatura). "
            "Defina como false se nenhuma dessas informações estiver presente."
        )
