import sys
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from visualizacao import executar_iteracoes, gerar_svg_bipartido


def dados_pequenos():
    alunos = {
        "A1": {"preferencias": ["P1", "P2"], "nota": 5},
        "A2": {"preferencias": ["P1", "P2"], "nota": 4},
        "A3": {"preferencias": ["P1", "P2"], "nota": 4},
    }
    projetos = {
        "P1": {"vagas": 1, "nota_minima": 3},
        "P2": {"vagas": 1, "nota_minima": 3},
    }
    alocacao = {"A1": "P1", "A2": None, "A3": None}
    selecionados = {"P1": ["A1"], "P2": []}
    return alunos, projetos, alocacao, selecionados


def encontrar_caminho(aluno, alunos, projetos, alocacao, selecionados, trilha=None):
    caminho = [("A2", "P1"), ("A1", "P2")]
    if trilha is not None:
        if aluno == "A2":
            trilha.extend(caminho)
        elif aluno == "A3":
            trilha.append(("A3", "P1"))
    return caminho if aluno == "A2" else None


def aplicar_caminho(caminho, alocacao, selecionados):
    for aluno, projeto_novo in reversed(caminho):
        projeto_antigo = alocacao[aluno]
        if projeto_antigo is not None:
            selecionados[projeto_antigo].remove(aluno)
        selecionados[projeto_novo].append(aluno)
        alocacao[aluno] = projeto_novo


def verificar_estabilidade(alunos, projetos, alocacao, selecionados):
    return []


class TestVisualizacao(unittest.TestCase):
    def executar(self, verificar=verificar_estabilidade, historico=None):
        alunos, projetos, alocacao, selecionados = dados_pequenos()
        estados = executar_iteracoes(
            alunos,
            projetos,
            alocacao,
            selecionados,
            historico or [],
            "aluno",
            encontrar_caminho,
            aplicar_caminho,
            verificar,
            quantidade=10,
        )
        return alunos, projetos, estados

    def test_ten_deterministic_iterations_accept_stable_augmenting_path(self):
        alunos, projetos, estados = self.executar()
        self.assertEqual(len(estados), 10)
        self.assertEqual([estado["aumentos"] for estado in estados], [1] + [0] * 9)
        self.assertEqual(estados[-1]["alocados"], 2)
        self.assertEqual(estados[-1]["selecionados"], {"P1": ["A2"], "P2": ["A1"]})
        self.assertTrue(all(estado["capacidades_validas"] for estado in estados))

    def test_unstable_augmentation_is_rolled_back_and_marked_rejected(self):
        alunos, projetos, _, _ = dados_pequenos()

        def instavel(*args):
            return [("A2", "P2")]

        _, _, estados = self.executar(verificar=instavel)
        self.assertEqual(estados[-1]["alocados"], 1)
        self.assertEqual(estados[0]["aumentos"], 0)
        self.assertEqual(estados[0]["rejeicoes_por_instabilidade"], 1)
        self.assertIn(("A2", "P1"), estados[0]["arestas_rejeitadas"])

    def test_svg_contains_bipartite_nodes_and_required_edge_colors(self):
        alunos, projetos, estados = self.executar(
            historico=[("A3", "P2", "rejeitado_preferencia")]
        )
        svg = gerar_svg_bipartido(alunos, projetos, estados[0], "Preferência dos alunos")
        document = ET.fromstring(svg)
        namespace = "{http://www.w3.org/2000/svg}"
        self.assertEqual(len(document.findall(f".//{namespace}circle")), 3)
        self.assertEqual(len(document.findall(f".//{namespace}rect")), 3)
        for color in ("#2563eb", "#15803d", "#dc2626"):
            self.assertIn(color, svg)
        self.assertIn("A3", svg)


if __name__ == "__main__":
    unittest.main()
