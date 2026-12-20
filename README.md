# Measured Source

![Same traffic, different review lists. Of 320 connections with changed fingerprints, 163 left the simulated review list and 157 stayed off.](cover.png)

**Would a measurement update change which connections you review?** We compared two versions of TShark on the same recorded TLS handshakes. Every connection got a different JA4 fingerprint. Only **163 of 320** changed review status.

**[Explore the interactive study](https://ammardread.github.io/measured-source/)** · [Read the method](METHOD.md)

## Try it offline

1. Download the repository as a ZIP, extract it, and open [index.html](index.html) in a browser with JavaScript enabled. Keep the files together. No server, installation or account is needed.
2. Select **Change the rule**. Keep **Once** selected and switch from **Run · 16** to **Batch · 80**. The old version’s list shrinks from 163 to 26. Switch to **All 320** and just 2 remain.
3. Under **Follow one connection**, select a run and a position. Compare the two fingerprint strings, their frequencies and the decisions. Use **Reset to study rule** to return to the original comparison.

The grouping experiment is exploratory. Pooling runs changes both the group size and the number of browser sessions represented.

## What the study measured

We flagged a connection if its full fingerprint appeared **exactly once within the first 16 connections of its run**. We counted separately for each version, then matched decisions by run and position.

| Across 20 runs | TShark 4.6.4 | TShark 4.6.9 |
|---|---:|---:|
| Connections marked for review | 163 | 0 |
| Connections off the list | 157 | 320 |

Zero means every fingerprint repeated within its run. **It says nothing about whether the traffic was safe.** This was a simulated rule on one lab host, not a measure of real alerts, detection accuracy or analyst workload.

Wireshark [documented the fix in 4.6.9, issue 21548](https://www.wireshark.org/docs/relnotes/wireshark-4.6.9.html). Our contribution is measuring how that known change affected a downstream decision in this setup. See the [method, pilots and limits](METHOD.md).

## Check the arithmetic

From the extracted directory, with Python 3.10 or newer and no third-party packages:

```sh
python3 verify.py
```

After validation, expect these lines:

```text
Changed fingerprints: 320
Page visits: 480
Connections opened: 510
Median drop (first 16 per run): 53.125 percentage points
Median drop (first 8 per run): 75 percentage points
Pooled changed decisions: 163/320 (50.94%)
```

The medians summarize the 20 run-level drops in review share. The pooled percentage counts decisions that changed in either direction across the 320 selected connections, not all 510 opened connections.

In the first `run` row, `reviewed old/new` is `163/0`, `changed/stayed` is `163/157`, and `out/in` is `163/0`. The check reports a decrease in **20/20** runs. It also reports the exploratory settings separately from the planned eight-connection check.

[verify.py](verify.py) recounts [the paired observations](pairs.csv), checks [the run summaries](runs.csv) and, when present, compares [the browser data](data.js) with the CSVs. These files let you reproduce the counts, **not** independently extract fingerprints from packets. The captures are not distributed.

## How this was made

This was a human-directed, AI-assisted lab study. The project owner approved the study plan and design. AI assistants helped design the experiment, write and run collection and analysis code, check the results, and build and review the interactive explanation. A separate automated recount is not independent human peer review.

## Reuse

[MIT](LICENSE) covers the code. [CC BY 4.0](LICENSE-CC-BY-4.0.txt) covers the original study text, artwork and rights held in the derived tables. The bundled fonts retain their own SIL Open Font Licenses.

Credit the study to [Ammardread](https://github.com/Ammardread). See [scope, attribution and third-party notices](NOTICE.md).
