# Música na área de trabalho

Projeto para Fedora KDE Plasma: o Strawberry toca a coleção quando a área de trabalho está ativa e pausa quando uma janela de aplicativo fica ativa. Um atalho global permite suspender a automação ou liberar a música enquanto um aplicativo está aberto.

## O que há aqui

- `musicas/`: coloque seus arquivos de áudio nesta pasta.
- `kwin/desktopmusic/`: script do KWin que acompanha a janela ativa e controla o Strawberry por MPRIS/D-Bus.
- `scripts/install.sh`: instala e ativa o script na sessão atual do Plasma.
- `scripts/uninstall.sh`: desativa e remove a integração do KWin.

A pasta `musicas/` já contém cinco arquivos (três MP3 e dois MP4); eles permanecem no local original.

O projeto não instala o Strawberry nem inicia a reprodução sozinho. O Strawberry precisa estar aberto e com uma faixa ou playlist carregada. Assim, você escolhe a música e a ordem de reprodução no player.

Para iniciar o Strawberry junto com o KDE, adicione-o em **Configurações do Sistema → Inicialização e desligamento → Autostart** e ajuste as preferências do player para iniciar minimizado, se quiser.

## Preparar o Strawberry

1. Instale o Strawberry pelos repositórios do Fedora ou pelo Discover.
2. Abra o Strawberry e adicione a pasta `musicas/` à coleção.
3. Escolha uma faixa ou playlist e inicie a reprodução.
4. Deixe o Strawberry rodando (pode minimizá-lo para a bandeja, se essa opção estiver ativa).

O controle só atua sobre o Strawberry; ele não pausa vídeos ou áudio de outros aplicativos.

A integração reage aos eventos de foco e troca de área de trabalho do KWin, sem ficar consultando o estado em loop.

## Instalar

Em uma sessão do Fedora KDE Plasma, abra um terminal nesta pasta e execute:

```bash
bash scripts/install.sh
```

O instalador registra o pacote em `~/.local/share/kwin/scripts/`, ativa a opção correspondente em `kwinrc` e pede ao KWin para recarregar a configuração. A integração não requer `sudo`; se faltar o comando `qdbus-qt6`, instale as ferramentas Qt 6 com `sudo dnf install qt6-qttools`.

## Como funciona

- **Automático:** sem uma janela de aplicativo ativa, o player recebe `Play`; com um aplicativo ativo, recebe `Pause`.
- **Atalho `Ctrl+Alt+M`:** o primeiro toque suspende a automação no estado adequado ao momento (silencia na área de trabalho ou libera a música sobre um aplicativo); o próximo toque retorna ao modo automático.
- Ao reiniciar a sessão do Plasma, a integração volta ao modo automático.

Você pode alterar a combinação em **Configurações do Sistema → Teclado → Atalhos → KWin**, na ação **Música na área de trabalho: alternar automação**. Se `Ctrl+Alt+M` já estiver em uso, escolha outra combinação nessa tela.

## Remover

Execute:

```bash
bash scripts/uninstall.sh
```

## Limites

- Esta integração acompanha a janela ativa do KWin. Se um aplicativo estiver ativo, a música pausa mesmo que a janela esteja minimizada ou parcialmente coberta; mostrar a área de trabalho ou ficar sem janela ativa retoma a música.
- O atalho de liberação é uma exceção temporária e pode deixar a música tocando enquanto você usa aplicativos, até pressioná-lo novamente.
- A integração depende do script JavaScript do KWin e do MPRIS do Strawberry, recursos do KDE Plasma e do Strawberry.

## Referências

- [API de scripts do KWin](https://develop.kde.org/docs/plasma/kwin/api/) e [guia de instalação de scripts do KWin](https://develop.kde.org/docs/plasma/kwin/).
- [Controles MPRIS do Strawberry](https://wiki.strawberrymusicplayer.org/wiki/Using_MPRIS2).
