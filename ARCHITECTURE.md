# Architecture: QualitySaathi AI

## Overview

A FastAPI backend runs the image gate and a PatchCore anomaly model on the CPU, stores inspections in SQLite and issues HMAC-signed batch records. A React client covers the station, reports, passport and buyer views.

## Diagram

```mermaid
flowchart LR
  n0["Photo<br/><small>Camera or upload</small>"]
  n1["Quality gate<br/><small>Blur, lighting</small>"]
  n2["PatchCore<br/><small>Trained on good fabric</small>"]
  n3["Supervisor<br/><small>Confirms or rejects</small>"]
  n4["Batch report<br/><small>Honest coverage</small>"]
  n5["Signed passport<br/><small>HMAC QR record</small>"]
  n0 --> n1
  n1 --> n2
  n2 --> n3
  n3 --> n4
  n4 --> n5
```

## Components

| Component | Location | Responsibility |
|---|---|---|
| API | `backend/main.py` | FastAPI app and startup seeding |
| AI pipeline | `backend/ai/` | Quality gate, PatchCore, rule-based agents, benchmarks |
| Frontend | `frontend/` | React station, batch, passport and buyer pages |
| Demo guide | `DEMO.md` | Five-minute live walkthrough |
| Project site | `docs/` | Static website |

## Data flow

1. A photo passes the blur and lighting gate, or is retaken
2. PatchCore compares patch features with a bank built from defect-free fabric
3. Flagged units wait for a supervisor verdict
4. The owner signs the batch once no flags are open
5. A buyer scan rebuilds the record from live data and compares signatures

## Key design decisions

- Anomaly detection trained on good fabric only: small mills rarely have labelled defects
- A human confirms every flag: the model proposes, the supervisor decides
- Coverage is inspected over produced: uninspected units are never shown as passed

## Limitations and current status

**Status:** Completed - live tested locally on demo data

- On the AITEX benchmark PatchCore caught 47.6% of defect tiles with 2.3% false alarms
- Demo batches use synthetic fabric; no factory phone photos tested yet
- The offline sync screen is simulated
