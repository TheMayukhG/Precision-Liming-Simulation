# Soil pH, Nitrogen Response, and Liming Model — Five-Year Simulation Framework

This repository contains an empirical model designed to simulate soil acidification dynamics, nitrogen response under varying pH conditions, and the impact of different liming strategies over a five-year agricultural cycle. The model is calibrated for specific crops and soils using field trial data and aims to provide actionable recommendations for fertilizer and lime application.

## Features

- Simulates annual changes in soil pH based on rainfall, urea application, and liming.
- Models crop yield response as a function of nitrogen availability and soil pH.
- Evaluates three liming strategies: furrow (targeted), broadcast (full-field), and random (blind).
- Computes net profit for each scenario, enabling optimization under economic constraints.
- Includes graphical interface using Dear PyGui for interactive visualization.

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Steps

1. Clone the repository:

```bash
git clone https://github.com/yourusername/soil-ph-liming-model.git
cd soil-ph-liming-model
```

2. Install required dependencies from `requirements.txt`:

```bash
pip install -r requirements.txt
```

3. Ensure you have Dear PyGui installed (required for UI):

```bash
pip install dearpygui
```

4. Optional: If using a specific plotting backend, ensure matplotlib is available.

### Running the Model

1. Set environment variables if needed (e.g., path to local soil-test data).

2. Run the main script:

```bash
python main.py
```

This will launch the graphical interface with default parameters. You can also run simulations programmatically using `run_simulation()` from the model module.

## Model Structure

The core simulation is implemented in the function `run_simulation(start_ph, urea_kg, rain_mm, soil_key, crop_key, lime_mode="furrow", soc_pct=0.6)`:

- **Inputs**:
  - Initial soil pH (`start_ph`)
  - Urea application rate (kg/acre)
  - Annual rainfall (mm)
  - Soil type key (e.g., "Red/Lateritic Sandy Loam")
  - Crop type key (e.g., "Rice", "Wheat")
  - Liming mode: “furrow”, “broadcast”, “random”, or “none”
  - Soil organic carbon percentage (`soc_pct`)

- **Outputs**:
  - Annual pH trajectory
  - Net profit over five years
  - Average yield per year

The model uses empirical constants derived from field trials and soil-test data. These are stored in the `CROPS` and `SOILS` dictionaries, which map crop types to optimal pH, nitrogen response parameters, and economic values, and soil types to buffering capacity, leaching coefficients, and native base saturation.

## Optimization Module

The function `advise_optimal(...)` computes an optimization curve across urea application rates (0–250 kg/acre) for a given scenario. It returns the optimal combination of urea dose and liming strategy that maximizes profit under user-defined goals:

- “Maximum net return”
- “Minimum input for 90% yield”
- “Minimum input for 85% yield”

The optimization curve is returned as a dictionary with keys: `"u"` (urea rates), `"profit_k"` (normalized profit), `"unlimed_profit_k"` (profit without liming), and `"yields"`.

## UI Components

The graphical interface, built using Dear PyGui, includes:

- Input controls for soil pH, rainfall, crop type, soil type, urea rate, and liming mode.
- Plots showing profit vs. urea application, yield vs. urea, and pH trajectory over time.
- Toggle between “Five-year simulation” and “Optimization curve” views.
- Real-time updates triggered by user input via `update_ui()`.

## Calibration

All constants in the model are empirical. They should be calibrated against local soil-test data and field trials before use as prescriptions. The calibration process involves adjusting parameters such as:

- Lime neutralization efficiency (`beta_eff`)
- Soil buffering capacity
- Crop yield response to pH and nitrogen

Calibration is performed by comparing simulated outputs with observed yields, profits, or pH trajectories from experimental plots.

## Usage Example (Programmatic)

```python
from model import run_simulation

# Simulate for Rice on Alluvial Loam with 50 kg urea, 1200 mm rain, furrow liming
result = run_simulation(start_ph=5.8, urea_kg=50, rain_mm=1200, soil_key="Alluvial Loam (1100)", crop_key="Rice (opt pH 6.0, ₹32k/ac)", lime_mode="furrow", soc_pct=0.6)

print("Net Profit:", result["net_profit"])
print("Final pH:", result["final_ph"])
```

## Dependencies

- `math`
- `random`
- `dearpygui` (for UI)
- `matplotlib` (optional, for plotting backend)
- `numpy` (optional, for numerical operations)

## License

MIT License — see `LICENSE.md`.

---

This model is designed to be transparent and adaptable. It can be extended with additional crops, soils, or liming methods by updating the `CROPS`, `SOILS`, and `LIME_MODES` dictionaries.

For questions or contributions, please open an issue on GitHub.
