"""Rotinas de visualização e execução rastreável dos caminhos alternados.

O módulo não depende de NetworkX ou Matplotlib: as figuras são SVG e usam os
mesmos estados de alocação produzidos pelo notebook.
"""

from html import escape


CORES_ARESTAS = {
    "base": "#cbd5e1",
    "proposta": "#2563eb",
    "emparelhamento": "#15803d",
    "rejeicao": "#dc2626",
}


def arestas_rejeitadas_historico(historico, lado_proponente):
    """Converte os eventos de rejeição em pares (aluno, projeto)."""
    rejeitadas = set()
    for evento in historico:
        if len(evento) < 3 or not str(evento[2]).startswith("rejeitado"):
            continue
        primeiro, segundo = evento[:2]
        if lado_proponente == "aluno":
            rejeitadas.add((primeiro, segundo))
        elif lado_proponente == "projeto":
            rejeitadas.add((segundo, primeiro))
        else:
            raise ValueError("lado_proponente deve ser 'aluno' ou 'projeto'")
    return rejeitadas


def _copiar_selecionados(selecionados):
    return {projeto: list(alunos) for projeto, alunos in selecionados.items()}


def _arestas_emparelhadas(selecionados):
    return {
        (aluno, projeto)
        for projeto, alunos in selecionados.items()
        for aluno in alunos
    }


def _capacidades_validas(projetos, selecionados):
    return all(
        len(selecionados.get(projeto, ())) <= dados["vagas"]
        for projeto, dados in projetos.items()
    )


def executar_iteracoes(
    alunos,
    projetos,
    alocacao_inicial,
    selecionados_inicial,
    historico_base,
    lado_proponente,
    buscar_caminhos,
    aplicar_caminho,
    verificar_estabilidade,
    quantidade=10,
):
    """Registra dez rodadas determinísticas e só aceita aumentos estáveis.

    Um caminho descoberto é aplicado primeiro sobre cópias. O aumento só entra
    no estado corrente quando respeita as capacidades e continua sem pares
    bloqueantes; os demais caminhos são registrados como rejeitados.
    """
    alocacao = dict(alocacao_inicial)
    selecionados = _copiar_selecionados(selecionados_inicial)
    rejeitadas_base = arestas_rejeitadas_historico(historico_base, lado_proponente)
    estados = []

    for numero in range(1, quantidade + 1):
        nao_alocados_antes = [
            aluno for aluno in alunos if alocacao.get(aluno) is None
        ]
        propostas = set()
        caminhos_rejeitados = set()
        tentativas = 0
        aumentos = 0
        rejeicoes_por_instabilidade = 0

        for aluno in nao_alocados_antes:
            if alocacao.get(aluno) is not None:
                continue

            trilha = []
            caminho = buscar_caminhos(
                aluno,
                alunos,
                projetos,
                alocacao,
                selecionados,
                trilha=trilha,
            )
            propostas.update(trilha)
            if caminho is None:
                continue

            tentativas += 1
            alocacao_candidata = dict(alocacao)
            selecionados_candidatos = _copiar_selecionados(selecionados)
            aplicar_caminho(caminho, alocacao_candidata, selecionados_candidatos)

            if not _capacidades_validas(projetos, selecionados_candidatos):
                caminhos_rejeitados.update(caminho)
                continue

            bloqueadores_candidatos = verificar_estabilidade(
                alunos,
                projetos,
                alocacao_candidata,
                selecionados_candidatos,
            )
            if bloqueadores_candidatos:
                caminhos_rejeitados.update(caminho)
                rejeicoes_por_instabilidade += 1
                continue

            alocacao = alocacao_candidata
            selecionados = selecionados_candidatos
            aumentos += 1

        arestas_emparelhadas = _arestas_emparelhadas(selecionados)
        propostas -= arestas_emparelhadas
        propostas -= caminhos_rejeitados
        bloqueadores = verificar_estabilidade(
            alunos, projetos, alocacao, selecionados
        )
        estados.append(
            {
                "iteracao": numero,
                "alocacao": dict(alocacao),
                "selecionados": _copiar_selecionados(selecionados),
                "propostas_ativas": frozenset(propostas),
                "arestas_rejeitadas": frozenset(
                    rejeitadas_base | caminhos_rejeitados
                ),
                "tentativas": tentativas,
                "aumentos": aumentos,
                "caminhos_rejeitados": len(caminhos_rejeitados),
                "rejeicoes_por_instabilidade": rejeicoes_por_instabilidade,
                "alocados": sum(len(lista) for lista in selecionados.values()),
                "projetos_ocupados": sum(bool(lista) for lista in selecionados.values()),
                "sem_projeto": sum(
                    alocacao.get(aluno) is None for aluno in alunos
                ),
                "pares_bloqueantes": list(bloqueadores),
                "capacidades_validas": _capacidades_validas(projetos, selecionados),
            }
        )

    return estados


def gerar_svg_bipartido(
    alunos,
    projetos,
    estado,
    nome_variante,
    largura=1100,
    altura=1540,
):
    """Desenha uma fotografia do grafo bipartido em SVG acessível e escalável."""
    estudantes = list(alunos)
    lista_projetos = list(projetos)
    topo, base = 150, altura - 95
    x_aluno, x_projeto = 175, largura - 175

    def coordenadas(ids, x):
        if len(ids) == 1:
            return {ids[0]: (x, (topo + base) / 2)}
        passo = (base - topo) / (len(ids) - 1)
        return {identificador: (x, topo + i * passo) for i, identificador in enumerate(ids)}

    pos_alunos = coordenadas(estudantes, x_aluno)
    pos_projetos = coordenadas(lista_projetos, x_projeto)
    emparelhadas = _arestas_emparelhadas(estado["selecionados"])
    ativas = set(estado["propostas_ativas"])
    rejeitadas = set(estado["arestas_rejeitadas"])

    def estilo_aresta(aluno, projeto):
        aresta = (aluno, projeto)
        if aresta in emparelhadas:
            return CORES_ARESTAS["emparelhamento"], 2.8, 0.95, "emparelhamento temporário"
        if aresta in ativas:
            return CORES_ARESTAS["proposta"], 1.8, 0.9, "proposta ativa"
        if aresta in rejeitadas:
            return CORES_ARESTAS["rejeicao"], 1.45, 0.8, "rejeição"
        return CORES_ARESTAS["base"], 0.75, 0.56, "preferência ainda não tentada"

    alocados = estado["alocados"]
    ocupados = estado["projetos_ocupados"]
    estavel = not estado["pares_bloqueantes"]
    subtitulo = (
        f"{alocados} alunos alocados | {ocupados} projetos ocupados | "
        f"{estado['aumentos']} aumentos estáveis nesta iteração | "
        f"{'estável' if estavel else str(len(estado['pares_bloqueantes'])) + ' pares bloqueantes'}"
    )

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {largura} {altura}" '
        f'role="img" aria-labelledby="titulo-svg descricao-svg">',
        '<style>text{font-family:Arial,Helvetica,sans-serif} .rotulo{font-size:12px}</style>',
        f'<title id="titulo-svg">Iteração {estado["iteracao"]} - {escape(nome_variante)}</title>',
        f'<desc id="descricao-svg">Grafo bipartido com {len(estudantes)} alunos e '
        f'{len(lista_projetos)} projetos. {escape(subtitulo)}. As cores indicam propostas, '
        'emparelhamentos temporários e rejeições.</desc>',
        f'<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{largura/2}" y="37" text-anchor="middle" font-size="22" font-weight="700">'
        f'Iteração {estado["iteracao"]} — {escape(nome_variante)}</text>',
        f'<text x="{largura/2}" y="64" text-anchor="middle" font-size="14">'
        f'{escape(subtitulo)}</text>',
        f'<text x="{x_aluno}" y="102" text-anchor="middle" font-size="14" font-weight="700">'
        f'Alunos ({len(estudantes)})</text>',
        f'<text x="{x_projeto}" y="102" text-anchor="middle" font-size="14" font-weight="700">'
        f'Projetos ({len(lista_projetos)})</text>',
    ]

    for aluno in estudantes:
        for projeto in dict.fromkeys(alunos[aluno]["preferencias"]):
            if projeto not in pos_projetos:
                continue
            x1, y1 = pos_alunos[aluno]
            x2, y2 = pos_projetos[projeto]
            cor, espessura, opacidade, estado_aresta = estilo_aresta(aluno, projeto)
            partes.append(
                f'<line x1="{x1}" y1="{y1:.2f}" x2="{x2}" y2="{y2:.2f}" '
                f'stroke="{cor}" stroke-width="{espessura}" opacity="{opacidade}">'
                f'<title>{escape(aluno)} — {escape(projeto)}: {estado_aresta}</title></line>'
            )

    for aluno, (x, y) in pos_alunos.items():
        cor = "#15803d" if estado["alocacao"].get(aluno) is not None else "#64748b"
        partes.append(
            f'<circle cx="{x}" cy="{y:.2f}" r="3.7" fill="{cor}" stroke="#ffffff" '
            f'stroke-width="0.7"><title>{escape(aluno)} — nota {alunos[aluno]["nota"]}</title></circle>'
        )

    for projeto, (x, y) in pos_projetos.items():
        vagas = projetos[projeto]["vagas"]
        selecionados = estado["selecionados"].get(projeto, [])
        preenchimento = "#dcfce7" if selecionados else "#f8fafc"
        partes.append(
            f'<rect x="{x-7}" y="{y-7:.2f}" width="14" height="14" rx="2" '
            f'fill="{preenchimento}" stroke="#334155" stroke-width="1.2">'
            f'<title>{escape(projeto)} — {len(selecionados)}/{vagas} vagas ocupadas; '
            f'nota mínima {projetos[projeto]["nota_minima"]}</title></rect>'
        )
        partes.append(
            f'<text class="rotulo" x="{x+13}" y="{y+4:.2f}">{escape(projeto)}</text>'
        )

    legenda_y = altura - 42
    legenda = [
        (CORES_ARESTAS["proposta"], "proposta ativa"),
        (CORES_ARESTAS["emparelhamento"], "emparelhamento temporário"),
        (CORES_ARESTAS["rejeicao"], "rejeição"),
        (CORES_ARESTAS["base"], "preferência não tentada"),
    ]
    espacamento = largura / len(legenda)
    for i, (cor, rotulo) in enumerate(legenda):
        x = 25 + i * espacamento
        partes.append(
            f'<line x1="{x}" y1="{legenda_y}" x2="{x+30}" y2="{legenda_y}" '
            f'stroke="{cor}" stroke-width="3"/><text x="{x+38}" y="{legenda_y+4}" '
            f'font-size="11">{escape(rotulo)}</text>'
        )

    partes.append("</svg>")
    return "".join(partes)
