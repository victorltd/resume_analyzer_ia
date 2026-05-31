import re
import streamlit as st
import plotly.graph_objects as go

BREAKDOWN_LABELS = {
    "keywords": "Palavras-chave",
    "formatting_ats": "Formatacao ATS",
    "formatting": "Formatacao ATS",
    "structure": "Estrutura",
    "contact": "Contato",
    "results": "Resultados",
    "experience": "Experiencia",
    "education": "Formacao",
    "content": "Conteudo",
    "readability": "Legibilidade",
}


def render_score_gauge(score: int):
    if score < 40:
        color = "#ef4444"
        label = "Baixo"
    elif score < 70:
        color = "#f59e0b"
        label = "Medio"
    else:
        color = "#10b981"
        label = "Alto"

    st.markdown(f"""
    <div style="text-align: center; margin: 0;">
        <div style="font-size: 13px; color: #888; margin-bottom: 8px;">Nota geral</div>
        <div style="font-size: 72px; font-weight: 800; color: {color}; line-height: 1;">{score}</div>
        <div style="font-size: 14px; color: #888;">de 100</div>
        <div style="
            background: {color}18;
            color: {color};
            padding: 4px 16px;
            border-radius: 20px;
            font-size: 13px;
            font-weight: 600;
            display: inline-block;
            margin-top: 8px;
        ">{label}</div>
    </div>
    """, unsafe_allow_html=True)


def render_radar_chart(breakdown: dict):
    categories = list(breakdown.keys())
    values = list(breakdown.values())

    categories_display = [
        BREAKDOWN_LABELS.get(c, c.replace("_", " ").title()) for c in categories
    ]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values + [values[0]],
        theta=categories_display + [categories_display[0]],
        fill="toself",
        fillcolor="rgba(59, 130, 246, 0.2)",
        line=dict(color="#3b82f6", width=2),
        name="Score",
    ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], showticklabels=False),
            angularaxis=dict(rotation=90, direction="clockwise"),
        ),
        showlegend=False,
        margin=dict(l=30, r=30, t=20, b=20),
        height=350,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    st.plotly_chart(fig, use_container_width=True)


def render_breakdown_bars(breakdown: dict):
    """Renderiza barras horizontais individuais para cada criterio."""
    for key, value in breakdown.items():
        label = BREAKDOWN_LABELS.get(key, key.replace("_", " ").title())

        if value >= 80:
            color = "#10b981"
        elif value >= 50:
            color = "#f59e0b"
        else:
            color = "#ef4444"

        description = _get_breakdown_description(key, value)

        st.markdown(f"""
        <div style="margin-bottom: 12px;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 2px;">
                <span style="font-size: 14px; font-weight: 500;">{label}</span>
                <span style="font-size: 14px; font-weight: 700; color: {color};">{value}</span>
            </div>
            <div style="
                background: #334155;
                border-radius: 4px;
                height: 6px;
                overflow: hidden;
            ">
                <div style="
                    background: {color};
                    width: {value}%;
                    height: 100%;
                    border-radius: 4px;
                    transition: width 0.5s;
                "></div>
            </div>
            <div style="font-size: 12px; color: #94a3b8; margin-top: 3px;">{description}</div>
        </div>
        """, unsafe_allow_html=True)


def _get_breakdown_description(key: str, value: int) -> str:
    if key == "keywords":
        if value >= 80:
            return "Excelente uso de termos tecnicos especificos, essenciais para a area."
        elif value >= 50:
            return "Uso razoavel de palavras-chave, mas pode melhorar a densidade de termos tecnicos."
        else:
            return "Baixa presenca de palavras-chave da vaga. Adicione termos tecnicos relevantes."
    elif key in ("formatting_ats", "formatting"):
        if value >= 80:
            return "O layout e limpo e legivel, otimo para parsers ATS."
        elif value >= 50:
            return "Layout aceitavel, mas com alguns elementos que podem confundir parsers."
        else:
            return "Problemas serios de formatacao detectados. Corrija tabelas, colunas e fontes."
    elif key == "structure":
        if value >= 80:
            return "A organizacao esta correta e as secoes sao bem definidas, facilitando a leitura."
        elif value >= 50:
            return "Estrutura razoavel, mas algumas secoes poderiam ser melhor organizadas."
        else:
            return "Estrutura confusa. Use secoes padronizadas com titulos claros."
    elif key == "contact":
        if value >= 80:
            return "Todas as informacoes de contato necessarias, incluindo LinkedIn e GitHub."
        elif value >= 50:
            return "Contato basico presente. Considere adicionar LinkedIn, GitHub ou portfolio."
        else:
            return "Informacoes de contato insuficientes ou mal posicionadas."
    elif key == "results":
        if value >= 80:
            return "Otimo uso de metricas quantitativas e verbos de acao fortes."
        elif value >= 50:
            return "Apresenta alguns resultados, mas pode expandir o uso de metricas numericas."
        else:
            return "Foco excessivo em tarefas. Adicione metricas e resultados concretos."
    elif key in ("education", "formacao"):
        if value >= 80:
            return "Formacao bem alinhada e claramente apresentada."
        else:
            return "Formacao pode ser melhor detalhada ou organizada."
    elif key in ("experience", "experiencia"):
        if value >= 80:
            return "Experiencia bem descrita e alinhada com o esperado."
        else:
            return "Descricao de experiencia pode ser mais especifica e rica em detalhes."
    elif key == "content":
        if value >= 80:
            return "Conteudo rico em verbos de acao, metricas e realizacoes concretas."
        else:
            return "Conteudo generico. Enriqueza com verbos de acao e metricas."
    elif key == "readability":
        if value >= 80:
            return "Otima legibilidade, paragrafos concisos e bem espacados."
        else:
            return "Texto denso ou mal distribuido. Use paragrafos mais curtos e espacamento."
    return ""


def render_acoes(proximas_acoes: list):
    if not proximas_acoes:
        return

    prioridade_config = {
        "Alta": {"icon": "🔴", "bg": "#ef444420", "border": "#ef4444", "color": "#ef4444"},
        "alta": {"icon": "🔴", "bg": "#ef444420", "border": "#ef4444", "color": "#ef4444"},
        "Media": {"icon": "🟡", "bg": "#f59e0b20", "border": "#f59e0b", "color": "#f59e0b"},
        "media": {"icon": "🟡", "bg": "#f59e0b20", "border": "#f59e0b", "color": "#f59e0b"},
        "Baixa": {"icon": "🟢", "bg": "#10b98120", "border": "#10b981", "color": "#10b981"},
        "baixa": {"icon": "🟢", "bg": "#10b98120", "border": "#10b981", "color": "#10b981"},
    }

    for acao in proximas_acoes:
        if isinstance(acao, str):
            prioridade_map = {
                "alta": "Alta", "média": "Media", "media": "Media",
                "baixa": "Baixa",
            }
            prioridade = "Media"
            texto_acao = acao
            match = re.match(
                r"^(alta|média|media|baixa)\s*:?\s*",
                acao.strip(),
                re.IGNORECASE,
            )
            if match:
                key = match.group(1).lower()
                prioridade = prioridade_map.get(key, "Media")
                texto_acao = acao[match.end():].strip()
            texto_impacto = ""
        else:
            prioridade = str(acao.get("prioridade", "Media"))
            texto_acao = str(acao.get("acao", ""))
            texto_impacto = str(acao.get("impacto", ""))

        texto_acao = re.sub(r"<[^>]*>", "", texto_acao)
        texto_impacto = re.sub(r"<[^>]*>", "", texto_impacto)

        cfg = prioridade_config.get(prioridade, prioridade_config["Media"])

        st.markdown(f"""
        <div style="
            border-left: 4px solid {cfg['border']};
            padding: 12px 16px;
            margin-bottom: 10px;
            background: {cfg['bg']};
            border-radius: 0 8px 8px 0;
        ">
            <div style="
                display: flex;
                align-items: center;
                gap: 8px;
                margin-bottom: 6px;
            ">
                <span style="font-size: 12px; font-weight: 700; color: {cfg['color']};">
                    {cfg['icon']} {prioridade}
                </span>
            </div>
            <div style="font-size: 14px; color: #e2e8f0; margin-bottom: 4px;">
                {texto_acao}
            </div>
            <div style="font-size: 12px; color: #94a3b8;">
                {texto_impacto}
            </div>
        </div>
        """, unsafe_allow_html=True)


def render_keyword_tags(keywords: list, label: str, color: str):
    count = len(keywords)
    st.markdown(f"**{label}** ({count})")

    if not keywords:
        st.caption("Nenhuma encontrada")
        return

    tags_html = " ".join([
        f'<span style="background:{color}; color:white; padding:4px 12px; '
        f'border-radius:20px; font-size:13px; margin:2px; display:inline-block;">'
        f'{kw}</span>'
        for kw in keywords
    ])
    st.markdown(tags_html, unsafe_allow_html=True)


def render_analysis_summary_card(
    analysis_id: str,
    filename: str,
    score: int,
    cargo: str,
    mode: str,
    created_at: str,
):
    if score >= 80:
        score_color = "#10b981"
    elif score >= 50:
        score_color = "#f59e0b"
    else:
        score_color = "#ef4444"

    mode_label = "Com vaga" if mode == "com_vaga" else "Apenas CV"
    cargo_str = cargo or "Nao detectado"

    st.markdown(f"""
    <div style="
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    ">
        <div style="flex: 1;">
            <div style="font-size: 14px; font-weight: 600; color: #e2e8f0;">{filename}</div>
            <div style="font-size: 12px; color: #94a3b8;">
                {cargo_str} &middot; {mode_label} &middot; {created_at[:10]}
            </div>
        </div>
        <div style="
            font-size: 24px;
            font-weight: 800;
            color: {score_color};
            min-width: 60px;
            text-align: right;
        ">{score}</div>
    </div>
    """, unsafe_allow_html=True)
