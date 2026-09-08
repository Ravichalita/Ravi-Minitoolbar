import { convertTextParts, countText, safeLink, shortcutKey, shortcutConflict, filterFonts, clampPopup } from './simulator-core.mjs?v=2.5.0-sim1';
import { icons } from './simulator-icons.mjs?v=2.5.0-sim1';

const messages = {
    pt: {
        editor: 'Documento de demonstração', toolbar: 'Formatação da seleção', open: 'Abrir / focar barra',
        automatic: 'Barra automática', shortcuts: 'Configurar atalhos…', light: 'Tema claro', dark: 'Tema escuro',
        font: 'Fonte', search: 'Buscar fontes', noFonts: 'Nenhuma fonte encontrada', size: 'Tamanho da fonte',
        more: 'Mais ações', text: 'Texto', paragraph: 'Parágrafo', review: 'Links e revisão', styles: 'Estilos',
        upper: 'MAIÚSCULAS', lower: 'minúsculas', titlecase: 'Iniciais Maiúsculas', sentence: 'Início de frase', cycle: 'Alternar caixa',
        bullets: 'Marcadores', numbering: 'Numeração', removeList: 'Remover lista', indent: 'Aumentar recuo', outdent: 'Diminuir recuo',
        single: 'Entrelinha simples', oneHalf: 'Entrelinha 1,5', double: 'Entrelinha dupla',
        link: 'Inserir / editar hiperlink…', unlink: 'Remover hiperlink', comment: 'Inserir comentário…',
        paint: 'Pincel de formatação', words: 'Contagem de palavras', thesaurus: 'Sinônimos — disponível no Writer',
        body: 'Corpo de texto', h1: 'Título 1', h2: 'Título 2', h3: 'Título 3', title: 'Título', subtitle: 'Subtítulo',
        bold: 'Negrito', italic: 'Itálico', underline: 'Sublinhado', strikeThrough: 'Tachado', superscript: 'Sobrescrito', subscript: 'Subscrito',
        decrease: 'Diminuir fonte', increase: 'Aumentar fonte', align: 'Alinhamento', justifyLeft: 'Esquerda', justifyCenter: 'Centro',
        justifyRight: 'Direita', justifyFull: 'Justificado', color: 'Cor da fonte', highlight: 'Realce', clear: 'Limpar formatação direta',
        autoColor: 'Cor automática', noHighlight: 'Sem realce', select: 'Selecione um trecho do documento primeiro.',
        ready: 'Selecione um trecho para começar. Escape fecha a barra; Tab percorre os controles.',
        applied: 'Formatação aplicada.', copied: 'Formatação copiada. Selecione outro trecho para aplicar. Escape cancela.',
        cancel: 'Cancelar', close: 'Fechar', apply: 'Aplicar', remove: 'Remover atalho', action: 'Ação', key: 'Tecla',
        url: 'Endereço (https://, http:// ou mailto:)', invalidUrl: 'Digite um endereço válido com https://, http:// ou mailto:.',
        note: 'Comentário', comments: 'Comentários da demonstração', deleteComment: 'Excluir comentário',
        wordLabel: 'palavras', characters: 'caracteres', withoutSpaces: 'sem espaços',
        shortcutHelp: 'Válidos enquanto o foco estiver na demonstração. Nenhum atalho vem atribuído. O navegador e o sistema podem reservar outras teclas.',
        modifier: 'Use Ctrl ou Alt com uma letra.', reserved: 'Combinação reservada nesta demonstração. Experimente Ctrl+Alt+Shift com uma letra.',
        conflict: 'Essa combinação já pertence a outra ação.', saved: 'Atalho salvo.', removed: 'Atalho removido.',
        current: 'Atalho atual', unassigned: 'Não atribuído', undo: 'Desfazer', redo: 'Refazer',
        fontHelp: 'Amostra de fontes para esta demonstração; a aparência depende das fontes disponíveis no navegador.',
        limits: 'Demonstração no navegador. Sinônimos e a integração com os comandos do Writer exigem a extensão. As edições ficam apenas nesta página.',
        automaticOn: 'Barra automática ativada.', automaticOff: 'Barra automática desativada. Use Abrir / focar barra ou um atalho configurado.',
        unavailable: 'Esta ação não está disponível para a seleção atual.'
    },
    en: {
        editor: 'Demo document', toolbar: 'Selection formatting', open: 'Open / focus toolbar',
        automatic: 'Automatic toolbar', shortcuts: 'Configure shortcuts…', light: 'Light theme', dark: 'Dark theme',
        font: 'Font', search: 'Search fonts', noFonts: 'No fonts found', size: 'Font size', more: 'More actions',
        text: 'Text', paragraph: 'Paragraph', review: 'Links and review', styles: 'Styles', upper: 'UPPERCASE', lower: 'lowercase',
        titlecase: 'Capitalize Every Word', sentence: 'Sentence case', cycle: 'Cycle case', bullets: 'Bullets', numbering: 'Numbering',
        removeList: 'Remove list', indent: 'Increase indent', outdent: 'Decrease indent', single: 'Single line spacing', oneHalf: '1.5 line spacing', double: 'Double line spacing',
        link: 'Insert / edit hyperlink…', unlink: 'Remove hyperlink', comment: 'Insert comment…', paint: 'Clone formatting', words: 'Word count',
        thesaurus: 'Thesaurus — available in Writer', body: 'Body Text', h1: 'Heading 1', h2: 'Heading 2', h3: 'Heading 3', title: 'Title', subtitle: 'Subtitle',
        bold: 'Bold', italic: 'Italic', underline: 'Underline', strikeThrough: 'Strikethrough', superscript: 'Superscript', subscript: 'Subscript',
        decrease: 'Decrease font size', increase: 'Increase font size', align: 'Alignment', justifyLeft: 'Left', justifyCenter: 'Center',
        justifyRight: 'Right', justifyFull: 'Justified', color: 'Font color', highlight: 'Highlight', clear: 'Clear direct formatting',
        autoColor: 'Automatic color', noHighlight: 'No highlight', select: 'Select a passage in the document first.',
        ready: 'Select a passage to start. Escape closes the toolbar; Tab moves between controls.', applied: 'Formatting applied.',
        copied: 'Formatting copied. Select another passage to apply. Escape cancels.', cancel: 'Cancel', close: 'Close', apply: 'Apply',
        remove: 'Remove shortcut', action: 'Action', key: 'Key', url: 'Address (https://, http://, or mailto:)',
        invalidUrl: 'Enter a valid address using https://, http://, or mailto:.', note: 'Comment', comments: 'Demo comments', deleteComment: 'Delete comment',
        wordLabel: 'words', characters: 'characters', withoutSpaces: 'without spaces',
        shortcutHelp: 'Active while focus is within the demo. No shortcut is assigned initially. Your browser and operating system may reserve other keys.',
        modifier: 'Use Ctrl or Alt with a letter.', reserved: 'Combination reserved in this demo. Try Ctrl+Alt+Shift with a letter.',
        conflict: 'This combination is already assigned to another action.', saved: 'Shortcut saved.', removed: 'Shortcut removed.',
        current: 'Current shortcut', unassigned: 'Not assigned', undo: 'Undo', redo: 'Redo',
        fontHelp: 'Sample fonts for this demo; their appearance depends on the fonts available in your browser.',
        limits: 'Browser demonstration. The thesaurus and Writer command integration require the extension. Edits stay on this page only.',
        automaticOn: 'Automatic toolbar enabled.', automaticOff: 'Automatic toolbar disabled. Use Open / focus toolbar or a configured shortcut.',
        unavailable: 'This action is unavailable for the current selection.'
    }
};
const initialDocuments = {
    pt: '<h2>Suas ideias, com a formatação certa.</h2><p>Selecione uma palavra ou frase para experimentar a <strong>Mini Toolbar 2.5.0</strong>. Busque uma fonte, explore suas prévias e use o botão de marcadores para criar uma lista.</p><p>No menu <strong>Mais ações</strong>, transforme este texto em maiúsculas, ajuste a entrelinha ou aplique um título. Você também pode inserir um link, deixar um comentário e contar as palavras da seleção.</p><p>Prefere usar o teclado? Configure um atalho para abrir a barra. Tab percorre os controles, Enter confirma e Escape fecha. Experimente aqui mesmo.</p>',
    en: '<h2>Your ideas, with the right formatting.</h2><p>Select a word or sentence to try <strong>Mini Toolbar 2.5.0</strong>. Search for a font, browse its preview, and use the bullets button to create a list.</p><p>In <strong>More actions</strong>, change this text to uppercase, adjust line spacing, or apply a heading. You can also insert a link, leave a comment, and count the words in your selection.</p><p>Prefer the keyboard? Configure a shortcut to open the toolbar. Tab moves between controls, Enter confirms, and Escape closes. Give it a try here.</p>'
};
const fonts = ['Arial', 'Calibri', 'Cambria', 'Candara', 'Comic Sans MS', 'Consolas', 'Courier New', 'Georgia', 'Helvetica', 'Inter', 'Liberation Sans', 'Liberation Serif', 'Outfit', 'Palatino Linotype', 'Segoe UI', 'Tahoma', 'Times New Roman', 'Trebuchet MS', 'Verdana'];
const sizes = [8, 9, 10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 48, 72];
const groups = {
    text: ['upper', 'lower', 'titlecase', 'sentence', 'cycle'],
    paragraph: ['bullets', 'numbering', 'removeList', 'indent', 'outdent', 'single', 'oneHalf', 'double'],
    review: ['link', 'unlink', 'comment', 'paint', 'words', 'thesaurus'],
    styles: ['body', 'h1', 'h2', 'h3', 'title', 'subtitle']
};
const toggleCommands = ['bold', 'italic', 'underline', 'strikeThrough', 'superscript', 'subscript'];
const blockSelector = 'p,h1,h2,h3,h4,h5,h6,li,blockquote,div';
const palette = ['#000000', '#434343', '#888888', '#cccccc', '#ffffff', '#ff0000', '#ff9900', '#ffff00', '#00cc00', '#00ccff', '#0066ff', '#9933ff', '#cc0000', '#996600', '#009900', '#006666', '#003399', '#660099', '#ff9999', '#ffcc99', '#ffff99', '#99ff99', '#99ccff', '#cc99ff'];

export function mountSimulator(root, initialLanguage = 'pt') {
    let language = initialLanguage, savedRange = null, activePopup = null, popupTrigger = null;
    let automatic = true, brush = null, suppressSelection = false, dismissed = false, commentId = 0;
    let notes = [], bindings = {}, undo = [], redo = [], lastSnapshot = null;
    const documents = {};
    const t = key => messages[language][key] || key;
    const locale = () => language === 'pt' ? 'pt-BR' : 'en-US';
    const say = key => { status.textContent = t(key); };
    try { bindings = JSON.parse(localStorage.getItem('mini-toolbar-demo-shortcuts') || '{}'); } catch { /* Optional preference storage. */ }
    if (!bindings || typeof bindings !== 'object' || Array.isArray(bindings)) bindings = {};
    bindings = Object.fromEntries(Object.entries(bindings).filter(([action, combo]) =>
        ['open', 'more', 'automatic'].includes(action) && typeof combo === 'string' && !shortcutConflict(combo, {}, action)));
    root.innerHTML = `
        <div class="sim-header"><div class="sim-title">Mini Toolbar <span class="sim-version">2.5.0</span></div>
            <button type="button" class="sim-control" id="sim-theme" data-label="light"></button></div>
        <div class="sim-controls-row">
            <button type="button" class="sim-control" id="sim-open" data-label="open"></button>
            <label class="sim-check"><input id="sim-automatic" type="checkbox" checked><span data-label="automatic"></span></label>
            <button type="button" class="sim-control" id="sim-shortcuts" data-label="shortcuts"></button>
            <button type="button" class="sim-control sim-history" id="sim-undo" data-label="undo" disabled></button>
            <button type="button" class="sim-control sim-history" id="sim-redo" data-label="redo" disabled></button>
        </div>
        <div class="editor-area" id="editor-area" contenteditable="true" role="textbox" aria-multiline="true" spellcheck="true"></div>
        <div class="interactive-toolbar" id="interactive-toolbar" role="toolbar" hidden>
            <button type="button" class="sim-font-trigger" id="sim-font" aria-expanded="false" aria-controls="sim-font-panel"><span id="sim-font-name">Arial</span><span aria-hidden="true">⌄</span></button>
            <select class="sim-size" id="sim-size">${sizes.map(size => `<option value="${size}">${size}</option>`).join('')}</select>
        </div>
        <div class="sim-popup sim-font-panel" id="sim-font-panel" hidden>
            <input type="search" id="sim-font-search" autocomplete="off" aria-controls="sim-font-list">
            <div id="sim-font-list" class="sim-font-list" role="group"></div>
            <p class="sim-popup-help" data-label="fontHelp"></p>
        </div>
        <div class="sim-popup sim-more-panel" id="sim-more-panel" hidden></div>
        <div class="sim-popup" id="sim-color-panel" hidden></div>
        <div class="sim-popup" id="sim-align-panel" hidden></div>
        <aside class="sim-comments" id="sim-comments" hidden></aside>
        <p class="sim-status" id="sim-status" role="status" aria-live="polite"></p>
        <p class="sim-limit" data-label="limits"></p>
        <dialog class="sim-dialog" id="sim-dialog" aria-labelledby="sim-dialog-title"><form id="sim-dialog-form">
            <h3 id="sim-dialog-title"></h3><div id="sim-dialog-content"></div>
            <p id="sim-dialog-error" role="alert"></p>
            <div class="sim-dialog-actions"><button type="button" class="sim-control" id="sim-dialog-cancel" data-label="cancel"></button><button type="submit" class="sim-control sim-primary" id="sim-dialog-apply" data-label="apply"></button></div>
        </form></dialog>`;
    const $ = selector => root.querySelector(selector);
    const editor = $('#editor-area'), toolbar = $('#interactive-toolbar'), status = $('#sim-status');
    const fontButton = $('#sim-font'), sizeSelect = $('#sim-size'), fontPanel = $('#sim-font-panel');
    const fontSearch = $('#sim-font-search'), fontList = $('#sim-font-list'), morePanel = $('#sim-more-panel');
    const dialog = $('#sim-dialog'), dialogContent = $('#sim-dialog-content'), dialogError = $('#sim-dialog-error');
    let dialogSubmit = null, dialogReturn = null;

    function button(key, action = key, icon = null) {
        const element = document.createElement('button');
        element.type = 'button'; element.dataset.action = action;
        if (icon) {
            element.className = 'sim-icon'; element.dataset.tooltip = key;
            element.innerHTML = `<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[icon]}</svg>`;
        } else { element.dataset.label = key; element.textContent = t(key); }
        return element;
    }
    function separator() { const line = document.createElement('span'); line.className = 'sim-divider'; line.setAttribute('aria-hidden', 'true'); toolbar.append(line); }
    toolbar.append(button('decrease', 'decrease', 'Down'), button('increase', 'increase', 'Up'));
    separator();
    ['Bold', 'Ital', 'Undr', 'Strk', 'Sup', 'Sub'].forEach((icon, i) => toolbar.append(button(toggleCommands[i], toggleCommands[i], icon)));
    separator();
    toolbar.append(button('align', 'align', 'Lft'), button('bullets', 'bullets', 'Bullets'), button('color', 'color', 'Fcol'), button('highlight', 'highlight', 'Hlit'));
    separator();
    toolbar.append(button('clear', 'clear', 'Clr'), button('more', 'more', 'More'));
    for (const action of ['color', 'highlight', 'align', 'more']) {
        const trigger = toolbar.querySelector(`[data-action="${action}"]`);
        trigger.setAttribute('aria-expanded', 'false');
        trigger.setAttribute('aria-controls', `sim-${action === 'highlight' ? 'color' : action}-panel`);
    }

    function validRange(range = savedRange) {
        return range && editor.contains(range.startContainer) && editor.contains(range.endContainer) && !range.collapsed && range.toString().trim();
    }
    function currentRange() {
        const selection = window.getSelection();
        if (!selection.rangeCount) return null;
        const range = selection.getRangeAt(0);
        return editor.contains(range.startContainer) && editor.contains(range.endContainer) ? range : null;
    }
    function restoreRange() {
        if (!validRange()) { say('select'); return false; }
        editor.focus({ preventScroll: true });
        const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(savedRange);
        return true;
    }
    function bookmark() {
        const range = currentRange() || savedRange;
        if (!range || !editor.contains(range.startContainer) || !editor.contains(range.endContainer)) return null;
        const prefix = document.createRange(); prefix.selectNodeContents(editor); prefix.setEnd(range.startContainer, range.startOffset);
        return { start: prefix.toString().length, end: prefix.toString().length + range.toString().length };
    }
    function restoreBookmark(mark) {
        if (!mark) { savedRange = null; return; }
        const walker = document.createTreeWalker(editor, NodeFilter.SHOW_TEXT);
        let offset = 0, node, start = null, end = null;
        while ((node = walker.nextNode())) {
            const length = node.textContent.length;
            if (!start && offset + length >= mark.start) start = [node, Math.max(0, mark.start - offset)];
            if (!end && offset + length >= mark.end) end = [node, Math.max(0, mark.end - offset)];
            offset += length;
        }
        if (!start || !end) { savedRange = null; return; }
        savedRange = document.createRange(); savedRange.setStart(...start); savedRange.setEnd(...end);
        const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(savedRange);
    }
    function snapshot() { return { html: editor.innerHTML, notes: JSON.stringify(notes), mark: bookmark() }; }
    function record(before) {
        const after = snapshot();
        if (before && (before.html !== after.html || before.notes !== after.notes)) {
            undo.push(before); if (undo.length > 80) undo.shift(); redo = [];
        }
        lastSnapshot = after; updateHistory();
    }
    function updateHistory() { $('#sim-undo').disabled = !undo.length; $('#sim-redo').disabled = !redo.length; }
    function history(backwards) {
        const from = backwards ? undo : redo, to = backwards ? redo : undo;
        if (!from.length) return;
        closePopup(); brush = null; to.push(snapshot());
        const previous = from.pop(); editor.innerHTML = previous.html; notes = JSON.parse(previous.notes);
        editor.focus({ preventScroll: true }); restoreBookmark(previous.mark); renderComments();
        lastSnapshot = snapshot(); updateHistory(); updateStates();
        if (validRange() && automatic) showToolbar(); else hideToolbar();
    }
    function transaction(change) {
        if (!restoreRange()) return false;
        const before = snapshot();
        suppressSelection = true;
        try { change(); const range = currentRange(); if (range) savedRange = range.cloneRange(); }
        finally { suppressSelection = false; }
        record(before); updateStates(); say('applied'); return true;
    }
    function execute(command, value = null) { document.execCommand(command, false, value); }
    function selectedBlocks() {
        // Text boundaries exclude a neighbouring paragraph when the selection
        // ends exactly at its first character.
        return [...new Set(selectedSegments().map(({ node }) => node.parentElement.closest(blockSelector)))]
            .filter(block => block && block !== editor);
    }
    function selectedText() {
        const fragment = savedRange.cloneContents();
        for (const element of fragment.querySelectorAll('br,p,h1,h2,h3,h4,h5,h6,li,blockquote,div')) {
            if (element.tagName === 'BR') element.replaceWith(document.createTextNode('\n'));
            else element.append(document.createTextNode('\n'));
        }
        return fragment.textContent.replace(/\n+$/u, '');
    }
    function selectNodes(nodes) {
        if (!nodes.length) return;
        savedRange = document.createRange();
        savedRange.setStart(nodes[0], 0); savedRange.setEnd(nodes.at(-1), nodes.at(-1).length);
        const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(savedRange);
    }
    function selectedSegments() {
        const walker = document.createTreeWalker(editor, NodeFilter.SHOW_TEXT), segments = [];
        while (walker.nextNode()) {
            const node = walker.currentNode;
            if (!savedRange.intersectsNode(node)) continue;
            const start = node === savedRange.startContainer ? savedRange.startOffset : 0;
            const end = node === savedRange.endContainer ? savedRange.endOffset : node.length;
            if (end > start) segments.push({ node, start, end });
        }
        return segments;
    }
    function splitSelectedText() {
        const segments = selectedSegments();
        // Split only text boundaries. Moving a multi-paragraph fragment back into
        // its starting paragraph would create nested, invalid block elements.
        const selected = [];
        for (const { node, start, end } of segments.reverse()) {
            if (end < node.length) node.splitText(end);
            selected.unshift(start ? node.splitText(start) : node);
        }
        return selected;
    }
    function styleSelection(styles) {
        const textNodes = splitSelectedText();
        for (const node of textNodes) {
            const span = document.createElement('span'); Object.assign(span.style, styles);
            node.replaceWith(span); span.append(node);
        }
        selectNodes(textNodes);
    }
    function convertSelection(mode) {
        const nodes = splitSelectedText();
        const entries = []; let previousBlock = null;
        for (const node of nodes) {
            const block = node.parentElement?.closest(blockSelector);
            if (entries.length && previousBlock !== block) entries.push({ text: '\n' });
            entries.push({ node, text: node.textContent }); previousBlock = block;
        }
        const converted = convertTextParts(entries.map(entry => entry.text), mode, locale());
        entries.forEach((entry, index) => { if (entry.node) entry.node.textContent = converted[index]; });
        selectNodes(nodes);
    }
    function selectedElement() { return savedRange?.startContainer.nodeType === 3 ? savedRange.startContainer.parentElement : savedRange?.startContainer; }
    function updateStates() {
        if (!validRange()) return;
        for (const command of [...toggleCommands, 'bullets']) {
            const active = document.queryCommandState(command === 'bullets' ? 'insertUnorderedList' : command);
            const control = toolbar.querySelector(`[data-action="${command}"]`);
            control.classList.toggle('is-active', active); control.setAttribute('aria-pressed', String(active));
        }
        const style = getComputedStyle(selectedElement());
        $('#sim-font-name').textContent = style.fontFamily.split(',')[0].replace(/["']/g, '').trim();
        const pt = Math.round(parseFloat(style.fontSize) * 0.75 * 10) / 10;
        sizeSelect.querySelector('[data-current]')?.remove();
        if (!sizes.includes(pt)) { const option = new Option(String(pt), String(pt)); option.dataset.current = ''; sizeSelect.add(option); }
        sizeSelect.value = String(pt);
    }
    function positionPopup(panel, anchor) {
        const rect = anchor.getBoundingClientRect();
        const position = clampPopup(rect, panel.getBoundingClientRect(), { width: window.innerWidth, height: window.innerHeight });
        panel.style.left = `${position.left}px`; panel.style.top = `${position.top}px`;
    }
    function showToolbar(focus = false) {
        if (!validRange()) { say('select'); return; }
        dismissed = false;
        toolbar.hidden = false;
        const rect = savedRange.getBoundingClientRect();
        const position = clampPopup(rect, toolbar.getBoundingClientRect(), { width: window.innerWidth, height: window.innerHeight });
        toolbar.style.left = `${position.left}px`; toolbar.style.top = `${position.top}px`;
        updateStates(); if (focus) fontButton.focus({ preventScroll: true });
    }
    function hideToolbar() { toolbar.hidden = true; closePopup(); }
    function closePopup(focus = false) {
        if (activePopup) activePopup.hidden = true;
        popupTrigger?.setAttribute('aria-expanded', 'false');
        if (focus) popupTrigger?.focus({ preventScroll: true });
        activePopup = null; popupTrigger = null;
    }
    function openPopup(panel, trigger, focusTarget = null) {
        if (activePopup === panel && popupTrigger === trigger) { closePopup(true); return; }
        closePopup(); activePopup = panel; popupTrigger = trigger;
        panel.hidden = false; trigger.setAttribute('aria-expanded', 'true');
        positionPopup(panel, trigger);
        (focusTarget || panel.querySelector('button:not(:disabled),input'))?.focus({ preventScroll: true });
    }
    function renderFonts() {
        fontList.replaceChildren();
        for (const font of filterFonts(fonts, fontSearch.value)) {
            const item = document.createElement('button'); item.type = 'button'; item.className = 'sim-font-option';
            item.textContent = font; item.style.fontFamily = `"${font}", sans-serif`;
            item.addEventListener('click', () => { closePopup(); transaction(() => styleSelection({ fontFamily: font })); showToolbar(); fontButton.focus(); });
            fontList.append(item);
        }
        if (!fontList.children.length) { const empty = document.createElement('p'); empty.className = 'sim-popup-help'; empty.textContent = t('noFonts'); fontList.append(empty); }
    }
    function openFonts() { fontSearch.value = ''; renderFonts(); openPopup(fontPanel, fontButton, fontSearch); }
    function renderMore() {
        morePanel.replaceChildren();
        for (const [group, actions] of Object.entries(groups)) {
            const section = document.createElement('details'); section.open = group === 'text';
            const heading = document.createElement('summary'); heading.textContent = t(group); section.append(heading);
            for (const action of actions) {
                const item = button(action); item.className = 'sim-menu-item';
                if (action === 'thesaurus') item.disabled = true;
                if (action === 'unlink' && !selectedElement()?.closest('a') && !savedRange?.cloneContents().querySelector('a')) item.disabled = true;
                section.append(item);
            }
            morePanel.append(section);
        }
    }
    function openMore() { if (!validRange()) { say('select'); return; } showToolbar(); renderMore(); openPopup(morePanel, toolbar.querySelector('[data-action="more"]')); }
    function openColors(mode) {
        const panel = $('#sim-color-panel'); panel.replaceChildren();
        const reset = button(mode === 'color' ? 'autoColor' : 'noHighlight'); reset.className = 'sim-menu-item';
        reset.addEventListener('click', () => { closePopup(); transaction(() => execute(mode === 'color' ? 'foreColor' : 'hiliteColor', mode === 'color' ? '#242628' : 'transparent')); });
        panel.append(reset);
        const grid = document.createElement('div'); grid.className = 'sim-color-grid';
        for (const color of palette) {
            const item = document.createElement('button'); item.type = 'button'; item.className = 'sim-swatch';
            item.style.backgroundColor = color; item.title = color; item.setAttribute('aria-label', `${t(mode)} ${color}`);
            item.addEventListener('click', () => { closePopup(); transaction(() => execute(mode === 'color' ? 'foreColor' : 'hiliteColor', color)); });
            grid.append(item);
        }
        panel.append(grid); openPopup(panel, toolbar.querySelector(`[data-action="${mode}"]`));
    }
    function openAlignment() {
        const panel = $('#sim-align-panel'); panel.replaceChildren();
        ['justifyLeft', 'justifyCenter', 'justifyRight', 'justifyFull'].forEach(action => { const item = button(action); item.className = 'sim-menu-item'; panel.append(item); });
        openPopup(panel, toolbar.querySelector('[data-action="align"]'));
    }

    function showDialog(title, content, submit, returnTo = fontButton) {
        closePopup(); dialogReturn = returnTo;
        $('#sim-dialog-title').textContent = t(title); dialogContent.replaceChildren(content);
        dialogError.textContent = ''; dialogSubmit = submit;
        $('#sim-dialog-apply').hidden = !submit;
        $('#sim-dialog-cancel').textContent = t(submit ? 'cancel' : 'close');
        dialog.showModal();
    }
    function field(label, control) { const wrapper = document.createElement('label'); wrapper.className = 'sim-field'; const text = document.createElement('span'); text.textContent = t(label); wrapper.append(text, control); return wrapper; }
    function closeDialog() { dialog.close(); if (validRange() && dialogReturn === fontButton) showToolbar(); dialogReturn?.focus({ preventScroll: true }); }
    $('#sim-dialog-form').addEventListener('submit', event => { event.preventDefault(); dialogSubmit?.(); });
    $('#sim-dialog-cancel').addEventListener('click', closeDialog);
    dialog.addEventListener('cancel', event => { event.preventDefault(); closeDialog(); });
    function editLink() {
        const input = document.createElement('input'); input.type = 'url'; input.required = true; input.placeholder = 'https://';
        input.value = selectedElement()?.closest('a')?.getAttribute('href') || '';
        showDialog('link', field('url', input), () => {
            const url = safeLink(input.value);
            if (!url) { dialogError.textContent = t('invalidUrl'); return; }
            closeDialog(); transaction(() => {
                execute('createLink', url);
                for (const link of editor.querySelectorAll('a')) { link.target = '_blank'; link.rel = 'noopener noreferrer'; }
            });
        });
    }
    function addComment() {
        const quote = selectedText(); const input = document.createElement('textarea'); input.required = true; input.maxLength = 2000; input.rows = 4;
        showDialog('comment', field('note', input), () => {
            if (!input.value.trim()) return;
            closeDialog(); transaction(() => { notes.push({ id: ++commentId, quote, text: input.value.trim() }); }); renderComments();
        });
    }
    function renderComments() {
        const panel = $('#sim-comments'); panel.replaceChildren(); panel.hidden = !notes.length;
        const heading = document.createElement('h3'); heading.textContent = t('comments'); panel.append(heading);
        for (const note of notes) {
            const card = document.createElement('article'), quote = document.createElement('blockquote'), text = document.createElement('p');
            quote.textContent = note.quote; text.textContent = note.text;
            const remove = button('deleteComment'); remove.className = 'sim-control';
            remove.addEventListener('click', () => { const before = snapshot(); notes = notes.filter(item => item.id !== note.id); renderComments(); record(before); });
            card.append(quote, text, remove); panel.append(card);
        }
    }
    function wordCount() {
        const counts = countText(selectedText(), locale()), content = document.createElement('dl'); content.className = 'sim-counts';
        for (const [key, label] of [['words', 'wordLabel'], ['characters', 'characters'], ['withoutSpaces', 'withoutSpaces']]) {
            const term = document.createElement('dt'), value = document.createElement('dd'); term.textContent = t(label); value.textContent = String(counts[key]); content.append(term, value);
        }
        showDialog('words', content, null);
    }
    function configureShortcuts() {
        const content = document.createElement('div'), action = document.createElement('select'), key = document.createElement('select');
        for (const name of ['open', 'more', 'automatic']) action.add(new Option(t(name), name));
        for (const letter of 'ABCDEFGHIJKLMNOPQRSTUVWXYZ') key.add(new Option(letter, letter));
        const modifiers = document.createElement('div'); modifiers.className = 'sim-modifiers';
        const checks = {};
        for (const name of ['Ctrl', 'Alt', 'Shift']) {
            const label = document.createElement('label'), input = document.createElement('input'); input.type = 'checkbox'; input.checked = true;
            checks[name] = input; label.append(input, document.createTextNode(name)); modifiers.append(label);
        }
        const help = document.createElement('p'); help.className = 'sim-popup-help'; help.textContent = t('shortcutHelp');
        const current = document.createElement('p'); const remove = button('remove'); remove.className = 'sim-control';
        const persist = () => { try { localStorage.setItem('mini-toolbar-demo-shortcuts', JSON.stringify(bindings)); } catch { /* Works for this visit without storage. */ } };
        const load = () => {
            const combo = bindings[action.value] || 'Ctrl+Alt+Shift+M'; const parts = combo.split('+');
            key.value = parts.at(-1); Object.entries(checks).forEach(([name, input]) => { input.checked = parts.includes(name); });
            current.textContent = `${t('current')}: ${bindings[action.value] || t('unassigned')}`; remove.disabled = !bindings[action.value]; dialogError.textContent = '';
        };
        action.addEventListener('change', load);
        remove.addEventListener('click', () => { delete bindings[action.value]; persist(); load(); say('removed'); });
        content.append(field('action', action), field('key', key), modifiers, current, remove, help);
        showDialog('shortcuts', content, () => {
            const combo = [...Object.entries(checks).filter(([, input]) => input.checked).map(([name]) => name), key.value].join('+');
            const conflict = shortcutConflict(combo, bindings, action.value);
            if (conflict) { dialogError.textContent = t(conflict); return; }
            bindings[action.value] = combo; persist(); closeDialog(); say('saved');
        }, $('#sim-shortcuts')); load();
    }

    function run(action) {
        if (!validRange()) { say('select'); return; }
        if (action === 'more') { openMore(); return; }
        if (action === 'color' || action === 'highlight') { openColors(action); return; }
        if (action === 'align') { openAlignment(); return; }
        closePopup();
        if (action === 'link') { editLink(); return; }
        if (action === 'comment') { addComment(); return; }
        if (action === 'words') { wordCount(); return; }
        if (action === 'paint') {
            const style = getComputedStyle(selectedElement());
            brush = Object.fromEntries(['fontFamily', 'fontSize', 'fontWeight', 'fontStyle', 'textDecoration', 'color', 'backgroundColor'].map(key => [key, style[key]]));
            editor.focus({ preventScroll: true }); hideToolbar(); say('copied'); return;
        }
        transaction(() => {
            if (toggleCommands.includes(action) || action.startsWith('justify') || action === 'unlink') execute(action);
            else if (['upper', 'lower', 'titlecase', 'sentence', 'cycle'].includes(action)) convertSelection(action === 'titlecase' ? 'title' : action);
            else if (action === 'bullets' || action === 'numbering') execute(action === 'bullets' ? 'insertUnorderedList' : 'insertOrderedList');
            else if (action === 'removeList') {
                const unordered = document.queryCommandState('insertUnorderedList');
                const ordered = document.queryCommandState('insertOrderedList');
                if (unordered) execute('insertUnorderedList'); if (ordered) execute('insertOrderedList');
            } else if (action === 'indent' || action === 'outdent') {
                selectedBlocks().forEach(block => { const value = parseFloat(block.style.marginLeft) || 0; block.style.marginLeft = `${Math.max(0, value + (action === 'indent' ? 24 : -24))}px`; });
            } else if (['single', 'oneHalf', 'double'].includes(action)) {
                selectedBlocks().forEach(block => { block.style.lineHeight = { single: '1', oneHalf: '1.5', double: '2' }[action]; });
            } else if (action === 'increase' || action === 'decrease') {
                const size = parseFloat(sizeSelect.value); const next = action === 'increase' ? sizes.find(value => value > size) || 72 : sizes.slice().reverse().find(value => value < size) || 8;
                styleSelection({ fontSize: `${next}pt` });
            } else if (action === 'clear') execute('removeFormat');
            else if (groups.styles.includes(action)) {
                execute('formatBlock', ['h1', 'h2', 'h3'].includes(action) ? action : 'p');
                selectedBlocks().forEach(block => { block.classList.remove('sim-document-title', 'sim-document-subtitle'); if (action === 'title' || action === 'subtitle') block.classList.add(`sim-document-${action}`); });
            }
        });
        if (validRange()) showToolbar();
    }

    root.addEventListener('click', event => {
        const control = event.target.closest('[data-action]');
        if (control && (toolbar.contains(control) || morePanel.contains(control) || $('#sim-align-panel').contains(control))) run(control.dataset.action);
    });
    // Do not collapse the document selection when clicking an icon or popup item.
    root.addEventListener('pointerdown', event => {
        if (event.target.closest('.sim-icon,.sim-menu-item,.sim-font-option,.sim-swatch')) event.preventDefault();
    });
    fontButton.addEventListener('click', openFonts);
    fontButton.addEventListener('keydown', event => { if (['ArrowDown', 'F4'].includes(event.key)) { event.preventDefault(); openFonts(); } });
    fontSearch.addEventListener('input', renderFonts);
    morePanel.addEventListener('toggle', () => { if (activePopup === morePanel) positionPopup(morePanel, popupTrigger); }, true);
    sizeSelect.addEventListener('change', () => { const size = Number(sizeSelect.value); if (Number.isFinite(size) && size >= 8 && size <= 72) transaction(() => styleSelection({ fontSize: `${size}pt` })); });
    $('#sim-open').addEventListener('click', () => showToolbar(true));
    $('#sim-shortcuts').addEventListener('click', configureShortcuts);
    $('#sim-automatic').addEventListener('change', event => { automatic = event.target.checked; if (!automatic) hideToolbar(); else if (validRange()) showToolbar(); say(automatic ? 'automaticOn' : 'automaticOff'); });
    $('#sim-theme').addEventListener('click', () => { root.classList.toggle('sim-light'); $('#sim-theme').textContent = t(root.classList.contains('sim-light') ? 'dark' : 'light'); });
    $('#sim-undo').addEventListener('click', () => history(true)); $('#sim-redo').addEventListener('click', () => history(false));

    document.addEventListener('selectionchange', () => {
        if (suppressSelection || dialog.open) return;
        const range = currentRange();
        if (range) {
            if (validRange(range)) {
                const changed = !savedRange || range.startContainer !== savedRange.startContainer || range.startOffset !== savedRange.startOffset || range.endContainer !== savedRange.endContainer || range.endOffset !== savedRange.endOffset;
                if (changed) { closePopup(); dismissed = false; }
                savedRange = range.cloneRange();
                if (automatic && !brush && !dismissed) showToolbar();
            } else if (document.activeElement === editor) { savedRange = null; hideToolbar(); }
        }
    });
    document.addEventListener('pointerdown', event => {
        if (!root.contains(event.target)) { savedRange = null; brush = null; hideToolbar(); }
        else if (editor.contains(event.target)) { dismissed = false; closePopup(); }
    });
    function applyBrush() {
        if (!brush) return;
        const range = currentRange();
        if (validRange(range)) { savedRange = range.cloneRange(); const styles = brush; brush = null; transaction(() => styleSelection(styles)); if (automatic) showToolbar(); }
    }
    editor.addEventListener('pointerup', applyBrush);
    editor.addEventListener('keyup', event => { if (event.key.startsWith('Arrow')) applyBrush(); });
    editor.addEventListener('input', () => {
        if (suppressSelection) return;
        savedRange = null; hideToolbar(); record(lastSnapshot);
    });
    editor.addEventListener('beforeinput', event => {
        if (event.inputType === 'historyUndo' || event.inputType === 'historyRedo') { event.preventDefault(); history(event.inputType === 'historyUndo'); }
        else lastSnapshot = snapshot();
    });
    editor.addEventListener('paste', event => { event.preventDefault(); execute('insertText', event.clipboardData.getData('text/plain')); });
    editor.addEventListener('drop', event => event.preventDefault());
    editor.addEventListener('click', event => { if (event.target.closest('a')) event.preventDefault(); });
    root.addEventListener('keydown', event => {
        if (dialog.open) return;
        if (event.key === 'Escape') {
            event.preventDefault(); brush = null;
            if (activePopup) closePopup(true);
            else { dismissed = true; hideToolbar(); if (validRange()) restoreRange(); else editor.focus({ preventScroll: true }); say('ready'); }
            return;
        }
        const editableControl = event.target.matches('input,textarea,select');
        if (!editableControl && !event.altKey && (event.ctrlKey || event.metaKey) && ['z', 'y'].includes(event.key.toLowerCase())) {
            event.preventDefault(); history(event.key.toLowerCase() === 'z' && !event.shiftKey); return;
        }
        if (activePopup && ['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'PageDown', 'PageUp', 'Home', 'End'].includes(event.key)) {
            if (event.target === fontSearch && ['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
            if (event.target.tagName === 'SUMMARY' && ['ArrowLeft', 'ArrowRight'].includes(event.key)) {
                event.preventDefault(); event.target.parentElement.open = event.key === 'ArrowRight'; return;
            }
            if (event.target === fontSearch && ['Home', 'End'].includes(event.key)) return;
            const controls = [...activePopup.querySelectorAll('button:not(:disabled),summary')].filter(control => !control.closest('details:not([open])') || control.tagName === 'SUMMARY');
            const current = controls.indexOf(document.activeElement);
            const step = event.target.classList.contains('sim-swatch') ? 6 : 1;
            let next = current + ({ ArrowDown: step, ArrowUp: -step, ArrowLeft: -1, ArrowRight: 1, PageDown: 7, PageUp: -7 }[event.key] || 0);
            if (event.key === 'Home') next = 0; if (event.key === 'End') next = controls.length - 1;
            if (controls.length) { event.preventDefault(); controls[Math.max(0, Math.min(next, controls.length - 1))].focus(); }
            return;
        }
        if (activePopup === fontPanel && event.target === fontSearch && event.key === 'Enter') {
            event.preventDefault(); fontList.querySelector('button')?.click(); return;
        }
        if (editableControl) return;
        const action = Object.keys(bindings).find(name => bindings[name] === shortcutKey(event));
        if (!action) return;
        event.preventDefault();
        if (action === 'open') showToolbar(true);
        else if (action === 'more') openMore();
        else { $('#sim-automatic').checked = !automatic; $('#sim-automatic').dispatchEvent(new Event('change')); }
    });
    function reposition() { if (!toolbar.hidden) showToolbar(); if (activePopup) positionPopup(activePopup, popupTrigger); }
    window.addEventListener('resize', reposition);
    window.addEventListener('scroll', () => { if (!toolbar.hidden) { const rect = editor.getBoundingClientRect(); if (rect.bottom < 0 || rect.top > window.innerHeight) hideToolbar(); else reposition(); } }, { passive: true });

    function setLanguage(next) {
        next = next === 'en' ? 'en' : 'pt';
        if (lastSnapshot) documents[language] = { html: editor.innerHTML, notes, undo, redo };
        language = next; closePopup(); if (dialog.open) dialog.close(); hideToolbar(); savedRange = null; brush = null;
        const stored = documents[language]; editor.innerHTML = stored?.html || initialDocuments[language];
        notes = stored?.notes || []; undo = stored?.undo || []; redo = stored?.redo || [];
        root.querySelectorAll('[data-label]').forEach(element => { element.textContent = t(element.dataset.label); });
        root.querySelectorAll('[data-tooltip]').forEach(element => { element.title = t(element.dataset.tooltip); element.setAttribute('aria-label', t(element.dataset.tooltip)); });
        editor.setAttribute('aria-label', t('editor')); editor.lang = language;
        toolbar.setAttribute('aria-label', t('toolbar')); fontButton.setAttribute('aria-label', t('font'));
        fontSearch.placeholder = t('search'); fontSearch.setAttribute('aria-label', t('search'));
        sizeSelect.setAttribute('aria-label', t('size')); $('#sim-theme').textContent = t(root.classList.contains('sim-light') ? 'dark' : 'light');
        renderComments(); updateHistory(); lastSnapshot = snapshot(); say('ready');
    }
    setLanguage(language);
    return { setLanguage };
}
