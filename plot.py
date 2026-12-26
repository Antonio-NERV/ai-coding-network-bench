"""Generate a self-contained, bilingual SVG directly from the four tables."""

from html import escape
from pathlib import Path

from analyze import analyze


def render():
    report = analyze()
    ink, muted, teal, rust = "#102e45", "#425e73", "#00796c", "#ae4017"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="650" '
           'viewBox="0 0 1100 650" role="img" aria-labelledby="title desc">',
           '<title id="title">AI coding network measurements · AI 编程网络测量</title>',
           '<desc id="desc">Content and text timing coverage, then a comparison '
           'of small web requests and larger uploads. Two historical samples.</desc>',
           '<rect width="1100" height="650" fill="white"/>',
           '<g font-family="Arial, PingFang SC, Noto Sans CJK SC, sans-serif">']

    def text(x, y, value, size=20, color=ink, bold=False, end=False):
        weight = 700 if bold else 400
        align = "end" if end else "start"
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{weight}" text-anchor="{align}">{escape(value)}</text>')

    def box(x, y, w, h, color="#e7eff4"):
        svg.append(f'<rect x="{x}" y="{y}" width="{w:.2f}" height="{h}" fill="{color}"/>')

    text(40, 50, "Where the timing record ends", 32, bold=True)
    text(1060, 50, "哪些延迟被记录了？", 27, bold=True, end=True)
    count = report["coverage"]["cohorts"]["all"]
    n = count["calls"]
    text(40, 88, f"01   Timing coverage across {n:,} successful calls", 21, muted)
    text(1060, 88, f"{n:,} 次成功调用的计时覆盖率", 20, muted, end=True)
    for y, label, key, color in ((145, "First content  首内容", "content", teal),
                                 (205, "First text  首文本", "text", rust)):
        size = count[key + "_n"]
        text(40, y, label, 21, bold=True)
        box(300, y - 23, 520, 26)
        box(300, y - 23, 520 * size / n, 26, color)
        text(1060, y, f"{size:,}   ({100 * size / n:.2f}%)", 23, color, True, True)
    text(40, 255, "A missing text timestamp can reflect a tool call or a logging gap.", 19, muted)
    text(40, 284, "缺少首文本计时可能与工具调用或记录缺失有关，无法据此认定请求失败。", 18, muted)
    box(40, 309, 1020, 2)
    text(40, 357, "02   Separate historical checks", 22, muted)
    text(1060, 357, "另一组历史检查", 21, muted, end=True)
    text(40, 410, "Route  线路", 19, bold=True)
    text(246, 410, "Web first byte  网页首字节", 19, bold=True)
    text(620, 410, "4 MiB upload  上传总耗时", 19, bold=True)
    for y, route in ((463, "A1"), (523, "B1")):
        row = report["probes"]
        ms = row["web_first_byte_ms"][route]
        batch = row["upload_by_kib_and_entry"]["4096"][route[0]]
        text(40, y, route, 24, bold=True)
        text(246, y, f"{ms} ms", 24)
        times = [f"{t / 1000:.3f} s" for t in batch["completed_ms"]]
        if batch["timeouts"]:
            times.append(str(batch["timeouts"]) + " timeouts  超时")
        text(620, y, "   /   ".join(times), 24, rust if batch["timeouts"] else teal, True)
    text(40, 580, "One small check and two uploads per route. Different targets. Upload timeout was 20 s.", 19, muted)
    text(40, 612, "每条线路各一次小网页检查和两次 4 MiB 上传。目标不同，上传超时阈值为 20 秒。", 18, muted)
    return "\n".join(svg + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    output = Path(__file__).resolve().parent / "figures" / "overview.svg"
    output.parent.mkdir(exist_ok=True)
    output.write_bytes(render().encode("utf-8"))
