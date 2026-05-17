class LocalizationEngine {
    constructor(dictionary, defaultLanguage = "uz") {
        this.dictionary = dictionary;
        this.currentLanguage = localStorage.getItem("agroflux_lang") || defaultLanguage;
        this.flags = { uz: "🇺🇿", ru: "🇷🇺", en: "🇬🇧" };
        this.labels = { uz: "UZ", ru: "RU", en: "ENG" };
    }

    init() {
        document.getElementById("languageToggle").addEventListener("click", () => {
            document.getElementById("languageMenu").classList.toggle("hidden");
        });
        document.querySelectorAll(".lang-option").forEach((button) => {
            button.addEventListener("click", () => this.setLanguage(button.dataset.lang));
        });
        this.apply();
    }

    setLanguage(language) {
        this.currentLanguage = language;
        localStorage.setItem("agroflux_lang", language);
        document.getElementById("languageMenu").classList.add("hidden");
        this.apply();
    }

    translate(key) {
        return this.dictionary[this.currentLanguage][key] || this.dictionary.en[key] || key;
    }

    apply() {
        document.documentElement.lang = this.currentLanguage;
        document.getElementById("activeFlag").textContent = this.flags[this.currentLanguage];
        document.getElementById("activeLang").textContent = this.labels[this.currentLanguage];
        document.querySelectorAll("[data-i18n]").forEach((element) => {
            element.textContent = this.translate(element.dataset.i18n);
        });
        renderCachedResult();
    }
}

const translations = {
    uz: {
        "nav.subtitle": "Fazoviy o'g'it optimallashtirish",
        "hero.eyebrow": "AI + NDVI + Optimallashtirish",
        "hero.title": "O'zgaruvchan o'g'it sepish xaritasi",
        "hero.copy": "NIR/Red matritsalarni kiriting va NDVI, optimal o'g'it, hosil hamda foyda gridlarini oling.",
        "form.soil": "Tuproq turi",
        "form.crop": "Ekin navi",
        "form.price": "Hosil narxi",
        "form.cost": "Azot narxi",
        "form.fixed": "Doimiy xarajat",
        "form.nir": "NIR band matritsasi",
        "form.red": "Red band matritsasi",
        "form.submit": "Fazoviy optimallashtirishni ishga tushirish",
        "soil.loamy": "Qumoq",
        "soil.clay": "Loy",
        "soil.sandy": "Qumli",
        "soil.silt": "Soz",
        "crop.cotton": "Paxta",
        "crop.wheat": "G'alla",
        "crop.corn": "Makkajo'xori",
        "crop.vegetable": "Sabzavot",
        "results.eyebrow": "Optimallashtirish natijasi",
        "results.title": "Fazoviy grid natijalari",
        "results.profit": "Maksimal umumiy foyda",
        "results.calibration": "AI kalibrlash",
        "grid.ndvi": "NDVI grid",
        "grid.soil": "Tuproq azoti grid",
        "grid.fertilizer": "Optimal o'g'it grid",
        "grid.yield": "Kutilayotgan hosil grid",
        "risk.PROCEED": "DAVOM ETISH",
        "risk.HOLD_HEAVY_RAIN_PREDICTED": "TO'XTATISH: KUCHLI YOMG'IR XAVFI"
    },
    ru: {
        "nav.subtitle": "Пространственная оптимизация удобрений",
        "hero.eyebrow": "AI + NDVI + Оптимизация",
        "hero.title": "Карта дифференцированного внесения",
        "hero.copy": "Введите матрицы NIR/Red и получите NDVI, оптимальную норму удобрений, урожайность и прибыль.",
        "form.soil": "Тип почвы",
        "form.crop": "Сорт культуры",
        "form.price": "Цена урожая",
        "form.cost": "Цена азота",
        "form.fixed": "Постоянные затраты",
        "form.nir": "Матрица NIR",
        "form.red": "Матрица Red",
        "form.submit": "Запустить пространственную оптимизацию",
        "soil.loamy": "Суглинистая",
        "soil.clay": "Глинистая",
        "soil.sandy": "Песчаная",
        "soil.silt": "Илистая",
        "crop.cotton": "Хлопок",
        "crop.wheat": "Пшеница",
        "crop.corn": "Кукуруза",
        "crop.vegetable": "Овощи",
        "results.eyebrow": "Результат оптимизации",
        "results.title": "Пространственные сетки",
        "results.profit": "Максимальная общая прибыль",
        "results.calibration": "AI-калибровка",
        "grid.ndvi": "Сетка NDVI",
        "grid.soil": "Сетка азота почвы",
        "grid.fertilizer": "Сетка оптимального удобрения",
        "grid.yield": "Сетка ожидаемой урожайности",
        "risk.PROCEED": "ПРОДОЛЖАТЬ",
        "risk.HOLD_HEAVY_RAIN_PREDICTED": "СТОП: РИСК СИЛЬНОГО ДОЖДЯ"
    },
    en: {
        "nav.subtitle": "Spatial fertilizer optimization",
        "hero.eyebrow": "AI + NDVI + Optimization",
        "hero.title": "Variable Rate Fertilizer Map",
        "hero.copy": "Enter NIR/Red matrices and generate NDVI, optimal fertilizer, yield and profit grids.",
        "form.soil": "Soil type",
        "form.crop": "Crop variety",
        "form.price": "Crop price",
        "form.cost": "Nitrogen cost",
        "form.fixed": "Fixed cost",
        "form.nir": "NIR band matrix",
        "form.red": "Red band matrix",
        "form.submit": "Run spatial optimization",
        "soil.loamy": "Loamy",
        "soil.clay": "Clay",
        "soil.sandy": "Sandy",
        "soil.silt": "Silt",
        "crop.cotton": "Cotton",
        "crop.wheat": "Wheat",
        "crop.corn": "Corn",
        "crop.vegetable": "Vegetable",
        "results.eyebrow": "Optimization result",
        "results.title": "Spatial output grids",
        "results.profit": "Total maximized profit",
        "results.calibration": "AI calibration",
        "grid.ndvi": "NDVI grid",
        "grid.soil": "Soil nitrogen grid",
        "grid.fertilizer": "Optimal fertilizer grid",
        "grid.yield": "Expected yield grid",
        "risk.PROCEED": "PROCEED",
        "risk.HOLD_HEAVY_RAIN_PREDICTED": "HOLD: HEAVY RAIN RISK"
    }
};

const i18n = new LocalizationEngine(translations);
let cachedResult = null;

document.getElementById("optimizerForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const errorBox = document.getElementById("errorBox");
    errorBox.classList.add("hidden");

    try {
        const payload = {
            nir_band: JSON.parse(document.getElementById("nirBand").value),
            red_band: JSON.parse(document.getElementById("redBand").value),
            soil_type: document.getElementById("soilType").value,
            crop_variety: document.getElementById("cropVariety").value,
            p_crop: Number(document.getElementById("pCrop").value),
            c_n: Number(document.getElementById("cN").value),
            c_fixed: Number(document.getElementById("cFixed").value)
        };
        const response = await fetch("/api/v1/spatial-optimize", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });
        if (!response.ok) {
            throw new Error(await response.text());
        }
        cachedResult = await response.json();
        renderCachedResult();
    } catch (error) {
        errorBox.textContent = error.message;
        errorBox.classList.remove("hidden");
    }
});

function renderCachedResult() {
    if (!cachedResult) return;
    document.getElementById("profitValue").textContent = Number(cachedResult.total_maximized_field_profit).toLocaleString();
    document.getElementById("calibrationValue").textContent =
        `k=${cachedResult.calibration.k_ndvi}, Nbase=${cachedResult.calibration.n_base}, Ymax=${cachedResult.calibration.y_max}, bn=${cachedResult.calibration.b_n}`;
    const riskBadge = document.getElementById("riskBadge");
    riskBadge.textContent = i18n.translate(`risk.${cachedResult.weather_risk_alert}`);
    riskBadge.className = cachedResult.weather_risk_alert === "PROCEED"
        ? "rounded-full bg-emerald-100 px-3 py-1 text-xs font-black text-emerald-800"
        : "rounded-full bg-red-100 px-3 py-1 text-xs font-black text-red-800";

    const grids = [
        ["grid.ndvi", cachedResult.ndvi_grid],
        ["grid.soil", cachedResult.soil_nitrogen_grid],
        ["grid.fertilizer", cachedResult.optimal_fertilizer_grid],
        ["grid.yield", cachedResult.expected_yield_grid]
    ];
    document.getElementById("gridOutput").innerHTML = grids.map(([labelKey, grid]) => `
        <article class="rounded-xl border border-emerald-100 bg-white p-5 shadow-sm">
            <h3 class="mb-3 text-lg font-black">${i18n.translate(labelKey)}</h3>
            <div class="overflow-auto">
                <table class="w-full border-collapse text-center font-mono text-sm">
                    <tbody>${grid.map((row) => `<tr>${row.map((cell) => `<td class="border border-slate-200 px-3 py-2">${cell}</td>`).join("")}</tr>`).join("")}</tbody>
                </table>
            </div>
        </article>
    `).join("");
}

i18n.init();
