# Biblioteca de Descobertas — Lio Nutri · Mountain Food

Materiais do jogo educativo sobre alimentação, ciência e vida cotidiana, desenvolvido para Lio Nutri — Mountain Food.

## Cartas

O conjunto completo reúne **56 cartas** em cinco conjuntos. As cartas têm 80 × 120 mm e estão prontas para impressão A4 frente e verso:

- [Prancha visual completa — 56 cartas, 112 faces e imagens](assets/cartas/prancha-visual-completa.png)
- [Catálogo visual paginado — 56 cartas, 112 faces e modelos](assets/cartas/catalogo-visual-completo.pdf)
- [PDF completo para impressão — frente e verso](assets/cartas/cartas-completas-frente-verso.pdf)
- [Instruções de impressão e conferência de dimensões](docs/impressao-cartas.md)
- [Dados consolidados das cartas](data/cards/biblioteca-de-descobertas.csv)
- [Fontes e siglas](docs/fontes-cartas.md)
- [Mapa da Expedição — material de apoio](assets/cartas/mapa-da-expedicao.pdf)

O catálogo separa os cinco conjuntos, mostra as duas faces de cada carta e inclui o mapa e o cartão informativo botânico como peças independentes. Os PDFs individuais estão em `assets/cartas/`. Os versos estão espelhados horizontalmente para impressão duplex pela borda longa; imprima em tamanho real (100%).

## Brinde e cartão informativo

- [Linha de comunicação Sublimar × Lio Nutri](docs/brinde-sublimar-lionutri.md)
- [Cartão informativo para impressão — 80 × 120 mm](assets/cartao-educativo-lionutri.pdf)
- [Prévia PNG](assets/cartao-educativo-lionutri.png)

## Fundos botânicos para os cinco modelos

Cinco fundos PNG independentes, sem texto, em 2:3 e preparados para 80 × 120 mm a 325 dpi:

- [Pergunta & Descoberta](assets/ilustracoes/fundo-educativo-pergunta-descoberta.png)
- [Pistas da Origem](assets/ilustracoes/fundo-educativo-pistas-origem.png)
- [Antes, Depois e Por Quê](assets/ilustracoes/fundo-educativo-antes-depois-porque.png)
- [Cesta de Ideias](assets/ilustracoes/fundo-educativo-cesta-ideias.png)
- [Expedição do Conhecimento](assets/ilustracoes/fundo-educativo-expedicao-conhecimento.png)

## Série fotográfica

Dez imagens originais em linguagem fotográfica editorial, inspiradas nas referências de gastronomia premium e lifestyle outdoor. Os PNGs verticais variam de 848 × 1264 px a 1696 × 2528 px. A direção visual combina luz natural, pedra e aço, tons neutros e verdes, com acentos de frutas vermelhas.

- [Prancha geral com as dez cenas](assets/campanha/prancha-serie-fotografica.jpg)
- [Pergunta & Descoberta — preparo artesanal de um coquetel cítrico](assets/campanha/foto-pergunta-descoberta.png)
- [Bebida de frutas vermelhas — berries, gelo e cristal](assets/campanha/foto-frutas-vermelhas-bebida.png)
- [Pistas da Origem — ingredientes, grãos e pós de frutas](assets/campanha/foto-pistas-origem.png)
- [Antes, Depois e Por Quê — comparação de duas bebidas](assets/campanha/foto-antes-depois.png)
- [Cesta de Ideias — trufas de coco e frutas vermelhas](assets/campanha/foto-cesta-ideias.png)
- [Sorbet de frutas — framboesa e coco](assets/campanha/foto-sorbet-frutas.png)
- [Confeitaria artesanal — finalização com pó de framboesa](assets/campanha/foto-chef-finaliza-frutas.png)
- [Expedição do Conhecimento — refeição outdoor na montanha](assets/campanha/foto-expedicao-conhecimento.png)
- [Café da manhã no acampamento — aveia quente e frutas](assets/campanha/foto-preparo-cafe-campamento.png)
- [Pausa na trilha — lanche com vista para as montanhas](assets/campanha/foto-lanche-pausa-na-trilha.png)

## Regenerar os PDFs das cartas

Com Python instalado (o arquivo de requisitos inclui ReportLab, Pillow e pypdfium2):

```bash
python -m pip install -r requirements-cards.txt
python scripts/build_card_decks.py
python scripts/build_illustration_board.py
```
