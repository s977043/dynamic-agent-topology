"""Manual browser experiment; uses a separately provisioned Playwright and Chromium."""

from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml
from playwright.sync_api import sync_playwright

from replay_report import CASES, render, replay

EXPECTED = [
    ["baseline", "completed", "passed", "unknown", "matched", "yes", "—"],
    [
        "denied",
        "completed",
        "unknown",
        "denied",
        "matched",
        "no",
        "excluded:verification",
    ],
    ["failed", "completed", "failed", "unknown", "matched", "yes", "—"],
    ["missing", "unknown", "unknown", "unknown", "unknown", "no", "unknown:missing"],
    [
        "old-attempt",
        "unknown",
        "unknown",
        "unknown",
        "mismatch",
        "no",
        "mismatch:digest, mismatch:key",
    ],
    [
        "conflict",
        "unknown",
        "unknown",
        "unknown",
        "conflict",
        "no",
        "conflict:duplicate, mismatch:digest",
    ],
    ["stale", "unknown", "unknown", "unknown", "stale", "no", "stale:expired"],
    [
        "declared",
        "completed",
        "passed",
        "unknown",
        "matched",
        "no",
        "excluded:declaration",
    ],
]


def visible(page, table):
    return page.locator(f"#{table} tbody tr:visible").evaluate_all(
        "rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent))"
    )


def check_layout(page, table):
    assert page.locator(f"#{table}").evaluate("""t=>{
       const box=t.parentElement, first=t.tBodies[0].rows[0].cells[0];
       const x=first.getBoundingClientRect().left;
       box.scrollLeft=box.scrollWidth;
       const a=first.getBoundingClientRect(), z=first.parentElement.lastElementChild.getBoundingClientRect();
       box.scrollLeft=0;
       return Math.abs(a.left-x)<1 && a.right<=z.left+1 && z.right<=box.getBoundingClientRect().right+1;
    }""")


def check(page, expected):
    assert page.locator("#trace th").all_text_contents() == [
        "ケース",
        "実行",
        "検証イベント数",
        "検証結果",
        "承認",
        "鮮度",
        "診断",
    ]
    assert page.locator("#joined th").all_text_contents() == [
        "ケース",
        "実行",
        "検証結果",
        "承認",
        "照合",
        "集計適格",
        "理由",
    ]
    for table in ("trace", "joined"):
        check_layout(page, table)
    assert not any(
        token in page.content() for token in ("CANARY", "/Users", "rm -rf", "prompt")
    )
    page.locator("select").focus()
    for key, i in [
        ("Home", 0),
        ("ArrowDown", 1),
        ("ArrowDown", 2),
        ("End", 3),
        ("ArrowUp", 2),
        ("ArrowUp", 1),
        ("Home", 0),
    ]:
        page.keyboard.press(key)
        rows = [
            r
            for r in expected
            if (True, r[6] != "—", r[5] == "stale", r[1] == "unknown")[i]
        ]
        assert visible(page, "trace") == rows
        assert visible(page, "joined") == EXPECTED
        assert (
            page.locator("output").inner_text() == f"{len(rows)} / {len(expected)} 件"
        )


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    expected = []
    for case in yaml.safe_load(CASES.read_text(encoding="utf-8"))["cases"]:
        e = case["expect"]
        expected.append(
            [
                case["name"],
                e["execution"]["status"],
                str(e["verification"]["observedEvents"]),
                e["verification"]["status"],
                e["authorization"]["status"],
                e["freshness"]["status"],
                ", ".join(e["diagnostics"]) or "—",
            ]
        )
    views = list(replay())
    doc = render(views)
    assert doc == render(views)
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        print("Chromium", browser.version)
        target = Path(tmp) / "view.html"
        for width in (390, 1280):
            context = browser.new_context(
                viewport={"width": width, "height": 850},
                service_workers="block",
                offline=True,
            )
            events = []
            context.on(
                "request",
                lambda req: (
                    events.append(req.url) if req.url != target.as_uri() else None
                ),
            )
            page = context.new_page()
            page.on("pageerror", lambda err: events.append(str(err)))
            page.on("websocket", lambda ws: events.append(ws.url))
            target.write_text(doc, encoding="utf-8")
            page.goto(target.as_uri())
            check(page, expected)
            malicious = "<img src=x onerror=alert(1)>"
            # Display-only: the real 31 rows cannot distinguish a column swap.
            probe = deepcopy(views[0][1])
            probe["verification"]["status"] = "passed"
            probe["authorization"]["status"] = "unknown"
            target.write_text(render([(malicious, probe)]), encoding="utf-8")
            page.reload()
            assert page.locator("output").inner_text() == "1 / 1 件"
            assert not page.locator("img").count()
            assert visible(page, "trace")[0][0] == malicious
            assert visible(page, "trace")[0][3:5] == ["passed", "unknown"]
            context.close()
            assert not events, events
            print(width, len(expected), len(EXPECTED), "OK")
        browser.close()


if __name__ == "__main__":
    main()
