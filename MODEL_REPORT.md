# TRACEGUARD Model Training & Evaluation Report

All metrics below were measured strictly on **held-out test sessions** (`TG-3F35822EA7D1, TG-58D6B1CEFDE8, TG-6369E548C7C9, TG-72E096658403, TG-9685F5895D8C, TG-EC59167A6C62`) that were excluded from feature scaling, base-model training, and out-of-fold fusion calibration.

## 1. Model Comparison (Held-Out Test Set)

| Model | Accuracy | Precision | Recall | F1-Score | ROC-AUC | FPR | FNR | Latency (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mouse BiLSTM (50x7) | 0.9912 | 0.9840 | 0.9880 | 0.9860 | 0.9998 | 0.0073 | 0.0120 | 0.388 |
| Keyboard Random Forest | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.048 |
| Keyboard BiLSTM (Experimental) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.000 |
| Browser+Session Random Forest | 0.9688 | 0.9815 | 0.9298 | 0.9550 | 0.9971 | 0.0097 | 0.0702 | 0.022 |
| Session Isolation Forest | 0.6937 | 0.8636 | 0.1667 | 0.2794 | 0.8693 | 0.0146 | 0.8333 | 0.000 |
| Multimodal Fusion (All Modalities) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.140 |
| Multimodal Fusion (Mouse Only) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0000 | 0.0000 | 0.000 |

## 2. Per-Session Held-Out Test Predictions

| Session ID | True Label | Mouse Prob | Keyboard Prob | Browser Prob | Fused Bot Prob |
|---|---|---:|---:|---:|---:|
| TG-3F35822EA7D1 | BOT | 0.9968 | 0.9959 | 0.9218 | 0.9995 |
| TG-58D6B1CEFDE8 | HUMAN | 0.0357 | 0.0000 | 0.1299 | 0.0007 |
| TG-6369E548C7C9 | HUMAN | 0.0270 | 0.0000 | 0.1539 | 0.0008 |
| TG-72E096658403 | BOT | 0.9893 | 1.0000 | 0.7848 | 0.9989 |
| TG-9685F5895D8C | BOT | 0.9960 | 1.0000 | 0.6544 | 0.9977 |
| TG-EC59167A6C62 | BOT | 0.7301 | 0.9991 | 0.7807 | 0.9925 |

## 3. Auxiliary Human Benchmarks (Zero Bot Mixing)

- **balabit_rdp_human_benchmark**: evaluated `600` human windows; mean bot probability = `0.6937`, human pass rate (<0.5) = `0.2433` (9 Hz RDP administrative sessions vs 60 Hz browser training distribution).
- **cmu_keystroke_human_benchmark**: evaluated `500` human windows; mean bot probability = `0.0849`, human pass rate (<0.5) = `1.0000` (Fixed password '.tie5Roanl' (11 chars) typed by 51 human subjects).

## 4. Generated Evaluation Plots

- `documentation/plots/mouse_training_history.png`
- `documentation/plots/confusion_matrices.png`
- `documentation/plots/roc_curves.png`
- `documentation/plots/feature_importance.png`
