import test from 'node:test';
import assert from 'node:assert/strict';
import { convertTextParts, countText, safeLink, shortcutKey, shortcutConflict, filterFonts, clampPopup } from '../website/simulator-core.mjs';

test('case conversion preserves rich-text boundaries inside a word', () => {
    assert.deepEqual(convertTextParts(['m', 'INI', ' ', 'to', 'OLBAR'], 'title'), ['M', 'ini', ' ', 'To', 'olbar']);
});
test('uppercase supports accents and expanding Unicode characters', () => {
    assert.deepEqual(convertTextParts(['ação ', 'straße'], 'upper'), ['AÇÃO ', 'STRASSE']);
});
test('sentence state crosses formatting spans and punctuation', () => {
    assert.deepEqual(convertTextParts(['olá! “', 'NOVA ', 'FRASE.”\n', 'outra'], 'sentence'), ['Olá! “', 'Nova ', 'frase.”\n', 'Outra']);
});
test('title case handles paragraph boundaries and apostrophes', () => {
    assert.equal(convertTextParts(["ONE\nTWO don't"], 'title', 'en-US')[0], "One\nTwo Don't");
});
test('cycle runs lowercase, title case, uppercase, lowercase', () => {
    let parts = ['ação ', 'rápida'];
    parts = convertTextParts(parts, 'cycle'); assert.equal(parts.join(''), 'Ação Rápida');
    parts = convertTextParts(parts, 'cycle'); assert.equal(parts.join(''), 'AÇÃO RÁPIDA');
    parts = convertTextParts(parts, 'cycle'); assert.equal(parts.join(''), 'ação rápida');
});
test('font search is case and accent insensitive without changing the catalog', () => {
    const fonts = ['Árial', 'Inter', 'Times New Roman'];
    assert.deepEqual(filterFonts(fonts, '  ARI '), ['Árial']);
    assert.deepEqual(filterFonts(fonts, 'missing'), []);
    assert.deepEqual(filterFonts(fonts, ''), fonts);
});
test('word counting handles punctuation, Portuguese and emoji', () => {
    assert.deepEqual(countText('Olá, mundo! 🌍'), { words: 2, characters: 13, withoutSpaces: 11 });
    assert.deepEqual(countText(''), { words: 0, characters: 0, withoutSpaces: 0 });
});
test('links reject executable protocols and relative input', () => {
    for (const link of ['javascript:alert(1)', 'data:text/html,test', 'file:///C:/test', '/relative', '//example.com', 'not a url', 'java\nscript:alert(1)']) assert.equal(safeLink(link), null, link);
    assert.equal(safeLink(' https://example.com/a?q=1 '), 'https://example.com/a?q=1');
    assert.equal(safeLink('mailto:user@example.com'), 'mailto:user@example.com');
});
test('shortcut matching includes every modifier', () => {
    assert.equal(shortcutKey({ key: 'm', ctrlKey: true, altKey: true, shiftKey: true }), 'Ctrl+Alt+Shift+M');
    assert.equal(shortcutKey({ key: 'm', ctrlKey: true, altKey: true }), 'Ctrl+Alt+M');
});
test('shortcut configuration rejects conflicts, browser keys and unmodified letters', () => {
    const bindings = { open: 'Ctrl+Alt+Shift+M' };
    assert.equal(shortcutConflict('Ctrl+Alt+Shift+M', bindings, 'more'), 'conflict');
    assert.equal(shortcutConflict('Ctrl+Alt+Shift+M', bindings, 'open'), null);
    assert.equal(shortcutConflict('Ctrl+L', {}, 'open'), 'reserved');
    assert.equal(shortcutConflict('Alt+F4', {}, 'open'), 'reserved');
    assert.equal(shortcutConflict('M', {}, 'open'), 'modifier');
});
test('popup flips above selection and clamps at the right viewport edge', () => {
    assert.deepEqual(clampPopup({ left: 900, top: 700, bottom: 720 }, { width: 300, height: 200 }, { width: 1000, height: 800 }), { left: 692, top: 492 });
});
test('popup remains reachable in a small viewport', () => {
    assert.deepEqual(clampPopup({ left: -10, top: 30, bottom: 50 }, { width: 304, height: 400 }, { width: 320, height: 240 }), { left: 8, top: 8 });
});
