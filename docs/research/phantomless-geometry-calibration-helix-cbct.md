# Summary: Phantomless Geometric Calibration of Helical CBCT

## 1. Initial Situation and Objectives

The aim is to investigate phantomless geometric calibration of a cone-beam CT system (CBCT) with a helical trajectory.

The available raw data consist of a 3D projection dataset with the dimensions:

- Projection angle or acquisition index
- Detector height
- Detector width

The goal is to determine the static geometric detector parameters so that simulated projections match the measured projections as closely as possible. The corrected geometry is then to be used for an iterative reconstruction.

An important distinction: the initial focus is not on estimating periodic or acquisition-dependent detector motions, but on a constant geometric misalignment over the entire scan.

Another key goal is to perform the calibration as directly as possible in projection space, without first having to reconstruct a full 3D volume.

## 2. Basic Idea of the Proposed Method

The calibration is to be based on automatically detected image features in the projections:

- Edges and lines
- Distinctive points and structures
- Where applicable, recognizable features across multiple projections

These features are tracked across different projection angles. Their positions on the detector allow conclusions to be drawn about the underlying geometry.

The central idea is a joint optimization of:

1. static detector geometry,
2. unknown 3D positions of the detected features,
3. deviations between measured and predicted detector positions.

Conceptually, this corresponds to a bundle adjustment optimization, as known from photogrammetry and structure-from-motion.

## 3. Mathematical Formulation

For an unknown 3D feature point \(X_i\) and its measured detector position \(m_{ij}=(u_{ij},v_{ij})\) in projection \(j\), a projection function is defined:

\[ \hat m_{ij}=\Pi(X_i,\beta_j,\theta) \]

where:

- \(X_i\): unknown 3D position of the feature
- \(\beta_j\): known or nominal scan pose of the respective projection
- \(\theta\): static detector geometry to be determined
- \(\Pi\): projection model of the CBCT system

The optimization is:

\[ \min_{\theta,X_i} \sum_{i,j} w_{ij} \left\| m_{ij}-\Pi(X_i,\beta_j,\theta) \right\|^2 + \lambda Q(\theta) \]

The first term minimizes the reprojection error. The second term \(Q(\theta)\) contains physical constraints or regularizations, for example plausible bounds for detector translations and rotations.

### Alternative for Edges

Instead of tracking only individual points, edge information can also be used.

To this end, an edge map \(E_j\) and an associated distance transform \(D_j\) are generated from each projection. The error of a predicted feature can then be assessed via its distance to the nearest edge:

\[ E_{\mathrm{edge}}= \sum_{i,j}w_{ij} D_j\left(\Pi(X_i,\beta_j,\theta)\right)^2 \]

This allows optimization even when no reliable point-wise correspondence between projections is possible.

However, pure edge distances can be ambiguous. A robust method should therefore combine edge orientations, local image features and, where applicable, point correspondences.

### Possible Hybrid Objective Function

\[ E(\theta)= \lambda_1 E_{\mathrm{tracks}} +\lambda_2 E_{\mathrm{edges}} +\lambda_3 E_{\mathrm{DCC}} +\lambda_4 E_{\mathrm{prior}} \]

This could take feature tracks, edges, helical projection consistency and physical prior information into account jointly.

## 4. Geometry Parameters to Be Estimated

The static detector geometry can initially be described by the following parameters:

| Parameter      | Meaning                                 |
| -------------- | --------------------------------------- |
| \(\Delta u\)   | horizontal detector shift               |
| \(\Delta v\)   | vertical detector shift                 |
| \(\rho\)       | rotation within the detector plane      |
| \(\alpha\)     | detector tilt about one axis             |
| \(\gamma\)     | detector tilt about the second axis      |
| \(\Delta n\)   | shift along the detector normal          |

Not all parameters are necessarily independently determinable. For example, detector shifts may be coupled with the object position or the rotation axis. A shift along the detector normal, in turn, may be related to the source-to-detector distance and the magnification.

Recommended procedure:

1. First estimate \(\Delta u,\Delta v,\rho\).
2. Then add the detector tilts \(\alpha,\gamma\).
3. Only then test whether \(\Delta n\) can be reliably identified from the available data.

The nominal source trajectory, the rotation angles, the helical table feed and the other known system parameters should be kept fixed or explicitly regularized wherever possible.

## 5. Particularities of the Helical Trajectory

The helical trajectory is interesting for calibration because the source additionally moves in the axial direction during the rotation.

This can provide additional geometric information and improve the identifiability of certain parameters. However, it must be verified experimentally which parameters can actually be estimated independently.

Of particular relevance here are the so-called data consistency conditions (DCC) for helical CBCT. These describe mathematical consistency conditions between different projections and can be used as additional optimization constraints.

DCC can help find a geometrically plausible solution, but they do not automatically replace the feature-based estimation of the detector pose.

## 6. Proposed Workflow

1. **Define the nominal geometry**
    
   Define the existing system parameters, source trajectory, detector dimensions, pixel size and helical table feed.

2. **Prepare the projection data**
    
   If required, perform dark- and flat-field correction, handle defective pixels and generate suitable projection data. For initial experiments, logarithmized, corrected projections can be used.

3. **Extract features**
    
   Automatically detect edges, distinctive points and lines in each projection.

4. **Link features across projections**
    
   Track recognizable features across multiple angles and determine reliability weights.

5. **Optimize the geometry**
    
   Estimate the static detector parameters and unknown 3D feature positions jointly from the reprojection error.

6. **Validate the result**
    
   Check the reprojection error, geometric plausibility and agreement in projections not used for the optimization.

7. **Perform iterative reconstruction**
    
   Use the estimated geometry for forward projection and iterative reconstruction.

8. **Optional alternating refinement**
    
   If needed, optimize geometry and volume alternately to further improve the agreement between simulated and measured projections.

An important methodological point: if the object and the geometry are optimized simultaneously, they can compensate for each other. Suitable constraints, reference coordinates and physical priors are therefore necessary.

## 7. Relevant Scientific Work

| Paper | Essence and Suitability |
|-------|-------------------------|
| Sawall, Knaup & Kachelrieß (2012) – A robust geometry estimation method for spiral, sequential and circular cone-beam micro-CT | Estimates the geometry from the projected trajectory of a single metal sphere, also for spiral CT. No dedicated calibration phantom, but an artificial marker. The most direct precursor to feature-based helical calibration. |
| Panetta et al. (2008) – An optimization-based method for geometrical calibration in cone-beam CT without dedicated phantoms | Phantomless geometric calibration based on general projection data and an optimization objective. Fundamental reference for phantomless calibration. |
| Lesaint et al. (2017) – Calibration for Circular Cone-Beam CT Based on Consistency Conditions | Uses projection consistency conditions for phantomless calibration with circular trajectories. Methodologically interesting as a basis for additional consistency terms. |
| Mouchet et al. (2023) – Cone-Beam Pair-Wise Data Consistency Conditions in Helical CT | Develops pairwise DCC for helical CT. Particularly relevant for the mathematical description of projection consistency and as a possible regularization. |
| Stayman et al. (2024) – Fully automatic online geometric calibration for non-circular cone-beam CT orbits using fiducials with unknown placement | Estimates geometry and unknown fiducial positions jointly. Relevant for joint optimization of geometry and unknown 3D points, but still requires markers. |
| Phantom-Free Geometric Refinement for Industrial CBCT Using Physical Constraints and a Normalized Low-Rank Projection Prior (2026) | Phantomless refinement using projection features, physical bounds and a low-rank projection prior. A very recent comparative approach. |
| Shim et al. (2026) – Self-Operating Geometry Calibration for Cone-Beam Computed Tomography Using Brute-Force Search | Phantomless estimation of detector shifts and in-plane rotation through multi-stage search and image similarity optimization. |

### Literature Links

- Sawall et al. 2012: https://pubmed.ncbi.nlm.nih.gov/22957606/
- Panetta et al. 2008: https://pubmed.ncbi.nlm.nih.gov/18583729/
- Lesaint et al. 2017: https://ieeexplore.ieee.org/document/7999272/
- Mouchet et al. 2023: https://pubmed.ncbi.nlm.nih.gov/37053055/
- Stayman et al. 2024: https://pmc.ncbi.nlm.nih.gov/articles/PMC11963847/
- Phantom-Free Geometric Refinement 2026: https://pmc.ncbi.nlm.nih.gov/articles/PMC13517192/
- Shim et al. 2026: https://eurekamag.com/research/104/262/104262982.php
- parallelproj FBP example: https://parallelproj.readthedocs.io/en/v1.9.1/auto_examples/05_algorithms/05_run_fbp.html
- ASTRA FDK CUDA: https://github.com/astra-toolbox/astra-toolbox/blob/master/cuda/3d/fdk.cu

## 11. Implementation Details (FDK/Reconstruction)

### Available Libraries

| Library | FDK | FBP | GPU | CT focus |
|------------|-----|-----|-----|----------|
| **parallelproj** | ❌ (2D only) | ✅ (2D) | ✅ CUDA (25-68x) | PET/SPECT |
| **ASTRA** | ✅ (CUDA) | ✅ | ✅ | CBCT |
| **TomoPy** | ✅ | ✅ | ✅ | Synchrotron CT |

### ASTRA FDK Steps (from fdk.cu)

```c++
// 1. PRE-WEIGHTING
float fW = fCentralRayLength * (M_PI / 2.0f) / n_angles;
float weight = fW / fRayLength;  // cos(θ) / r
 
// Parker weighting for short-scan (< 360°)
if (fBeta <= 2.0f*(fCentralFanAngle + fGamma)) {
    weight = sin²(π/4 * β / (fan_angle + γ));
}

// 2. FILTER (FFT-based)
cufftPlan1d(planF, padded_det, CUFFT_R2C, n_angles);
cufftExecR2C(forward FFT);
apply_filter_in_frequency_domain();  // Ram-Lak, Shepp-Logan, etc.
cufftExecC2R(inverse FFT);

// 3. BACKPROJECTION
ConeBP(volume, projections);
```

### Filter Types (ASTRA)

- `ram-lak` (Ramp filter)
- `shepp-logan`
- `cosine`
- `hamming`
- `hann`

### Additional Items for Helical FDK

- Tam-Danielsson windowing
- z-filtering for redundant data

## 12. Implementation Planning

### Phase A: Fundamentals

1. [ ] Load projection data (DICOM, raw)
2. [ ] Define the geometry model (source, detector, angles)
3. [ ] Test forward projection with parallelproj/ASTRA

### Phase B: FDK Implementation

4. [ ] Implement pre-weighting
5. [ ] FFT-based filtering (Ram-Lak)
6. [ ] Back-projection (cone-beam)
7. [ ] Short-scan Parker weighting

### Phase C: Geometry Calibration

8. [ ] Feature extraction (edges, features)
9. [ ] Feature tracking across projections
10. [ ] Bundle adjustment: geometry + 3D points
11. [ ] Optimization with scipy.optimize

### Phase D: Validation

12. [ ] Measure reprojection error
13. [ ] Compare reconstruction with estimated vs. nominal geometry
14. [ ] Optional: iterative refinement
- Mouchet et al. 2023: https://pubmed.ncbi.nlm.nih.gov/37053055/
- Stayman et al. 2024: https://pmc.ncbi.nlm.nih.gov/articles/PMC11963847/
- Phantom-Free Geometric Refinement 2026: https://pmc.ncbi.nlm.nih.gov/articles/PMC13517192/
- Shim et al. 2026: https://eurekamag.com/research/104/262/104262982.php

## 8. Research Approach and Possible Research Gap

The literature shows that phantomless geometry calibration, feature-based geometry estimation and projection consistency have already been investigated.

However, the combination of the following properties appears to be an interesting approach:

- helical CBCT data
- automatically extracted natural edges and feature tracks instead of dedicated metal markers
- static detector pose only as the geometry to be determined
- joint optimization of detector pose and unknown 3D feature points
- no prior full 3D reconstruction
- use of the estimated geometry for iterative reconstruction

The research gap should not be presented as established or entirely novel before a systematic literature review has been performed. In particular, Sawall et al. (2012) are an important precursor, since geometry estimation from a projected feature trajectory is already carried out there.

## 9. Possible Working Title and Research Question

**Working title:**

Feature-Based Phantomless Detector Geometry Calibration for Helical Cone-Beam CT Without Full Volume Reconstruction

**Central research question:**

Can the static detector geometry of a helical CBCT system be reliably estimated solely from automatically extracted edges and feature trajectories in projection space, without first reconstructing a full 3D volume?

**Possible scientific contributions:**

1. Development of an automatic method for extracting and linking natural image features across helical projections.
2. Development of a joint optimization for estimating the static detector pose and the unknown 3D feature positions.
3. Investigation of the identifiability of the individual geometry parameters and comparison with DCC-based and full volume-based calibration methods.

## 10. Main Conclusion

The most promising approach is a projection-based, feature-supported optimization following the principle of bundle adjustment, supplemented by helical DCC and physical constraints.

This could allow the static detector geometry to be estimated without a full volume reconstruction. The central technical and scientific sticking point will be assigning natural features across the projections and demonstrating which static geometry parameters can actually be determined uniquely from these data.
