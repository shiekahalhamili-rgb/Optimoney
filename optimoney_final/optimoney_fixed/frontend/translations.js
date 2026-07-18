// ===========================================================
// Translation dictionary — English / Arabic
// Applied to any element with data-i18n (textContent) or
// data-i18n-placeholder (placeholder attribute).
// ===========================================================

const TRANSLATIONS = {
  en: {
    brand: "Optimoney",
    uploadFile: "Upload file",
    account: "Account",
    currentBalance: "Current Balance",
    monthlyIncome: "Monthly Income",
    monthlyExpenses: "Monthly Expenses",
    savings: "Savings",
    healthScore: "Financial Health Score",
    spendingTrend: "Spending Trend",
    spendingByCategory: "Spending by Category",
    advisorEyebrow: "AI Financial Advisor",
    advisorTitle: "How can I help today?",
    advisorGreeting: "Hello! I've reviewed your account. Ask me anything about your finances.",
    suggestion1: "Will my balance last until payday?",
    suggestion2: "How can I save more?",
    suggestion3: "Can I save 4,000 SAR in 4 months?",
    chatPlaceholder: "Type a question…",
    uploadModalTitle: "Upload transactions",
    uploadModalSub: "Replace the current dataset with your own .xlsx or .csv file.",
    dropzoneTitle: "Click to upload, or drag a file here",
    uploadProgress: "Reading your transactions…",
    loadingDashboard: "Preparing your dashboard…",
    emptyTitle: "No data loaded yet",
    emptySub: "Upload an Excel or CSV file to see your dashboard.",
    riskGreen: "Healthy",
    riskYellow: "Caution",
    riskRed: "Needs attention",
    healthExcellent: "Excellent",
    healthGood: "Good",
    healthFair: "Fair",
    healthNeedsAttention: "Needs attention",
    trendUp: "Trending up",
    trendDown: "Trending down",
    trendFlat: "Stable",
    confidenceHigh: "High confidence",
    confidenceMedium: "Medium confidence",
    confidenceLow: "Low confidence",
    toastUploadSuccess: "Data loaded successfully.",
    toastUploadError: "Something went wrong reading that file.",
    toastInvalidFile: "Please upload a .xlsx or .csv file.",
    toastChatError: "Sorry, I couldn't get an answer just now. Please try again.",
    toastOllamaDown: "The AI advisor isn't reachable. Make sure Ollama is running.",
    toastModelMissing: "The AI model isn't installed yet.",
    errNoData: "No data loaded yet. Please upload a file to get started.",
    errCustomerNotFound: "That account couldn't be found.",
    errGeneric: "Something went wrong. Please try again.",
    errNetwork: "Couldn't reach the server. Check your connection and try again.",
    errPartialLoad: "Some parts of the dashboard couldn't be loaded. Retrying may help.",
    chartUnavailable: "Chart couldn't be displayed right now.",

    navOverview: "Overview",
    navAnalytics: "Analytics",
    navInsights: "Insights",
    navPlanning: "Planning",
    navTransactions: "Transactions",
    eomBalance: "Expected End-of-Month Balance",
    aiInsights: "AI Insights",
    smartRecommendations: "Smart Recommendations",
    recentTransactions: "Recent Transactions",
    noInsightsYet: "No insights yet — check back after a few transactions.",
    noTransactionsYet: "No transactions to show yet.",

    goalPlanner: "Savings Goal Planner",
    goalNameLabel: "Goal name",
    goalNamePlaceholder: "e.g. Vacation",
    goalAmountLabel: "Target amount (SAR)",
    goalDateLabel: "Target date",
    goalCalculate: "Calculate",
    goalMonthly: "Monthly",
    goalWeekly: "Weekly",
    goalDaily: "Daily",
    goalCompletion: "Est. completion",
    goalFillFields: "Please enter a target amount and date.",
    goalPastDate: "Target date must be in the future.",
    goalFeasible: "This goal is on track with your current savings rate. Keep it up!",
    goalNotFeasible: "This goal isn't feasible at your current savings rate.",
    goalSuggestAlt: "At your current pace, you'd save about {amount} by {date} — or reach this goal by {altDate} instead.",

    whatIfTitle: "What Happens If...?",
    whatIfPlaceholder: "I spend 500 SAR less every month",
    whatIfSimulate: "Simulate",
    whatIfChip1: "I spend 500 SAR less every month",
    whatIfChip2: "What if I receive a bonus of 3000 SAR?",
    whatIfChip3: "What if my rent increases by 10%?",
    whatIfBefore: "Before",
    whatIfAfter: "After",
    whatIfImproves: "This improves your finances",
    whatIfWorsens: "This would hurt your finances",
    whatIfMixed: "Mixed impact",
    whatIfSavingsFlat: "Your monthly savings stay about the same.",
    whatIfSavingsUp: "Your monthly savings would increase by about {amount}.",
    whatIfSavingsDown: "Your monthly savings would decrease by about {amount}.",
    toastWhatIfError: "Couldn't simulate that scenario. Please try again.",
  },
  ar: {
    brand: "أوبتيموني",
    uploadFile: "رفع ملف",
    account: "الحساب",
    currentBalance: "الرصيد الحالي",
    monthlyIncome: "الدخل الشهري",
    monthlyExpenses: "المصروفات الشهرية",
    savings: "المدخرات",
    healthScore: "درجة الصحة المالية",
    spendingTrend: "اتجاه الإنفاق",
    spendingByCategory: "الإنفاق حسب الفئة",
    advisorEyebrow: "المستشار المالي الذكي",
    advisorTitle: "كيف يمكنني مساعدتك اليوم؟",
    advisorGreeting: "مرحبًا! لقد اطلعت على حسابك. اسألني أي شيء عن أموالك.",
    suggestion1: "هل سيكفي رصيدي حتى الراتب القادم؟",
    suggestion2: "كيف يمكنني الادخار أكثر؟",
    suggestion3: "هل يمكنني ادخار 4,000 ريال خلال 4 أشهر؟",
    chatPlaceholder: "اكتب سؤالاً…",
    uploadModalTitle: "رفع بيانات المعاملات",
    uploadModalSub: "استبدل البيانات الحالية بملف .xlsx أو .csv الخاص بك.",
    dropzoneTitle: "اضغط للرفع، أو اسحب الملف هنا",
    uploadProgress: "جاري قراءة معاملاتك…",
    loadingDashboard: "جاري تجهيز لوحة التحكم…",
    emptyTitle: "لا توجد بيانات محمّلة بعد",
    emptySub: "ارفع ملف Excel أو CSV لعرض لوحة التحكم.",
    riskGreen: "وضع جيد",
    riskYellow: "تنبيه",
    riskRed: "يحتاج انتباه",
    healthExcellent: "ممتاز",
    healthGood: "جيد",
    healthFair: "متوسط",
    healthNeedsAttention: "يحتاج انتباه",
    trendUp: "في ارتفاع",
    trendDown: "في انخفاض",
    trendFlat: "مستقر",
    confidenceHigh: "ثقة عالية",
    confidenceMedium: "ثقة متوسطة",
    confidenceLow: "ثقة منخفضة",
    toastUploadSuccess: "تم تحميل البيانات بنجاح.",
    toastUploadError: "حدث خطأ أثناء قراءة الملف.",
    toastInvalidFile: "الرجاء رفع ملف .xlsx أو .csv.",
    toastChatError: "عذرًا، لم أتمكن من الإجابة الآن. حاول مرة أخرى.",
    toastOllamaDown: "تعذر الوصول إلى المستشار الذكي. تأكد من تشغيل Ollama.",
    toastModelMissing: "نموذج الذكاء الاصطناعي غير مثبت بعد.",
    errNoData: "لا توجد بيانات محمّلة بعد. الرجاء رفع ملف للبدء.",
    errCustomerNotFound: "تعذر العثور على هذا الحساب.",
    errGeneric: "حدث خطأ ما. الرجاء المحاولة مرة أخرى.",
    errNetwork: "تعذر الوصول إلى الخادم. تحقق من اتصالك وحاول مرة أخرى.",
    errPartialLoad: "تعذّر تحميل بعض أجزاء لوحة التحكم. قد تساعد إعادة المحاولة.",
    chartUnavailable: "تعذّر عرض الرسم البياني حاليًا.",

    navOverview: "نظرة عامة",
    navAnalytics: "التحليلات",
    navInsights: "الرؤى",
    navPlanning: "التخطيط",
    navTransactions: "المعاملات",
    eomBalance: "الرصيد المتوقع نهاية الشهر",
    aiInsights: "رؤى ذكية",
    smartRecommendations: "توصيات ذكية",
    recentTransactions: "أحدث المعاملات",
    noInsightsYet: "لا توجد رؤى بعد — تحقق مرة أخرى بعد بضع معاملات.",
    noTransactionsYet: "لا توجد معاملات لعرضها بعد.",

    goalPlanner: "مخطط أهداف الادخار",
    goalNameLabel: "اسم الهدف",
    goalNamePlaceholder: "مثال: رحلة سفر",
    goalAmountLabel: "المبلغ المستهدف (ريال)",
    goalDateLabel: "التاريخ المستهدف",
    goalCalculate: "احسب",
    goalMonthly: "شهريًا",
    goalWeekly: "أسبوعيًا",
    goalDaily: "يوميًا",
    goalCompletion: "تاريخ الإنجاز المتوقع",
    goalFillFields: "الرجاء إدخال المبلغ المستهدف والتاريخ.",
    goalPastDate: "يجب أن يكون التاريخ المستهدف في المستقبل.",
    goalFeasible: "هذا الهدف قابل للتحقيق بمعدل ادخارك الحالي. استمر!",
    goalNotFeasible: "هذا الهدف غير قابل للتحقيق بمعدل ادخارك الحالي.",
    goalSuggestAlt: "بمعدلك الحالي، ستدخر حوالي {amount} بحلول {date} — أو يمكنك تحقيق هذا الهدف بحلول {altDate} بدلاً من ذلك.",

    whatIfTitle: "ماذا لو...؟",
    whatIfPlaceholder: "أنفقت 500 ريال أقل كل شهر",
    whatIfSimulate: "محاكاة",
    whatIfChip1: "أنفقت 500 ريال أقل كل شهر",
    whatIfChip2: "ماذا لو حصلت على مكافأة 3000 ريال؟",
    whatIfChip3: "ماذا لو زاد إيجاري بنسبة 10%؟",
    whatIfBefore: "قبل",
    whatIfAfter: "بعد",
    whatIfImproves: "هذا يحسّن وضعك المالي",
    whatIfWorsens: "هذا قد يضر بوضعك المالي",
    whatIfMixed: "تأثير متفاوت",
    whatIfSavingsFlat: "مدخراتك الشهرية تبقى كما هي تقريبًا.",
    whatIfSavingsUp: "ستزيد مدخراتك الشهرية بحوالي {amount}.",
    whatIfSavingsDown: "ستنقص مدخراتك الشهرية بحوالي {amount}.",
    toastWhatIfError: "تعذّرت محاكاة هذا السيناريو. حاول مرة أخرى.",
  },
};

// Transaction category names come from the dataset itself (English). Map
// the common ones so the category chart reads naturally in Arabic too;
// anything not in this list falls back to its original name.
const CATEGORY_TRANSLATIONS = {
  ar: {
    "Groceries": "البقالة",
    "Restaurants & Cafes": "المطاعم والمقاهي",
    "Restaurants": "المطاعم",
    "Dining": "المطاعم",
    "Shopping": "التسوق",
    "Transportation": "المواصلات",
    "Transport": "المواصلات",
    "Fuel": "الوقود",
    "Bills": "الفواتير",
    "Utilities & Bills": "الفواتير والمرافق",
    "Telecom": "الاتصالات",
    "Entertainment": "الترفيه",
    "Subscriptions": "الاشتراكات",
    "Healthcare": "الرعاية الصحية",
    "Health & Pharmacy": "الصحة والصيدلية",
    "Rent": "الإيجار",
    "Salary": "الراتب",
    "Transfer": "التحويلات",
    "Cash Withdrawal": "سحب نقدي",
    "Travel": "السفر",
    "Other": "أخرى",
  },
};

function translateCategory(name) {
  if (state.language === "ar" && CATEGORY_TRANSLATIONS.ar[name]) {
    return CATEGORY_TRANSLATIONS.ar[name];
  }
  return name;
}

function t(key) {
  const lang = document.documentElement.getAttribute("lang") || "en";
  return (TRANSLATIONS[lang] && TRANSLATIONS[lang][key]) || TRANSLATIONS.en[key] || key;
}

// Parameterized translation — substitutes {placeholders} in the translated
// string with the given values, e.g. tf("whatIfSavingsUp", { amount: "500 SAR" }).
function tf(key, params = {}) {
  let str = t(key);
  Object.keys(params).forEach((k) => {
    str = str.split(`{${k}}`).join(params[k]);
  });
  return str;
}

function applyTranslations() {
  const lang = document.documentElement.getAttribute("lang") || "en";
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = TRANSLATIONS[lang][el.dataset.i18n] ?? el.textContent;
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    el.placeholder = TRANSLATIONS[lang][el.dataset.i18nPlaceholder] ?? el.placeholder;
  });
}
