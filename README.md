🇧🇷 Português · [🇺🇸 English](README.en.md)

# Pomar Dock

A Dock do Pomar: um fork do plank-reloaded com ampliação, o menu do botão direito do Mac, apps recentes, selos e o pulo ao abrir.

Faz parte do **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, que dá o jeito do Mac a qualquer computador com Ubuntu 24.04, principalmente aos Macs antigos. O desenvolvimento acontece no `pomar-os`; este repositório é uma cópia sincronizada a cada versão, para quem quer estudar ou reaproveitar só este programa.

![Dock](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/area-de-trabalho-escuro.webp)

## O que faz

- Fork do plank-reloaded (versão fixa, conferida por SHA-256) com os patches do Pomar, compilado na instalação; o plank do Ubuntu fica de reserva
- Menu como no Mac: janelas do app, Opções (Manter na Dock, Abrir ao Iniciar Sessão, Mostrar nos Arquivos, Atribuir a), Mostrar Todas as Janelas, Ocultar e Encerrar (⌥ vira Forçar Encerrar)
- Apps sugeridos e recentes: até três apps fora da Dock, depois de um separador, como no macOS
- Selo vermelho e barra de progresso no ícone (Correio, Loja, Arquivos, e qualquer app que use o LauncherEntry)
- O ícone pula até o app abrir e quando o app pede atenção; "puf" ao tirar um item
- Tamanho, ampliação, posição, minimizar usando, minimizar no ícone, ocultar, animar, indicadores e apps recentes em Ajustes ▸ Mesa e Dock

## Usar

O jeito mais simples é instalar o Pomar OS inteiro: veja o [guia de instalação](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALAR.md).

Para estudar ou rodar só este programa num Ubuntu 24.04 com KDE Plasma 5, o código está em `src/` (com `src/comum/`, a biblioteca comum dos apps). As dependências de cada app estão na etapa `75-macos.sh` do pomar-os.

Os nomes que aparecem na tela vêm do pacote de marca (`src/comum/marca.py`).

## Testes

Os arquivos `teste_*.py` rodam sem tela (`QT_QPA_PLATFORM=offscreen`), com dados e serviços falsos.

## Licença e autores

GPL-3.0. Criado por **Alan Grossi** e **Claude** (Anthropic), 2026.

