import difflib
import re

import pandas as pd

from core.settings import settings


class ExcelUtils:
    _df: pd.DataFrame | None = None

    @classmethod
    def carregar_base(cls) -> None:
        try:
            cls._df = pd.read_excel(settings.CAMINHO_EXCEL, usecols=["Nome", "CR", "CPF"], dtype=str)
            cls._df["Nome"] = cls._df["Nome"].fillna("").str.upper().str.strip()
            cls._df["CR"] = cls._df["CR"].fillna("").str.strip()
            cls._df["CPF"] = (
                cls._df["CPF"]
                .fillna("")
                .str.replace(r"\.0$", "", regex=True)
                .str.strip()
                .apply(lambda x: x.zfill(11) if x and x != "nan" else None)
            )
        except Exception as e:
            print(f"Erro ao carregar base do Excel: {e}")
            cls._df = pd.DataFrame(columns=["Nome", "CR", "CPF"])

    @staticmethod
    def carregar_planilha_database() -> pd.DataFrame:
        arquivos = sorted(settings.DATABASE_DIR.glob("*.xlsx"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not arquivos:
            return pd.DataFrame(columns=["Colaborador", "JornadaData"])

        df = pd.read_excel(arquivos[0], dtype=str)
        df["Colaborador"] = df["Colaborador"].fillna("").str.strip()
        datas = pd.to_datetime(df["JornadaData"], errors="coerce")

        # Processa a partir da data mais antiga; linhas sem data válida ficam no fim.
        ordem = datas.sort_values(kind="stable", na_position="last").index
        df = df.loc[ordem].reset_index(drop=True)
        datas = datas.loc[ordem].reset_index(drop=True)

        df["JornadaData"] = datas.dt.strftime("%d/%m/%Y").fillna("")
        return df

    @classmethod
    def buscar_cpf(cls, nome_portal: str, cr_portal: str) -> str | None:
        if cls._df is None:
            cls.carregar_base()

        if cls._df.empty or not nome_portal or not cr_portal:
            return None

        nome_limpo = re.sub(r"^\d+\s*-\s*", "", str(nome_portal)).upper().strip()

        cr_match = re.match(r"^(\d+)", str(cr_portal).strip())
        if not cr_match:
            return None
        cr_id = cr_match.group(1)

        filtro_cr = cls._df[cls._df["CR"].astype(str).str.startswith(cr_id)]
        if filtro_cr.empty:
            return None

        melhor_cpf = None
        melhor_score = 0.0

        for _, row in filtro_cr.iterrows():
            nome_excel = str(row["Nome"]).upper().strip()
            score = difflib.SequenceMatcher(None, nome_limpo, nome_excel).ratio()
            if score > melhor_score:
                melhor_score = score
                melhor_cpf = row["CPF"]

        return melhor_cpf if melhor_score >= 0.90 else None
