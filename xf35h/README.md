# Arch R para XiFan XF35H

Versao **nao oficial** do [Arch R](https://github.com/archr-linux/Arch-R), **somente para o XF35H**.
Baseada na imagem para clones `ArchR-R36S.aarch64-20261219-clone`.

## O que muda
- Perfil proprio (DTB) com a tela do XF35H
- RGB dos analogicos, com o app **RGB Control** no menu Ports
- Troca entre alto-falante e fone corrigida
- Analogico do PPSSPP corrigido

## Instalar
Baixe a imagem em **Releases**, grave no cartao SD e ligue o console.

## Gerar a imagem a partir do Arch R original
No Linux, com `mtools e2fsprogs fdisk device-tree-compiler`:

    bash incluir_rgb.sh ArchR-clone.img

## Avisos
- Nao use em outros aparelhos: os analogicos podem parar de funcionar.
- Uma atualizacao do sistema pode remover parte das mudancas.
- Os arquivos desta pasta nao sao compilados junto com o codigo do fork.

## Creditos
- [Arch R](https://github.com/archr-linux/Arch-R)
- `arquivos/mcu_led` vem do [dArkOS4clone](https://github.com/lcdyk0517/dArkOS4clone),
  com a porta serial alterada de /dev/ttyS2 para /dev/ttyS1.

Os fontes dos overlays estao em `fonte/`.
