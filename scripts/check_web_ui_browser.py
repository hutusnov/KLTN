"""Optional browser checks. Run with Playwright, Chrome and this package installed."""

import argparse
import json
import re
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from netpolguard.ui import Workbench, create_server

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--screenshots", type=Path)
args = parser.parse_args()
if args.screenshots:
    args.screenshots.mkdir(exist_ok=False, parents=True)
with (
    tempfile.TemporaryDirectory() as td,
    create_server(
        Workbench(
            td,
            discovery={"context": "test-only", "namespaces": ["lab"]},
            model="test:1b",
            endpoint="http://127.0.0.1:11439",
        ),
        0,
    ) as server,
    sync_playwright() as pw,
):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    b = pw.chromium.launch(channel="chrome", headless=True)
    p = b.new_page(viewport={"width": 1366, "height": 850})
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(20000)
    p.goto("http://" + server.host)

    def ready():
        p.wait_for_selector("body:not(.busy)")
        assert not p.locator("#error").is_visible(), p.locator("#error").inner_text()

    def click(selector):
        p.click(selector)
        ready()

    def nav(page):
        click("nav [data-nav=" + page + "]")

    def snap(name):
        if args.screenshots:
            p.screenshot(path=str(args.screenshots / (name + ".png")))

    p.wait_for_selector("#list")
    ready()
    snap("overview")
    assert p.locator("#list tr").count() == 8
    p.select_option("#filter", "under-permission")
    assert p.locator("#list tr").count() == 1
    click("#list tr")
    click("#inspect")
    assert p.locator("details[open]").count() == 1
    click("#goPatch")
    click("#suggest")
    assert "candidate.yaml" in p.locator("#proposal").inner_text()
    assert "không còn quy tắc Ingress" not in p.locator("#proposal").text_content()
    p.select_option("#target", "r02")
    click("#suggest")
    assert "r03" in p.locator("#proposal").text_content()
    assert "không còn quy tắc Ingress" in p.locator("#proposal").text_content()
    snap("patch")
    policy = server.app.state("demo")["project"]["policy"]
    policy["spec"]["ingress"][0]["from"][0]["podSelector"]["matchLabels"]["app"] = (
        "checkout"
    )
    replies = [
        {"models": [{"name": "test:1b", "digest": "sha256:test"}]},
        {"details": {"family": "test"}},
        {"version": "test"},
        {
            "done": True,
            "done_reason": "stop",
            "message": {
                "content": json.dumps(
                    {"explanation": "Restore checkout", "policy": policy}
                )
            },
        },
    ]
    p.select_option("#target", "r02")
    with patch(
        "netpolguard.remediation.local.exchange", side_effect=replies
    ) as exchange:
        click("#modelSuggest")
        assert exchange.call_count == 4
        assert "Chưa kiểm chứng" in p.locator("#proposal").text_content()
        with p.expect_download() as proposal:
            click("#patchJson")
        assert (
            json.loads(proposal.value.path().read_text(encoding="utf8"))["provenance"][
                "provider"
            ]
            == "ollama-local"
        )
    nav("run")
    p.select_option("#mode", "s2")
    click("#plan")
    assert "2 / 8" in p.locator("#log").inner_text()
    click("#test")
    snap("s2")
    nav("history")
    click("#diff")
    assert "Chưa đo" in p.locator("#delta").inner_text()
    nav("projects")
    snap("library")
    click("[data-clone=demo]")
    assert p.locator(".edit tbody tr").count() == 8
    click("#review")
    assert "bản sao" in p.input_value("#version")
    nav("projects")
    assert p.locator("[data-sample]").count() == 7
    for field, ext in (("tam", "yaml"), ("oam", "json")):
        with p.expect_download() as sample:
            click(f"[data-{field}=minimal]")
        assert sample.value.suggested_filename == f"minimal-{field}.{ext}"
    click("[data-copy=minimal]")
    click("#toEdit")
    assert p.is_enabled("#review")
    nav("projects")
    click("[data-sample=teastore]")
    assert p.locator("#list tr").count() == 21
    nav("projects")
    click("[data-sample=both]")
    assert "48" in p.locator("#log").inner_text()
    nav("projects")
    click("[data-source=cluster]")
    info = server.app.handle(
        {
            "op": "inventory",
            "manifests": Path("examples/runtime/app.yaml").read_text(encoding="utf8"),
        }
    )
    with patch("netpolguard.ui.discover", return_value=info) as discover:
        p.fill("#readContext", "wrong")
        p.click("#discover")
        p.wait_for_selector("#error")
        discover.assert_not_called()
        click("#useContext")
        assert p.input_value("#readContext") == "test-only"
        click("#discover")
        discover.assert_called_once_with(
            {"context": "test-only", "namespaces": ["lab"]}
        )
        p.wait_for_selector("#toEdit")
        click("#backSource")
    click("[data-source=manifest]")
    p.set_input_files("#manifest", "examples/runtime/app.yaml")
    click("#draft")
    click("#toEdit")
    click("#add")
    assert p.locator("[data-key=source] option").count() == 4
    assert p.input_value("[data-key=expected]") == ""
    assert p.is_disabled("#review")
    p.fill("[data-key=port]", "65536")
    snap("errors")
    p.select_option("[data-key=destination]", "w1")
    assert p.input_value("[data-key=port]") == "8080"
    p.select_option("[data-key=expected]", "deny")
    click("#add")
    p.select_option("[data-i='1'][data-key=destination]", "w1")
    p.select_option("[data-i='1'][data-key=expected]", "allow")
    assert "Xung đột" in p.locator(".edit").inner_text()
    assert p.is_disabled("#exportTam")
    click("[data-delete='1']")
    click("#review")
    p.set_input_files("#attach", "examples/oam/match.json")
    expect(p.locator("#checkOam")).to_contain_text("OAM")
    assert p.is_disabled("#saveTam")
    p.set_input_files("#attach", [])
    click("#saveTam")
    assert p.is_disabled("#test")
    click("#plan")
    nav("projects")
    click("[data-source=files]")
    p.fill("#new [name=name]", "Shop CLI")
    p.fill("[name=tam]", "bad: [")
    p.wait_for_selector("#importCheck.fail")
    assert p.is_disabled("#new button[type=submit]")
    p.set_input_files("[data-upload=tam]", "examples/tam/minimal.yaml")
    p.set_input_files("[data-upload=oam]", "examples/oam/match.json")
    expect(p.locator("[name=oam]")).to_have_value(re.compile(".+"))
    click("#new button[type=submit]")

    click("#validate")
    click("#test")
    assert p.locator("#list tr").count() == 2
    nav("results")
    with p.expect_download() as dl:
        click('[data-art="oam.json"]')
    assert dl.value.suggested_filename == "oam.json"
    p.set_viewport_size({"width": 390, "height": 844})
    nav("home")
    snap("mobile")
    assert p.evaluate(
        'document.querySelector("main").scrollWidth<=document.querySelector("main").clientWidth'
    )
    assert not errors, errors
    print("Browser checks passed")
    b.close()
    server.shutdown()
