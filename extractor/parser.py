"""Parses r/PTOrdenado template posts (Portuguese salary/conditions survey) into structured records."""
import re
import unicodedata

# canonical_field -> list of label variants as they appear in posts (before the colon)
FIELD_ALIASES = {
    "idade": ["idade"],
    "formacao_academica": ["formacao academica", "formacao"],
    "experiencia_profissional": ["experiencia profissional", "experiencia"],
    "estado_civil": ["estado civil"],
    "dependentes": ["pessoas dependentes/filhos", "pessoas dependentes", "dependentes/filhos", "filhos"],

    "sector_industria": ["sector/industria", "setor/industria", "sector", "setor"],
    "cidade_empregador": ["cidade/regiao do empregador", "cidade/regiao empregador"],
    "num_trabalhadores": ["numero de trabalhadores", "numero de funcionarios", "n de trabalhadores"],
    "multinacional": ["multinacional"],

    "cargo_atual": ["cargo atual"],
    "anos_empresa_atual": ["anos na empresa atual", "anos na empresa"],
    "horas_trabalho": ["horas de trabalho"],
    "media_horas_semana": ["media de horas por semana, incluindo horas extraordinarias", "media de horas por semana"],
    "turnos_horario": ["trabalho por turnos ou das 9h as 5h (flexivel?)", "trabalho por turnos ou horario fixo", "turnos ou horario"],
    "permanencia_24h": ["servico de permanencia 24h", "permanencia 24h"],
    "dias_ferias": ["dias de ferias/ano", "dias de ferias"],

    "salario_bruto_mes": ["salario bruto/mes (anual)", "salario bruto/mes", "salario bruto mensal", "salario bruto"],
    "salario_liquido_mes": ["salario liquido medio/mes (incluindo compensacoes)", "salario liquido medio/mes", "salario liquido mensal", "salario liquido"],
    "compensacoes_liquidas": ["compensacoes liquidas"],
    "decimo_terceiro_quarto": ["13o/14o mes (completo? duodecimos?)", "13o/14o mes", "decimo terceiro/decimo quarto mes"],
    "vales_refeicao": ["vales de refeicao", "subsidio de alimentacao"],
    "carro_empresa": ["carro da empresa e/ou cartao de combustivel", "carro da empresa"],
    "seguro_grupo": ["seguro de grupo (% empregador)", "seguro de grupo"],
    "outros_seguros": ["outros seguros"],
    "outros_beneficios": ["outros beneficios (bonus, opcoes de compra de acoes, ...)", "outros beneficios"],

    "cidade_trabalho": ["cidade/regiao de trabalho"],
    "distancia_casa_trabalho": ["distancia casa-trabalho (km's/tempo)", "distancia casa-trabalho"],
    "modo_deslocacao": ["como te deslocas?", "como te deslocas"],
    "compensacao_deslocacao": ["como e compensada a deslocacao casa-trabalho?", "como e compensada a deslocacao casa-trabalho"],
    "dias_teletrabalho": ["dias de teletrabalho/semana", "dias de teletrabalho"],

    "facilidade_folga": ["com que facilidade podes planear um dia de folga?", "com que facilidade podes planear um dia de folga"],
    "trabalho_stressante": ["o teu trabalho e stressante?", "o teu trabalho e stressante"],
    "possibilidades_formacao": ["possibilidades de formacao"],
    "responsavel_equipa": ["responsavel por uma equipa e/ou projetos (relatorios)", "responsavel por uma equipa e/ou projetos", "responsavel por uma equipa"],
}

_LABEL_TO_FIELD = {}
for field, aliases in FIELD_ALIASES.items():
    for alias in aliases:
        _LABEL_TO_FIELD[alias] = field


def _strip_accents(s: str) -> str:
    s = s.replace("º", "o").replace("ª", "a")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _normalize_label(s: str) -> str:
    s = _strip_accents(s.lower()).strip()
    s = re.sub(r"\s+", " ", s)
    s = s.strip(" *:-?")
    return s


LINE_RE = re.compile(r"^\s*\**\s*([^:*]{2,120}?)\s*\**\s*:\s*(.+?)\s*$")
# For fields phrased as a yes/no question with no colon, e.g. "Multinacional? Não"
QUESTION_RE = re.compile(r"^\s*\**\s*(.+?\?)\s+(\S.*?)\s*$")


def parse_post(raw_text: str) -> dict:
    """Extract known fields from a raw post body. Unmatched lines are kept under '_unmatched'."""
    record = {field: None for field in FIELD_ALIASES}
    unmatched = []

    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = LINE_RE.match(line)
        if not m:
            m = QUESTION_RE.match(line)
        if not m:
            continue
        label_raw, value = m.groups()
        label_norm = _normalize_label(label_raw)
        field = _LABEL_TO_FIELD.get(label_norm)
        if field is None:
            # try fuzzy: match if normalized label starts with a known alias or vice versa
            for alias, f in _LABEL_TO_FIELD.items():
                if label_norm.startswith(alias) or alias.startswith(label_norm):
                    field = f
                    break
        if field:
            record[field] = value.strip()
        else:
            unmatched.append(f"{label_raw}: {value}")

    record["_unmatched"] = unmatched
    record["_raw_text"] = raw_text
    return record


def extract_title(raw_title: str) -> str:
    """Post titles are typically '<Job Title> [TÍTULO DA PROFISSÃO]' style or free text; just clean brackets hint."""
    return re.sub(r"\[.*?t[ií]tulo da profiss[aã]o.*?\]", "", raw_title, flags=re.IGNORECASE).strip()
