# Manage Your Excel

A modular Python toolkit for surgical ETL on Microsoft Excel files. Combines a Streamlit GUI for interactive analyst decisions with a robust Pandas/Pydantic pipeline for automated transformations.

---

## Features

- **Parametrized reading** — define cell ranges, row/column bounds, and target sheets to avoid loading junk headers or metadata
- **Schema validation** — Pydantic/Pandera models enforce types, ranges, and business rules before any export
- **Interactive decisions** — column mapping, null handling strategy, and type casting are chosen by the analyst via GUI, not hard-coded
- **Full change log** — every transformation is recorded in a structured JSON/CSV audit trail
- **Multi-format export** — output to `.xlsx`, `.csv`, `.parquet`, or `.json`

**Roadmap:**
- SLM wrapper (Phi-3) for semantic column-mapping suggestions
- OCR wrapper (Tesseract / EasyOCR) for extracting data from image-embedded cells

---

## Architecture

```
┌─────────────────────────────────────────────┐
│              Streamlit GUI                  │
│  Upload · Column mapper · Schema editor     │
│  Change log viewer · Export controls        │
└──────┬──────────┬───────────┬───────────────┘
       │          │           │
   ┌───▼──┐  ┌───▼──────┐  ┌─▼────────┐  ┌────────┐
   │Reader│─►│Transformer│─►│Validator │─►│ Logger │
   │Pandas│  │Null/type  │  │Pydantic/ │  │JSON/CSV│
   │Range │  │casting    │  │Pandera   │  │audit   │
   └──────┘  └──────────┘  └──────────┘  └────────┘
                   │              │
            ┌──────▼──────────────▼──────┐
            │          Exporter          │
            │  .xlsx · .csv · .parquet   │
            └────────────────────────────┘
```

---

## Project Structure

```
manage-your-excel/
├── app/
│   └── main.py              # Streamlit entry point
├── core/
│   ├── reader.py            # Parametrized Excel loader
│   ├── transformer.py       # Null handling, type casting, renaming
│   ├── validator.py         # Pydantic/Pandera schema validation
│   ├── exporter.py          # Multi-format export
│   └── logger.py            # Change log generation
├── schemas/
│   └── example_schema.py    # Sample Pandera schema
├── ai/                      # Roadmap — not active
│   ├── slm_wrapper.py       # Phi-3 column mapping suggestions
│   └── ocr_wrapper.py       # Tesseract/EasyOCR cell extraction
├── tests/
│   ├── test_reader.py
│   ├── test_transformer.py
│   └── test_validator.py
├── data/
│   └── samples/             # Sample Excel files for testing
├── docs/
│   └── architecture.png
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Stack

| Layer      | Library            |
|------------|--------------------|
| GUI        | Streamlit          |
| Core ETL   | Pandas             |
| Validation | Pydantic, Pandera  |
| Export     | openpyxl, pyarrow  |
| Testing    | pytest             |
| AI (roadmap) | Phi-3, Tesseract, EasyOCR |

---

## Quickstart

```bash
git clone https://github.com/<your-user>/manage-your-excel.git
cd manage-your-excel
pip install -r requirements.txt
streamlit run app/main.py
```

---

## Roadmap

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Reader module with parametrized ranges | In progress |
| 2 | Transformer: null handling + type casting | Planned |
| 3 | Validator with Pandera schema support | Planned |
| 4 | Logger + Change log export | Planned |
| 5 | Streamlit GUI integration | Planned |
| 6 | SLM column mapping suggestions | Roadmap |
| 7 | OCR wrapper for image cells | Roadmap |

---

## License

MIT