// Guide/Tutorial System - Professional Edition
const guideSteps = {
    ar: [
        {
            title: '🎓 مرحباً بك في نظام الأنشطة الجامعية',
            description: 'نظام متكامل لإدارة الأنشطة والفعاليات الجامعية. سنرشدك عبر الميزات الرئيسية خطوة بخطوة.',
            target: '.auth-card',
            position: 'center',
            icon: 'fas fa-graduation-cap'
        },
        {
            title: '🎨 تخصيص المظهر',
            description: 'غيّر مظهر الموقع حسب ذوقك! الثيمات المتاحة: (أسود، أبيض، أزرق، أخضر).',
            target: '.theme-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-palette'
        },
        {
            title: '🌍 اختر لغتك المفضلة',
            description: 'الموقع يدعم 4 لغات: العربية، الإنجليزية، الفرنسية، والكردية. عند التبديل، تتحدث الواجهات والحقول والدليل تلقائياً.',
            target: '.language-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-globe'
        },
        {
            title: '📣 إعلان قبل التسجيل',
            description: 'اطّلع على الإعلان عبر زر "إعلان". إذا كان إلزامياً، يجب الضغط على "أفهم" قبل إنشاء الحساب.',
            target: 'button[title="إعلان"]',
            position: 'bottom',
            icon: 'fas fa-bullhorn'
        },
        {
            title: '👤 اختر دورك',
            description: 'اختر ما إذا كنت طالباً أو موظفاً. كل دور له واجهة خاصة به مع ميزات مختلفة.',
            target: '.role-selector',
            position: 'top',
            icon: 'fas fa-user-check'
        },
        {
            title: '🔐 تسجيل الدخول الآمن',
            description: 'أدخل بيانات المستخدم بأمان. النظام محمي بتشفير قوي والبيانات آمنة تماماً.',
            target: '.submit-btn',
            position: 'top',
            icon: 'fas fa-lock'
        }
    ],
    en: [
        {
            title: '🎓 Welcome to University Activities System',
            description: 'A comprehensive system for managing university activities and events. We\'ll guide you through the main features step by step.',
            target: '.auth-card',
            position: 'center',
            icon: 'fas fa-graduation-cap'
        },
        {
            title: '🎨 Customize Your Experience',
            description: 'Available themes: Black, White, Blue, Green.',
            target: '.theme-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-palette'
        },
        {
            title: '🌍 Choose Your Language',
            description: 'Supports 4 languages: Arabic, English, French, and Kurdish. UI, fields and guide switch instantly.',
            target: '.language-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-globe'
        },
        {
            title: '📣 Pre‑Registration Announcement',
            description: 'Open with the "Announcement" button. If mandatory, press "I Understand" before creating an account.',
            target: 'button[title="إعلان"]',
            position: 'bottom',
            icon: 'fas fa-bullhorn'
        },
        {
            title: '👤 Select Your Role',
            description: 'Choose whether you are a Student or Employee. Each role has its own interface with different features.',
            target: '.role-selector',
            position: 'top',
            icon: 'fas fa-user-check'
        },
        {
            title: '🔐 Secure Login',
            description: 'Enter your credentials securely. The system is protected with strong encryption and your data is completely safe.',
            target: '.submit-btn',
            position: 'top',
            icon: 'fas fa-lock'
        }
    ],
    fr: [
        {
            title: '🎓 Bienvenue dans le Système d\'Activités Universitaires',
            description: 'Un système complet de gestion des activités et événements universitaires. Nous vous guiderons à travers les fonctionnalités principales étape par étape.',
            target: '.auth-card',
            position: 'center',
            icon: 'fas fa-graduation-cap'
        },
        {
            title: '🎨 Personnalisez Votre Expérience',
            description: 'Thèmes disponibles : Noir, Blanc, Bleu, Vert.',
            target: '.theme-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-palette'
        },
        {
            title: '🌍 Choisissez Votre Langue',
            description: 'Prend en charge 4 langues: arabe, anglais, français et kurde. L’UI, les champs et le guide basculent instantanément.',
            target: '.language-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-globe'
        },
        {
            title: '📣 Annonce avant inscription',
            description: 'Ouvrez via le bouton "Annonce". Si elle est obligatoire, cliquez sur "Je comprends" avant de créer un compte.',
            target: 'button[title="إعلان"]',
            position: 'bottom',
            icon: 'fas fa-bullhorn'
        },
        {
            title: '👤 Sélectionnez Votre Rôle',
            description: 'Choisissez si vous êtes un Étudiant ou un Employé. Chaque rôle a sa propre interface avec des fonctionnalités différentes.',
            target: '.role-selector',
            position: 'top',
            icon: 'fas fa-user-check'
        },
        {
            title: '🔐 Connexion Sécurisée',
            description: 'Entrez vos identifiants en toute sécurité. Le système est protégé par un chiffrement fort et vos données sont complètement sûres.',
            target: '.submit-btn',
            position: 'top',
            icon: 'fas fa-lock'
        }
    ]
    ,
    ku: [
        {
            title: '🎓 بەخێربێیت بۆ سیستەمی چالاکیی زانکۆ',
            description: 'سیستەمێکی تەواوە لەبەرێوەبردنی چالاکییەکان و ئامادەکارییەکان. پێ بە پێ ڕێنمایی دەکرێیت.',
            target: '.auth-card',
            position: 'center',
            icon: 'fas fa-graduation-cap'
        },
        {
            title: '🎨 تەیما بگۆڕە',
            description: 'تەیماکانى بەردەست: (ڕەش، سپی، شین، سەوز).',
            target: '.theme-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-palette'
        },
        {
            title: '🌍 زمانی دڵخواز هەڵبژێرە',
            description: 'پشتیوانی لە ٤ زمان: عەربی، ئینگلیزی، فەرەنسێ و کوردی. بە گۆڕینی زمان، هەموو پێکهاتەکان و ڕێنمایی دەگۆڕن.',
            target: '.language-toggle-btn',
            position: 'bottom',
            icon: 'fas fa-globe'
        },
        {
            title: '📣 ئەگەری ئاگانامەی پێش خۆتۆمارکردن',
            description: 'لە دوگمەی "ئاگانامە" دەکرێت بکردرێت. ئەگەر لازم بێت، پێویستە "تێگەیشتم" بکۆیت پێش دروستکردنی هەژمار.',
            target: 'button[title="إعلان"]',
            position: 'bottom',
            icon: 'fas fa-bullhorn'
        },
        {
            title: '👤 ڕۆڵەکەت هەڵبژێرە',
            description: 'دیار بکە خوێندکاریت یان کارمەند. هەر ڕۆڵێک یەکەی تایبەتی هەیە و تایبەتمەندییە جیاوازەکان.',
            target: '.role-selector',
            position: 'top',
            icon: 'fas fa-user-check'
        },
        {
            title: '🔐 چوونەژوورەوەی پارێزراو',
            description: 'زانیارییەکان بە شێوەیەکی پارێزراو داخل بکە. سیستەمەکە بە تێپەڕبوونی بەهێز پارێزراوە.',
            target: '.submit-btn',
            position: 'top',
            icon: 'fas fa-lock'
        }
    ]
};



function refreshGuideLanguage(lang) {
    if (!isGuideActive) return;
    showGuideStep(lang);
}

// Keyboard navigation
document.addEventListener('keydown', (e) => {
    if (!isGuideActive) return;
    if (e.key === 'ArrowRight') prevGuideStep();
    if (e.key === 'ArrowLeft') nextGuideStep();
    if (e.key === 'Escape') endGuide();
});
