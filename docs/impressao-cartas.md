# Impressão da Biblioteca de Descobertas

## Catálogo visual

`assets/cartas/catalogo-visual-completo.pdf` é uma apresentação de **21 páginas em A4 paisagem**: visão geral, todas as 56 cartas com frente e verso, seções por conjunto/naipes, o mapa da Expedição e, na última página, a ilustração botânica original ao lado de sua aplicação no cartão educativo. As páginas destacam as cores e a estrutura comum das faces; a visão geral confirma que os cinco modelos e as 112 faces estão presentes.

As cartas de jogo não têm ilustrações individuais — usam tipografia, logotipos e formas gráficas. A aquarela botânica pertence ao cartão informativo independente, e o mapa é material de apoio, não uma carta.

**Índice:** 1 visão geral; 2–9 Pergunta & Descoberta (por naipe); 10–11 Pistas da Origem; 12–13 Antes, Depois e Por Quê; 14–15 Cesta de Ideias; 16–19 Expedição do Conhecimento (por área); 20 mapa da Expedição; 21 cartão informativo.

## Prancha única de imagens

`assets/cartas/prancha-visual-completa.png` é a prancha de alta resolução (4.600 × 10.716 px): reúne as 56 cartas em pares frente/verso, separadas pelos cinco conjuntos, além das três marcas, da arte botânica original, do cartão educativo final e do mapa. Os arquivos vetoriais/PDF são versões alternativas das mesmas peças, não imagens independentes adicionais. A prancha é longa de propósito; use o zoom para ler as miniaturas sem cortes.

## Conjunto completo

`assets/cartas/cartas-completas-frente-verso.pdf` contém **56 cartas** em 14 folhas A4, com a frente e o verso em páginas consecutivas. A ordem dos conjuntos é:

1. Pergunta & Descoberta — 24 cartas
2. Pistas da Origem — 8 cartas
3. Antes, Depois e Por Quê — 8 cartas
4. Cesta de Ideias — 8 cartas
5. Expedição do Conhecimento — 8 cartas

As cartas medem **80 × 120 mm**. Cada folha reúne quatro cartas. Os versos foram espelhados horizontalmente para alinhar com as frentes quando impressos em duplex pela borda longa.

## Configuração sugerida

- Papel: A4, orientação retrato.
- Escala: tamanho real / 100% — desative “ajustar à página”.
- Impressão: frente e verso, virar pela borda longa.
- Corte: acompanhe o contorno fino das cartas; há um intervalo de 4 mm entre elas.
- Papel mais encorpado pode deixar as cartas mais firmes; faça primeiro um teste de alinhamento frente/verso.

No arquivo completo, as páginas 1–2 formam a primeira folha física, 3–4 a segunda, e assim por diante. Os PDFs individuais seguem a mesma sequência e configuração.

## PDFs por conjunto

- `pergunta-e-descoberta-frente-verso.pdf` — 24 cartas, 12 páginas.
- `pistas-da-origem-frente-verso.pdf` — 8 cartas, 4 páginas.
- `antes-depois-e-por-que-frente-verso.pdf` — 8 cartas, 4 páginas.
- `cesta-de-ideias-frente-verso.pdf` — 8 cartas, 4 páginas.
- `expedicao-do-conhecimento-frente-verso.pdf` — 8 cartas, 4 páginas.

O mapa da Expedição é um material de apoio separado: `assets/cartas/mapa-da-expedicao.pdf`.

## Dados, fontes e regeneração

O conteúdo consolidado está em `data/cards/biblioteca-de-descobertas.csv` (56 linhas, sem contar o cabeçalho). As siglas de fonte impressas no verso estão explicadas em `docs/fontes-cartas.md`.

Para regenerar os PDFs e o catálogo, instale `requirements-cards.txt` e execute `python scripts/build_card_decks.py` na raiz do repositório. Depois execute `python scripts/build_illustration_board.py` para reconstruir a prancha única. As cartas repetem códigos como `J-01` entre conjuntos distintos; use o nome do conjunto impresso na carta para identificá-las.

## Conferência do formato

O guia-fonte da própria Biblioteca de Descobertas especifica as cartas de jogo como **80 × 120 mm**. Essa medida foi conferida contra o gerador (`CARD_W` e `CARD_H`) e os PDFs finais: as cartas mantêm o formato indicado e as folhas de impressão continuam A4. A dimensão foi confirmada no material do jogo; não foi inferida a partir do cartão educativo independente.
