from src.deepseek_client import call_llm
from src.gupy_prompt import GUPY_APRESENTESE_PROMPT, GUPY_OPTIMIZE_PROMPT


def build_gupy_resume(fields: dict) -> str:
    linhas = []

    nome = fields.get("nome_completo", "").strip()
    email = fields.get("email", "").strip()
    telefone = fields.get("telefone", "").strip()
    linkedin = fields.get("linkedin", "").strip()
    github = fields.get("github", "").strip()
    cidade = fields.get("cidade", "").strip()
    estado = fields.get("estado", "").strip()
    cargo_atual = fields.get("cargo_atual", "").strip()
    experiencias = fields.get("experiencias", [])
    formacao = fields.get("formacao", [])
    habilidades = fields.get("habilidades", [])
    idiomas = fields.get("idiomas", [])
    certificacoes = fields.get("certificacoes", [])

    if nome:
        linhas.append(nome.upper())
        linhas.append("")

    contato_partes = []
    if cidade or estado:
        local = f"{cidade}/{estado}" if cidade and estado else (cidade or estado)
        contato_partes.append(local)
    if email:
        contato_partes.append(email)
    if telefone:
        contato_partes.append(telefone)
    if contato_partes:
        linhas.append(" | ".join(contato_partes))

    links_partes = []
    if linkedin:
        links_partes.append(f"LinkedIn: {linkedin}")
    if github:
        links_partes.append(f"GitHub: {github}")
    if links_partes:
        linhas.append(" | ".join(links_partes))

    linhas.append("")

    if cargo_atual:
        linhas.append("RESUMO PROFISSIONAL")
        linhas.append(f"Profissional com experiencia como {cargo_atual}.")
        linhas.append("")

    if experiencias:
        experiencias = sorted(
            experiencias,
            key=lambda e: _data_sort(e.get("data_inicio", "")),
            reverse=True,
        )
        linhas.append("EXPERIENCIA PROFISSIONAL")
        for exp in experiencias:
            empresa = exp.get("empresa", "").strip()
            cargo = exp.get("cargo", "").strip()
            inicio = exp.get("data_inicio", "").strip()
            fim = exp.get("data_fim", "").strip()
            descricao = exp.get("descricao", "").strip()

            periodo = f"{inicio} - {fim}" if inicio else (fim or "")
            cabecalho = cargo
            if empresa:
                cabecalho += f" | {empresa}"
            if periodo:
                cabecalho += f" | {periodo}"

            linhas.append(f"- {cabecalho}")
            if descricao:
                linhas.append(f"  {descricao}")
        linhas.append("")

    if formacao:
        formacao = sorted(
            formacao,
            key=lambda f: f.get("ano_conclusao", ""),
            reverse=True,
        )
        linhas.append("FORMACAO ACADEMICA")
        for edu in formacao:
            curso = edu.get("curso", "").strip()
            instituicao = edu.get("instituicao", "").strip()
            nivel = edu.get("nivel", "").strip()
            ano = edu.get("ano_conclusao", "").strip()

            texto = curso
            partes = []
            if nivel:
                partes.append(nivel)
            if instituicao:
                partes.append(instituicao)
            if ano:
                partes.append(ano)
            if partes:
                texto += " | " + " | ".join(partes)
            linhas.append(f"- {texto}")
        linhas.append("")

    if habilidades:
        linhas.append("HABILIDADES")
        linhas.append("- " + ", ".join(habilidades))
        linhas.append("")

    if idiomas:
        linhas.append("IDIOMAS")
        for idioma in idiomas:
            linhas.append(f"- {idioma}")
        linhas.append("")

    if certificacoes:
        linhas.append("CERTIFICACOES")
        for cert in certificacoes:
            linhas.append(f"- {cert}")
        linhas.append("")

    return "\n".join(linhas)


def generate_apresente_se(fields: dict, job_description: str) -> str:
    partes = []

    nome = fields.get("nome_completo", "").strip()
    cargo = fields.get("cargo_atual", "").strip()
    experiencias = fields.get("experiencias", [])
    formacao = fields.get("formacao", [])
    habilidades = fields.get("habilidades", [])
    idiomas = fields.get("idiomas", [])
    certificacoes = fields.get("certificacoes", [])

    if nome:
        partes.append(f"Nome: {nome}")
    if cargo:
        partes.append(f"Cargo atual: {cargo}")

    if experiencias:
        partes.append("Experiencias:")
        for exp in experiencias:
            empresa = exp.get("empresa", "").strip()
            cargo_exp = exp.get("cargo", "").strip()
            inicio = exp.get("data_inicio", "").strip()
            fim = exp.get("data_fim", "").strip()
            descricao = exp.get("descricao", "").strip()
            exp_str = f"  - {cargo_exp} em {empresa} ({inicio} a {fim})"
            if descricao:
                exp_str += f": {descricao}"
            partes.append(exp_str)

    if formacao:
        partes.append("Formacao:")
        for edu in formacao:
            curso = edu.get("curso", "").strip()
            instituicao = edu.get("instituicao", "").strip()
            nivel = edu.get("nivel", "").strip()
            ano = edu.get("ano_conclusao", "").strip()
            partes.append(f"  - {curso} ({nivel}) - {instituicao}, {ano}")

    if habilidades:
        partes.append("Habilidades: " + ", ".join(habilidades))

    if idiomas:
        partes.append("Idiomas: " + ", ".join(idiomas))

    if certificacoes:
        partes.append("Certificacoes: " + ", ".join(certificacoes))

    dados = "\n".join(partes)

    prompt = GUPY_APRESENTESE_PROMPT.replace("{user_message}", dados)

    vaga_info = ""
    if job_description.strip():
        vaga_info = f"\nDESCRICAO DA VAGA:\n---\n{job_description.strip()}\n---"

    user_message = dados + vaga_info

    return call_llm(prompt, user_message, response_format="text")


def optimize_gupy_resume(resume_text: str, job_description: str) -> str:
    user_message = f"""CURRICULO ATUAL:
---
{resume_text}
---"""
    if job_description.strip():
        user_message += f"""

DESCRICAO DA VAGA:
---
{job_description.strip()}
---"""
    return call_llm(GUPY_OPTIMIZE_PROMPT, user_message, response_format="text")


def _data_sort(data_str: str) -> str:
    """Converte data para string ordenavel YYYYMM. Ex: 'Jan/2020' -> '202001'."""
    import re

    data_str = data_str.lower().strip()
    if not data_str or data_str == "atual":
        return "999999"

    meses = {
        "jan": "01", "fev": "02", "mar": "03", "abr": "04",
        "mai": "05", "jun": "06", "jul": "07", "ago": "08",
        "set": "09", "out": "10", "nov": "11", "dez": "12",
        "january": "01", "february": "02", "march": "03",
        "april": "04", "may": "05", "june": "06",
        "july": "07", "august": "08", "september": "09",
        "october": "10", "november": "11", "december": "12",
    }

    match = re.match(r"(\d{2})/(\d{4})", data_str)
    if match:
        return match.group(2) + match.group(1)

    match = re.match(r"(\d{4})", data_str)
    if match:
        return match.group(1) + "00"

    for nome, num in meses.items():
        if nome in data_str:
            match_ano = re.search(r"(\d{4})", data_str)
            if match_ano:
                return match_ano.group(1) + num
            return "0000" + num

    return "000000"
