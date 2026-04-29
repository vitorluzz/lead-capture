from __future__ import annotations

from dataclasses import dataclass, asdict


FIELD_ORDER = [
    "nome_empresa",
    "telefone",
    "endereco",
    "cidade",
    "estado",
    "site",
    "avaliacao",
    "num_avaliacoes",
    "categoria",
    "palavra_chave_busca",
    "cidade_buscada",
    "data_extracao",
]


@dataclass
class Lead:
    nome_empresa: str = ""
    telefone: str = ""
    endereco: str = ""
    cidade: str = ""
    estado: str = ""
    site: str = ""
    avaliacao: str = ""
    num_avaliacoes: str = ""
    categoria: str = ""
    palavra_chave_busca: str = ""
    cidade_buscada: str = ""
    data_extracao: str = ""

    def to_dict(self) -> dict[str, str]:
        data = asdict(self)
        return {field: str(data.get(field, "") or "") for field in FIELD_ORDER}


@dataclass
class RunResult:
    total_extraido: int
    duplicatas_removidas: int
    leads_validos: int
    csv_path: str
    xlsx_path: str
    stopped: bool = False
