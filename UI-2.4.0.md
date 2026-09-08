# Interface — versão 2.4.0

A barra flutuante recebeu ícones vetoriais originais com traços arredondados, controles sem molduras em relevo, mais espaço interno e separadores entre grupos. Os temas claro e escuro usam superfícies neutras e destaque verde suave para a formatação ativa. Cor da fonte e realce aparecem em pequenos indicadores; a paleta usa amostras circulares.

Os ícones são desenhados em controles de imagem UNO, com eventos de clique, arraste, Enter, Espaço e foco. Isso evita as bordas quadradas impostas pelos botões tradicionais do LibreOffice. Os seletores de fonte/tamanho e a ação Automática/Sem realce continuam usando controles nativos. Tooltips e nomes acessíveis identificam as ações; a leitura dos novos controles por leitores de tela ainda precisa de validação específica.

No Windows, o contorno da barra e dos popups também recebe cantos arredondados. Em outras plataformas, o contorno continua dependendo do sistema. O SVG é carregado em memória pelo GraphicProvider, com cache limitado a 96 entradas e sem dependências externas ou gravação de imagens no perfil. Se o carregamento inicial falhar, os controles voltam aos botões nativos.

## Validação

- 48 testes automatizados aprovados, incluindo ativação por teclado, clique/release dentro e fora da amostra e preservação de foco ao sair com o mouse.
- Smoke test com UNO real: fonte/tamanho, remoção de realce, cor automática, seleção mista, eventos, renderização SVG, cache e controles contidos no diálogo em ambos os temas e tamanhos.
- Instalação do OXT em perfil temporário, instanciação do serviço instalado e processamento de seleção aprovados.
- Conferência visual no Writer/Windows: tema escuro, ícones sem molduras em relevo, espaçamento e contorno arredondado. O tema claro e o tamanho ampliado tiveram verificação estrutural no UNO; ainda requerem revisão visual adicional, assim como Linux/macOS e DPI misto.

## Instalação

Instale `MiniToolbar.oxt` pelo gerenciador de extensões do LibreOffice e reinicie o aplicativo quando solicitado. O pacote contém a versão 2.4.0. A validação usou perfis temporários e não instalou esta versão no perfil principal.
