class Colaborador:
    def __init__(self):
        # Dados da grade
        self.nome: str | None = None
        self.cr: str | None = None
        self.motivo_abono: str | None = None
        self.data_base: str | None = None
        self.dias_abonados: int | None = None
        self.observacao: str | None = None

        # Dados do modal
        self.matricula: str | None = None
        self.filial: str | None = None
        self.horas_abono: str | None = None

        # Enriquecidos via Excel
        self.cpf: str | None = None
        self.email: str | None = None

    def __str__(self):
        return (
            f"Colaborador("
            f"nome={self.nome}, "
            f"cr={self.cr}, "
            f"motivo_abono={self.motivo_abono}, "
            f"data_base={self.data_base}, "
            f"dias_abonados={self.dias_abonados}, "
            f"observacao={self.observacao}, "
            f"matricula={self.matricula}, "
            f"filial={self.filial}, "
            f"horas_abono={self.horas_abono}, "
            f"cpf={self.cpf}, "
            f"email={self.email}"
            f")"
        )
