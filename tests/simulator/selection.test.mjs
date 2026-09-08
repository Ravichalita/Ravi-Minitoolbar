import test from 'node:test';
import assert from 'node:assert/strict';
import { JSDOM } from 'jsdom';
import { mountSimulator } from '../../website/simulator.mjs';

// DOM integration tests, without a browser. Native editing commands and visual
// layout are not emulated: tests exercise our own range, menu, and history code.
function fixture(t, html = '<p>Antes <strong>ação rápida</strong> depois.</p>') {
    const dom = new JSDOM('<div id="simulator"></div><button id="outside">Outside</button>', { url: 'https://demo.example/' });
    const { window } = dom;
    for (const key of ['window', 'document', 'NodeFilter', 'Option', 'Event', 'localStorage']) {
        Object.defineProperty(globalThis, key, { configurable: true, value: key === 'window' ? window : window[key] });
    }
    globalThis.getComputedStyle = window.getComputedStyle.bind(window);
    window.Range.prototype.getBoundingClientRect = () => ({ left: 100, right: 200, top: 100, bottom: 120, width: 100, height: 20 });
    window.document.queryCommandState = () => false;
    window.document.execCommand = command => { throw new Error(`Unexpected native command in DOM test: ${command}`); };
    if (!window.HTMLDialogElement.prototype.showModal) window.HTMLDialogElement.prototype.showModal = function () { this.open = true; };
    if (!window.HTMLDialogElement.prototype.close) window.HTMLDialogElement.prototype.close = function () { this.open = false; };
    const root = window.document.getElementById('simulator');
    const simulator = mountSimulator(root, 'pt');
    const $ = selector => root.querySelector(selector), editor = $('#editor-area');
    editor.innerHTML = html; editor.dispatchEvent(new window.Event('input'));
    function select(start, end) {
        editor.focus();
        const range = window.document.createRange(), walker = window.document.createTreeWalker(editor, window.NodeFilter.SHOW_TEXT);
        let offset = 0, started = false;
        while (walker.nextNode()) {
            const node = walker.currentNode;
            if (!started && offset + node.length >= start) { range.setStart(node, start - offset); started = true; }
            if (offset + node.length >= end) { range.setEnd(node, end - offset); break; }
            offset += node.length;
        }
        const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
        window.document.dispatchEvent(new window.Event('selectionchange'));
    }
    function action(name) {
        $('[data-action="more"]').click();
        $(`#sim-more-panel [data-action="${name}"]`).click();
    }
    t.after(() => window.close());
    return { window, root, editor, $, select, action, simulator };
}

test('font search applies only to selected text and keeps inline emphasis', t => {
    const { $, editor, select, action, window } = fixture(t);
    select(6, 17);
    $('#sim-font').click();
    $('#sim-font-search').value = 'geor'; $('#sim-font-search').dispatchEvent(new Event('input'));
    assert.equal($('#sim-font-list').textContent, 'Georgia');
    $('#sim-font-list button').click();
    assert.equal(editor.textContent, 'Antes ação rápida depois.');
    assert.equal(editor.querySelector('strong span').style.fontFamily, 'Georgia');
    assert.equal(editor.querySelector('strong span').textContent, 'ação rápida');
    assert.equal(editor.querySelectorAll('[style]').length, 1);
    // jsdom collapses its document selection on every control.focus(). Verify
    // the saved range by applying the next action after returning to the toolbar.
    action('upper');
    assert.equal(window.getSelection().toString(), 'AÇÃO RÁPIDA');
    assert.equal(editor.textContent, 'Antes AÇÃO RÁPIDA depois.');
});

test('case conversion crosses inline formatting and paragraphs without nesting blocks', t => {
    const { editor, select, action, window } = fixture(t, '<p>antes mi<strong>ni</strong></p><p>fim depois</p>');
    select(6, 13); action('upper');
    assert.equal(editor.innerHTML, '<p>antes MI<strong>NI</strong></p><p>FIM depois</p>');
    assert.equal(window.getSelection().toString(), 'MINIFIM');
    assert.equal(editor.querySelectorAll('p p').length, 0);
});

test('font size across paragraphs preserves paragraph structure and unselected tails', t => {
    const { $, editor, select } = fixture(t, '<p>prefix first</p><p>second suffix</p>');
    select(7, 18);
    $('#sim-size').value = '24'; $('#sim-size').dispatchEvent(new Event('change'));
    assert.equal(editor.querySelectorAll('p').length, 2);
    assert.equal(editor.querySelectorAll('p p').length, 0);
    assert.deepEqual([...editor.querySelectorAll('span')].map(span => span.textContent), ['first', 'second']);
    assert.ok([...editor.querySelectorAll('span')].every(span => span.style.fontSize === '24pt'));
});

test('undo and redo restore text, emphasis, and selected passage', t => {
    const { $, editor, select, action, window } = fixture(t);
    const before = editor.innerHTML;
    select(6, 17); action('upper'); const after = editor.innerHTML;
    $('#sim-undo').click(); assert.equal(editor.innerHTML, before); assert.equal(window.getSelection().toString(), 'ação rápida');
    $('#sim-redo').click(); assert.equal(editor.innerHTML, after); assert.equal(window.getSelection().toString(), 'AÇÃO RÁPIDA');
});

test('paragraph command excludes next paragraph at an exact selection boundary', t => {
    const { editor, select, action } = fixture(t, '<p>first</p><p>second</p>');
    select(0, 5); action('double');
    assert.equal(editor.children[0].style.lineHeight, '2');
    assert.equal(editor.children[1].style.lineHeight, '');
});

test('text edits invalidate saved selections before manual reopening', t => {
    const { $, editor, select } = fixture(t);
    select(6, 17);
    editor.textContent = 'new text'; editor.dispatchEvent(new Event('input'));
    $('#sim-open').click();
    assert.equal($('#interactive-toolbar').hidden, true);
    assert.match($('#sim-status').textContent, /Selecione/);
    assert.equal(editor.textContent, 'new text');
});

test('outside click invalidates the old selection', t => {
    const { $, select, window } = fixture(t);
    select(6, 17);
    window.document.getElementById('outside').dispatchEvent(new window.Event('pointerdown', { bubbles: true }));
    $('#sim-open').click(); assert.equal($('#interactive-toolbar').hidden, true);
});

test('changing language preserves edits in each separate document', t => {
    const { editor, simulator, select, action } = fixture(t);
    select(6, 17); action('upper'); const portuguese = editor.innerHTML;
    simulator.setLanguage('en'); assert.match(editor.textContent, /Your ideas/);
    assert.doesNotMatch(editor.textContent, /AÇÃO/);
    editor.innerHTML = '<p>English edit</p>'; editor.dispatchEvent(new Event('input'));
    simulator.setLanguage('pt'); assert.equal(editor.innerHTML, portuguese);
    simulator.setLanguage('en'); assert.equal(editor.textContent, 'English edit');
});

test('font picker keyboard navigation and Escape retain the passage for the next action', t => {
    const { $, select, action, editor, window } = fixture(t);
    select(6, 17); $('#sim-font').click();
    $('#sim-font-search').dispatchEvent(new window.KeyboardEvent('keydown', { key: 'ArrowDown', bubbles: true }));
    assert.equal(window.document.activeElement.textContent, 'Arial');
    window.document.activeElement.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'PageDown', bubbles: true }));
    assert.equal(window.document.activeElement.textContent, 'Georgia');
    window.document.activeElement.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    assert.equal($('#sim-font-panel').hidden, true);
    assert.equal(window.document.activeElement, $('#sim-font'));
    action('upper');
    assert.equal(editor.textContent, 'Antes AÇÃO RÁPIDA depois.');
});

test('comments render literal input and participate in undo', t => {
    const { $, select, action } = fixture(t);
    select(6, 17); action('comment');
    $('#sim-dialog textarea').value = '<img src=x onerror=alert(1)> a note';
    $('#sim-dialog-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
    assert.match($('#sim-comments').textContent, /<img src=x onerror=alert\(1\)> a note/);
    assert.equal($('#sim-comments img'), null);
    assert.equal($('#sim-comments blockquote').textContent, 'ação rápida');
    $('#sim-undo').click(); assert.equal($('#sim-comments').hidden, true);
});

test('configured shortcut opens toolbar with automatic display off', t => {
    const { $, editor, select, window } = fixture(t);
    $('#sim-shortcuts').click();
    $('#sim-dialog-form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
    assert.deepEqual(JSON.parse(window.localStorage.getItem('mini-toolbar-demo-shortcuts')), { open: 'Ctrl+Alt+Shift+M' });
    $('#sim-automatic').checked = false; $('#sim-automatic').dispatchEvent(new Event('change'));
    select(6, 17); assert.equal($('#interactive-toolbar').hidden, true);
    editor.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'M', ctrlKey: true, altKey: true, shiftKey: true, bubbles: true, cancelable: true }));
    assert.equal($('#interactive-toolbar').hidden, false);
    assert.equal(window.document.activeElement, $('#sim-font'));
});

test('word count separates paragraphs and explicit line breaks', t => {
    const { $, select, action } = fixture(t, '<p>first<br>second</p><p>third</p>');
    select(0, 16); action('words');
    assert.equal($('#sim-dialog-content dd').textContent, '3');
});

test('Escape keeps toolbar closed after asynchronous selection events', async t => {
    const { $, select, editor, window } = fixture(t);
    select(6, 17); $('#sim-open').click();
    $('#sim-font').dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    assert.equal($('#interactive-toolbar').hidden, true);
    assert.equal(window.document.activeElement, editor);
    assert.equal(window.getSelection().toString(), 'ação rápida');
    await new Promise(resolve => setTimeout(resolve, 20));
    assert.equal($('#interactive-toolbar').hidden, true);
});
