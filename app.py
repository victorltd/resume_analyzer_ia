import re
import streamlit as st
from src.secrets import sanitize_error
from src.parser import extract_text
from src.deepseek_client import analyze_resume, analyze_resume_only
from src.supabase_client import (
    get_or_create_device_id,
    add_quota,
    save_analysis,
)
from src.payment import create_pix_payment, check_payment_status, PRICING_PLANS
from src.utils import (
    render_score_gauge,
    render_radar_chart,
    render_breakdown_bars,
    render_acoes,
    render_keyword_tags,
)

MAX_FILE_SIZE_MB = 5
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

st.set_page_config(
    page_title="ResuMax - Analise ATS de Curriculos",
    page_icon="📄",
    layout="wide",
)

st.markdown("""
<style>
    .stButton > button { font-weight: 600; }
    .stDownloadButton > button { font-weight: 600; }
    div[data-testid="stFileUploadDropzone"] { border: 2px dashed #475569 !important; }
    div[data-testid="stFileUploadDropzone"]:hover { border-color: #3b82f6 !important; }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_analyze_resume(resume_text: str, job_description: str) -> dict:
    return analyze_resume(resume_text, job_description)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_analyze_resume_only(resume_text: str) -> dict:
    return analyze_resume_only(resume_text)


if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "analysis_mode" not in st.session_state:
    st.session_state.analysis_mode = None
if "resume_text" not in st.session_state:
    st.session_state.resume_text = None
if "file_name" not in st.session_state:
    st.session_state.file_name = None
if "file_size" not in st.session_state:
    st.session_state.file_size = 0
if "job_description" not in st.session_state:
    st.session_state.job_description = ""
if "device_id" not in st.session_state:
    st.session_state.device_id = None
if "payment_state" not in st.session_state:
    st.session_state.payment_state = None
if "show_payment" not in st.session_state:
    st.session_state.show_payment = False
device_id = get_or_create_device_id()
st.session_state.device_id = device_id


with st.sidebar:
    st.title("📄 ResuMax")

    st.divider()
    st.page_link("pages/1_Gupy.py", label="🛠️ Montar para GUPY", icon="🛠️")
    st.divider()
    st.caption("Powered by DeepSeek V4 Pro")


def handle_file_upload(uploaded_file):
    if uploaded_file is None:
        st.session_state.resume_text = None
        st.session_state.file_name = None
        st.session_state.file_size = 0
        return

    file_bytes = uploaded_file.read()

    if len(file_bytes) > MAX_FILE_SIZE_BYTES:
        st.error(
            sanitize_error(
                f"Arquivo excede o limite de {MAX_FILE_SIZE_MB} MB. "
                f"Tamanho: {len(file_bytes) / (1024*1024):.1f} MB"
            )
        )
        st.session_state.resume_text = None
        st.session_state.file_name = None
        st.session_state.file_size = 0
        return

    try:
        resume_text = extract_text(file_bytes, uploaded_file.name)
        st.session_state.resume_text = resume_text
        st.session_state.file_name = uploaded_file.name
        st.session_state.file_size = len(file_bytes)
    except Exception as e:
        st.error(sanitize_error(f"Erro ao processar arquivo: {e}"))
        st.session_state.resume_text = None
        st.session_state.file_name = None
        st.session_state.file_size = 0



if not st.session_state.analysis:

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("1. Curriculo")

        uploaded_file = st.file_uploader(
            f"Solte seu curriculo aqui — PDF ou DOCX ate {MAX_FILE_SIZE_MB} MB",
            type=["pdf", "docx"],
            key="file_uploader",
            help=f"Aceitamos PDF ou DOCX ate {MAX_FILE_SIZE_MB} MB. "
                 "A validacao acontece antes do envio.",
            label_visibility="collapsed",
        )

        if uploaded_file is not None:
            handle_file_upload(uploaded_file)

            if st.session_state.resume_text:
                st.success(
                    f"**{st.session_state.file_name}**  |  "
                    f"{st.session_state.file_size / 1024:.0f} KB  |  "
                    f"Pronto para analise"
                )

                char_count = len(st.session_state.resume_text)
                with st.expander(f"Texto extraido ({char_count} caracteres)"):
                    preview = st.session_state.resume_text[:2000]
                    if len(st.session_state.resume_text) > 2000:
                        preview += (
                            f"\n\n... +{len(st.session_state.resume_text) - 2000} "
                            "caracteres"
                        )
                    st.text(preview)

    with col2:
        st.subheader("2. Descricao da Vaga (opcional)")
        job_description = st.text_area(
            "Cole a descricao da vaga para comparacao de palavras-chave",
            value=st.session_state.job_description,
            height=320,
            placeholder=(
                "Ex: Estamos buscando um Desenvolvedor Python Senior com "
                "experiencia em Django, PostgreSQL, Docker, AWS..."
            ),
            key="job_textarea",
            help="Opcional. Com a vaga, comparamos keywords. "
                 "Sem a vaga, analisamos apenas formatacao e estrutura.",
            label_visibility="collapsed",
        )
        st.session_state.job_description = job_description

    st.divider()

    has_file = st.session_state.resume_text is not None
    has_job = bool(st.session_state.job_description.strip())

    col_btn, col_info = st.columns([1, 3])

    with col_btn:
        disabled = not has_file

        if st.button(
            "🔍 Analisar Curriculo",
            type="primary",
            disabled=disabled,
            use_container_width=True,
        ):
            mode = "com_vaga" if has_job else "sem_vaga"
            with st.spinner(
                "Analisando curriculo com IA... "
                "Isso pode levar alguns segundos."
            ):
                try:
                    if has_job:
                        result = cached_analyze_resume(
                            st.session_state.resume_text,
                            st.session_state.job_description,
                        )
                    else:
                        result = cached_analyze_resume_only(
                            st.session_state.resume_text
                        )

                    st.session_state.analysis = result
                    st.session_state.analysis_mode = mode

                    save_analysis(
                        device_id,
                        st.session_state.file_name,
                        st.session_state.file_size,
                        result,
                        st.session_state.resume_text,
                        st.session_state.job_description,
                        mode,
                    )
                    st.rerun()
                except Exception as e:
                    st.error(sanitize_error(f"Erro na analise: {e}"))

    with col_info:
        if not has_file:
            st.info("📎 Envie um curriculo para comecar")

    st.caption(
        "O arquivo e enviado apenas quando passa pelas regras de formato e tamanho. "
        f"PDF / DOCX / {MAX_FILE_SIZE_MB} MB"
    )

else:
    result = st.session_state.analysis
    is_cv_only = st.session_state.analysis_mode == "sem_vaga"

    st.divider()

    cargo = result.get("cargo_detectado", "")
    if cargo:
        st.markdown(f"Cargo detectado: **{cargo}**")

    st.markdown(
        f"**{result.get('overall_score', 0)}** de 100"
    )

    col_score, col_chart = st.columns([1, 2])

    with col_score:
        render_score_gauge(result.get("overall_score", 0))

    with col_chart:
        breakdown = result.get("breakdown", {})
        if breakdown:
            render_radar_chart(breakdown)
            st.markdown(
                "Combina aderencia a palavras-chave, legibilidade do parser "
                "e clareza da estrutura."
            )

    st.subheader("Detalhamento")
    breakdown = result.get("breakdown", {})
    if breakdown:
        render_breakdown_bars(breakdown)

    issues = result.get("formatting_issues", [])
    if issues:
        st.subheader("⚠️ Problemas de Formatacao")
        for issue in issues:
            st.warning(issue)

    if not is_cv_only:
        matching = result.get("matching_keywords", [])
        missing = result.get("missing_keywords", [])
        if matching or missing:
            st.subheader("🔑 Palavras-chave")
            col_match, col_miss = st.columns(2)

            with col_match:
                render_keyword_tags(
                    matching,
                    "Encontradas no curriculo",
                    "#10b981",
                )

            with col_miss:
                render_keyword_tags(
                    missing,
                    "Faltando no curriculo",
                    "#ef4444",
                )

    proximas_acoes = result.get("proximas_acoes", [])
    if proximas_acoes:
        st.subheader("Proximas acoes")
        st.caption("Recomendacoes priorizadas")
        render_acoes(proximas_acoes)

    suggestions = result.get("suggestions", [])
    if suggestions and not proximas_acoes:
        st.subheader("💡 Sugestoes de Melhoria")
        for i, suggestion in enumerate(suggestions, 1):
            clean = re.sub(r"<[^>]*>", "", str(suggestion))
            st.markdown(f"**{i}.** {clean}")

    optimized = result.get("optimized_resume", "")
    if optimized:
        st.subheader("📝 Curriculo Otimizado")
        with st.expander("Clique para ver o curriculo otimizado completo"):
            st.text_area(
                "Curriculo otimizado",
                value=optimized,
                height=400,
                key="optimized_text",
                label_visibility="collapsed",
            )
            st.download_button(
                label="📥 Baixar curriculo otimizado (TXT)",
                data=optimized,
                file_name="curriculo_otimizado.txt",
                mime="text/plain",
            )

    st.divider()
    st.caption(
        "Esta ferramenta e um assistente. "
        "Sempre revise o curriculo otimizado antes de envia-lo a uma vaga."
    )


if st.session_state.show_payment:
    with st.sidebar:
        st.divider()
        st.subheader("💳 Comprar analises")

        plan = st.selectbox(
            "Escolha o pacote",
            options=list(PRICING_PLANS.keys()),
            format_func=lambda x: (
                f"{PRICING_PLANS[x]['label']} — "
                f"R$ {PRICING_PLANS[x]['amount']:.2f}"
            ),
        )

        plan_data = PRICING_PLANS[plan]

        st.markdown(f"""
        <div style="
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 8px;
            padding: 16px;
            text-align: center;
        ">
            <div style="font-size: 24px; font-weight: 800; color: #e2e8f0;">
                R$ {plan_data['amount']:.2f}
            </div>
            <div style="font-size: 14px; color: #94a3b8;">
                {plan_data['label']}
            </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "🔑 Pagar com PIX",
            type="primary",
            use_container_width=True,
        ):
            with st.spinner("Gerando QR Code PIX..."):
                payment_result = create_pix_payment(
                    amount=plan_data["amount"],
                    description=plan_data["description"],
                    device_id=device_id,
                )

                if payment_result and "error" not in payment_result:
                    st.session_state.payment_state = {
                        "payment_id": payment_result["payment_id"],
                        "plan": plan,
                        **payment_result,
                    }
                    st.rerun()
                else:
                    error = (
                        payment_result.get("error", "Erro desconhecido")
                        if payment_result
                        else "Erro ao conectar"
                    )
                    st.error(sanitize_error(f"Erro ao gerar pagamento: {error}"))

        if st.button("Cancelar", use_container_width=True):
            st.session_state.show_payment = False
            st.rerun()

    if st.session_state.payment_state:
        payment = st.session_state.payment_state

        with st.sidebar:
            st.divider()
            st.subheader("📱 Pagamento PIX")

            if payment.get("qr_code_base64"):
                st.markdown(f"""
                <div style="text-align: center; padding: 16px;">
                    <img src="data:image/png;base64,{payment['qr_code_base64']}"
                         style="width: 200px; border-radius: 8px;">
                    <p style="font-size: 12px; color: #94a3b8; margin-top: 8px;">
                        Escaneie o QR Code com seu app de banco
                    </p>
                </div>
                """, unsafe_allow_html=True)

            if payment.get("qr_code"):
                st.code(payment["qr_code"], language=None)

            if st.button("Verificar pagamento", use_container_width=True):
                status = check_payment_status(payment["payment_id"])
                if status and status.get("status") == "approved":
                    plan_data = PRICING_PLANS[payment["plan"]]
                    add_quota(device_id, plan_data["quota_add"])
                    st.success("Pagamento aprovado! Analises liberadas.")
                    st.session_state.payment_state = None
                    st.session_state.show_payment = False
                    st.rerun()
                else:
                    st.info("Pagamento ainda nao confirmado. Tente novamente.")

            if st.button("Cancelar pagamento", use_container_width=True):
                st.session_state.payment_state = None
                st.session_state.show_payment = False
                st.rerun()
