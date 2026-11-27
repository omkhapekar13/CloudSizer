# Cloud Server Recommendation System - Model Evaluation Report

## Target: CPU Utilization / Response

- **Selected Algorithm**: `ExtraTrees`
- **Training Samples**: 24519
- **Test Samples**: 2450
- **Classes**: `['High', 'Low', 'Medium', 'Very Low']`

### Candidate Algorithm Comparison

| Algorithm | Accuracy | Precision (Macro) | Recall (Macro) | Macro F1 | Weighted F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `RandomForest` | 0.9661 | 0.8664 | 0.7605 | 0.8080 | 0.9645 |
| `ExtraTrees` **(Selected)** | 0.9653 | 0.7921 | 0.7097 | 0.7471 | 0.9639 |
| `GradientBoosting` | 0.9624 | 0.7812 | 0.5523 | 0.5849 | 0.9603 |
| `DecisionTree` | 0.9465 | 0.7310 | 0.6503 | 0.6844 | 0.9464 |
| `KNN` | 0.9612 | 0.9187 | 0.6778 | 0.7348 | 0.9596 |
| `LogisticRegression` | 0.9486 | 0.6452 | 0.5352 | 0.5805 | 0.9429 |
| `NaiveBayes` | 0.5604 | 0.2872 | 0.5492 | 0.2427 | 0.6718 |

### Confusion Matrix for Best Model (`ExtraTrees`)

| Predicted -> | High | Low | Medium | Very Low |
| :--- | :---: | :---: | :---: | :---: |
| **Actual High** | 6 | 1 | 0 | 0 |
| **Actual Low** | 0 | 99 | 1 | 50 |
| **Actual Medium** | 0 | 6 | 3 | 0 |
| **Actual Very Low** | 0 | 24 | 3 | 2257 |

---

## Target: MEMORY Utilization / Response

- **Selected Algorithm**: `KNN`
- **Training Samples**: 24489
- **Test Samples**: 2450
- **Classes**: `['High', 'Low', 'Medium', 'Very Low']`

### Candidate Algorithm Comparison

| Algorithm | Accuracy | Precision (Macro) | Recall (Macro) | Macro F1 | Weighted F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `RandomForest` | 0.9796 | 0.9267 | 0.8743 | 0.8969 | 0.9790 |
| `ExtraTrees` | 0.9804 | 0.9266 | 0.8762 | 0.8979 | 0.9799 |
| `GradientBoosting` | 0.9816 | 0.9327 | 0.8536 | 0.8844 | 0.9806 |
| `DecisionTree` | 0.9690 | 0.8459 | 0.8593 | 0.8523 | 0.9693 |
| `KNN` **(Selected)** | 0.9788 | 0.9371 | 0.8510 | 0.8831 | 0.9778 |
| `LogisticRegression` | 0.9098 | 0.7518 | 0.6320 | 0.6480 | 0.9024 |
| `NaiveBayes` | 0.8776 | 0.5469 | 0.5297 | 0.5086 | 0.8317 |

### Confusion Matrix for Best Model (`KNN`)

| Predicted -> | High | Low | Medium | Very Low |
| :--- | :---: | :---: | :---: | :---: |
| **Actual High** | 1184 | 0 | 2 | 0 |
| **Actual Low** | 1 | 239 | 1 | 19 |
| **Actual Medium** | 13 | 3 | 16 | 0 |
| **Actual Very Low** | 0 | 13 | 0 | 959 |

---

## Target: RESPONSE Utilization / Response

- **Selected Algorithm**: `RandomForest`
- **Training Samples**: 24519
- **Test Samples**: 2450
- **Classes**: `['High', 'Low', 'Very Low']`

### Candidate Algorithm Comparison

| Algorithm | Accuracy | Precision (Macro) | Recall (Macro) | Macro F1 | Weighted F1 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `RandomForest` **(Selected)** | 0.9669 | 0.8630 | 0.7561 | 0.8028 | 0.9654 |
| `ExtraTrees` | 0.9653 | 0.8436 | 0.7720 | 0.8048 | 0.9638 |
| `GradientBoosting` | 0.9637 | 0.8300 | 0.7445 | 0.7829 | 0.9619 |
| `DecisionTree` | 0.9527 | 0.7914 | 0.7261 | 0.7558 | 0.9514 |
| `KNN` | 0.9629 | 0.8995 | 0.7091 | 0.7757 | 0.9613 |
| `LogisticRegression` | 0.9494 | 0.8616 | 0.6027 | 0.6801 | 0.9446 |
| `NaiveBayes` | 0.5743 | 0.6713 | 0.6802 | 0.5232 | 0.6773 |

### Confusion Matrix for Best Model (`RandomForest`)

| Predicted -> | High | Low | Very Low |
| :--- | :---: | :---: | :---: |
| **Actual High** | 2261 | 22 | 1 |
| **Actual Low** | 51 | 98 | 1 |
| **Actual Very Low** | 0 | 6 | 10 |

---
