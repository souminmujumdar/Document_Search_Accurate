# COMPREHENSIVE TEST PLAN
## PDF Search System Testing Using Spare-Parts-Catalogue-of-1026e.pdf

---

## 📋 TEST OVERVIEW

**Test Document:** Spare-Parts-Catalogue-of-1026e.pdf (101 pages)
**Document Type:** Technical spare parts catalogue with mixed content (digital text + technical diagrams)
**Test Objective:** Validate both digital text extraction AND OCR capabilities
**Expected Content:** Part numbers, component names, specifications, assembly diagrams

---

## 🎯 CRITICAL TEST CATEGORIES

### CATEGORY 1: PART NUMBER SEARCHES (Highest Priority)
**Purpose:** Validate exact matching of alphanumeric codes

#### Test Set 1.1: Simple Part Numbers
```bash
# Test exact part numbers from different pages
15261036AA    # Page 9 - CRANKCASE ASSY
15262001AA    # Page 11 - TIMING COVER
15263001AA    # Page 13 - CYLINDER HEAD ASSY
31N0701090    # Page 9 - MHIL Part No.
31A1110103    # Page 11 - MHIL Part No.
MD008762      # Page 11 - OIL SEAL
F501412000    # Page 9 - CAP SEALING
MM43330601    # Page 13 - RETAINER VALVE STEM
K6516441      # Page 13 - THERMOSTAT
482622000     # Page 9 - CAP SEALING
```

**Expected Results:**
- ✅ Exact page number match
- ✅ Context showing part name
- ✅ Related MHIL part number if present

#### Test Set 1.2: Part Numbers with Hyphens/Special Characters
```bash
31A04-11024      # Page 17 - ROCKER ASSY (has hyphen)
31B30-00040      # Page 29 - COVER ASSY INLET
F2325-08000      # Page 17 - NUT JAM
30A63-00101      # Page 25 - GASKET TIE ROD
```

#### Test Set 1.3: Part Number Prefixes (Common Searches)
```bash
15261      # Should find all 15261xxx parts
31N        # Should find all 31Nxxxx parts
T21        # Should find all T21xxxx parts (standard parts)
MD         # Should find all MDxxxxxx parts
MM         # Should find all MMxxxxxx parts
F501       # Should find F501xxx parts
```

---

### CATEGORY 2: COMPONENT NAME SEARCHES

#### Test Set 2.1: Common Single-Word Components
```bash
GASKET         # Appears ~100+ times across document
BEARING        # Appears ~50+ times
BOLT           # Appears ~200+ times
WASHER         # Appears ~150+ times
SEAL           # Appears ~30+ times
SPRING         # Appears ~50+ times
VALVE          # Appears ~20+ times
SHAFT          # Appears ~40+ times
GEAR           # Appears ~30+ times
PIN            # Appears ~40+ times
```

#### Test Set 2.2: Assembly Names (Multi-word)
```bash
"CRANKCASE ASSY"              # Page 9
"WATER PUMP ASSY"             # Page 19
"CYLINDER HEAD ASSY"          # Page 13
"CLUTCH HOUSING"              # Page 35
"DIFFERENTIAL GEAR"           # Page 47
"FUEL INJECTION SYSTEM"       # Page 23
"POWER STEERING"              # Page 75
"HYDRAULIC LIFT ASSY"         # Page 79
"THREE POINT LINKAGE"         # Page 91
"WET BRAKE ASSEMBLY"          # Page 57
```

---

### CATEGORY 3: CASE SENSITIVITY TESTS

#### Test Set 3.1: Test WITH --case-sensitive flag
```bash
# Uppercase (should match)
python pdf_search_with_ocr.py catalogue.pdf "GASKET" --case-sensitive
python pdf_search_with_ocr.py catalogue.pdf "BEARING" --case-sensitive

# Lowercase (should NOT match or find very few)
python pdf_search_with_ocr.py catalogue.pdf "gasket" --case-sensitive
```

#### Test Set 3.2: Test WITHOUT --case-sensitive flag
```bash
# All variations should match
python pdf_search_with_ocr.py catalogue.pdf "gasket"    # Should match GASKET
python pdf_search_with_ocr.py catalogue.pdf "GASKET"    # Should match
python pdf_search_with_ocr.py catalogue.pdf "Gasket"    # Should match
```

---

### CATEGORY 4: WHOLE WORD MATCHING TESTS

#### Test Set 4.1: Words That Appear as Substrings
```bash
# WITHOUT --whole-word (should match all)
python pdf_search_with_ocr.py catalogue.pdf "ARM"
# Should find: ARM, ROCKER ARM, STEERING ARM, etc.

# WITH --whole-word (should match only exact word)
python pdf_search_with_ocr.py catalogue.pdf "ARM" --whole-word
# Should find: "ARM 2" but NOT "ROCKER ARM"
```

---

### CATEGORY 5: OCR-SPECIFIC TESTS (CRITICAL!)

**These test if text in IMAGES/DIAGRAMS is being extracted**

#### Test Set 10.1: Text Likely in Diagrams
```bash
# Numbers that appear in exploded view diagrams
1     # Part callout numbers in diagrams
2     # Part callout numbers
5     # Part callout numbers
10    # Part callout numbers

# Look for these in diagram annotations
"Sr. No."     # Column header in tables
"Part No."    # Column header
"Part Name"   # Column header
```

---

## 🚀 QUICK START TEST SEQUENCE

**Run these 10 tests first to validate basic functionality:**

```bash
# 1. Simple part number
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "15261036AA"

# 2. Common component
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "GASKET"

# 3. Assembly name
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "CRANKCASE ASSY"

# 4. Case sensitive test
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "BEARING" --case-sensitive

# 5. Whole word test
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "SHAFT" --whole-word

# 6. Measurement spec
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "M8X20"

# 7. Brand/model
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "1026e"

# 8. High-frequency term
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "SCREW"

# 9. Rare term
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "THERMOSTAT"

# 10. Export test
python pdf_search_with_ocr.py Spare-Parts-Catalogue-of-1026e.pdf "VALVE" --export test_results.json --stats
```

---

## 📊 EXPECTED RESULTS SUMMARY

| Test Category | Test Cases | Expected Pass Rate |
|--------------|------------|-------------------|
| Part Numbers | 30+ | 100% |
| Component Names | 40+ | 98-100% |
| Case Sensitivity | 10+ | 100% |
| Whole Word Matching | 10+ | 100% |
| OCR Text | 15+ | 90-95% |
| Export Functions | 5+ | 100% |

**TOTAL: 140+ individual test cases**

---

## 🔍 DEBUGGING CHECKLIST

If tests fail, check:
- [ ] Is Tesseract installed? (`tesseract --version`)
- [ ] Are all Python dependencies installed?
- [ ] Is the PDF file path correct?
- [ ] Is the PDF readable (not corrupted)?
- [ ] Are you comparing expected vs actual page numbers correctly?
- [ ] Is OCR enabled when testing image content?

---

**Happy Testing! 🚀**
