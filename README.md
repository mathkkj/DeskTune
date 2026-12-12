# DeskTune

Música ambiente para Fedora KDE Plasma. O DeskTune usa um player mpv próprio em segundo plano, toca os arquivos de `musicas/`, acompanha a janela ativa e aplica fading apenas à reprodução do projeto.

## Arquivos do projeto

- `musicas/`: arquivos pessoais. O Git ignora o conteúdo dessa pasta, exceto `musica.mp3`.
- `scripts/desktune-player.py`: controla o mpv por IPC e aplica o fading apenas ao DeskTune.
- `kwin/desktopmusic/`: integração do KWin, que controla o player próprio do DeskTune por MPRIS.
- `scripts/start-player.sh`: inicia o controlador Python e o mpv em segundo plano.
- `scripts/install.sh`: instala as dependências que faltam, ativa o script do KWin e configura o início automático.
- `scripts/uninstall.sh`: remove a integração e o início automático.

## Instalar

Em uma sessão do Fedora KDE Plasma, no terminal aberto nesta pasta, execute:

```bash
bash scripts/install.sh
```

Se `mpv`, `mpv-mpris` ou alguma ferramenta do KDE/D-Bus estiver faltando, o instalador instala os pacotes necessários pelo DNF e pode pedir sua senha de administrador. Depois, ele instala ou atualiza o script do KWin, ativa a integração e cria a entrada de início automático.

Após a instalação, o player será iniciado automaticamente na próxima sessão do KDE.

## Iniciar manualmente

Se quiser começar a reproduzir música imediatamente, sem precisar encerrar a sessão do KDE, execute:

```bash
bash scripts/start-player.sh
```

O player será iniciado em segundo plano, sem abrir uma janela.

O DeskTune utiliza uma instância própria do mpv, iniciada sem carregar as configurações do usuário. O controlador Python conversa com essa instância por um socket IPC exclusivo e gerencia a reprodução das músicas encontradas em `musicas/`.

O controlador reduz o volume antes do fim de cada faixa, faz fade-in na faixa seguinte e suaviza as transições de pausa e retomada conforme a regra de foco do KWin.

## Atalhos

O atalho padrão `Ctrl+Alt+M` mantém a lógica já existente: na área de trabalho, silencia; sobre um aplicativo, libera a música.

Você pode alterá-lo em **Configurações do Sistema → Teclado → Atalhos → Gerenciamento de Janelas**, na ação **DeskTune: alternar automação**.

## Remover

```bash
bash scripts/uninstall.sh
```

Isso desativa e remove a integração do KWin e a entrada de início automático. Não apaga suas músicas nem remove os pacotes mpv instalados pelo DNF.

## Referências

- [API de scripts do KWin](https://develop.kde.org/docs/plasma/kwin/api/) e [guia de instalação de scripts do KWin](https://develop.kde.org/docs/plasma/kwin/).
- [Plugin mpv-mpris](https://github.com/hoyon/mpv-mpris), que dá ao player próprio um nome MPRIS separado.
- [Pacote mpv no Fedora](https://packages.fedoraproject.org/pkgs/mpv/mpv/) e [pacote mpv-mpris no Fedora](https://packages.fedoraproject.org/pkgs/mpv-mpris/mpv-mpris/).