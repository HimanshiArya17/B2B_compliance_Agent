# B2B Compliance Agent

An automated backend system for B2B financial compliance — handling invoice verification, tax calculation, fraud detection, and approval workflows with minimal manual intervention.

---

## Overview

B2B Compliance Agent is a Python-based automation engine designed to streamline compliance operations for business transactions. It processes financial documents, performs 3-way matching across procurement records, detects anomalies via external API verification, and triggers automated approval and alerting workflows.

---

## Features

- **3-Way Document Matching** — Automatically cross-verifies Invoices, Purchase Orders, and Goods Received Notes to validate transactions with 98% matching accuracy
- **TDS Calculation** — Programmatically computes Indian Tax Deducted at Source (TDS) based on transaction type and vendor category
- **Fraud Detection** — Multi-layered anomaly detection using REST APIs for bank account verification and geolocation checks, catching 95% of simulated fraud cases
- **Approval Workflow Automation** — Multi-tier credit line routing with rule-based approval pipelines
- **Live Tracking & Alerts** — Real-time transaction logging via Google Sheets and automated email compliance alerts
- **PDF Data Extraction** — Parses and extracts structured data from uploaded invoice and PO documents

---

## Tech Stack

| Layer | Tools |
|---|---|
| Language | Python |
| Document Processing | PyPDF2 / pdfplumber |
| API Integration | REST APIs (bank verification, geolocation) |
| Workflow Automation | Google Sheets API, SMTP |
| System Design | Multi-tier pipeline architecture |

---

## Project Structure

```
b2b-compliance-agent/
├── extraction/
│   └── pdf_parser.py        # PDF data extraction logic
├── matching/
│   └── three_way_match.py   # Invoice × PO × GRN matching engine
├── compliance/
│   ├── tds_calculator.py    # TDS computation logic
│   └── approval_workflow.py # Multi-tier credit line routing
├── fraud/
│   └── fraud_detector.py    # REST API based anomaly detection
├── tracking/
│   ├── sheets_logger.py     # Google Sheets live logging
│   └── email_alerts.py      # Automated compliance email alerts
├── main.py                  # Entry point
└── requirements.txt
```

---

## How It Works

1. **Ingestion** — Upload Invoice, Purchase Order, and Goods Received Note PDFs
2. **Extraction** — Structured data is parsed from each document
3. **3-Way Match** — Cross-verification runs across all three documents to flag discrepancies
4. **TDS Calculation** — Tax liability is computed automatically based on vendor and transaction type
5. **Fraud Check** — Bank account and geolocation APIs validate transaction authenticity
6. **Approval Routing** — Transactions are routed through approval tiers based on credit line thresholds
7. **Logging & Alerts** — All outcomes are logged to Google Sheets and compliance alerts are sent via email

---

## Setup & Installation

### Prerequisites

- Python 3.8+
- Google Sheets API credentials (`credentials.json`)
- REST API keys for bank verification and geolocation services

### Installation

```bash
git clone https://github.com/<your-username>/b2b-compliance-agent.git
cd b2b-compliance-agent
pip install -r requirements.txt
```

### Configuration

Add your API keys and credentials to a `.env` file:

```env
GOOGLE_SHEETS_ID=your_sheet_id
BANK_VERIFY_API_KEY=your_key
GEO_API_KEY=your_key
SMTP_EMAIL=your_email
SMTP_PASSWORD=your_password
```

### Run

```bash
python main.py
```

---

## Results

| Metric | Value |
|---|---|
| 3-Way Matching Accuracy | 98% |
| Fraud Detection Rate | 95% of simulated anomalies |
| Processing Latency Reduction | 40% vs manual processing |

---

## Acknowledgements

Developed under the guidance of **Prof. Arpit Khandelwal**, IIT Jodhpur.

---

## License

MIT License
