# Emparelhamento Estável Máximo: Alocação de Alunos em Projetos

## Objetivos
Implementar uma solução algorítmica e visual para o problema de alocação estável máxima entre 200 alunos e 50 projetos universitários (limite de 80 vagas), respeitando requisitos mínimos de nota agregada, restrições de capacidade (mínimo de 1 aluno por projeto ativo) e listas de preferência bilaterais. O sistema simula tanto a abordagem orientada aos alunos quanto a orientada aos projetos (definida como proposta final), exibindo a evolução do grafo bipartido ao longo de 10 iterações com busca por caminhos alternados.

## Ferramentas
* **Linguagem:** Python 3.x
* **Manipulação de Grafos e Algoritmos:** `networkx` 
* **Visualização Gráfica:** `matplotlib` 
* **Manipulação de Dados e Saída Tabular:** `pandas` / `tabulate`
* **Base Teórica:** Algoritmo de Gale-Shapley

## Variações e critérios
- **Alunos propondo:** cada aluno tenta seus projetos pela ordem informada. O projeto prioriza maior nota; em empate, o identificador menor do aluno.
- **Projetos propondo:** cada projeto tenta alunos qualificados na mesma ordem de prioridade. O aluno mantém o projeto que prefere. Esta é a proposta final exigida.
- **Caminhos alternados:** a busca em largura começa nos alunos sem alocação e alterna entre projetos e seus ocupantes. O estado é copiado antes de cada tentativa; um aumento só é aceito se respeitar as vagas e continuar estável. As dez rodadas são determinísticas.
- **Visualização:** cada rodada exibe o grafo bipartido em SVG. Azul indica proposta ativa, verde indica emparelhamento temporário e vermelho indica rejeição. A matriz final apresenta a ordem do projeto na preferência do aluno e a posição do aluno na preferência do projeto.

## Verificação dos dados
A entrada tem 200 alunos, 50 projetos e 80 vagas somadas. Preferências repetidas são removidas sem alterar a ordem; referências a projetos que não existem são ignoradas. O teste de viabilidade da cota mínima encontrou 7 projetos sem nenhum candidato qualificado e uma cobertura máxima de 43 projetos com alunos distintos. Portanto, a exigência de ao menos um aluno em cada um dos 50 projetos é inviável com esta entrada.

As duas versões de Gale-Shapley produzem inicialmente emparelhamentos estáveis com 57 alunos distribuídos em 38 projetos. A etapa de caminhos alternados verifica estabilidade antes de aceitar um aumento, preservando a solução estável apresentada na matriz final.
