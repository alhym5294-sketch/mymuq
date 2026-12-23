/**
 * MUQANO Emoji → Unified Icon replacement
 * Progressively replaces emoji characters in rendered text nodes with the
 * Lucide-based icons defined in static/css/icon-system.css (i.fa-* masks).
 * Runs on DOMContentLoaded and observes dynamic content via MutationObserver.
 * Requires icon-system.css to be loaded on the page.
 */
(function () {
    'use strict';

    var SKIP_ANCESTORS = 'script,style,textarea,title,noscript,svg,[data-no-emoji-icons],.ace_editor,.CodeMirror';

    // emoji (or ZWJ sequence) -> icon-system.css class suffix (i.fa-<name>)
    var MAP = {
        '✅': 'check-circle',
        '✔️': 'check',
        '✔': 'check',
        '❌': 'times-circle',
        '✓': 'check',
        '⚠️': 'exclamation-triangle',
        '⚠': 'exclamation-triangle',
        'ℹ️': 'info-circle',
        'ℹ': 'info-circle',
        '❗': 'exclamation-circle',
        '❕': 'question-circle',
        '❓': 'question-circle',
        '❔': 'question-circle',
        '🚫': 'ban',
        '⛔': 'ban',
        '🔒': 'lock',
        '🔓': 'lock',
        '📍': 'map-marker-alt',
        '📌': 'map-pin',
        '🗺️': 'map',
        '🗺': 'map',
        '🧭': 'compass',
        '🌍': 'globe',
        '🌐': 'globe',
        '🏠': 'home',
        '🏡': 'home',
        '🏢': 'building',
        '🏬': 'store',
        '🏨': 'hotel',
        '🏥': 'hospital',
        '🏦': 'bank',
        '🏫': 'school',
        '🏭': 'industry-alt',
        '🏪': 'store',
        '⛪': 'place-of-worship',
        '🕌': 'place-of-worship',
        '🏛️': 'landmark',
        '🏛': 'landmark',
        '👤': 'user',
        '👥': 'users',
        '👨': 'user',
        '👩': 'user',
        '🧑': 'user',
        '👨‍👩‍👧': 'users',
        '👨‍👩‍👧‍👦': 'users',
        '👨‍👩‍👦': 'users',
        '👩‍👩‍👧': 'users',
        '🧒': 'child',
        '👶': 'child',
        '🧑‍💼': 'user-tie',
        '👨‍💼': 'user-tie',
        '👩‍💼': 'user-tie',
        '👨‍⚕️': 'user-md',
        '👩‍⚕️': 'user-md',
        '🧑‍🏫': 'chalkboard-teacher',
        '👨‍🏫': 'chalkboard-teacher',
        '👩‍🏫': 'chalkboard-teacher',
        '👮': 'user-shield',
        '💂': 'user-shield',
        '🕵️': 'user-shield',
        '💬': 'comment',
        '💭': 'comment-dots',
        '🗨️': 'comment',
        '🗨': 'comment',
        '📞': 'phone',
        '📱': 'mobile-alt',
        '📲': 'mobile-alt',
        '☎️': 'phone',
        '☎': 'phone',
        '📧': 'envelope',
        '✉️': 'envelope',
        '✉': 'envelope',
        '📨': 'inbox',
        '📩': 'inbox',
        '📤': 'paper-plane',
        '📥': 'inbox',
        '🔔': 'bell',
        '🔕': 'bell-slash',
        '📢': 'bullhorn',
        '📣': 'bullhorn',
        '💌': 'envelope-open',
        '🗣️': 'comment',
        '🗣': 'comment',
        '📅': 'calendar-alt',
        '📆': 'calendar',
        '🗓️': 'calendar-alt',
        '🗓': 'calendar-alt',
        '⏰': 'clock',
        '⌚': 'clock',
        '⏱️': 'stopwatch',
        '⏱': 'stopwatch',
        '⏳': 'hourglass-half',
        '⌛': 'hourglass',
        '🕐': 'clock',
        '🕑': 'clock',
        '🕒': 'clock',
        '🕓': 'clock',
        '📝': 'edit',
        '✏️': 'pen',
        '✏': 'pen',
        '🖊️': 'pen',
        '🖊': 'pen',
        '📋': 'clipboard-list',
        '📃': 'file-alt',
        '📄': 'file-alt',
        '📑': 'file-contract',
        '🗂️': 'folder-open',
        '🗂': 'folder-open',
        '📁': 'folder',
        '📂': 'folder-open',
        '🗃️': 'archive',
        '🗃': 'archive',
        '📎': 'paperclip',
        '🔖': 'bookmark',
        '📚': 'book-open',
        '📖': 'book-open',
        '📕': 'book-open',
        '📗': 'book-open',
        '📘': 'book-open',
        '📙': 'book-open',
        '📓': 'sticky-note',
        '📔': 'sticky-note',
        '📒': 'sticky-note',
        '🗞️': 'newspaper',
        '🗞': 'newspaper',
        '📰': 'newspaper',
        '📜': 'file-alt',
        '💰': 'money-bill-wave',
        '💵': 'money-bill',
        '💴': 'money-bill',
        '💶': 'money-bill',
        '💷': 'money-bill',
        '💸': 'money-bill-transfer',
        '🪙': 'coins',
        '💳': 'credit-card',
        '🛒': 'shopping-cart',
        '🛍️': 'shopping-bag',
        '🛍': 'shopping-bag',
        '🏷️': 'tag',
        '🏷': 'tag',
        '💼': 'briefcase',
        '👛': 'wallet',
        '👜': 'shopping-bag',
        '🎟️': 'ticket-alt',
        '🎟': 'ticket-alt',
        '🧾': 'receipt',
        '📊': 'chart-bar',
        '📈': 'chart-line',
        '📉': 'chart-line',
        '🗒️': 'chart-area',
        '🗒': 'chart-area',
        '🧮': 'calculator',
        '📐': 'ruler',
        '📏': 'ruler',
        '📷': 'camera',
        '📸': 'camera',
        '🖼️': 'image',
        '🖼': 'image',
        '🎬': 'film',
        '🎥': 'video',
        '📺': 'tv',
        '📻': 'radio',
        '🎵': 'music',
        '🎶': 'music',
        '🎧': 'headphones',
        '🎤': 'microphone',
        '🎙️': 'microphone-alt',
        '🎙': 'microphone-alt',
        '📹': 'video-camera',
        '📼': 'film',
        '🎞️': 'film',
        '🎞': 'film',
        '📽️': 'video-camera',
        '📽': 'video-camera',
        '🎴': 'dice',
        '➕': 'plus',
        '➖': 'minus',
        '✖️': 'times',
        '✖': 'times',
        '✕': 'times',
        '🔍': 'search',
        '🔎': 'search',
        '⚙️': 'cog',
        '⚙': 'cog',
        '🔧': 'wrench',
        '🛠️': 'tools',
        '🛠': 'tools',
        '🔨': 'hammer',
        '🗑️': 'trash',
        '🗑': 'trash',
        '🧹': 'broom',
        '🧽': 'broom',
        '🧴': 'tint',
        '⬇️': 'arrow-down',
        '⬇': 'arrow-down',
        '⬆️': 'arrow-up',
        '⬆': 'arrow-up',
        '↗️': 'external-link-alt',
        '↗': 'external-link-alt',
        '➡️': 'arrow-right',
        '➡': 'arrow-right',
        '⬅️': 'arrow-left',
        '⬅': 'arrow-left',
        '🔙': 'undo',
        '🔄': 'sync',
        '🔃': 'redo',
        '↺': 'undo',
        '↻': 'redo',
        '⟳': 'sync',
        '🔁': 'sync',
        '🔂': 'sync',
        '⭐': 'star',
        '🌟': 'star',
        '✨': 'sparkles',
        '💫': 'sparkles',
        '🎉': 'party-popper',
        '🎊': 'confetti',
        '🎈': 'balloons',
        '🏆': 'trophy',
        '🏅': 'medal',
        '🎖️': 'medal',
        '🎖': 'medal',
        '🥇': 'medal',
        '🥈': 'medal',
        '🥉': 'medal',
        '👑': 'crown',
        '💎': 'gem',
        '🔮': 'sparkles',
        '🪄': 'sparkles',
        '🎁': 'gift',
        '🚗': 'car',
        '🚕': 'taxi',
        '🚙': 'car',
        '🚌': 'bus',
        '🚎': 'bus',
        '🏍️': 'motorbike',
        '🏍': 'motorbike',
        '🚲': 'bicycle',
        '🚂': 'train',
        '🚆': 'train',
        '✈️': 'plane',
        '✈': 'plane',
        '🛫': 'plane-departure',
        '🛬': 'plane-arrival',
        '🚢': 'ship',
        '⛵': 'sailboat',
        '🛥️': 'ship',
        '🛥': 'ship',
        '🚁': 'helicopter',
        '🚀': 'rocket',
        '🚑': 'truck-alt',
        '🚒': 'fire-extinguisher',
        '🏝️': 'umbrella-beach',
        '🏝': 'umbrella-beach',
        '🌴': 'palmtree',
        '🌳': 'tree-deciduous',
        '🌲': 'tree-pine',
        '🌱': 'seedling',
        '🌿': 'leaf',
        '🍃': 'leaf',
        '🍂': 'leaf',
        '🌸': 'flower',
        '🌺': 'flower',
        '🌞': 'sun',
        '🌝': 'sun',
        '🌙': 'moon',
        '🌚': 'moon',
        '☀️': 'sun',
        '☀': 'sun',
        '🌤️': 'cloud-sun',
        '⛅': 'cloud-sun',
        '☁️': 'cloud',
        '☁': 'cloud',
        '🌧️': 'cloud-rain',
        '🌧': 'cloud-rain',
        '⛈️': 'cloud-lightning',
        '❄️': 'snowflake',
        '❄': 'snowflake',
        '🌈': 'rainbow',
        '🔥': 'fire',
        '💧': 'tint',
        '💦': 'tint',
        '🌊': 'water',
        '🏖️': 'umbrella-beach',
        '🏖': 'umbrella-beach',
        '🏕️': 'campground',
        '🏕': 'campground',
        '☕': 'coffee',
        '🍵': 'coffee',
        '🥤': 'glass-water',
        '🍔': 'hamburger-alt',
        '🍟': 'fries',
        '🍕': 'pizza',
        '🍦': 'ice-cream',
        '🎂': 'birthday-cake',
        '🍰': 'cake',
        '🍪': 'cookie',
        '🥗': 'salad',
        '🍽️': 'utensils',
        '🍽': 'utensils',
        '🍴': 'utensils',
        '🍺': 'beer',
        '🍷': 'wine',
        '🥂': 'wine',
        '👍': 'thumbs-up',
        '👎': 'thumbs-down',
        '👏': 'hands-praying',
        '🙌': 'hands-helping',
        '🤝': 'handshake',
        '🙏': 'hands-praying',
        '💪': 'fist-raised',
        '✌️': 'hand',
        '✌': 'hand',
        '👋': 'hand',
        '👀': 'eye',
        '👁️': 'eye',
        '👁': 'eye',
        '🧠': 'brain',
        '❤️': 'heart',
        '❤': 'heart',
        '💛': 'heart',
        '💚': 'heart',
        '💙': 'heart',
        '💜': 'heart',
        '🧡': 'heart',
        '💖': 'heart',
        '💗': 'heart',
        '💓': 'heart',
        '💕': 'heart',
        '💝': 'heart',
        '😍': 'smile',
        '😊': 'smile',
        '🙂': 'smile',
        '😉': 'grin',
        '😂': 'laugh',
        '🤣': 'laugh',
        '😅': 'smile',
        '😄': 'smile',
        '😃': 'smile',
        '😁': 'grin',
        '😎': 'grin',
        '🤗': 'smile',
        '😢': 'frown',
        '😞': 'frown',
        '😠': 'frown',
        '😡': 'frown',
        '😱': 'exclamation-triangle',
        '😨': 'exclamation-triangle',
        '🤔': 'meh',
        '😐': 'meh',
        '😴': 'moon',
        '😷': 'plus-circle',
        '🤒': 'plus-circle',
        '🤕': 'plus-circle',
        '🤧': 'plus-circle',
        '🤢': 'exclamation-triangle',
        '🤮': 'exclamation-triangle',
        '💻': 'laptop',
        '🖥️': 'desktop',
        '🖥': 'desktop',
        '⌨️': 'keyboard',
        '⌨': 'keyboard',
        '🖱️': 'computer-mouse',
        '🖱': 'computer-mouse',
        '🖨️': 'print',
        '🖨': 'print',
        '💾': 'save',
        '💿': 'music',
        '📀': 'music',
        '🔋': 'battery-charging',
        '🔌': 'plug',
        '💡': 'lightbulb',
        '🔦': 'flashlight',
        '📡': 'satellite-dish',
        '🛰️': 'satellite',
        '🛰': 'satellite',
        '📶': 'wifi',
        '🛜': 'wifi',
        '🖧': 'project-diagram',
        '🕸️': 'project-diagram',
        '🕸': 'project-diagram',
        '🧩': 'puzzle',
        '🧲': 'magnet',
        '🔩': 'nut',
        '🧰': 'tools',
        '📦': 'box',
        '📫': 'envelope',
        '📪': 'envelope',
        '📬': 'envelope',
        '📭': 'envelope',
        '📮': 'envelope',
        '🧼': 'tint',
        '🪥': 'plus-circle',
        '🧻': 'file-alt',
        '🧷': 'paperclip',
        '🧺': 'shopping-basket',
        '🛁': 'bath',
        '🚿': 'shower',
        '🪒': 'cut',
        '💄': 'palette',
        '💅': 'spa',
        '🪞': 'search',
        '💇': 'spa',
        '💆': 'spa',
        '💈': 'cut',
        '🧖': 'spa',
        '🛀': 'bath',
        '🎀': 'ribbon',
        '🎗️': 'ribbon',
        '🎗': 'ribbon',
        '🥳': 'party-popper',
        '🧧': 'gift',
        '🧸': 'gift',
        '🪆': 'gift',
        '🎠': 'gift',
        '🎡': 'gift',
        '🎢': 'gift',
        '🎪': 'tent',
        '🎭': 'drama',
        '🎨': 'palette',
        '🎼': 'music',
        '🎹': 'music',
        '🥁': 'music',
        '🪘': 'music',
        '🎷': 'music',
        '🎺': 'music',
        '🎸': 'guitar',
        '🪕': 'music',
        '🎻': 'music',
        '🎲': 'dice',
        '♟️': 'brain',
        '♟': 'brain',
        '🎯': 'bullseye',
        '🎳': 'futbol',
        '🎮': 'gamepad',
        '🕹️': 'gamepad',
        '🕹': 'gamepad',
        '🪀': 'circle',
        '🪁': 'paper-plane',
        '🪂': 'umbrella',
        '🛷': 'snowflake',
        '🛹': 'bicycle',
        '🛼': 'running',
        '🛻': 'truck-alt',
        '🚜': 'tractor',
        '🛺': 'taxi',
        '🛵': 'motorbike',
        '🛸': 'rocket',
        '🛶': 'anchor',
        '🚤': 'ship',
        '🛳️': 'ship',
        '🛳': 'ship',
        '⛴️': 'ship',
        '⛴': 'ship',
        '🛩️': 'plane',
        '🛩': 'plane',
        '💺': 'circle',
        '🚟': 'tram',
        '🚠': 'train',
        '🚡': 'train',
        '🦯': 'blind',
        '🦽': 'wheelchair',
        '🦼': 'wheelchair',
        '🛗': 'arrow-up',
        '🧳': 'luggage',
        '🕰️': 'clock',
        '🕰': 'clock',
        '⏲️': 'stopwatch',
        '⏲': 'stopwatch',
        '🕯️': 'fire',
        '🕯': 'fire',
        '🪔': 'fire',
        '🧯': 'fire-extinguisher',
        '🛢️': 'industry-alt',
        '🛢': 'industry-alt',
        '⚖️': 'balance-scale',
        '⚖': 'balance-scale',
        '🪜': 'hard-hat',
        '🪛': 'screwdriver',
        '⚒️': 'hammer',
        '⚒': 'hammer',
        '⛏️': 'hammer',
        '⛏': 'hammer',
        '🪚': 'hammer',
        '🪫': 'battery',
        '🛡️': 'shield-alt',
        '🛡': 'shield-alt',
        '⚔️': 'shield-alt',
        '⚔': 'shield-alt',
        '🗡️': 'shield-alt',
        '🗡': 'shield-alt',
        '🔫': 'crosshairs',
        '🪃': 'paper-plane',
        '🏹': 'bullseye',
        '🪓': 'hammer',
        '⛓️': 'link',
        '⛓': 'link',
        '🔗': 'link',
    };

    // Remove duplicate keys (JS objects keep the last value anyway, but keep it clean)
    var ICONS = {};
    Object.keys(MAP).forEach(function (k) { ICONS[k] = MAP[k]; });

    function normalizeKey(text) {
        // strip variation selectors and zero-width joiners for lookup fallback
        return text.replace(/[️‍]/g, '');
    }

    function lookupIcon(text) {
        if (ICONS[text]) return ICONS[text];
        var norm = normalizeKey(text);
        if (ICONS[norm]) return ICONS[norm];
        // single-codepoint fallback (e.g. ❤️ -> ❤)
        var cp = Array.from(norm)[0];
        return cp ? ICONS[cp] : null;
    }

    var EMOJI_RE = /(?:[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}\u{FE0F}\u{200D}][\u{FE0F}\u{200D}\u{1F3FB}-\u{1F3FF}\u{20E3}]*)+/gu;

    function shouldSkip(node) {
        var p = node.parentElement;
        while (p) {
            if (p.nodeType !== 1) { p = p.parentElement; continue; }
            if (p.closest && p.closest(SKIP_ANCESTORS)) return true;
            if (p.hasAttribute && p.hasAttribute('data-no-emoji-icons')) return true;
            p = p.parentElement;
        }
        return false;
    }

    function replaceInTextNode(node) {
        var text = node.nodeValue;
        if (!text || !EMOJI_RE.test(text)) { EMOJI_RE.lastIndex = 0; return; }
        EMOJI_RE.lastIndex = 0;
        if (shouldSkip(node)) return;

        var frag = document.createDocumentFragment();
        var last = 0;
        var m;
        EMOJI_RE.lastIndex = 0;
        while ((m = EMOJI_RE.exec(text)) !== null) {
            var emoji = m[0];
            var icon = lookupIcon(emoji);
            if (m.index > last) frag.appendChild(document.createTextNode(text.slice(last, m.index)));
            if (icon) {
                var i = document.createElement('i');
                i.className = 'fa fa-' + icon + ' muqano-emoji-icon';
                i.setAttribute('aria-hidden', 'true');
                frag.appendChild(i);
            } else {
                frag.appendChild(document.createTextNode(emoji));
            }
            last = m.index + emoji.length;
        }
        if (last < text.length) frag.appendChild(document.createTextNode(text.slice(last)));
        node.parentNode.replaceChild(frag, node);
    }

    function walk(root) {
        if (!root) return;
        var nodes;
        if (root.nodeType === 3) {
            nodes = [root];
        } else {
            var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
                acceptNode: function (n) {
                    if (!n.nodeValue || !EMOJI_RE.test(n.nodeValue)) return NodeFilter.FILTER_REJECT;
                    EMOJI_RE.lastIndex = 0;
                    var p = n.parentElement;
                    if (p && p.closest && p.closest(SKIP_ANCESTORS)) return NodeFilter.FILTER_REJECT;
                    return NodeFilter.FILTER_ACCEPT;
                }
            });
            nodes = [];
            while (walker.nextNode()) nodes.push(walker.currentNode);
        }
        for (var i = 0; i < nodes.length; i++) {
            try { replaceInTextNode(nodes[i]); } catch (e) { /* ignore */ }
        }
    }

    var pendingNodes = [];
    var scheduled = false;
    function scheduleNodes(nodes) {
        for (var i = 0; i < nodes.length; i++) pendingNodes.push(nodes[i]);
        if (scheduled) return;
        scheduled = true;
        requestAnimationFrame(function () {
            scheduled = false;
            var batch = pendingNodes;
            pendingNodes = [];
            for (var j = 0; j < batch.length; j++) {
                try { walk(batch[j]); } catch (e) { /* ignore */ }
            }
        });
    }

    function init() {
        walk(document.body);
        if (typeof MutationObserver !== 'undefined' && document.body) {
            var mo = new MutationObserver(function (mutations) {
                var added = [];
                for (var i = 0; i < mutations.length; i++) {
                    var list = mutations[i].addedNodes;
                    for (var j = 0; j < list.length; j++) {
                        var n = list[j];
                        if (n.nodeType !== 1 && n.nodeType !== 3) continue;
                        if (n.nodeType === 1 && n.classList && n.classList.contains('muqano-emoji-icon')) continue;
                        added.push(n);
                    }
                }
                if (added.length) scheduleNodes(added);
            });
            mo.observe(document.body, { childList: true, subtree: true });
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
