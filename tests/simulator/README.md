# Testes do simulador

Na pasta `tests/simulator`, execute `npm ci --ignore-scripts` e `npm test` com Node.js compatível com jsdom 30.

Os testes usam o DOM do jsdom para verificar seleção parcial, formatação entre parágrafos, busca de fontes, desfazer/refazer, menus, comentários, atalhos e troca de idioma. Também exercitam conversões Unicode, contagem de palavras, validação de URLs e posicionamento dos popups.

Não há execução de navegador. Geometria visual, comandos nativos de edição do navegador (`execCommand`) e comportamento do teclado do sistema precisam de conferência específica no navegador. Os testes de DOM não substituem essa validação.

A dependência jsdom é exclusiva dos testes. O site publicado usa somente HTML, CSS e módulos JavaScript, sem dependências de execução.
