import streamlit as st
import re
from src.secrets import sanitize_error
from src.parser import extract_text as parse_file
from src.gupy_extractor import extract_fields
from src.gupy_builder import build_gupy_resume, generate_apresente_se, optimize_gupy_resume

st.set_page_config(
    page_title="GUPY - ResuMax",
    page_icon="🛠️",
    layout="wide",
)

with st.sidebar:
    st.page_link("app.py", label="📄 Voltar para Análise ATS", icon="📄")

MAX_FILE_SIZE_MB = 5
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

if "gupy_fields" not in st.session_state:
    st.session_state.gupy_fields = None
if "gupy_resume_text" not in st.session_state:
    st.session_state.gupy_resume_text = ""
if "gupy_apresente_se" not in st.session_state:
    st.session_state.gupy_apresente_se = ""
if "gupy_optimized_text" not in st.session_state:
    st.session_state.gupy_optimized_text = ""
if "gupy_job_description" not in st.session_state:
    st.session_state.gupy_job_description = ""


def _fields_to_form(fields: dict):
    st.session_state.gupy_fields = fields


def _sync_widget_keys(fields: dict):
    st.session_state.gupy_nome = fields.get("nome_completo", "")
    st.session_state.gupy_email = fields.get("email", "")
    st.session_state.gupy_telefone = fields.get("telefone", "")
    st.session_state.gupy_linkedin = fields.get("linkedin", "")
    st.session_state.gupy_github = fields.get("github", "")
    st.session_state.gupy_cidade = fields.get("cidade", "")
    st.session_state.gupy_estado = fields.get("estado", "")
    st.session_state.gupy_cargo_atual = fields.get("cargo_atual", "")
    st.session_state.gupy_experiencias_text = _experiencias_to_text(
        fields.get("experiencias", [])
    )
    st.session_state.gupy_formacao_text = _formacao_to_text(
        fields.get("formacao", [])
    )
    st.session_state.gupy_habilidades = "\n".join(
        fields.get("habilidades", [])
    )
    st.session_state.gupy_idiomas = "\n".join(
        fields.get("idiomas", [])
    )
    st.session_state.gupy_certificacoes = "\n".join(
        fields.get("certificacoes", [])
    )


def _parse_experiencias(texto: str) -> list:
    if not texto.strip():
        return []
    blocos = re.split(r"\n\s*---\s*\n", texto.strip())
    resultado = []
    for bloco in blocos:
        bloco = bloco.strip()
        if not bloco:
            continue
        exp = {
            "empresa": "", "cargo": "", "data_inicio": "",
            "data_fim": "", "descricao": "",
        }
        linhas = bloco.split("\n")
        desc_lines = []
        in_desc = False
        for linha in linhas:
            linha = linha.strip()
            if not linha:
                continue
            low = linha.lower()
            if low.startswith("empresa:"):
                exp["empresa"] = linha[len("empresa:"):].strip()
                in_desc = False
            elif low.startswith("cargo:"):
                exp["cargo"] = linha[len("cargo:"):].strip()
                in_desc = False
            elif low.startswith("período:") or low.startswith("periodo:"):
                periodo = linha.split(":", 1)[1].strip()
                partes = [p.strip() for p in periodo.split("-")]
                if len(partes) >= 1:
                    exp["data_inicio"] = partes[0]
                if len(partes) >= 2:
                    exp["data_fim"] = partes[1]
                in_desc = False
            elif low.startswith("descri"):
                exp["descricao"] = linha.split(":", 1)[1].strip()
                in_desc = True
            elif in_desc:
                desc_lines.append(linha)
            else:
                desc_lines.append(linha)
        if desc_lines and not exp["descricao"]:
            exp["descricao"] = " ".join(desc_lines)
        elif desc_lines:
            exp["descricao"] += " " + " ".join(desc_lines)
        resultado.append(exp)
    return resultado


def _parse_formacao(texto: str) -> list:
    if not texto.strip():
        return []
    blocos = re.split(r"\n\s*---\s*\n", texto.strip())
    resultado = []
    for bloco in blocos:
        bloco = bloco.strip()
        if not bloco:
            continue
        edu = {
            "instituicao": "", "curso": "", "nivel": "",
            "ano_conclusao": "",
        }
        for linha in bloco.split("\n"):
            linha = linha.strip()
            if not linha:
                continue
            low = linha.lower()
            if low.startswith("instituição:") or low.startswith("instituicao:"):
                edu["instituicao"] = linha.split(":", 1)[1].strip()
            elif low.startswith("curso:"):
                edu["curso"] = linha.split(":", 1)[1].strip()
            elif low.startswith("nível:") or low.startswith("nivel:"):
                edu["nivel"] = linha.split(":", 1)[1].strip()
            elif low.startswith("ano"):
                edu["ano_conclusao"] = linha.split(":", 1)[1].strip()
        resultado.append(edu)
    return resultado


def _experiencias_to_text(experiencias: list) -> str:
    if not experiencias:
        return ""
    blocos = []
    for exp in experiencias:
        linhas = []
        if exp.get("empresa"):
            linhas.append(f"Empresa: {exp['empresa']}")
        if exp.get("cargo"):
            linhas.append(f"Cargo: {exp['cargo']}")
        inicio = exp.get("data_inicio", "")
        fim = exp.get("data_fim", "")
        if inicio or fim:
            linhas.append(f"Período: {inicio} - {fim}")
        if exp.get("descricao"):
            linhas.append(f"Descrição: {exp['descricao']}")
        blocos.append("\n".join(linhas))
    return "\n---\n".join(blocos)


def _formacao_to_text(formacao: list) -> str:
    if not formacao:
        return ""
    blocos = []
    for edu in formacao:
        linhas = []
        if edu.get("instituicao"):
            linhas.append(f"Instituição: {edu['instituicao']}")
        if edu.get("curso"):
            linhas.append(f"Curso: {edu['curso']}")
        if edu.get("nivel"):
            linhas.append(f"Nível: {edu['nivel']}")
        if edu.get("ano_conclusao"):
            linhas.append(f"Ano: {edu['ano_conclusao']}")
        blocos.append("\n".join(linhas))
    return "\n---\n".join(blocos)


st.title("🛠️ Montar Currículo para GUPY")
st.caption(
    "Preencha os campos abaixo no formato ideal para a IA da GUPY. "
    "Quanto mais completo, melhor o ranqueamento."
)

col_up, col_vaga = st.columns(2)

with col_up:
    uploaded_file = st.file_uploader(
        f"1. Upload do currículo (PDF/DOCX, até {MAX_FILE_SIZE_MB} MB) — opcional",
        type=["pdf", "docx"],
        key="gupy_uploader",
    )

    if uploaded_file is not None:
        file_bytes = uploaded_file.read()
        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            st.error(
                sanitize_error(
                    f"Arquivo excede {MAX_FILE_SIZE_MB} MB. "
                    f"Tamanho: {len(file_bytes) / (1024*1024):.1f} MB"
                )
            )
        else:
            try:
                resume_text = parse_file(file_bytes, uploaded_file.name)
                st.success(
                    f"**{uploaded_file.name}** | "
                    f"{len(file_bytes) / 1024:.0f} KB | "
                    f"{len(resume_text)} caracteres extraídos"
                )
                with st.expander("Ver texto extraído"):
                    st.text(resume_text[:3000])
                if st.button("🤖 Extrair campos com IA", use_container_width=True):
                    with st.spinner(
                        "Extraindo campos estruturados... "
                        "Isso pode levar alguns segundos."
                    ):
                        try:
                            fields = extract_fields(resume_text)
                            st.session_state.gupy_fields = fields
                            _sync_widget_keys(fields)
                            st.rerun()
                        except Exception as e:
                            st.error(sanitize_error(f"Erro na extração: {e}"))
            except Exception as e:
                st.error(sanitize_error(f"Erro ao processar arquivo: {e}"))

with col_vaga:
    job_description = st.text_area(
        "2. Descrição da vaga (opcional)",
        value=st.session_state.gupy_job_description,
        height=200,
        placeholder="Cole aqui a descrição da vaga da GUPY...",
        key="gupy_vaga_textarea",
    )
    st.session_state.gupy_job_description = job_description

st.divider()

fields = st.session_state.gupy_fields or {}

st.subheader("3. Editar campos")

contact_col1, contact_col2 = st.columns(2)

with contact_col1:
    nome = st.text_input(
        "Nome completo", value=fields.get("nome_completo", ""),
        key="gupy_nome",
    )
    email = st.text_input(
        "Email", value=fields.get("email", ""), key="gupy_email",
    )
    telefone = st.text_input(
        "Telefone", value=fields.get("telefone", ""), key="gupy_telefone",
    )
    cargo_atual = st.text_input(
        "Cargo atual", value=fields.get("cargo_atual", ""),
        key="gupy_cargo_atual",
    )

with contact_col2:
    linkedin = st.text_input(
        "LinkedIn", value=fields.get("linkedin", ""), key="gupy_linkedin",
    )
    github = st.text_input(
        "GitHub", value=fields.get("github", ""), key="gupy_github",
    )
    cidade = st.text_input(
        "Cidade", value=fields.get("cidade", ""), key="gupy_cidade",
    )
    estado = st.text_input(
        "Estado (UF)", value=fields.get("estado", ""), key="gupy_estado",
    )

st.divider()

st.caption(
    "Separe cada experiência por `---` (três traços). "
    "Use o formato: Empresa: / Cargo: / Período: / Descrição:"
)
experiencias_text = st.text_area(
    "Experiência Profissional",
    value=_experiencias_to_text(fields.get("experiencias", [])),
    height=250,
    key="gupy_experiencias_text",
    placeholder=(
        "Empresa: Empresa X\n"
        "Cargo: Desenvolvedor Python\n"
        "Período: Jan/2022 - atual\n"
        "Descrição: Liderei migração de 3 sistemas para Docker, "
        "reduzindo custos de infra em 40%.\n"
        "---\n"
        "Empresa: Startup Y\n"
        "Cargo: Estagiário\n"
        "Período: Jan/2020 - Dez/2021\n"
        "Descrição: Desenvolvi APIs REST com Django e PostgreSQL."
    ),
)

st.caption(
    "Separe cada formação por `---` (três traços). "
    "Use o formato: Instituição: / Curso: / Nível: / Ano:"
)
formacao_text = st.text_area(
    "Formação Acadêmica",
    value=_formacao_to_text(fields.get("formacao", [])),
    height=150,
    key="gupy_formacao_text",
    placeholder=(
        "Instituição: Universidade Federal\n"
        "Curso: Ciência da Computação\n"
        "Nível: Graduação\n"
        "Ano: 2022\n"
        "---\n"
        "Instituição: Instituto Y\n"
        "Curso: Técnico em Informática\n"
        "Nível: Técnico\n"
        "Ano: 2018"
    ),
)

col_habs, col_idiomas, col_certs = st.columns(3)

with col_habs:
    habilidades_text = st.text_area(
        "Habilidades (uma por linha)",
        value="\n".join(fields.get("habilidades", [])),
        height=150,
        key="gupy_habilidades",
        placeholder="Python\nDjango\nPostgreSQL\nDocker\nAWS",
    )

with col_idiomas:
    idiomas_text = st.text_area(
        "Idiomas (um por linha)",
        value="\n".join(fields.get("idiomas", [])),
        height=150,
        key="gupy_idiomas",
        placeholder="Inglês avançado\nEspanhol básico",
    )

with col_certs:
    certificacoes_text = st.text_area(
        "Certificações (uma por linha)",
        value="\n".join(fields.get("certificacoes", [])),
        height=150,
        key="gupy_certificacoes",
        placeholder="AWS Solutions Architect\nScrum Master",
    )

st.divider()

def _read_form_fields(nome, email, telefone, linkedin, github, cidade, estado,
                      cargo_atual, experiencias_text, formacao_text,
                      habilidades_text, idiomas_text, certificacoes_text):
    return {
        "nome_completo": nome,
        "email": email,
        "telefone": telefone,
        "linkedin": linkedin,
        "github": github,
        "cidade": cidade,
        "estado": estado,
        "cargo_atual": cargo_atual,
        "experiencias": _parse_experiencias(experiencias_text),
        "formacao": _parse_formacao(formacao_text),
        "habilidades": [h.strip() for h in habilidades_text.split("\n") if h.strip()],
        "idiomas": [i.strip() for i in idiomas_text.split("\n") if i.strip()],
        "certificacoes": [c.strip() for c in certificacoes_text.split("\n") if c.strip()],
    }


st.subheader("4. Gerar")

has_job = bool(st.session_state.gupy_job_description.strip())

col_btn1, col_btn2, col_btn3 = st.columns(3)

with col_btn1:
    if st.button("📄 Gerar Currículo GUPY", type="primary", use_container_width=True):
        built_fields = _read_form_fields(
            nome, email, telefone, linkedin, github, cidade, estado,
            cargo_atual, experiencias_text, formacao_text,
            habilidades_text, idiomas_text, certificacoes_text,
        )
        st.session_state.gupy_fields = built_fields
        st.session_state.gupy_resume_text = build_gupy_resume(built_fields)
        st.session_state.gupy_optimized_text = ""
        st.session_state.gupy_apresente_se = ""
        st.rerun()

with col_btn2:
    if st.button(
        "📝 Gerar Apresente-se",
        type="secondary",
        use_container_width=True,
        disabled=not has_job,
    ):
        built_fields = _read_form_fields(
            nome, email, telefone, linkedin, github, cidade, estado,
            cargo_atual, experiencias_text, formacao_text,
            habilidades_text, idiomas_text, certificacoes_text,
        )
        st.session_state.gupy_fields = built_fields
        with st.spinner("Gerando Apresente-se..."):
            try:
                apresente = generate_apresente_se(
                    built_fields, st.session_state.gupy_job_description,
                )
                st.session_state.gupy_apresente_se = apresente
                st.rerun()
            except Exception as e:
                st.error(sanitize_error(f"Erro ao gerar Apresente-se: {e}"))

with col_btn3:
    has_resume = bool(st.session_state.gupy_resume_text.strip())
    if st.button(
        "🚀 Otimizar com IA",
        type="secondary",
        use_container_width=True,
        disabled=not has_resume,
    ):
        with st.spinner("Otimizando currículo com IA..."):
            try:
                optimized = optimize_gupy_resume(
                    st.session_state.gupy_resume_text,
                    st.session_state.gupy_job_description,
                )
                st.session_state.gupy_optimized_text = optimized
                st.rerun()
            except Exception as e:
                st.error(sanitize_error(f"Erro ao otimizar: {e}"))

if st.session_state.gupy_resume_text:
    st.divider()
    st.subheader("📄 Currículo Formatado para GUPY")
    st.text_area(
        "Resultado",
        value=st.session_state.gupy_resume_text,
        height=400,
        key="gupy_resultado",
        label_visibility="collapsed",
    )
    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        st.download_button(
            label="📥 Baixar currículo (TXT)",
            data=st.session_state.gupy_resume_text,
            file_name="curriculo_gupy.txt",
            mime="text/plain",
            use_container_width=True,
        )

if st.session_state.gupy_optimized_text:
    st.divider()
    st.subheader("🚀 Currículo Otimizado com IA")
    st.caption("Descrições reescritas, verbos de ação, keywords da vaga incorporadas.")
    st.text_area(
        "Otimizado",
        value=st.session_state.gupy_optimized_text,
        height=400,
        key="gupy_optimizado",
        label_visibility="collapsed",
    )
    st.download_button(
        label="📥 Baixar currículo otimizado (TXT)",
        data=st.session_state.gupy_optimized_text,
        file_name="curriculo_gupy_otimizado.txt",
        mime="text/plain",
    )

if st.session_state.gupy_apresente_se:
    st.divider()
    st.subheader("📝 Apresente-se GUPY")
    char_count = len(st.session_state.gupy_apresente_se)
    st.caption(f"{char_count} de 1500 caracteres")
    st.info(st.session_state.gupy_apresente_se)
    st.download_button(
        label="📥 Baixar Apresente-se (TXT)",
        data=st.session_state.gupy_apresente_se,
        file_name="apresente_se_gupy.txt",
        mime="text/plain",
    )
