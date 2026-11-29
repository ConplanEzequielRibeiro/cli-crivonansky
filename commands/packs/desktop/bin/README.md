# `VirtualDesktop11.exe`

Binário usado por `/desktop apps` para mover janelas entre desktops virtuais no
Windows (não versionado). Coloque o arquivo aqui:

```
commands/packs/desktop/bin/VirtualDesktop11.exe
```

Enquanto ele não existir, `/desktop apps` inicia o aplicativo e apenas registra
`erro ao mover janela ativa` ao tentar mover. O caminho legado
(`commands/complements/load_app_plugin/VirtualDesktop11.exe`) continua sendo aceito
como fallback durante a migração.

Uso interno (chamado pelo handler): `VirtualDesktop11.exe /gd:<desktop> /mw:<pid>`
ou `/gd:<desktop> /ma` para a janela ativa.
