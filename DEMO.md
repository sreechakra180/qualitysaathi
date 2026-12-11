# QualitySaathi AI — run and demo guide

## Run it

```powershell
cd "D:\all projects\tech 4 bharath\qualitysaathi\backend"
```
```powershell
python main.py
```

Wait about **1 minute** (the AI model loads), then open http://localhost:8050. Stop with `Ctrl+C`.
If the page looks old after a rebuild, press `Ctrl+F5`.

## 5-minute demo (in this order)

| # | Screen | Do this | Say this |
|---|---|---|---|
| 1 | Factory KPI | Just show it | "Every number here comes from stored inspections. This is demo data from synthetic fabric." |
| 2 | Single Unit (batch QSA-1143) | **Clean Fabric** -> PASS | "Good fabric passes." |
| 3 | Single Unit | **Fabric Hole**, then **Oil Stain** -> flagged with a box; show **Anomaly Heatmap** | "The model learned only from good fabric, and marks what looks different." |
| 4 | Single Unit | **Blur Gate** | "A bad photo is asked to be retaken and is never counted." |
| 5 | Single Unit | Switch language to Kannada / Hindi | "Guidance for line workers." (Voice playback needs internet.) |
| 6 | Batch Records (QSA-1143) | Type an owner name, **Sign Off** while flags are open -> blocked | "The owner cannot approve until a supervisor has checked every flag." |
| 7 | Single Unit | Click each flagged thumbnail in the filmstrip -> **Mark REJECT** or **Confirm PASS** | "The system proposes, the supervisor decides." |
| 8 | Batch Records | **Sign Off** again -> passport opens | "Coverage is stated honestly; uninspected units are never marked passed." |
| 9 | Quality Passport -> **Simulate Buyer Scan** | Show verified status, photos, hash | "The buyer sees exactly what was inspected, and later edits are detected." |
| 10 | AI Copilot | Ask "What is the defect trend across our recent batches?" | "Answers come only from stored records." |

**Skip in the live demo**
- **Conveyor Video Stream:** it currently flags almost every frame (the model was not trained on that video).
- **"Zero-internet" toggle:** the cloud sync behind it is simulated.
- Other copilot questions: it is a keyword bot and answers about the active batch, not always the one named.

## Reset the demo data

Stop the server, then:

```powershell
Remove-Item "D:\all projects\tech 4 bharath\qualitysaathi\backend\qualitysaathi.db"
```

The next start creates fresh demo data.

## Real-fabric benchmark

See `backend/ai/benchmarks/RESULTS.md`. To re-run the test (about 15 minutes):

```powershell
python -m ai.benchmark_aitex --model patchcore --split test --margin 1.0
```

## Optional: open the passport on a phone (same Wi-Fi, not yet tested)

Find the laptop's IP with `ipconfig`, then before starting the server:

```powershell
$env:BASE_URL = "http://YOUR-LAPTOP-IP:8050"
```

QR codes pick up this address when a batch is approved.

---

## Mail to the mentor (edit, then send yourself)

**To:** mngurunath3@gmail.com
**Cc:** your teammates
**Subject:** Team Samanvaya – GAVS Hackathon (QualitySaathi AI): prototype status and review request

Hi Gurunath,

We are Team Samanvaya, working on Problem 4.2 with QualitySaathi AI: offline-first visual inspection and a digital quality passport for small textile units.

**Working today**
- Photo quality check, AI defect detection with heatmap and boxes, and PASS / REVIEW / REJECT triage
- Supervisor verification, which must be complete before the owner can approve
- Batch report with honest coverage, and a QR quality passport that detects later changes to records
- Worker guidance in five languages

**Model results**
We use a PatchCore model that learns only from defect-free fabric. On the public AITEX dataset (lab images, held-out test) it flagged 47.6% of defective tiles at 2.3% false positives. Excluding the hardest fabric it flagged 79% (19 of 24 tiles, a small sample). Thin broken-pick defects are our main weakness. We have not yet tested on phone photos from a real mill.

**Not done yet**
Real offline sync and installable phone app, direct camera capture, user logins, and an LLM-based assistant (the current agents are rule-based).

**We would value your guidance on**
1. What will judges weigh most in the final round: detection accuracy, a working offline demo, or the business case?
2. Which one gap should we close first?
3. Do you know a textile unit or lab where we could collect real fabric photos?
4. Could we have a 30-minute review this week? We understand you need to approve our submission before we submit, so please tell us when you need the final version.

Thank you,
[Your name]
Team Samanvaya
