import os
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize


@dataclass(frozen=True)
class SoilCalibration:
    k_ndvi: float
    n_base: float


@dataclass(frozen=True)
class CropCalibration:
    y_max: float
    b_n: float


class AgroFluxSpatialEngine:
    """
    Spatial matrix optimizer for AgroFlux AI.
    All UI labels are localized in the frontend; backend returns stable numeric and status keys.
    """

    MAX_FERTILIZER = 300.0

    SOIL_MODELS = {
        "clay": SoilCalibration(k_ndvi=135.0, n_base=22.0),
        "sandy": SoilCalibration(k_ndvi=165.0, n_base=10.0),
        "loamy": SoilCalibration(k_ndvi=150.0, n_base=15.0),
        "loam": SoilCalibration(k_ndvi=150.0, n_base=15.0),
        "silt": SoilCalibration(k_ndvi=142.0, n_base=18.0),
    }

    CROP_MODELS = {
        "cotton": CropCalibration(y_max=45.0, b_n=0.025),
        "cotton_bukhara_102": CropCalibration(y_max=48.0, b_n=0.026),
        "cotton_sultan": CropCalibration(y_max=46.0, b_n=0.024),
        "wheat": CropCalibration(y_max=70.0, b_n=0.020),
        "wheat_krasnodar_99": CropCalibration(y_max=76.0, b_n=0.021),
        "corn": CropCalibration(y_max=95.0, b_n=0.018),
        "vegetable": CropCalibration(y_max=320.0, b_n=0.014),
    }

    def enhance_satellite_data(self, nir_matrix: np.ndarray, red_matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """
        Simulated AI Computer Vision layer.
        It marks clouds/shadows/dust anomalies and interpolates them with neighborhood statistics.
        """
        nir = nir_matrix.astype(float).copy()
        red = red_matrix.astype(float).copy()

        invalid = (
            ~np.isfinite(nir)
            | ~np.isfinite(red)
            | (nir < 0)
            | (red < 0)
            | (nir > 1.2)
            | (red > 1.2)
        )
        cloud_like = (nir > 0.92) & (red > 0.82)
        shadow_like = (nir < 0.04) & (red < 0.04)
        anomaly_mask = invalid | cloud_like | shadow_like

        nir[anomaly_mask] = np.nan
        red[anomaly_mask] = np.nan

        return self._interpolate_missing(nir), self._interpolate_missing(red)

    def calibrate_soil_model(self, soil_type: str) -> SoilCalibration:
        """
        Simulates ML regression calibration using historical soil test archives.
        """
        return self.SOIL_MODELS.get(soil_type.lower(), self.SOIL_MODELS["loamy"])

    def calibrate_crop_model(self, crop_variety: str) -> CropCalibration:
        """
        Simulates ML regression calibration using historical yield archive by crop variety.
        """
        return self.CROP_MODELS.get(crop_variety.lower(), self.CROP_MODELS.get(crop_variety.split("_")[0], self.CROP_MODELS["cotton"]))

    def calculate_ndvi_grid(self, nir: np.ndarray, red: np.ndarray) -> np.ndarray:
        denominator = nir + red
        return np.divide(nir - red, denominator, out=np.zeros_like(nir), where=denominator != 0)

    def estimate_soil_nitrogen_grid(self, ndvi: np.ndarray, calibration: SoilCalibration) -> np.ndarray:
        return np.maximum((calibration.k_ndvi * ndvi) + calibration.n_base, 0.0)

    def calculate_yield_grid(self, fertilizer: np.ndarray, soil_n: np.ndarray, calibration: CropCalibration) -> np.ndarray:
        return calibration.y_max * (1 - np.exp(-calibration.b_n * (soil_n + fertilizer)))

    def optimize_grid(
        self,
        soil_n_grid: np.ndarray,
        crop_calibration: CropCalibration,
        p_crop: float,
        c_n: float,
        c_fixed: float = 0.0,
    ) -> tuple[np.ndarray, np.ndarray, float]:
        fertilizer_grid = np.zeros_like(soil_n_grid)
        yield_grid = np.zeros_like(soil_n_grid)
        total_profit = 0.0

        for index in np.ndindex(soil_n_grid.shape):
            soil_n = float(soil_n_grid[index])

            def objective(x):
                fertilizer = float(x[0])
                expected_yield = crop_calibration.y_max * (1 - np.exp(-crop_calibration.b_n * (soil_n + fertilizer)))
                profit = (p_crop * expected_yield) - (c_n * fertilizer) - c_fixed
                return -profit

            solution = minimize(
                objective,
                [50.0],
                bounds=[(0.0, self.MAX_FERTILIZER)],
                method="L-BFGS-B",
            )
            optimal_fertilizer = float(solution.x[0]) if solution.success else 0.0
            expected_yield = crop_calibration.y_max * (
                1 - np.exp(-crop_calibration.b_n * (soil_n + optimal_fertilizer))
            )
            profit = (p_crop * expected_yield) - (c_n * optimal_fertilizer) - c_fixed

            fertilizer_grid[index] = optimal_fertilizer
            yield_grid[index] = expected_yield
            total_profit += profit

        return fertilizer_grid, yield_grid, float(total_profit)

    def predict_weather_risk(self) -> bool:
        """
        Simulated LSTM/Transformer weather-risk check.
        Set AGROFLUX_HEAVY_RAIN=1 to force HOLD in demos.
        """
        if os.getenv("AGROFLUX_HEAVY_RAIN", "0") == "1":
            return True
        forecast_precipitation_mm = np.array([4.0, 9.0, 12.0])
        return bool(np.max(forecast_precipitation_mm) > 25.0)

    def spatial_optimize(
        self,
        nir_band: list[list[float]],
        red_band: list[list[float]],
        soil_type: str,
        crop_variety: str,
        p_crop: float,
        c_n: float,
        c_fixed: float = 0.0,
    ) -> dict:
        nir = np.array(nir_band, dtype=float)
        red = np.array(red_band, dtype=float)
        if nir.shape != red.shape or len(nir.shape) != 2:
            raise ValueError("NIR and Red bands must be 2D matrices with the same shape.")

        clean_nir, clean_red = self.enhance_satellite_data(nir, red)
        soil_calibration = self.calibrate_soil_model(soil_type)
        crop_calibration = self.calibrate_crop_model(crop_variety)

        ndvi_grid = self.calculate_ndvi_grid(clean_nir, clean_red)
        soil_n_grid = self.estimate_soil_nitrogen_grid(ndvi_grid, soil_calibration)
        fertilizer_grid, expected_yield_grid, total_profit = self.optimize_grid(
            soil_n_grid=soil_n_grid,
            crop_calibration=crop_calibration,
            p_crop=p_crop,
            c_n=c_n,
            c_fixed=c_fixed,
        )
        weather_hold = self.predict_weather_risk()

        return {
            "ndvi_grid": self._round_grid(ndvi_grid),
            "soil_nitrogen_grid": self._round_grid(soil_n_grid),
            "optimal_fertilizer_grid": self._round_grid(fertilizer_grid),
            "expected_yield_grid": self._round_grid(expected_yield_grid),
            "total_maximized_field_profit": round(total_profit, 2),
            "weather_risk_alert": "HOLD_HEAVY_RAIN_PREDICTED" if weather_hold else "PROCEED",
            "calibration": {
                "k_ndvi": soil_calibration.k_ndvi,
                "n_base": soil_calibration.n_base,
                "y_max": crop_calibration.y_max,
                "b_n": crop_calibration.b_n,
            },
        }

    def _interpolate_missing(self, matrix: np.ndarray) -> np.ndarray:
        if not np.isnan(matrix).any():
            return matrix
        fallback = float(np.nanmean(matrix)) if np.isfinite(np.nanmean(matrix)) else 0.0
        filled = matrix.copy()
        rows, cols = filled.shape
        for row, col in zip(*np.where(np.isnan(filled))):
            neighbors = []
            for r in range(max(0, row - 1), min(rows, row + 2)):
                for c in range(max(0, col - 1), min(cols, col + 2)):
                    if np.isfinite(filled[r, c]):
                        neighbors.append(float(filled[r, c]))
            filled[row, col] = float(np.mean(neighbors)) if neighbors else fallback
        return filled

    def _round_grid(self, grid: np.ndarray) -> list[list[float]]:
        return np.round(grid.astype(float), 4).tolist()
