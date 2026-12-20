/**
 * DALAL EMOJI-ICON SYSTEM
 * Converts emoji characters used as icons inside text nodes into crisp
 * Lucide-style SVG-mask icons (rendered via css/icon-system.css fa-* hooks).
 * Pure progressive enhancement: if CSS is missing, original emoji remain.
 * Skips script/style/textarea/title/pre/code content.
 */
(function () {
  'use strict';

  var EMOJI_ICON = {
    // faces & people
    '😀': 'fa-face-smile-big', '😁': 'fa-face-smile-big', '😂': 'fa-face-smile-big',
    '🤣': 'fa-face-smile-big', '😊': 'fa-face-smile-big', '🙂': 'fa-face-smile-big',
    '😉': 'fa-face-smile-big', '😍': 'fa-heart', '😘': 'fa-heart', '😎': 'fa-face-smile-big',
    '🤩': 'fa-face-smile-big', '🥳': 'fa-party-popper', '😢': 'fa-face-frown',
    '😭': 'fa-face-frown', '😞': 'fa-face-frown', '😔': 'fa-face-frown',
    '😟': 'fa-face-frown', '😠': 'fa-face-frown', '😡': 'fa-face-frown',
    '🤬': 'fa-face-frown', '🤯': 'fa-circle-exclamation', '😵': 'fa-circle-exclamation',
    '🤔': 'fa-question-circle', '🙄': 'fa-eye', '😇': 'fa-face-smile-big',
    '🤗': 'fa-heart', '🤝': 'fa-handshake', '👏': 'fa-hands-helping',
    '🙌': 'fa-hands-helping', '👋': 'fa-hand', '🤞': 'fa-hand', '✌️': 'fa-hand',
    '👌': 'fa-hand', '🙏': 'fa-hands-praying', '💪': 'fa-dumbbell', '👎': 'fa-thumbs-down',
    '👍': 'fa-thumbs-up', '👤': 'fa-user', '👥': 'fa-users', '🧑‍💼': 'fa-user-tie',
    '👨‍🏫': 'fa-chalkboard-teacher', '🧑‍🎓': 'fa-user-graduate', '👶': 'fa-child',
    '👀': 'fa-eye', '🧠': 'fa-brain', '💀': 'fa-skull', '☠️': 'fa-skull',
    '👻': 'fa-ghost', '🤖': 'fa-robot', '👽': 'fa-robot-face', '🧌': 'fa-paw',
    '🐶': 'fa-dog', '🐱': 'fa-cat', '🐭': 'fa-rat', '🐹': 'fa-rat',
    '🐰': 'fa-rabbit', '🦊': 'fa-squirrel', '🐻': 'fa-bear', '🐼': 'fa-bear',
    '🐨': 'fa-bear', '🐯': 'fa-cat', '🦁': 'fa-cat', '🐮': 'fa-cow',
    '🐷': 'fa-pig', '🐸': 'fa-frog', '🐵': 'fa-monkey', '🙈': 'fa-eye',
    '🙉': 'fa-eye', '🙊': 'fa-eye', '🐔': 'fa-egg', '🐧': 'fa-bird',
    '🐦': 'fa-bird', '🦅': 'fa-bird', '🦆': 'fa-duck', '🦉': 'fa-bird',
    '🦇': 'fa-bug', '🐺': 'fa-dog', '🐗': 'fa-pig', '🐴': 'fa-horse',
    '🦄': 'fa-horse', '🐝': 'fa-bug', '🐛': 'fa-bug', '🦋': 'fa-flower',
    '🐌': 'fa-bug', '🐞': 'fa-bug', '🐜': 'fa-bug', '🐢': 'fa-turtle',
    '🐍': 'fa-snake', '🦎': 'fa-snake', '🦖': 'fa-squirrel', '🦕': 'fa-squirrel',
    '🐙': 'fa-water', '🦑': 'fa-water', '🦐': 'fa-water', '🦀': 'fa-water',
    '🐠': 'fa-fish', '🐟': 'fa-fish', '🐡': 'fa-fish', '🦈': 'fa-water',
    '🐬': 'fa-water', '🐳': 'fa-water', '🐋': 'fa-water', '🦭': 'fa-water',
    '🐊': 'fa-water', '🐅': 'fa-cat', '🐆': 'fa-cat', '🦓': 'fa-horse',
    '🦒': 'fa-horse', '🦛': 'fa-cow', '🦏': 'fa-cow', '🐘': 'fa-cow',
    '🦘': 'fa-rabbit', '🦙': 'fa-horse', '🦚': 'fa-bird', '🦜': 'fa-bird',
    '🦢': 'fa-duck', '🦩': 'fa-bird', '🕊️': 'fa-dove', '🐓': 'fa-egg',
    '🦃': 'fa-egg', '🦤': 'fa-egg', '🦚': 'fa-bird', '🦜': 'fa-bird',
    '🐈‍⬛': 'fa-cat', '🐕‍🦺': 'fa-dog', '🐈': 'fa-cat', '🐕': 'fa-dog',
    // symbols & marks
    '❤️': 'fa-heart', '🧡': 'fa-heart', '💛': 'fa-heart', '💚': 'fa-heart',
    '💙': 'fa-heart', '💜': 'fa-heart', '🖤': 'fa-heart', '🤍': 'fa-heart',
    '🤎': 'fa-heart', '💔': 'fa-heart', '❣️': 'fa-heart', '💕': 'fa-heart',
    '💞': 'fa-heart', '💓': 'fa-heart', '💗': 'fa-heart', '💖': 'fa-heart',
    '💘': 'fa-heart', '💝': 'fa-heart', '💟': 'fa-heart', '♥️': 'fa-heart',
    '⭐': 'fa-star', '🌟': 'fa-star', '✨': 'fa-sparkles', '💫': 'fa-sparkles',
    '🎇': 'fa-sparkles', '🎆': 'fa-sparkles', '🌠': 'fa-star', '☄️': 'fa-star',
    '🔥': 'fa-fire', '💥': 'fa-bolt', '⚡': 'fa-bolt', '🌪️': 'fa-tornado',
    '🌈': 'fa-rainbow', '☀️': 'fa-sun', '🌙': 'fa-moon', '🌛': 'fa-moon',
    '🌜': 'fa-moon', '🌚': 'fa-moon', '🌕': 'fa-moon', '🌖': 'fa-moon',
    '🌗': 'fa-moon', '🌘': 'fa-moon', '🌑': 'fa-moon', '🌒': 'fa-moon',
    '🌓': 'fa-moon', '🌔': 'fa-moon', '🌙': 'fa-moon', '🌃': 'fa-city',
    '⭐': 'fa-star', '🌠': 'fa-star', '☁️': 'fa-cloud', '⛅': 'fa-cloud-sun',
    '🌤️': 'fa-cloud-sun', '🌥️': 'fa-cloud', '🌦️': 'fa-cloud-rain',
    '🌧️': 'fa-cloud-rain', '⛈️': 'fa-cloud-lightning', '🌩️': 'fa-cloud-lightning',
    '🌨️': 'fa-cloud-snow', '🌨': 'fa-cloud-snow', '❄️': 'fa-snowflake',
    '☃️': 'fa-snowflake', '⛄': 'fa-snowflake', '🌬️': 'fa-wind', '💨': 'fa-wind',
    '🌫️': 'fa-fog', '🌁': 'fa-fog', '☔': 'fa-umbrella', '☂️': 'fa-umbrella',
    '⛱️': 'fa-umbrella-beach', '🏖️': 'fa-umbrella-beach', '🌊': 'fa-water',
    '💧': 'fa-droplet', '💦': 'fa-droplet', '🌊': 'fa-water',
    '🎉': 'fa-party-popper', '🎊': 'fa-party-popper', '🎈': 'fa-party-popper',
    '🎁': 'fa-gift', '🎀': 'fa-gift', '🎗️': 'fa-gift', '🏆': 'fa-trophy',
    '🥇': 'fa-medal', '🥈': 'fa-medal', '🥉': 'fa-medal', '🏅': 'fa-medal',
    '🎖️': 'fa-medal', '🏵️': 'fa-award', '🎗️': 'fa-gift', '🎟️': 'fa-ticket',
    '🎫': 'fa-ticket', '📌': 'fa-thumbtack', '📍': 'fa-map-pin', '🗺️': 'fa-map',
    '🧭': 'fa-compass', '🛤️': 'fa-route', '🛣️': 'fa-road', '🗾': 'fa-map',
    '🏔️': 'fa-mountain-snow', '⛰️': 'fa-mountain', '🗻': 'fa-mountain-snow',
    '🏕️': 'fa-tent', '⛺': 'fa-tent', '🏠': 'fa-home', '🏡': 'fa-home',
    '🏘️': 'fa-city', '🏚️': 'fa-home', '🏗️': 'fa-hard-hat', '🏭': 'fa-factory',
    '🏢': 'fa-building', '🏬': 'fa-store', '🏣': 'fa-envelope', '🏤': 'fa-envelope',
    '🏥': 'fa-hospital', '🏦': 'fa-bank', '🏨': 'fa-hotel', '🏪': 'fa-store',
    '🏫': 'fa-school', '🏩': 'fa-heart', '💒': 'fa-ring', '🏛️': 'fa-landmark',
    '⛪': 'fa-church', '🕌': 'fa-mosque', '🕍': 'fa-star', '🛕': 'fa-temple',
    '🕋': 'fa-mosque', '⛩️': 'fa-temple', '🛤️': 'fa-route', '🎑': 'fa-moon',
    '🏞️': 'fa-trees', '🌅': 'fa-sunrise', '🌄': 'fa-sunrise', '🌠': 'fa-star',
    '🌇': 'fa-sunset', '🌆': 'fa-city', '🌃': 'fa-city', '🌌': 'fa-sparkles',
    '🌉': 'fa-bridge', '🌁': 'fa-fog', '🌤': 'fa-cloud-sun', '🌥': 'fa-cloud',
    '🌦': 'fa-cloud-rain', '🌧': 'fa-cloud-rain', '⛈': 'fa-cloud-lightning',
    '🌩': 'fa-cloud-lightning', '🌨': 'fa-cloud-snow', '☂': 'fa-umbrella',
    '⛱': 'fa-umbrella-beach', '🏖': 'fa-umbrella-beach',
    // transport
    '🚗': 'fa-car', '🚕': 'fa-taxi', '🚙': 'fa-car', '🚌': 'fa-bus',
    '🚎': 'fa-bus', '🏎️': 'fa-car', '🚓': 'fa-car', '🚑': 'fa-ambulance',
    '🚒': 'fa-truck', '🚐': 'fa-truck', '🚚': 'fa-truck-moving',
    '🚛': 'fa-truck', '🚜': 'fa-tractor', '🛵': 'fa-motorbike', '🏍️': 'fa-motorbike',
    '🛺': 'fa-car', '🚲': 'fa-bicycle', '🛴': 'fa-bicycle', '🛹': 'fa-skateboard',
    '🛼': 'fa-skateboard', '🚁': 'fa-helicopter', '✈️': 'fa-plane',
    '🛩️': 'fa-plane', '🛫': 'fa-plane-departure', '🛬': 'fa-plane-arrival',
    '🪂': 'fa-parachute', '💺': 'fa-armchair', '🛰️': 'fa-satellite',
    '🚀': 'fa-rocket', '🛸': 'fa-rocket', '🚁': 'fa-helicopter',
    '🛶': 'fa-ship', '⛵': 'fa-sailboat', '🚤': 'fa-ship', '🛳️': 'fa-ship',
    '⛴️': 'fa-ship', '🚢': 'fa-ship', '⚓': 'fa-anchor', '🪝': 'fa-fish',
    '🛟': 'fa-life-buoy', '🚧': 'fa-cone', '🚦': 'fa-cone', '🚥': 'fa-cone',
    '🚏': 'fa-bus', '🗿': 'fa-landmark',
    // objects
    '💡': 'fa-lightbulb', '🔦': 'fa-flashlight', '🕯️': 'fa-fire',
    '📱': 'fa-mobile-alt', '📲': 'fa-mobile-alt', '💻': 'fa-laptop',
    '🖥️': 'fa-desktop', '⌨️': 'fa-keyboard', '🖱️': 'fa-computer-mouse',
    '🖨️': 'fa-print', '📷': 'fa-camera', '📸': 'fa-camera', '📹': 'fa-video',
    '🎥': 'fa-video', '📞': 'fa-phone', '☎️': 'fa-phone', '📟': 'fa-mobile-alt',
    '📺': 'fa-tv', '📻': 'fa-radio', '🎙️': 'fa-microphone', '⏱️': 'fa-stopwatch',
    '⏲️': 'fa-timer', '⏰': 'fa-clock', '🕰️': 'fa-clock', '⏳': 'fa-hourglass',
    '⌛': 'fa-hourglass', '🧭': 'fa-compass', '🔋': 'fa-battery',
    '🔌': 'fa-plug', '💾': 'fa-save', '💿': 'fa-save', '📀': 'fa-save',
    '🖥️': 'fa-desktop', '🖲️': 'fa-computer-mouse', '🕹️': 'fa-gamepad',
    '🗜️': 'fa-compress', '💽': 'fa-save', '💾': 'fa-save', '📼': 'fa-video',
    '📷': 'fa-camera', '📸': 'fa-camera', '📹': 'fa-video', '🎞️': 'fa-film',
    '📽️': 'fa-video', '🎥': 'fa-video', '📺': 'fa-tv', '📻': 'fa-radio',
    // communication
    '📧': 'fa-envelope', '✉️': 'fa-envelope', '📨': 'fa-envelope',
    '📩': 'fa-envelope', '💌': 'fa-envelope', '📤': 'fa-paper-plane',
    '📥': 'fa-inbox', '📦': 'fa-box', '📫': 'fa-inbox', '📪': 'fa-inbox',
    '📬': 'fa-inbox', '📭': 'fa-inbox', '📮': 'fa-envelope', '🗳️': 'fa-check',
    '✏️': 'fa-pen', '✒️': 'fa-pen', '🖊️': 'fa-pen', '🖋️': 'fa-pen',
    '🖌️': 'fa-paintbrush', '🖍️': 'fa-pen', '📝': 'fa-pen', '💼': 'fa-briefcase',
    '📁': 'fa-folder', '📂': 'fa-folder-open', '🗂️': 'fa-folder', '📅': 'fa-calendar',
    '🗓️': 'fa-calendar', '📆': 'fa-calendar', '📇': 'fa-address-book',
    '🗃️': 'fa-archive', '🗄️': 'fa-archive', '📊': 'fa-chart-bar',
    '📈': 'fa-chart-line', '📉': 'fa-chart-line', '🗒️': 'fa-clipboard-list',
    '🗓': 'fa-calendar', '📋': 'fa-clipboard-list', '📌': 'fa-thumbtack',
    '📍': 'fa-map-pin', '📎': 'fa-paperclip', '🖇️': 'fa-paperclip',
    '📏': 'fa-ruler', '📐': 'fa-ruler', '✂️': 'fa-scissors', '🖊': 'fa-pen',
    '📌': 'fa-thumbtack', '📍': 'fa-map-pin', '✈️': 'fa-plane',
    '📧': 'fa-envelope', '💬': 'fa-comment', '🗨️': 'fa-comment-dots',
    '💭': 'fa-comment-dots', '🗯️': 'fa-comment', '♻️': 'fa-sync',
    '🔃': 'fa-sync', '🔄': 'fa-sync', '🔙': 'fa-arrow-left', '🔚': 'fa-arrow-left',
    '🔛': 'fa-arrow-right', '🔜': 'fa-arrow-right', '🔝': 'fa-arrow-up',
    '🔜': 'fa-arrow-right', '↗️': 'fa-arrow-right', '↘️': 'fa-arrow-down',
    '↙️': 'fa-arrow-left', '↖️': 'fa-arrow-up', '↕️': 'fa-arrow-up',
    '↔️': 'fa-arrow-right', '🔄': 'fa-sync', '🔃': 'fa-sync-alt',
    '⤴️': 'fa-arrow-up', '⤵️': 'fa-arrow-down', '🔀': 'fa-shuffle',
    '🔁': 'fa-redo', '🔂': 'fa-repeat', '▶️': 'fa-play', '⏸️': 'fa-pause-circle',
    '⏯️': 'fa-play', '⏹️': 'fa-stop', '⏺️': 'fa-stop', '⏭️': 'fa-arrow-right',
    '⏮️': 'fa-arrow-left', '⏩': 'fa-fast-forward', '⏪': 'fa-fast-backward',
    '🔼': 'fa-arrow-up', '⏫': 'fa-arrow-up', '🔽': 'fa-arrow-down',
    '⏬': 'fa-arrow-down', '➡️': 'fa-arrow-right', '⬅️': 'fa-arrow-left',
    '⬆️': 'fa-arrow-up', '⬇️': 'fa-arrow-down', '↩️': 'fa-undo',
    '↪️': 'fa-reply', '🔃': 'fa-sync', '🔄': 'fa-sync-alt',
    // money & business
    '💰': 'fa-money-bill', '💵': 'fa-money-bill', '💴': 'fa-money-bill',
    '💶': 'fa-money-bill', '💷': 'fa-money-bill', '💸': 'fa-money-bill-wave',
    '💳': 'fa-credit-card', '💎': 'fa-gem', '⚖️': 'fa-balance-scale',
    '🪙': 'fa-coins', '💱': 'fa-exchange-alt', '💲': 'fa-dollar-sign',
    '🏦': 'fa-bank', '🏧': 'fa-credit-card', '💹': 'fa-chart-line',
    '📈': 'fa-chart-line', '📉': 'fa-chart-line', '🧾': 'fa-receipt',
    '🧮': 'fa-calculator', '📊': 'fa-chart-bar', '📉': 'fa-chart-line',
    '🔒': 'fa-lock', '🔓': 'fa-lock-open', '🔏': 'fa-lock', '🔐': 'fa-lock',
    '🔑': 'fa-key', '🗝️': 'fa-key', '🔨': 'fa-hammer', '🛠️': 'fa-tools',
    '⛏️': 'fa-hammer', '⚒️': 'fa-hammer', '🛡️': 'fa-shield-alt',
    '⚙️': 'fa-cog', '🗜️': 'fa-compress', '⚗️': 'fa-flask', '🧪': 'fa-flask',
    '🧫': 'fa-flask', '🧬': 'fa-dna', '🔬': 'fa-microscope', '🔭': 'fa-telescope',
    '📡': 'fa-satellite-dish', '💉': 'fa-syringe', '💊': 'fa-pills',
    '🩹': 'fa-bandage', '🩺': 'fa-stethoscope', '🩻': 'fa-x-ray',
    '🚑': 'fa-ambulance', '🚨': 'fa-exclamation-triangle', '🚔': 'fa-car',
    '🚓': 'fa-car', '🚒': 'fa-truck', '🚁': 'fa-helicopter',
    // food & drink
    '🍎': 'fa-apple', '🍏': 'fa-apple', '🍐': 'fa-citrus', '🍊': 'fa-citrus',
    '🍋': 'fa-citrus', '🍌': 'fa-citrus', '🍉': 'fa-citrus', '🍇': 'fa-citrus',
    '🍓': 'fa-citrus', '🫐': 'fa-citrus', '🍈': 'fa-citrus', '🍒': 'fa-citrus',
    '🍑': 'fa-citrus', '🥭': 'fa-citrus', '🍍': 'fa-citrus', '🥥': 'fa-citrus',
    '🥝': 'fa-citrus', '🍅': 'fa-leaf', '🥑': 'fa-leaf', '🥦': 'fa-leaf',
    '🥬': 'fa-leaf', '🥒': 'fa-leaf', '🌶️': 'fa-pepper-hot', '🫑': 'fa-leaf',
    '🌽': 'fa-wheat', '🥕': 'fa-carrot', '🧄': 'fa-leaf', '🧅': 'fa-leaf',
    '🥔': 'fa-carrot', '🍠': 'fa-carrot', '🥐': 'fa-bread-slice',
    '🥯': 'fa-bread-slice', '🍞': 'fa-bread-slice', '🥖': 'fa-bread-slice',
    '🥨': 'fa-bread-slice', '🧀': 'fa-cheese', '🥚': 'fa-egg', '🍳': 'fa-egg',
    '🥓': 'fa-bacon', '🥩': 'fa-drumstick', '🍗': 'fa-drumstick', '🍖': 'fa-drumstick',
    '🦴': 'fa-drumstick', '🌭': 'fa-hotdog', '🍔': 'fa-hamburger-alt',
    '🍟': 'fa-fries', '🍕': 'fa-pizza', '🫓': 'fa-pizza', '🥪': 'fa-sandwich',
    '🥙': 'fa-sandwich', '🧆': 'fa-sandwich', '🌮': 'fa-sandwich', '🌯': 'fa-sandwich',
    '🫔': 'fa-sandwich', '🥗': 'fa-salad', '🥘': 'fa-soup', '🫕': 'fa-soup',
    '🍲': 'fa-soup', '🍛': 'fa-soup', '🍜': 'fa-soup', '🍝': 'fa-utensils',
    '🍣': 'fa-utensils', '🍱': 'fa-utensils', '🥟': 'fa-utensils', '🍤': 'fa-utensils',
    '🍙': 'fa-utensils', '🍚': 'fa-utensils', '🍘': 'fa-utensils', '🍥': 'fa-utensils',
    '🥠': 'fa-utensils', '🥡': 'fa-utensils', '🦀': 'fa-utensils', '🦞': 'fa-utensils',
    '🦐': 'fa-utensils', '🦑': 'fa-utensils', '🍦': 'fa-ice-cream',
    '🍧': 'fa-ice-cream', '🍨': 'fa-ice-cream', '🍩': 'fa-donut',
    '🍪': 'fa-cookie', '🎂': 'fa-cake', '🍰': 'fa-cake', '🧁': 'fa-cupcake',
    '🥧': 'fa-cake', '🍫': 'fa-candy', '🍬': 'fa-candy', '🍭': 'fa-lollipop',
    '🍮': 'fa-candy', '🍯': 'fa-candy', '🍼': 'fa-milk', '🥛': 'fa-milk',
    '☕': 'fa-mug-hot', '🫖': 'fa-teapot', '🍵': 'fa-mug-hot', '🧋': 'fa-cup-soda',
    '🥤': 'fa-cup-soda', '🧃': 'fa-cup-soda', '🧋': 'fa-cup-soda',
    '🍶': 'fa-wine', '🍺': 'fa-beer', '🍻': 'fa-beer', '🥂': 'fa-wine',
    '🍷': 'fa-wine', '🥃': 'fa-whiskey-glass', '🍸': 'fa-martini',
    '🍹': 'fa-cocktail-alt', '🧉': 'fa-cup-soda', '🍾': 'fa-champagne',
    '🧊': 'fa-snowflake', '🥄': 'fa-utensils', '🍴': 'fa-utensils',
    '🍽️': 'fa-utensils', '🥣': 'fa-soup', '🥡': 'fa-utensils',
    '🥢': 'fa-utensils', '🧂': 'fa-leaf', '🫙': 'fa-milk', '🥫': 'fa-box',
    // activity & sport
    '⚽': 'fa-futbol', '🏀': 'fa-futbol', '🏈': 'fa-futbol', '⚾': 'fa-futbol',
    '🥎': 'fa-futbol', '🎾': 'fa-futbol', '🏐': 'fa-futbol', '🏉': 'fa-futbol',
    '🥏': 'fa-futbol', '🎱': 'fa-circle', '🪀': 'fa-circle', '🏓': 'fa-circle',
    '🏸': 'fa-circle', '🥅': 'fa-circle', '⛳': 'fa-circle', '🪁': 'fa-kite',
    '🏹': 'fa-bullseye', '🎣': 'fa-fish', '🤿': 'fa-swimmer', '🥊': 'fa-dumbbell',
    '🥋': 'fa-dumbbell', '🎽': 'fa-dumbbell', '🛹': 'fa-skateboard',
    '🛼': 'fa-skateboard', '🛷': 'fa-snowflake', '⛸️': 'fa-snowflake',
    '🥌': 'fa-circle', '🎿': 'fa-snowflake', '⛷️': 'fa-snowflake',
    '🏂': 'fa-snowflake', '🪂': 'fa-parachute', '🏋️': 'fa-dumbbell',
    '🤼': 'fa-running', '🤸': 'fa-running', '⛹️': 'fa-running',
    '🤺': 'fa-running', '🤾': 'fa-running', '🏌️': 'fa-running',
    '🏇': 'fa-running', '🧘': 'fa-spa', '🏄': 'fa-swimmer', '🏊': 'fa-swimmer',
    '🤽': 'fa-swimmer', '🚣': 'fa-ship', '🧗': 'fa-hiking', '🚵': 'fa-bicycle',
    '🚴': 'fa-bicycle', '🏆': 'fa-trophy', '🥇': 'fa-medal', '🥈': 'fa-medal',
    '🥉': 'fa-medal', '🏅': 'fa-medal', '🎖️': 'fa-medal', '🏵️': 'fa-award',
    '🎗️': 'fa-gift', '🎫': 'fa-ticket', '🎟️': 'fa-ticket', '🎪': 'fa-tent',
    '🤹': 'fa-running', '🎭': 'fa-drama', '🩰': 'fa-music', '🎨': 'fa-palette',
    '🎬': 'fa-film', '🎤': 'fa-microphone', '🎧': 'fa-headphones',
    '🎼': 'fa-music', '🎹': 'fa-music', '🥁': 'fa-drum', '🎷': 'fa-music',
    '🎺': 'fa-music', '🪗': 'fa-music', '🎸': 'fa-guitar', '🪕': 'fa-guitar',
    '🎻': 'fa-music', '🎲': 'fa-dice', '♟️': 'fa-crown', '🎯': 'fa-bullseye',
    '🎳': 'fa-circle', '🎮': 'fa-gamepad', '🎰': 'fa-dice', '🧩': 'fa-puzzle',
    // travel & places
    '🚂': 'fa-train', '🚃': 'fa-train', '🚄': 'fa-train', '🚅': 'fa-train',
    '🚆': 'fa-train', '🚇': 'fa-train', '🚈': 'fa-train', '🚉': 'fa-train',
    '🚊': 'fa-train', '🚝': 'fa-train', '🚞': 'fa-train', '🚋': 'fa-train',
    '🚌': 'fa-bus', '🚍': 'fa-bus', '🚎': 'fa-bus', '🚐': 'fa-truck',
    '🚑': 'fa-ambulance', '🚒': 'fa-truck', '🚓': 'fa-car', '🚔': 'fa-car',
    '🚕': 'fa-taxi', '🚖': 'fa-taxi', '🚗': 'fa-car', '🚘': 'fa-car',
    '🚙': 'fa-car', '🚚': 'fa-truck-moving', '🚛': 'fa-truck',
    '🚜': 'fa-tractor', '🛴': 'fa-bicycle', '🚲': 'fa-bicycle',
    '🛵': 'fa-motorbike', '🏍️': 'fa-motorbike', '🛺': 'fa-car',
    '🚨': 'fa-exclamation-triangle', '🚥': 'fa-cone', '🚦': 'fa-cone',
    '🛑': 'fa-stop', '🚧': 'fa-cone', '⚓': 'fa-anchor', '⛵': 'fa-sailboat',
    '🛶': 'fa-ship', '🚤': 'fa-ship', '🛳️': 'fa-ship', '⛴️': 'fa-ship',
    '🛥️': 'fa-ship', '🚢': 'fa-ship', '✈️': 'fa-plane', '🛩️': 'fa-plane',
    '🛫': 'fa-plane-departure', '🛬': 'fa-plane-arrival', '🪂': 'fa-parachute',
    '💺': 'fa-armchair', '🚁': 'fa-helicopter', '🚟': 'fa-train',
    '🚠': 'fa-train', '🚡': 'fa-train', '🛰️': 'fa-satellite',
    '🚀': 'fa-rocket', '🛸': 'fa-rocket', '🛎️': 'fa-bell', '🧳': 'fa-luggage',
    '⌛': 'fa-hourglass', '⏳': 'fa-hourglass', '⌚': 'fa-clock',
    '⏰': 'fa-clock', '🕰️': 'fa-clock', '⏱️': 'fa-stopwatch', '⏲️': 'fa-timer',
    '🕛': 'fa-clock', '🕧': 'fa-clock', '🕐': 'fa-clock', '🕜': 'fa-clock',
    '🕑': 'fa-clock', '🕝': 'fa-clock', '🕒': 'fa-clock', '🕞': 'fa-clock',
    '🕓': 'fa-clock', '🕟': 'fa-clock', '🕔': 'fa-clock', '🕠': 'fa-clock',
    '🕕': 'fa-clock', '🕡': 'fa-clock', '🕖': 'fa-clock', '🕢': 'fa-clock',
    '🕗': 'fa-clock', '🕣': 'fa-clock', '🕘': 'fa-clock', '🕤': 'fa-clock',
    '🕙': 'fa-clock', '🕥': 'fa-clock', '🕚': 'fa-clock', '🕦': 'fa-clock',
    // nature
    '🌲': 'fa-tree-pine', '🌳': 'fa-tree-deciduous', '🌴': 'fa-palmtree',
    '🌵': 'fa-cactus', '🌱': 'fa-seedling', '🌿': 'fa-leaf', '☘️': 'fa-leaf',
    '🍀': 'fa-leaf', '🍃': 'fa-leaf', '🍂': 'fa-leaf', '🍁': 'fa-tree',
    '🌾': 'fa-wheat', '💐': 'fa-flower', '🌷': 'fa-flower', '🌹': 'fa-flower',
    '🥀': 'fa-flower', '🌺': 'fa-flower', '🌸': 'fa-flower', '🌼': 'fa-flower',
    '🌻': 'fa-flower', '🌞': 'fa-sun', '🌝': 'fa-sun', '🌚': 'fa-moon',
    '🌛': 'fa-moon', '🌜': 'fa-moon', '🌙': 'fa-moon', '🌎': 'fa-globe',
    '🌍': 'fa-globe', '🌏': 'fa-globe', '🌐': 'fa-globe', '🗺️': 'fa-map',
    '🗾': 'fa-map', '🏔️': 'fa-mountain-snow', '⛰️': 'fa-mountain',
    '🌋': 'fa-mountain', '🗻': 'fa-mountain-snow', '🏕️': 'fa-tent', '⛺': 'fa-tent',
    '🌲': 'fa-tree-pine', '🌳': 'fa-tree-deciduous', '🌴': 'fa-palmtree',
    '🌵': 'fa-cactus', '🌾': 'fa-wheat', '🌿': 'fa-leaf', '☘️': 'fa-leaf',
    '🍀': 'fa-leaf', '🍁': 'fa-tree', '🍂': 'fa-leaf', '🍃': 'fa-leaf',
    '🌰': 'fa-nut', '🫘': 'fa-nut', '🥜': 'fa-nut', '🍄': 'fa-mushroom',
    '🌍': 'fa-globe', '🌎': 'fa-globe', '🌏': 'fa-globe', '🌐': 'fa-globe',
    '🗺️': 'fa-map', '🗾': 'fa-map', '🏔️': 'fa-mountain-snow',
    '⛰️': 'fa-mountain', '🌋': 'fa-mountain', '🗻': 'fa-mountain-snow',
    '🏕️': 'fa-tent', '⛺': 'fa-tent', '🏠': 'fa-home', '🏡': 'fa-home',
    '🏘️': 'fa-city', '🏚️': 'fa-home', '🏗️': 'fa-hard-hat', '🏭': 'fa-factory',
    '🏢': 'fa-building', '🏬': 'fa-store', '🏣': 'fa-envelope', '🏤': 'fa-envelope',
    '🏥': 'fa-hospital', '🏦': 'fa-bank', '🏨': 'fa-hotel', '🏪': 'fa-store',
    '🏫': 'fa-school', '🏩': 'fa-heart', '💒': 'fa-ring', '🏛️': 'fa-landmark',
    '⛪': 'fa-church', '🕌': 'fa-mosque', '🕍': 'fa-star', '🛕': 'fa-temple',
    '🕋': 'fa-mosque', '⛩️': 'fa-temple', '🛤️': 'fa-route', '🛣️': 'fa-road',
    '🎑': 'fa-moon', '🏞️': 'fa-trees', '🌅': 'fa-sunrise', '🌄': 'fa-sunrise',
    '🌠': 'fa-star', '🎇': 'fa-sparkles', '🎆': 'fa-sparkles', '🌇': 'fa-sunset',
    '🌆': 'fa-city', '🌃': 'fa-city', '🌌': 'fa-sparkles', '🌉': 'fa-bridge',
    '🌁': 'fa-fog', '🌤': 'fa-cloud-sun', '🌥': 'fa-cloud', '🌦': 'fa-cloud-rain',
    '🌧': 'fa-cloud-rain', '⛈': 'fa-cloud-lightning', '🌩': 'fa-cloud-lightning',
    '🌨': 'fa-cloud-snow', '☂': 'fa-umbrella', '⛱': 'fa-umbrella-beach',
    '🏖': 'fa-umbrella-beach', '🏜️': 'fa-sun', '🏝️': 'fa-umbrella-beach',
    '🏞️': 'fa-trees', '🌅': 'fa-sunrise', '🌄': 'fa-sunrise', '🌠': 'fa-star',
    '🎇': 'fa-sparkles', '🎆': 'fa-sparkles', '🌇': 'fa-sunset', '🌆': 'fa-city',
    '🌃': 'fa-city', '🌌': 'fa-sparkles', '🌉': 'fa-bridge', '🌁': 'fa-fog',
    // objects & tech
    '⌚': 'fa-clock', '📱': 'fa-mobile-alt', '📲': 'fa-mobile-alt', '💻': 'fa-laptop',
    '🖥️': 'fa-desktop', '🖨️': 'fa-print', '⌨️': 'fa-keyboard', '🖱️': 'fa-computer-mouse',
    '🖲️': 'fa-computer-mouse', '💽': 'fa-save', '💾': 'fa-save', '💿': 'fa-save',
    '📀': 'fa-save', '🧮': 'fa-calculator', '🎥': 'fa-video', '📷': 'fa-camera',
    '📸': 'fa-camera', '📹': 'fa-video', '📽️': 'fa-video', '🎞️': 'fa-film',
    '📞': 'fa-phone', '☎️': 'fa-phone', '📟': 'fa-mobile-alt', '📠': 'fa-fax',
    '📺': 'fa-tv', '📻': 'fa-radio', '🎙️': 'fa-microphone', '🎚️': 'fa-sliders-h',
    '🎛️': 'fa-sliders-h', '🧭': 'fa-compass', '⏱️': 'fa-stopwatch', '⏲️': 'fa-timer',
    '⏰': 'fa-clock', '🕰️': 'fa-clock', '⌛': 'fa-hourglass', '⏳': 'fa-hourglass',
    '📡': 'fa-satellite-dish', '🔋': 'fa-battery', '🔌': 'fa-plug', '💡': 'fa-lightbulb',
    '🔦': 'fa-flashlight', '🕯️': 'fa-fire', '🪔': 'fa-fire', '🧯': 'fa-flame',
    '🛢️': 'fa-oil', '💸': 'fa-money-bill-wave', '💵': 'fa-money-bill',
    '💴': 'fa-money-bill', '💶': 'fa-money-bill', '💷': 'fa-money-bill',
    '💰': 'fa-money-bill', '💳': 'fa-credit-card', '💎': 'fa-gem',
    '⚖️': 'fa-balance-scale', '🪙': 'fa-coins', '💱': 'fa-exchange-alt',
    '💲': 'fa-dollar-sign', '✉️': 'fa-envelope', '📧': 'fa-envelope',
    '📨': 'fa-envelope', '📩': 'fa-envelope', '📤': 'fa-paper-plane',
    '📥': 'fa-inbox', '📦': 'fa-box', '📫': 'fa-inbox', '📪': 'fa-inbox',
    '📬': 'fa-inbox', '📭': 'fa-inbox', '📮': 'fa-envelope', '🗳️': 'fa-check',
    '✏️': 'fa-pen', '✒️': 'fa-pen', '🖊️': 'fa-pen', '🖋️': 'fa-pen',
    '🖌️': 'fa-paintbrush', '🖍️': 'fa-pen', '📝': 'fa-pen', '💼': 'fa-briefcase',
    '📁': 'fa-folder', '📂': 'fa-folder-open', '🗂️': 'fa-folder', '📅': 'fa-calendar',
    '🗓️': 'fa-calendar', '📆': 'fa-calendar', '📇': 'fa-address-book',
    '🗃️': 'fa-archive', '🗄️': 'fa-archive', '📊': 'fa-chart-bar',
    '📈': 'fa-chart-line', '📉': 'fa-chart-line', '🗒️': 'fa-clipboard-list',
    '📋': 'fa-clipboard-list', '📌': 'fa-thumbtack', '📍': 'fa-map-pin',
    '📎': 'fa-paperclip', '🖇️': 'fa-paperclip', '📏': 'fa-ruler', '📐': 'fa-ruler',
    '✂️': 'fa-scissors', '🖊': 'fa-pen', '📌': 'fa-thumbtack',
    '🔒': 'fa-lock', '🔓': 'fa-lock-open', '🔏': 'fa-lock', '🔐': 'fa-lock',
    '🔑': 'fa-key', '🗝️': 'fa-key', '🔨': 'fa-hammer', '🛠️': 'fa-tools',
    '⛏️': 'fa-hammer', '⚒️': 'fa-hammer', '🛡️': 'fa-shield-alt',
    '⚙️': 'fa-cog', '🗜️': 'fa-compress', '⚗️': 'fa-flask', '🧪': 'fa-flask',
    '🧫': 'fa-flask', '🧬': 'fa-dna', '🔬': 'fa-microscope', '🔭': 'fa-telescope',
    '📡': 'fa-satellite-dish', '💉': 'fa-syringe', '💊': 'fa-pills',
    '🩹': 'fa-bandage', '🩺': 'fa-stethoscope', '🩻': 'fa-x-ray',
    '🚑': 'fa-ambulance', '🚨': 'fa-exclamation-triangle', '🚔': 'fa-car',
    '🚓': 'fa-car', '🚒': 'fa-truck', '🚁': 'fa-helicopter',
    '🔕': 'fa-bell-slash', '🔔': 'fa-bell', '🔍': 'fa-search', '🔎': 'fa-search',
    '🔏': 'fa-lock', '🔐': 'fa-lock', '🔓': 'fa-lock-open', '🔒': 'fa-lock',
    '🔑': 'fa-key', '🗝️': 'fa-key', '🔨': 'fa-hammer', '🛠️': 'fa-tools',
    '⛏️': 'fa-hammer', '⚒️': 'fa-hammer', '🛡️': 'fa-shield-alt',
    '⚙️': 'fa-cog', '🗜️': 'fa-compress', '⚗️': 'fa-flask', '🧪': 'fa-flask',
    '🧫': 'fa-flask', '🧬': 'fa-dna', '🔬': 'fa-microscope', '🔭': 'fa-telescope',
    '📡': 'fa-satellite-dish', '💉': 'fa-syringe', '💊': 'fa-pills',
    '🩹': 'fa-bandage', '🩺': 'fa-stethoscope', '🩻': 'fa-x-ray',
    // flags & keycaps intentionally left as emoji (not icons)
  };

  var KEYS = Object.keys(EMOJI_ICON).sort(function (a, b) { return b.length - a.length; });
  if (!KEYS.length) return;

  var ESC = KEYS.map(function (k) {
    return k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }).join('|');
  var RE = new RegExp('(' + ESC + '|[\u{1F3FB}-\u{1F3FF}])', 'gu');
  var TONE_RE = /^[\u{1F3FB}-\u{1F3FF}]$/u;

  function inSkip(node) {
    var p = node.parentElement;
    return !!(p && p.closest('script,style,textarea,title,noscript,pre,code,svg'));
  }

  function iconEl(fa) {
    var i = document.createElement('i');
    i.className = 'fas ' + fa + ' emoji-icon';
    i.setAttribute('aria-hidden', 'true');
    return i;
  }

  function processTextNode(tn) {
    if (inSkip(tn)) return;
    var text = tn.nodeValue;
    if (!text || text.indexOf('\uFE0F') === -1 && !/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}\u{2B00}-\u{2BFF}]/u.test(text)) return;
    if (!RE.test(text)) { RE.lastIndex = 0; return; }
    RE.lastIndex = 0;

    var frag = document.createDocumentFragment();
    var last = 0, m;
    while ((m = RE.exec(text))) {
      var ch = m[1];
      if (last < m.index) frag.appendChild(document.createTextNode(text.slice(last, m.index)));
      var fa = EMOJI_ICON[ch];
      if (fa) {
        frag.appendChild(iconEl(fa));
      } else if (!TONE_RE.test(ch)) {
        // skin-tone modifier -> drop silently; anything else keep as-is
        frag.appendChild(document.createTextNode(ch));
      }
      last = m.index + ch.length;
    }
    if (last < text.length) frag.appendChild(document.createTextNode(text.slice(last)));
    tn.parentNode.replaceChild(frag, tn);
  }

  function walk(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) { return inSkip(n) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT; }
    });
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(processTextNode);
  }

  function schedule(root) {
    if (typeof requestIdleCallback === 'function') {
      requestIdleCallback(function () { walk(root || document.body); });
    } else {
      setTimeout(function () { walk(root || document.body); }, 1);
    }
  }

  var scheduled = false;
  function queue(root) {
    if (scheduled) return;
    scheduled = true;
    setTimeout(function () { scheduled = false; schedule(root); }, 30);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { schedule(document.body); });
  } else {
    schedule(document.body);
  }

  if (typeof MutationObserver !== 'undefined') {
    var mo = new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {
        var added = muts[i].addedNodes;
        for (var j = 0; j < added.length; j++) {
          var n = added[j];
          if (n.nodeType === 1) { queue(n); }
          else if (n.nodeType === 3) { queue(n.parentNode); }
        }
      }
    });
    mo.observe(document.documentElement, { childList: true, subtree: true });
  }
})();

/* ============================================================
   GLOBAL TABLE SCROLL GUARD
   Wraps any <table> not already inside a scroll container with
   an overflow-x:auto wrapper so tables never break mobile layout.
   ============================================================ */
(function () {
  'use strict';
  function wrapTables(root) {
    var scope = root || document;
    var tables = scope.querySelectorAll ? scope.querySelectorAll('table') : [];
    for (var i = 0; i < tables.length; i++) {
      var t = tables[i];
      if (t.closest('.table-responsive,.table-scroll,.table-wrap,.table-wrapper,.table-container,.dataTables_wrapper,.table-responsive-wrapper')) continue;
      var w = document.createElement('div');
      w.className = 'table-responsive table-scroll-guard';
      w.style.overflowX = 'auto';
      w.style.webkitOverflowScrolling = 'touch';
      w.style.maxWidth = '100%';
      t.parentNode.insertBefore(w, t);
      w.appendChild(t);
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { wrapTables(document); });
  } else {
    wrapTables(document);
  }
  if (typeof MutationObserver !== 'undefined') {
    var tmo = new MutationObserver(function (muts) {
      for (var i = 0; i < muts.length; i++) {
        var added = muts[i].addedNodes;
        for (var j = 0; j < added.length; j++) {
          var n = added[j];
          if (n.nodeType === 1) {
            if (n.tagName === 'TABLE') { wrapTables(n.parentNode); }
            else if (n.querySelectorAll) { wrapTables(n); }
          }
        }
      }
    });
    tmo.observe(document.documentElement, { childList: true, subtree: true });
  }
})();
