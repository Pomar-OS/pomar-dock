🇧🇷 Português · [🇺🇸 English](README.en.md)

# Pomar Dock

A Dock (plank) com ampliação dos ícones e o menu do botão direito igual ao do Mac.

Faz parte do **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, que dá o jeito do Mac a qualquer computador com Ubuntu 24.04, principalmente aos Macs antigos. O desenvolvimento acontece no `pomar-os`; este repositório é uma cópia sincronizada a cada versão, para quem quer estudar ou reaproveitar só este programa.

![Dock](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/area-de-trabalho-escuro.webp)

## O que faz

- Patch sobre o plank do Ubuntu: menu com Opções (Manter na Dock, Abrir ao Iniciar Sessão, Mostrar nos Arquivos), Mostrar Todas as Janelas, Ocultar e Encerrar
- Compilado na instalação; o plank original fica de reserva
- Tamanho, ampliação, posição e ocultar em Ajustes ▸ Mesa e Dock

## Usar

O jeito mais simples é instalar o Pomar OS inteiro: veja o [guia de instalação](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALAR.md).

Para estudar ou rodar só este programa num Ubuntu 24.04 com KDE Plasma 5, o código está em `src/` (com `src/comum/`, a biblioteca comum dos apps). As dependências de cada app estão na etapa `75-macos.sh` do pomar-os.

Os nomes que aparecem na tela vêm do pacote de marca (`src/comum/marca.py`).

## Testes

Os arquivos `teste_*.py` rodam sem tela (`QT_QPA_PLATFORM=offscreen`), com dados e serviços falsos.

## Licença e autores

GPL-3.0. Criado por **Alan Grossi** e **Claude** (Anthropic), 2026.

