# Cardaire: Eternal Aces em português brasileiro

Tradução de fã para Windows, preparada para o pacote original da **build 26909838**. Inclui menus, diálogos, escolhas, objetivos, tutorial de duelo e 277 descrições de cartas. Os nomes originais das cartas facilitam a consulta a guias e listas de baralhos. Textos incorporados à arte permanecem no idioma original.

## Como instalar

1. Feche o jogo. Na Steam, use **Gerenciar → Explorar arquivos locais** para encontrar a pasta que contém `Cardaire.exe` e `Cardaire.pck`.
2. Instale o [Python 3.14 para Windows](https://www.python.org/downloads/windows/) com o Tkinter.
3. Baixe o arquivo `Cardaire-PT-BR.zip` na [página da versão](https://github.com/mayccoisa/cardaire-eternal-aces-ptbr/releases/latest). Extraia o ZIP e deixe `Instalar-PT-BR.cmd`, `instalar.py` e `pt-br.json` juntos.
4. Abra `Instalar-PT-BR.cmd`, escolha a pasta do jogo e aguarde a confirmação.
5. Abra o Cardaire. A tela de título deve mostrar **APERTE UM BOTÃO PARA CONTINUAR**.

A tradução é aplicada à sua cópia local. Antes da troca, o instalador confere o SHA-256 do pacote e guarda uma cópia em `Cardaire.pck.backup-ptbr`. Se a Steam atualizar o jogo, a nova build pode precisar de uma versão compatível da tradução.

## Como voltar ao inglês

1. Feche o jogo e abra a pasta de instalação.
2. Renomeie `Cardaire.pck` para `Cardaire.pck.traduzido`.
3. Renomeie `Cardaire.pck.backup-ptbr` para `Cardaire.pck` e abra o jogo.

## O que vem no ZIP

O catálogo `pt-br.json` contém as substituições em português e os dados necessários para localizar cada texto. O instalador usa a cópia do jogo no seu computador. Você precisa ter o Cardaire instalado.
