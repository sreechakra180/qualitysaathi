# 🏆 QualitySaathi AI
### Offline-First AI Quality Inspection & Digital Quality Passport for Bharat MSMEs
**Tech4Bharat — GAVS Hackathon 2026**  
**Problem Statement 4.2 · Applied AI Systems Track · Industrial Manufacturing**  
*“Manual inspection lets defects through and keeps small units out of bigger supply chains.”*

> **Core Insight:** *Detecting defects is only half the solution. Proving quality completes it.*

---

## 🎯 Executive Summary & Problem 4.2 Alignment

Small manufacturing enterprises across India lose major contracts and suffer high rejection rates because quality cannot be consistently inspected or proven.

| Problem Dimension | Challenge on Factory Floor | QualitySaathi AI Solution |
|---|---|---|
| **Defect Escapes** | Manual eye inspection misses **10–15%** of defects due to fatigue, lighting shifts, and high line speed. | OpenCV pre-screening (blur/illumination gates) + **PatchCore** anomaly detection on nominal fabrics. |
| **No Defect Data** | Small units cannot collect thousands of labeled defect images for supervised deep learning. | **Unsupervised Anomaly Detection** (PatchCore / EfficientAD) — learns exclusively from normal/good samples. |
| **Trust Deficit** | Buyers demand documented quality history; MSMEs have thin or missing records. | **Digital Quality Passport** with tamper-evident SHA-256 hash and scannable QR code. |
| **Zero Internet** | Connectivity drops frequently in industrial clusters (Surat, Tiruppur, Panipat). | **100% Offline-First Architecture** on local edge station; syncs when network returns. |
| **Accountability** | Black-box AI risks false certs or blind approvals. | **Human-in-the-Loop Gate**: The AI proposes triage (GREEN / YELLOW / RED); the supervisor decides, and the factory owner signs off. |

---

## 🏗️ 7-Stage End-to-End Product Workflow

As specified in **Slide 6 of the Official PPT**:

1. **Product Registration & Spec Configuration:** Configure GSM, tolerances, and defect categories once (Cotton 220 GSM, Silk, Box packaging).
2. **Shop-Floor Image Capture:** Smartphone or industrial USB camera capture at the production line.
3. **Image Quality Gate:** Blocks blurred frames (Laplacian variance < 75) or poor illumination (< 35 or > 230) before AI runs.
4. **AI Anomaly Inspection:** PatchCore memory-bank features generate pixel heatmaps and localized defect bounding boxes offline.
5. **Human Verification Gate:** Supervisor reviews and confirms uncertain (YELLOW) or reject (RED) cases.
6. **Structured Batch Reporting:** Honest coverage accounting (e.g. 412 / 500 units inspected · 82.4% coverage · 88 uninspected units never marked as passed).
7. **Owner Approval Gate & QR Passport:** Authorised owner sign-off seals the record, issuing a cryptographically verifiable QR Digital Quality Passport.

---

## 🤖 3 Specialized Agentic AI Capabilities (Slide 8)

All agents are **Bounded by Design**: they reference stored evidence and **never certify quality independently**.

1. **Inspection Assistant (Agent 1):**
   - Multilingual shopfloor guidance (**English, Kannada, Hindi, Tamil, Telugu**).
   - Audio/speech synthesis for hands-free operator assistance.
   - Plain-language explanation of flagged defect regions.
2. **Quality Analysis Agent (Agent 2):**
   - Mines stored inspection records for batch drift and recurring defect patterns.
   - Highlights root causes (e.g., selvedge friction on Loom #4).
3. **Documentation Agent (Agent 3):**
   - Assembles audit-grade batch reports with actual inspection coverage.
   - Checks completeness gaps and routes to the owner for sign-off.

---

## 🎥 Continuous Conveyor & Loom Video Stream Inspection (New!)

To showcase industrial readiness on high-speed continuous lines, QualitySaathi AI supports **Continuous Video Inspection**:
1. **Preloaded Video Feeds:**
   - 🏭 `conveyor_continuous_inspection.mp4`: Synthetic 15s conveyor test rolling cotton fabric with passing flaws (holes, oil stains, broken yarn).
   - 🧵 `pattu_weaving_himachal.mp4`: Authentic traditional woolen handloom weaving recorded in Kullu, Himachal Pradesh.
   - 🥻 `tant_saree_weaving_bengal.mp4`: High-density Tant cotton saree weaving in Nadia, West Bengal.
   - 📤 **Custom Video Upload:** Line supervisors can upload any `.mp4`, `.webm`, or `.mov` factory recording.
2. **Video AI Capabilities:**
   - Real-time frame sampling (1 to 5 FPS).
   - OpenCV Image Quality Gate pre-screening on each sampled frame.
   - PatchCore anomaly detection tracking defects as fabric travels down the conveyor.
   - **Annotated HUD Video Generation:** Generates a downloadable MP4 video with real-time bounding boxes, anomaly percentage, frame index, and triage banner rendered directly on the stream.
   - **Interactive Timeline Scrubbing:** Click on any defect event (e.g. `00:03.5 - Hole`) to jump the video player directly to that flaw!

---

## 🎨 Luxury Minimalist Design System
The frontend has been built using a **warm ivory, cream, and walnut brown** aesthetic with butter-smooth transitions:
- `--ivory`: `#FAF8F5` (Clean canvas background)
- `--cream`: `#F4EFE6` (Warm surface cards)
- `--sand`: `#E7DEC8` (Subtle dividers & borders)
- `--caramel`: `#C2A382` (Secondary indicators & accents)
- `--walnut`: `#8C6239` (Primary brand CTA)
- `--espresso`: `#2B1C11` (Deep typography & headers)

---

## 🚀 How to Run the Platform

### Option A: Unified Full-Stack Server (Instant 1-Command Startup)
Both the FastAPI backend and the compiled React frontend run on a single unified port:

```bash
cd "d:\all projects\tech 4 bharath\qualitysaathi\backend"
python main.py
```
Open **`http://localhost:8000`** in your browser.

- **Main Dashboard & Inspection Station:** `http://localhost:8000`
- **Interactive Swagger API Documentation:** `http://localhost:8000/docs`
- **Sample Batch QSA-1142 Digital Passport:** `http://localhost:8000/api/passport/verify/QSA-1142`

### Option B: Development Mode (Vite Hot-Reload)

**Terminal 1 (Backend):**
```bash
cd "d:\all projects\tech 4 bharath\qualitysaathi\backend"
python -m uvicorn main:app --reload --port 8000
```

**Terminal 2 (Frontend):**
```bash
cd "d:\all projects\tech 4 bharath\qualitysaathi\frontend"
npm run dev
```
Open **`http://localhost:5173`**.

---

## 📊 Live Pre-Seeded Demonstration Batch (`QSA-1142`)
Matches **Slide 10** of the competition PPT:
- **Manufacturer:** Sri Lakshmi Textiles
- **Product:** Cotton fabric · 220 GSM (Spec v1.3)
- **Total Produced:** 500 units
- **Inspected:** 412 units (**82.4% honest coverage**)
- **Passed Units:** 396 units
- **Defects Flagged:** 16 (7 holes · 5 stains · 4 broken threads)
- **Uninspected Units:** 88 (honestly disclosed)
- **Line Supervisor:** R. Kumar · Shift B · 11:42 AM
- **Owner Sign-off:** S. Murthy · Approved · 12:05 PM
- **Digital Passport:** `QSA-PASS-QSA-1142` (with live QR verification)

---

## 🏆 Hackathon Winning Criteria Matrix

| Criterion | QualitySaathi Implementation |
|---|---|
| **Technical Innovation** | PatchCore normal-only anomaly detection + OpenCV CLAHE gates + ONNX runtime edge execution. |
| **Edge & Offline Feasibility** | 100% functionality without internet; simulated offline toggle with queuing relay. |
| **Market Viability for Bharat** | Designed for 6.3 crore Indian MSMEs without requiring expensive proprietary German/Japanese vision rigs. |
| **Traceability & Trust** | Cryptographically signed digital passports prove quality to Tier-1 buyers and exporters. |
| **Operator Usability** | Multilingual local voice guidance (Kannada, Hindi, Tamil, Telugu, English) for shop-floor workers. |
