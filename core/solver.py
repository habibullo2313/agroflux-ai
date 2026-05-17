import numpy as np
from scipy.optimize import minimize


K_NDVI = 150.0
N_BASE = 15.0
Y_MAX = 45.0
B_N = 0.025
MAX_FERTILIZER = 300.0

CROP_MODELS = {
    "cotton": {
        "name": "Paxta",
        "y_max": 45.0,
        "b_n": 0.025,
        "default_price": 850000,
    },
    "wheat": {
        "name": "G'alla",
        "y_max": 70.0,
        "b_n": 0.020,
        "default_price": 320000,
    },
    "corn": {
        "name": "Makkajo'xori",
        "y_max": 95.0,
        "b_n": 0.018,
        "default_price": 260000,
    },
    "vegetable": {
        "name": "Sabzavot",
        "y_max": 320.0,
        "b_n": 0.014,
        "default_price": 90000,
    },
}


def calculate_ndvi(nir: float, red: float) -> float:
    """
    NDVI = (NIR - Red) / (NIR + Red)
    """
    if (nir + red) == 0:
        return 0.0
    return (nir - red) / (nir + red)


def estimate_soil_nitrogen(nir: float, red: float) -> float:
    """
    Sun'iy yo'ldosh spektrlaridan NDVI va tuproqdagi mavjud azotni hisoblaydi.
    Natija kg/ga birlikda qaytadi.
    """
    ndvi = calculate_ndvi(nir, red)
    soil_nitrogen = (K_NDVI * ndvi) + N_BASE
    return max(0.0, soil_nitrogen)


def estimate_soil_nitrogen_from_ndvi(ndvi: float) -> float:
    """
    Tayyor NDVI raster/nuqta qiymatidan tuproqdagi mavjud azotni hisoblaydi.
    Sentinel-2 yoki dron fayllarida NIR/Red emas, NDVI tayyor bo'lsa shu funksiya ishlatiladi.
    """
    soil_nitrogen = (K_NDVI * ndvi) + N_BASE
    return max(0.0, soil_nitrogen)


def get_crop_model(crop_type: str) -> dict:
    return CROP_MODELS.get(crop_type, CROP_MODELS["cotton"])


def calculate_yield(
    fertilizer_nitrogen: float,
    soil_nitrogen: float,
    crop_type: str = "cotton",
) -> float:
    """
    Mitscherlich-Baule modeli orqali kutilayotgan hosildorlikni hisoblaydi.
    Natija ts/ga birlikda qaytadi.
    """
    crop_model = get_crop_model(crop_type)
    total_nitrogen = soil_nitrogen + fertilizer_nitrogen
    crop_yield = crop_model["y_max"] * (1 - np.exp(-crop_model["b_n"] * total_nitrogen))
    return crop_yield


def optimize_fertilizer(
    nir: float,
    red: float,
    crop_price: float,
    nitrogen_cost: float,
    crop_type: str = "cotton",
) -> dict:
    """
    Sof foydani maksimal qiladigan optimal azotli o'g'it miqdorini topadi.
    """
    ndvi = calculate_ndvi(nir, red)
    soil_nitrogen = estimate_soil_nitrogen(nir, red)
    crop_model = get_crop_model(crop_type)

    def objective_function(fertilizer_amount):
        crop_yield = calculate_yield(fertilizer_amount[0], soil_nitrogen, crop_type)
        profit = (crop_price * crop_yield) - (nitrogen_cost * fertilizer_amount[0])
        return -profit

    bounds = [(0.0, MAX_FERTILIZER)]
    initial_guess = [50.0]

    solution = minimize(
        objective_function,
        initial_guess,
        bounds=bounds,
        method="L-BFGS-B",
    )

    if solution.success:
        optimal_fertilizer = float(solution.x[0])
        final_yield = calculate_yield(optimal_fertilizer, soil_nitrogen, crop_type)
        max_profit = float(-solution.fun)
        no_fertilizer_yield = calculate_yield(0, soil_nitrogen, crop_type)
        no_fertilizer_profit = crop_price * no_fertilizer_yield
        extra_profit = max_profit - no_fertilizer_profit

        return {
            "status": "Muvaffaqiyatli",
            "ndvi": round(ndvi, 4),
            "nir": round(nir, 4),
            "red": round(red, 4),
            "ekin_turi": crop_model["name"],
            "tuproqdagi_azot_kg_ga": round(soil_nitrogen, 2),
            "optimal_sepish_miqdori_kg_ga": round(optimal_fertilizer, 2),
            "kutilayotgan_hosil_ts_ga": round(final_yield, 2),
            "sof_foyda_som_ga": round(max_profit, 2),
            "ogitsiz_hosil_ts_ga": round(no_fertilizer_yield, 2),
            "qoshimcha_foyda_som_ga": round(extra_profit, 2),
            "roi_foiz": round((extra_profit / (nitrogen_cost * optimal_fertilizer) * 100), 2)
            if optimal_fertilizer > 0
            else 0.0,
            "ai_tavsiya": build_recommendation(ndvi, soil_nitrogen, optimal_fertilizer, crop_model["name"]),
            "model": {
                "k_ndvi": K_NDVI,
                "n_base": N_BASE,
                "y_max": crop_model["y_max"],
                "b_n": crop_model["b_n"],
                "max_fertilizer": MAX_FERTILIZER,
            },
        }

    return {
        "status": "Xatolik",
        "message": "Matematik model yechim topa olmadi.",
    }


def optimize_fertilizer_from_ndvi(
    ndvi: float,
    crop_price: float,
    nitrogen_cost: float,
    crop_type: str = "cotton",
) -> dict:
    """
    Sentinel-2/dron NDVI faylidan kelgan tayyor NDVI bo'yicha optimal o'g'itni hisoblaydi.
    """
    soil_nitrogen = estimate_soil_nitrogen_from_ndvi(ndvi)
    crop_model = get_crop_model(crop_type)

    def objective_function(fertilizer_amount):
        crop_yield = calculate_yield(fertilizer_amount[0], soil_nitrogen, crop_type)
        profit = (crop_price * crop_yield) - (nitrogen_cost * fertilizer_amount[0])
        return -profit

    solution = minimize(
        objective_function,
        [50.0],
        bounds=[(0.0, MAX_FERTILIZER)],
        method="L-BFGS-B",
    )

    if solution.success:
        optimal_fertilizer = float(solution.x[0])
        final_yield = calculate_yield(optimal_fertilizer, soil_nitrogen, crop_type)
        max_profit = float(-solution.fun)
        no_fertilizer_yield = calculate_yield(0, soil_nitrogen, crop_type)
        no_fertilizer_profit = crop_price * no_fertilizer_yield
        extra_profit = max_profit - no_fertilizer_profit

        return {
            "status": "Muvaffaqiyatli",
            "ndvi": round(ndvi, 4),
            "ekin_turi": crop_model["name"],
            "tuproqdagi_azot_kg_ga": round(soil_nitrogen, 2),
            "optimal_sepish_miqdori_kg_ga": round(optimal_fertilizer, 2),
            "kutilayotgan_hosil_ts_ga": round(final_yield, 2),
            "sof_foyda_som_ga": round(max_profit, 2),
            "qoshimcha_foyda_som_ga": round(extra_profit, 2),
            "roi_foiz": round((extra_profit / (nitrogen_cost * optimal_fertilizer) * 100), 2)
            if optimal_fertilizer > 0
            else 0.0,
            "ai_tavsiya": build_recommendation(ndvi, soil_nitrogen, optimal_fertilizer, crop_model["name"]),
        }

    return {
        "status": "Xatolik",
        "message": "Matematik model NDVI fayli bo'yicha yechim topa olmadi.",
    }


def build_recommendation(
    ndvi: float,
    soil_nitrogen: float,
    optimal_fertilizer: float,
    crop_name: str,
) -> str:
    if ndvi < 0.4:
        zone = "qizil zona"
        condition = "o'simlik rivojlanishi sust va azot yetishmovchiligi ehtimoli yuqori"
    elif ndvi < 0.65:
        zone = "sariq zona"
        condition = "dala o'rtacha holatda, azot balansini ehtiyotkorlik bilan to'ldirish kerak"
    else:
        zone = "yashil zona"
        condition = "dala nisbatan unumdor, ortiqcha o'g'it xarajatini kamaytirish mumkin"

    return (
        f"{crop_name} bo'yicha bu maydon {zone} sifatida baholandi: {condition}. "
        f"Tuproqdagi mavjud azot taxminan {soil_nitrogen:.2f} kg/ga. "
        f"Iqtisodiy model {optimal_fertilizer:.2f} kg/ga azotli o'g'it sepishni tavsiya qiladi."
    )


if __name__ == "__main__":
    cotton_price = 850000
    nitrogen_price = 12000

    print("--- 1-NUQTA (Azot yetishmaydigan qizil zona) ---")
    red_zone = optimize_fertilizer(
        nir=0.4,
        red=0.2,
        crop_price=cotton_price,
        nitrogen_cost=nitrogen_price,
        crop_type="cotton",
    )
    for key, value in red_zone.items():
        print(f"{key}: {value}")

    print("\n--- 2-NUQTA (Unumdor yashil zona) ---")
    green_zone = optimize_fertilizer(
        nir=0.7,
        red=0.1,
        crop_price=cotton_price,
        nitrogen_cost=nitrogen_price,
        crop_type="cotton",
    )
    for key, value in green_zone.items():
        print(f"{key}: {value}")
