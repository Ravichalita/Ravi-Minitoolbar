// Pure helpers shared by the demo and its Node tests.
export function convertTextParts(parts, mode, locale = 'pt-BR') {
    const source = parts.join('');
    if (mode === 'cycle') {
        const upper = source.toLocaleUpperCase(locale);
        const lower = source.toLocaleLowerCase(locale);
        mode = source === upper && upper !== lower ? 'lower'
            : source === lower ? 'title' : 'upper';
    }
    let wordStart = true;
    let sentenceStart = true;
    return parts.map(part => Array.from(part, char => {
        const letter = /\p{L}/u.test(char);
        let output = char;
        if (mode === 'upper') output = char.toLocaleUpperCase(locale);
        else if (mode === 'lower') output = char.toLocaleLowerCase(locale);
        else if (mode === 'title' || mode === 'sentence') {
            output = (mode === 'title' ? wordStart : sentenceStart)
                ? char.toLocaleUpperCase(locale) : char.toLocaleLowerCase(locale);
        }
        if (letter) sentenceStart = false;
        else if (/[.!?\n]/u.test(char)) sentenceStart = true;
        if (letter || /\p{N}/u.test(char)) wordStart = false;
        else if (!/[’']/u.test(char)) wordStart = true;
        return output;
    }).join(''));
}

export function countText(text, locale = 'pt-BR') {
    const words = Array.from(new Intl.Segmenter(locale, { granularity: 'word' }).segment(text))
        .filter(segment => segment.isWordLike).length;
    return { words, characters: Array.from(text).length,
        withoutSpaces: Array.from(text.replace(/\s/gu, '')).length };
}

export function safeLink(value) {
    try {
        const url = new URL(value.trim());
        return ['https:', 'http:', 'mailto:'].includes(url.protocol) ? url.href : null;
    } catch { return null; }
}

export function shortcutKey(event) {
    return [event.ctrlKey && 'Ctrl', event.altKey && 'Alt', event.shiftKey && 'Shift',
        event.metaKey && 'Meta', String(event.key).toUpperCase()].filter(Boolean).join('+');
}

export function shortcutConflict(combo, bindings, action) {
    if (!/^(Ctrl|Alt|Meta)\+/.test(combo) || !/\+([A-Z]|F(?:[1-9]|1[0-2]))$/.test(combo)) return 'modifier';
    const key = combo.split('+').at(-1);
    // Conservatively reserve browser/editor combinations; OS bindings are unknowable.
    if (/^F(?:[1-9]|1[0-2])$/.test(key) || combo.startsWith('Meta+') ||
        ['Alt+F', 'Alt+D', 'Alt+E', 'Alt+X'].includes(combo) ||
        (/^Ctrl\+(Shift\+)?[A-Z]$/.test(combo) && !combo.includes('Alt'))) return 'reserved';
    return Object.entries(bindings).some(([name, value]) => name !== action && value === combo) ? 'conflict' : null;
}

export function filterFonts(fonts, query) {
    const normalized = value => value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
    return fonts.filter(font => normalized(font).includes(normalized(query.trim())));
}

export function clampPopup(anchor, size, viewport) {
    const gap = 8;
    const left = Math.max(gap, Math.min(anchor.left, viewport.width - size.width - gap));
    const below = anchor.bottom + gap;
    const top = below + size.height <= viewport.height - gap ? below
        : Math.max(gap, anchor.top - size.height - gap);
    return { left, top };
}
