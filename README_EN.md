# Hospital Infection Outbreak "Script-Style" Desktop Simulation Sandbox

## Project Overview

Model hospital infection outbreak detection rules as a "multi-act script + props checklist" desktop exercise. Infection control specialists go through levels on desensitized data, with each level corresponding to a data checkpoint (e.g., "2 cases of the same pathogen in the same ward within 3 days"). Passing all levels = complete outbreak chain. Output includes printable script PDF and pass/fail scoring report.

Core modules: data loading → field mapping → time window rule engine → SimPy simulation → puzzle interface → scoring engine.

Tech stack: Python (rule engine + SimPy) + React (puzzle interface) + CLI.

## Features

- **Rule Engine**: Hospital infection outbreak detection rules YAML DSL, supporting conditions such as time window, infection source, pathogen, bed contact, etc.
- **Data Loaders**: Three-source data for bed transfers, antimicrobial orders, and microbiological culture results
- **SimPy Simulation**: Simulates patient flow and infection spread, generating outbreak chain hypothetical scenarios
- **Script Generator**: Converts outbreak chain detection results into multi-act script format
- **Scoring Engine**: Calculates training scores, outputs pass/fail determination
- **PDF Export**: Generates printable script PDF for departmental dress rehearsals
- **Excel Export**: Checkpoint checklist export for infection control specialists to record passing status
- **React Puzzle Interface**: Frontend interactive puzzle chain passing interface
- **FastAPI Backend**: Provides script generation and scoring API

## Installation

### Requirements

- Python 3.10+
- Node.js 18+ (for frontend)
- npm or yarn

### Backend Installation

```bash
cd infection-outbreak-script-drill
pip install -r requirements.txt
```

### Frontend Installation

```bash
cd frontend
npm install
```

## Usage Examples

### 1. Import Bed Transfer Data

```bash
python -m cli.main import --data-type bed_transfer --file data/bed_transfer_sample.csv
```

### 2. Run Rule Engine

```bash
python -m cli.main run --rule-id R001
```

### 3. Generate Script

```bash
python -m cli.main generate-script --output scripts/outbreak_script.txt
```

### 4. Export PDF

```bash
python -m cli.main export-pdf --input scripts/outbreak_script.txt --output scripts/outbreak_script.pdf
```

### 5. Calculate Score

```bash
python -m cli.main score --checkpoint-results data/checkpoints.json
```

## Project Structure

```
infection-outbreak-script-drill/
├── cli/                  # CLI main entry
├── data/                 # Data directory
│   ├── loaders/          # Data loaders
│   └── sample/           # Desensitized sample data
├── engine/               # Rule engine & scoring engine
├── generators/           # Script generator & exporter
├── simulation/           # SimPy simulation engine
├── backend/              # FastAPI backend service
├── frontend/             # React frontend (optional)
├── tests/                # Unit tests
├── scripts/              # Example run scripts
├── requirements.txt      # Python dependencies
└── README.md
```

## Technical Architecture

- **Rule Engine**: PyYAML + custom DSL
- **Simulation Engine**: SimPy discrete event simulation
- **Web Framework**: FastAPI + uvicorn
- **Frontend**: React + TypeScript + Vite
- **PDF Generation**: reportlab
- **Excel Export**: openpyxl
- **CLI**: click

## Example Rule

Rule R001: 2 cases of the same pathogen in the same ward within 3 days

```yaml
rule_id: R001
name: "Same Ward Clustered Outbreak"
description: "2 or more cases of the same pathogen infection in the same ward within 3 days"
time_window_days: 3
pathogen_filter: "Same species"
bed_contact_required: true
min_cases: 2
department_scope: "Same ward"
severity: "high"
```

## Running Tests

```bash
pytest tests/ --verbose --cov=src
```

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
