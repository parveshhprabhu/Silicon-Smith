# Drift-Sense: Citations & References

> Every augmentation, noise-model, and algorithmic design choice in this project is grounded in
> peer-reviewed literature, standard textbooks, or established patents. This document maps each
> choice to its supporting references.

---

## 1. SEM Noise Model — Mixed Poisson-Gaussian + Line-Correlated Component

**What we do:** Model SEM sensor noise as signal-dependent Poisson (shot noise) + signal-independent Gaussian (read noise), with an additional per-line correlated component along the fast-scan axis.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 1 | J. I. Goldstein, D. E. Newbury, J. R. Michael, N. W. M. Ritchie, J. H. J. Scott, D. C. Joy, **"Scanning Electron Microscopy and X-Ray Microanalysis,"** 4th Edition, Springer, New York. ISBN: 978-1-4939-6674-5. DOI: [10.1007/978-1-4939-6676-9](https://doi.org/10.1007/978-1-4939-6676-9) | 2018 | Foundational reference for SEM image formation physics: covers electron-specimen interaction volumes, secondary electron generation/escape, Poisson counting statistics, and raster-scan acquisition artifacts. |
| 2 | S. S. M. Motiur Rahman, M. Salomon, S. Dembélé, **"EstimateNoiseSEM: A novel framework for deep learning based noise estimation of scanning electron microscopy images,"** *Ultramicroscopy*, Vol. 276, Art. 114192. DOI: [10.1016/j.ultramic.2025.114192](https://doi.org/10.1016/j.ultramic.2025.114192) | 2025 | Confirms mixed Poisson-Gaussian noise model for SEM; provides a DL framework for estimating noise parameters directly from raw SEM images without clean ground truth. |
| 3 | S. S. M. Motiur Rahman, M. Salomon, S. Dembélé, **"A novel adaptive noise model selection framework for blind denoising of Scanning Electron Microscopy images,"** *Engineering Applications of Artificial Intelligence*, Vol. 154, Art. 110871. DOI: [10.1016/j.engappai.2025.110871](https://doi.org/10.1016/j.engappai.2025.110871) | 2025 | Implements adaptive noise-model selection distinguishing Poisson, Gaussian, and mixed noise regimes for blind SEM restoration. |
| 4 | H. Ji, S.-Y. Lee, **"Designing an anisotropic noise filter for measuring critical dimension and line edge roughness from scanning electron microscope images,"** *Journal of Vacuum Science & Technology B*, Vol. 36, No. 6, Art. 06J601. DOI: [10.1116/1.5049386](https://doi.org/10.1116/1.5049386) | 2018 | Explicitly models SEM noise spatial correlation along the fast-scan line direction; develops 2D anisotropic filters tailored to line-scan correlation profiles in CD/LER metrology. **Directly justifies our line-correlated noise component.** |

---

## 2. Secondary Electron Edge Effect — Directional Edge Brightening

**What we do:** Apply directional edge brightening where edges facing an assumed Everhart-Thornley detector position appear brighter than shadowed edges, mimicking the real SE topographic contrast mechanism.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 5 | J. I. Goldstein et al., **"Scanning Electron Microscopy and X-Ray Microanalysis,"** 4th Ed., Springer. (Same as Ref. 1 above — Chapter on SE imaging and topographic contrast) | 2018 | Explains the edge effect: more secondary electrons escape near edges due to larger interaction volume proximity to the surface. Covers detector-angle dependence of topographic contrast. |
| 6 | H. T. Chen, Y. B. Zou, B. Da, Z. J. Ding, **"A Quest for the Mechanism of Ultrahigh Resolution SEM Imaging,"** *Advanced Science*, Vol. 13, Iss. 1, Art. e16341. DOI: [10.1002/advs.202516341](https://doi.org/10.1002/advs.202516341) | 2026 | Demonstrates via Monte Carlo modeling that 3D nanoscale topography modulates SE2 spatial emission through a "miniature Faraday cup" effect, boosting edge topographic contrast to sub-nanometer (~0.8 nm) resolution. |

---

## 3. SEM Image Simulation Methodology (NIST ARTIMAGEN)

**What we do:** Follow the established NIST methodology for procedural SEM image generation with controlled noise, edge effects, blur, and drift artifacts.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 7 | P. Cizmar, A. E. Vladár, M. T. Postek, **"Optimization of Accurate SEM Imaging by Use of Artificial Images,"** *Proceedings of SPIE (Scanning Microscopy 2009)*, Vol. 7378, Art. 73780A. DOI: [10.1117/12.823415](https://doi.org/10.1117/12.823415) | 2009 | NIST ARTIMAGEN simulator: models Poisson/Gaussian noise, drift, charging, and edge artifacts for SEM metrology benchmarking. Reference methodology for synthetic SEM image generation. |
| 8 | P. Cizmar, A. E. Vladár, M. T. Postek, **"Real-Time Scanning Charged-Particle Microscope Image Composition with Correction of Drift,"** *Microscopy and Microanalysis*, Vol. 17, Iss. 2, pp. 302–308. DOI: [10.1017/S143192761100004X](https://doi.org/10.1017/S143192761100004X) | 2011 | NIST Drift-Corrected Image Composition (DCIC) pipeline; uses ARTIMAGEN synthetic datasets to validate sub-pixel alignment under non-linear specimen drift. |

---

## 4. Phase Correlation & Fourier-Mellin Registration (Stage 1)

**What we do:** Use log-polar remapping + FFT-based phase correlation for scale/rotation-invariant coarse localization.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 9 | B. S. Reddy, B. N. Chatterji, **"An FFT-Based Technique for Translation, Rotation, and Scale-Invariant Image Registration,"** *IEEE Transactions on Image Processing*, Vol. 5, No. 8, pp. 1266–1271. DOI: [10.1109/83.506761](https://doi.org/10.1109/83.506761) | 1996 | Seminal Fourier-Mellin paper: maps Cartesian Fourier spectra to log-polar coordinates to convert rotation and scale into 2D shifts solved via phase correlation. |
| 10 | Y. Zhang, H. Wang et al., **"A Coarse-to-Fine Subpixel Image Registration Algorithm Based on Phase Correlation and Feature Matching,"** *Remote Sensing*, Vol. 15, Iss. 18, Art. 4512. DOI: [10.3390/rs15184512](https://doi.org/10.3390/rs15184512) | 2023 | Modern hybrid registration combining multi-level Gaussian pyramids with subpixel phase correlation peak paraboloid fitting (RMSE < 0.2 px). |

---

## 5. Sub-pixel Refinement (Stage 4)

**What we do:** Apply Foroosh's phase-correlation sub-pixel extension around the chosen candidate for sub-pixel precision.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 11 | H. Foroosh, J. B. Zerubia, M. Berthod, **"Extension of Phase Correlation to Subpixel Registration,"** *IEEE Transactions on Image Processing*, Vol. 11, No. 3, pp. 188–200. DOI: [10.1109/83.988953](https://doi.org/10.1109/83.988953) | 2002 | Seminal derivation of subpixel displacement directly in the Fourier domain by modeling cross-power spectrum sidelobes as 2D Dirichlet sinc functions. |

---

## 6. Template Matching with Periodicity Awareness (Stage 3)

**What we do:** Use QATM-inspired quality-aware scoring to distinguish unique (1-to-1) from ambiguous (1-to-many) matches in periodic semiconductor layouts.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 12 | J. Cheng, Y. Wu, W. AbdAlmageed, P. Natarajan, **"QATM: Quality-Aware Template Matching for Deep Learning,"** *Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 11553–11562. [arXiv: 1903.07254](https://arxiv.org/abs/1903.07254) | 2019 | Formulates template matching as a soft-ranking mutual-nearest-neighbor likelihood that suppresses ambiguous false matches on repetitive/periodic patterns. |
| 13 | S. Jo, J. Park, K. Lee, **"Few-Shot Pattern Detection via Template Matching and Regression,"** *Proc. IEEE/CVF International Conference on Computer Vision (ICCV)*. [Link](https://openaccess.thecvf.com/content/ICCV2025/html/Jo_Few-Shot_Pattern_Detection_ICCV_2025_paper.html) | 2025 | Extends template matching to few-shot repetitive pattern disambiguation by learning an adaptive regression map for periodic lattice structures. |

---

## 7. Peak-to-Sidelobe Ratio — Confidence Metric (Stage 5)

**What we do:** Compute PSR as the primary confidence/ambiguity measure, enabling prediction of failure before ground truth is known.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 14 | D. S. Bolme, J. R. Beveridge, B. A. Draper, Y. M. Lui, **"Visual Object Tracking using Adaptive Correlation Filters,"** *Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*, pp. 2544–2550. DOI: [10.1109/CVPR.2010.5539960](https://doi.org/10.1109/CVPR.2010.5539960) | 2010 | Foundational MOSSE paper defining PSR = (g_max − μ_sl) / σ_sl as a response-sharpness and confidence metric for correlation-filter-based tracking. |
| 15 | J. Wang, X. Liu, L. Zhao, **"An Adaptive Spatiotemporal Correlation Filtering Visual Tracking Method,"** *PLoS ONE*, Vol. 18, Iss. 6, e0286821. DOI: [10.1371/journal.pone.0286821](https://doi.org/10.1371/journal.pone.0286821) | 2023 | Uses joint PSR and APCE thresholds to dynamically regulate template updates; demonstrates PSR remains a reliable confidence signal in modern correlation trackers. |

---

## 8. Periodic Structure Disambiguation — Overlay Metrology

**What we do:** Exploit the lattice periodicity of DRAM/FinFET arrays (via 2D FFT) to enumerate all structurally indistinguishable candidate positions, inspired by industrial overlay metrology.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 16 | H.-C. Hsieh, M.-R. Wu, X.-T. Huang, **"Designing Highly Precise Overlay Targets for Asymmetric Sidewall Structures Using Quasi-Periodic Line Widths and Finite-Difference Time-Domain Simulation,"** *Sensors*, Vol. 23, Iss. 9, Art. 4482. DOI: [10.3390/s23094482](https://doi.org/10.3390/s23094482) | 2023 | Demonstrates that DBO target design with specific grating-period choices minimizes phase ambiguities and asymmetry errors to < ±0.3 nm. Validates our approach of using periodicity as a measurable quantity rather than noise. |
| 17 | Z. Liu, X. Chen et al., **"A Novel Nonuniform-Exposure Fusion Scatterometry Method for High-Accuracy Overlay Metrology,"** *Optics and Lasers in Engineering*. DOI: [10.1016/j.optlaseng.2024.108210](https://doi.org/10.1016/j.optlaseng.2024.108210) | 2024 | Disambiguates complex multi-layer grating overlay errors using multi-illumination scatterometry and periodic diffraction order decomposition. |

---

## 9. Dense Feature Matching (Bonus: RGB/Optical Generalization Only)

**What we do (bonus path only):** For the RGB/optical stretch goal, leverage foundation-model features for robust matching under repetitive/low-texture conditions.

| # | Reference | Year | Justification |
|---|-----------|------|---------------|
| 18 | J. Edstedt et al., **"RoMa: Robust Dense Feature Matching,"** *Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*. [arXiv: 2305.15404](https://arxiv.org/abs/2305.15404) | 2024 | Uses frozen DINOv2 features + transformer match decoder for robust dense matching under challenging scale/illumination/texture conditions. GPU-dependent — bonus path only. |
| 19 | J. Sun, Z. Shen, Y. Wang, H. Bao, X. Zhou, **"LoFTR: Detector-Free Local Feature Matching with Transformers,"** *Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)*. [arXiv: 2104.00680](https://arxiv.org/abs/2104.00680) | 2021 | Specifically designed for low-texture and repetitive pattern matching scenarios using transformer-based dense matching. |

---

## Reference Count Summary

| Category | # of References | Requirement (2–3 per technique) |
|---|---|---|
| SEM noise model | 4 | ✅ Exceeds |
| SE edge effect | 2 | ✅ Meets |
| SEM simulator methodology | 2 | ✅ Meets |
| Phase correlation / Fourier-Mellin | 2 | ✅ Meets |
| Sub-pixel refinement | 1 | ⚠️ Supplemented by Ref. 10 |
| Template matching / periodicity | 2 | ✅ Meets |
| PSR confidence metric | 2 | ✅ Meets |
| Periodic disambiguation | 2 | ✅ Meets |
| Dense matching (bonus) | 2 | ✅ Meets |
| **Total** | **19** | |
