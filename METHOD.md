# How the comparison works

**Question.** If we hold the recorded traffic and the review rule fixed, does the list change when we change the measurement tool version?

## Main study

On 16 December 2026 we fixed the plan locally before collection. This was not external preregistration. Four batches each ran five concurrent, isolated browser sessions on one Linux host. Each run started a fresh Chromium 156.0.8078.79 profile and a local TLS 1.3 server. The server served a fixed page, issued two session tickets and closed the HTTP/1.1 connection after each response.

Each run made 24 visits spaced at least one second after the preceding load. The 480 visits opened 510 TCP connections. We checked the opening order against the server log and took the first 16 distinct connections per run by initial SYN, not the first 16 successful fingerprints. All 20 runs qualified; none was replaced. Pilot data were excluded.

TShark 4.6.4 and 4.6.9 each read the same capture without external plugins. We matched the opening flow, completion frame and SHA-256 digest of the complete ClientHello message. The public pair key is `run,position`, not the fingerprint. Row order in [pairs.csv](pairs.csv) follows the selected connections. The batch key is in [runs.csv](runs.csv).

For each version and run, count each full JA4 value. Mark a row when its count is one. Subtract the newer marked count from the older, then divide by 16 and multiply by 100. The median decrease was **53.125 percentage points** (range 25–62.5). The aggregate share of changed decisions, **163/320 = 50.94%**, uses a different calculation. Our descriptive criterion was at least 18 valid runs and a decrease in at least 16 of 20 attempts. All 20 decreased. This is not a significance test.

**Planned sensitivity check.** Recounting only the first eight per run uses 160 observations, not 320. The median decrease was 75 percentage points. It did not reverse the direction.

The first eight connections per run produced 122 versus 0 review candidates. Run-level decreases ranged from 25 to 100 percentage points. For both window sizes, 20 runs decreased, none tied and none increased.

### Primary result by batch

Counts below sum the five separate run-level lists in each batch. The rule still applies within each run of 16. Pooling all 80 before counting is a separate exploratory comparison.

| Runs | 4.6.4 reviewed out of 80 | 4.6.9 reviewed out of 80 | Median drop (percentage points) |
|---|---:|---:|---:|
| R01–R05 | 41 | 0 | 50 |
| R06–R10 | 41 | 0 | 56.25 |
| R11–R15 | 39 | 0 | 50 |
| R16–R20 | 42 | 0 | 62.5 |

## What changed in the measurement?

JA4 summarizes handshake features rather than identifying a device. The [JA4 specification](https://github.com/FoxIO-LLC/ja4/blob/93219487700bbdb8fb8baea2c328fd8572a0e976/technical_details/JA4.md) excludes [GREASE values](https://www.rfc-editor.org/rfc/rfc8701#section-2). The older version included them in the signature algorithm list. Removing only those values, preserving order and recomputing the hash, matched the newer fields and fingerprint in all 320 selected pairs. This is a [known correction](https://www.wireshark.org/docs/relnotes/wireshark-4.6.9.html), not a newly discovered defect.

All selected pairs contained GREASE in that list. The browser offered a pre-shared key in 280 and the server accepted it in those 280. We distinguished the client offer from server acceptance; the two corrected fingerprints differed in the presence of that extension. The `grease`, `offered`, `accepted` and `explained` columns record lab checks, not facts a reader can independently establish from the hashes alone.

## Separate evidence

- **Pilots, before confirmation.** P01 lacked a visit log. In P02 (Chromium 151), signature algorithms contained no GREASE and both versions marked zero of 16. P03 and P04 (Chromium 156) each yielded 10 versus zero. Collection conditions varied; this does not isolate a browser-version effect. These pilot counts are contextual, not included in the public tables.
- **Exploration, after confirmation.** We regrouped the same 320 rows by batch (80) or together (320), and tried thresholds of at most two or three occurrences. We recomputed frequencies **after** grouping. Different groups include different numbers of browser sessions, so these comparisons cannot isolate group size alone.

The runs share a machine, browser build and page. They are not independent user populations. The [verification script](verify.py) tests the published arithmetic and table consistency; no network access or packet capture is needed. It cannot recreate the private lab, prove the extraction step or estimate real-world security performance.

[Back to the study overview](README.md)
