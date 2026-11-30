# Data Documentation

## AAPM Low-Dose CT Challenge 2016

This project is designed for use with data from the **AAPM Low-Dose CT 
Challenge 2016**. The challenge data are **NOT** distributed with 
this repository.

### Registration and Data Access

1. Visit the challenge website: https://www.aapm.org/grandchallenge/lowdosect/
2. Register for an account
3. Accept the terms of use (Data Use Agreement)
4. Download the data

### Required Citations

If you use the AAPM data in your research, please cite:

> The AAPM TG-201 supplementary data on low-dose CT
> 
> "Low-dose CT: The phantom database testing a proton therapy treatment planning system"
> - AAPM Task Group 201

Please also observe the official citation guidelines on the challenge website.

### No Redistribution of Data

**IMPORTANT:** This repository contains **NO** patient data. The 
AAPM data may not be redistributed under the Data Use Agreement.

This project offers instead:
- A synthetic demo phantom for tests
- Tools for loading your own (licensed) DICOM data
- Support for AAPM data you have downloaded yourself

### Your Own DICOM Data

You can use your own DICOM data:
1. Load a DICOM series into the app
2. The app expects DICOM files with valid HU values (RescaleSlope/Intercept)

### Other Datasets

The project works with **any** CT dataset that has the following structure:

**DICOM:**
- Valid HU values (RescaleSlope/Intercept)
- CT images (not other modalities)
- Supported extensions: `.dcm`, `.ima`, `.dicom`

**NumPy:**
- Shape: `(z, y, x)` (Slice-First)
- dtype: `int16`

**Supported challenge datasets:**
- AAPM Low-Dose CT Challenge 2016
- LIDC-IDRI
- NSCLC-Radiomics
- Your own DICOM series

The project distributes no data — users load their own.
