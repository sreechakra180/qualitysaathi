# Demo script: QualitySaathi AI

Video: [watch the video](https://sreechakra180.github.io/project-videos/qualitysaathi/) (2:53, 1080p)

| Time | On screen | Narration |
|---|---|---|
| 0:00 | It misses more than half the defects | On real fabric photos, my model found thirty nine of eighty two. Here is what it is still good for. |
| 0:07 | The problem, on the live app | A small fabric mill checks its cloth by eye. When a big buyer asks for proof of quality, there is none. |
| 0:14 | The problem, on the live app | QualitySaathi finds defects, and then gives the buyer a record that cannot be changed in secret. |
| 0:20 | The problem, on the live app | This is the running app, with demo data on synthetic fabric. |
| 0:24 | Inspecting fabric | At the station, a clean piece of cloth passes. |
| 0:28 | Inspecting fabric | A piece with a hole is flagged, and a box shows where. |
| 0:32 | Inspecting fabric | The heatmap shows what the model saw. Bright areas are unlike any good fabric it knows. |
| 0:38 | Inspecting fabric | A blurred photo is refused. The app asks for a new one, instead of guessing. |
| 0:45 | The passport | The owner signs a batch, and it gets a passport with a QR code. |
| 0:49 | The passport | The buyer scans it, and the server rebuilds the record from the database to see if it still matches. |
| 0:55 | Architecture | One FastAPI server does everything on a normal processor. A photo first passes a check for blur and light. |
| 1:03 | Architecture | Then PatchCore compares it with a memory of good fabric. |
| 1:06 | Architecture | The model only suggests. A supervisor confirms every flag. |
| 1:12 | Architecture | The batch report shows honest coverage, and the signed passport goes to the buyer. |
| 1:17 | One run, step by step | Here is one run, step by step. A photo passes the blur and lighting gate, or is retaken. PatchCore compares patch features with a bank built from defect-free fabric. Flagged units wait for a supervisor verdict. |
| 1:31 | One run, step by step | Then: the owner signs the batch once no flags are open. A buyer scan rebuilds the record from live data and compares signatures. |
| 1:40 | Learning only from good fabric | Mills have few photos of defects, so the model never needs them. It keeps a small memory of patches from good fabric. |
| 1:48 | Learning only from good fabric | The alarm level is the worst score seen on good calibration images. So good cloth stays below it. |
| 1:55 | Finding a defect | To inspect, it measures the distance from each patch to its nearest neighbour in memory. Far away means unusual. |
| 2:02 | The signature | The passport is signed with HMAC and a secret key, over sorted JSON, so the same record always gives the same signature. |
| 2:10 | Checking it again | On every scan the summary is built again from live rows. If someone edits a result after approval, the check fails. |
| 2:18 | Benchmark on real fabric photos | How good is it? On a public set of real fabric, it found thirty nine of eighty two defects, with about two percent false alarms. |
| 2:27 | What a reviewer should know | So it misses more than half of the defects. It can help an inspector, but it cannot replace one. |
| 2:33 | What a reviewer should know | The API has no login. Anyone on the network could approve a batch, so roles must come first. |
| 2:40 | What a reviewer should know | The signature shows changes only while the server and its key are safe. And the offline sync screen is simulated. |
| 2:48 | Closing card | Next steps: add login, then test with photos from a real mill. |

<!-- detailed-video:end -->
