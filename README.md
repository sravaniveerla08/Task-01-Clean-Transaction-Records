
# Task 01 – Clean Transaction Records
## Data Analyst Internship Project

### 1. Project Overview
This project focuses on cleaning and validating fictional retail transaction records as part of the Data Analyst Internship.

The main objective is to identify duplicate records, invalid dates, missing prices, and improve data quality to prepare a reliable dataset for further analysis.

### 2. Objectives
- Identify and remove exact duplicate records.
- Inspect repeated order IDs.
- Identify invalid transaction dates.
- Detect missing or invalid unit prices.
- Standardize category labels by removing extra spaces.
- Calculate revenue for valid, non-returned transactions.
- Validate the cleaned dataset using test cases.

### 3. Tools and Technologies
- Python
- Pandas
- Microsoft Excel
- GitHub
- CSV files

### 4. Dataset Description
The original dataset contains 525 transaction records and 8 columns.

The columns include:
- order_id
- date
- region
- category
- quantity
- unit_price
- unit_cost
- returned

The supplied data dictionary is included in the data folder.

### 5. Data Cleaning Process

**Step 1: Duplicate Identification**
- Identified 25 exact duplicate records.
- Removed duplicate rows while keeping the first occurrence.
- Repeated order IDs with different content were inspected rather than automatically deleted.

**Step 2: Date Validation**
- Checked transaction dates.
- Identified invalid dates.
- Quarantined records containing invalid dates.

**Step 3: Missing Price Handling**
- Identified records with missing unit prices.
- Quarantined records with missing or invalid prices.

**Step 4: Category Cleaning**
- Removed unnecessary leading and trailing spaces.
- Standardized whitespace in category labels.

**Step 5: Revenue Calculation**

Revenue was calculated using:

Revenue = Quantity × Unit Price

Revenue was calculated only for valid, non-returned transactions.

### 6. Data Cleaning Results

| Description | Records |
|---|---:|
| Original records | 525 |
| Exact duplicates removed | 25 |
| Quarantined records | 17 |
| Accepted clean records | 483 |

Quarantine findings:
- 10 invalid date occurrences.
- 8 missing unit price occurrences.
- 1 record had both issues.

The final reconciliation is:

483 + 25 + 17 = 525

Total calculated revenue for valid, non-returned transactions: 699,180.00

### 7. Validation and Testing

Six validation cases were performed.

1. Normal input dataset.
2. Missing input file.
3. Constraint violation.
4. Empty input file.
5. Header-only input file.
6. Synthetic normal dataset containing planted data-quality issues.

All six validation cases passed.

Expected results and observed results are documented in validation.csv.

### 8. Project Folder Structure

- data/ – Original dataset and data dictionary.
- output/ – Cleaned dataset, duplicate records, quarantined records and quality log.
- validation_evidence/ – Validation inputs and test outputs.
- clean_transactions.py – Data cleaning program.
- run_validation.py – Validation testing program.
- validation.csv – Validation results.
- README.md – Project documentation.

### 9. Assumptions and Limitations
- Only exact duplicate rows were removed.
- Repeated order IDs with different content were retained and flagged.
- Invalid dates and missing or invalid unit prices were quarantined.
- Returned transactions were retained, but revenue was left blank.
- Case variations in category names were reported but not converted to a common case.
- Original input data was preserved without modification.

### 10. Conclusion

This project demonstrates the importance of data cleaning and validation in data analysis.

The original retail transaction dataset was inspected, cleaned, and validated. Duplicate records were removed, invalid records were quarantined, and valid transaction revenue was calculated.

The final cleaned dataset and supporting quality reports provide a clear and reproducible data-cleaning workflow.

**Project Status: Completed**
