# AI Coding Network Bench

**English** · [简体中文](README.zh-CN.md) · [Data](data/) · [Analysis](analyze.py)

[v1.0.0](https://github.com/Antonio-NERV/ai-coding-network-bench/releases/tag/v1.0.0) · [DOI 10.5281/zenodo.25657158](https://doi.org/10.5281/zenodo.25657158) · [Hugging Face](https://huggingface.co/datasets/Antonio-Nerv/ai-coding-network-bench) · [MIT](LICENSE) · [Cite](CITATION.cff) · [Checksums](SHA256SUMS)

How much can a fast web response tell us about an AI coding session? In two historical checks, one route returned a small page's first byte **77 ms earlier** than the other. Both of its 4 MiB uploads timed out. The other route finished both uploads in under four seconds. The targets and clocks differed, so this example motivates recording upload outcomes alongside small checks.

In a separate collection of 3,134 successful calls, only **82** had a recorded time to first text. The first content could be a reasoning or tool event. A missing text timing can also reflect a gap in logging. These records cannot tell us when a user saw text.

![Timing availability and a separate historical comparison of web checks and uploads](figures/overview.svg)

## Reproduce the comparisons

Python 3.9+ with the standard library. All measurements are historical. These programs make no network calls or changes to a running service.

```sh
python3 -B analyze.py
python3 -B verify.py
python3 -B plot.py
```

The first command prints JSON. The second checks counts, subgroup arithmetic, key contrasts, missing completions and the SVG. Only the third rewrites the figure. To reuse the calculations, provide four CSVs with the same headers, group codes and cohort definitions using `python3 -B analyze.py --data path/to/tables`. The verifier checks this release only. All times in the CSVs are elapsed durations or signed differences in milliseconds.

## 1 · What do the four groups actually measure?

[coverage.csv](data/coverage.csv) holds 20 aggregate rows. These were routine and auxiliary calls from one computer through four anonymized service groups. All were classified as successful in the historical export. Their sampling periods and workloads differ. Failure rates cannot be estimated.

| Scope | Successful calls | First content recorded | First text recorded |
|---|---:|---:|---:|
| All | 3,134 | 2,548 (81.30%) | 82 (2.62%) |
| Restricted input and output range | 967 | 548 (56.67%) | 23 (2.38%) |

In the medium input band, group Q's median first content was 7.369 s and group T's was 7.938 s. At P90 the order reversed, at 23.433 s and 12.550 s. The recorded times covered 37/37 calls for Q and 218/338 for T. **Q led by 0.569 s at the median but trailed by 10.883 s at P90.** The example was picked after inspection. Unobserved times, task mix and cache use could change the comparison.

| Field | Definition |
|---|---|
| `group`, `cohort` | Q–T, with overlapping subsets. `all` includes auxiliary calls and varying reasoning levels. Other rows require high reasoning, no auxiliary flag and 50–500 output tokens. |
| `small`, `medium`, `large` | Values of `cohort`. Total input tokens including cache reads in [30k, 80k), [80k, 130k) and [130k, 210k). `matched` combines small and medium. It denotes range restriction only. Calls were never individually paired across groups. |
| `calls`, `content_n`, `text_n` | Number of eligible calls and counts with first-content or first-text timing. Coverage uses all eligible calls as denominator. |
| `content_median_ms`, `content_p90_ms`, `content_ge30s_n` | Source median, 90th percentile and count at or above 30 s among recorded first-content durations. The public tables support checking contrasts, not reconstructing individual durations or pooled quantiles. |

## 2 · When can a small check mislead?

[probes.csv](data/probes.csv) contains two small web checks transcribed from an incident report and 18 diagnostic upload records from the same investigation. The latter used random bytes and a separate upload service over HTTP/1.1. Measurements were taken after the incident. There is no synchronized record connecting a given upload to a stalled model call.

| Entry | Small web first byte | 4 MiB upload outcomes |
|---|---:|---|
| A, route A1 | 907 ms | 1.632 s and 3.783 s |
| B, route B1 | 830 ms | Both reached the 20 s timeout |

At 2 MiB, three route labels shared entry B. Six of seven attempts finished in 14.831–16.047 s and one timed out. Entry refers to a shared observed destination address. Backend identity is unknown. Few repetitions, unbalanced routes and different targets prevent a causal test of upload size or a reliable ranking.

- `entry` groups the observed address and `route` labels a route within it. `kind` is `web` or `upload`. `size_kib` is the planned payload in KiB and is blank for web checks.
- `outcome` is `response` for the small checks, `ok` for an upload with a successful client exit and HTTP 200, or `timeout` for a client timeout.
- `elapsed_ms` measures time to first byte for web checks and total client time until completion or timeout for uploads, rounded to milliseconds. The timeout budget was 20 s. The client sometimes returned just beyond it. Timeouts have unknown completion times and stay out of completion medians. A group with no completions returns JSON null.

## 3 · What happened after the local write?

[phases.csv](data/phases.csv) covers 99 regular successful calls using one reported model and reasoning setting, including tool turns. The three service groups use independent labels X–Z. In Y, **91.26%** of summed time to first content came after the local write. This period can include remaining transfer, queuing, computation and return traffic. A local write can finish while data are still buffered.

- `group`, `calls`, `text_n` identify the group, number of calls and number with text timing.
- `write` measures start to local write completion, `post` measures the remaining interval until first content, and `content` covers both. Each has `_total_ms` and `_median_ms` columns. Only the totals are additive. The percentage divides the post-write total by the content total.

## 4 · Do two observation points agree?

[offsets.csv](data/offsets.csv) contains two kinds of signed measurement difference. `comparison` sets the subtraction order. `kind` groups regular and auxiliary calls. Every `difference_ms` retains its sign. The two series use different events.

| Comparison | Pairs | Median | Matching rule and limits |
|---|---:|---:|---|
| `desktop_minus_gateway` | 8 | +6 ms | Desktop message-start time minus local gateway first-text time. Matched by session and window within the 99 calls. The range was +4 to +10 ms. Screen rendering was unmeasured. |
| `gateway_minus_remote` | 74 | +596 ms | Gateway first-content duration minus the remote service's reported first-output duration. Historical uniquely matched records. Excluding three auxiliary calls gives the same median for 71 regular pairs. Remote timing definitions were unaudited. |

The second difference cannot isolate network transit time. Original matching cannot be rechecked from offsets alone. None of the intervals measures absolute clock synchronization.

## Reuse and privacy

Report coverage beside every latency estimate. Keep timeout counts next to completed durations. Separate response headers, first content, first text and stream completion when collecting new data. The four tables have different units, overlap in part and must not be pooled. The 125 rows include aggregates. Samples come from one machine and were not randomized.

All group labels are local to their table. Records omit absolute times, source order, payloads, account and network identifiers, costs and logs. Distinctive measurement patterns may remain recognizable to holders of the original records. No private extraction code is distributed.

**Network Observatory** is the project pseudonym. The analysis has not been peer reviewed. OpenAI Codex assisted with data preparation, writing, translation, code and checks.
