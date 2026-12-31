"""Test the trusted local two-position WebGL fixture, with no network or sibling assets."""
import json
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    require(len(sys.argv) == 3, "expected FIXTURE.html CHROMIUM_EXECUTABLE")
    path, executable = map(Path, sys.argv[1:])
    require(path.is_file() and not path.is_symlink(), "expected a regular local fixture")
    path = path.resolve()
    require(len(list(path.parent.iterdir())) == 1, "fixture directory must contain only the HTML file")
    require(executable.is_file(), "Chromium executable missing")

    from playwright.sync_api import sync_playwright

    url = path.as_uri()
    external, errors = [], []

    def on_request(request):
        if request.url != url or request.resource_type != "document":
            external.append(request.resource_type)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(executable.resolve()), headless=True,
                                     args=["--use-gl=angle", "--use-angle=swiftshader",
                                           "--enable-unsafe-swiftshader"])
        try:
            context = browser.new_context(offline=True, service_workers="block")
            context.on("request", on_request)
            context.on("weberror", lambda event: errors.append(str(event.error)))
            context.on("console", lambda msg: errors.append("console") if msg.type == "error" else None)
            page = context.new_page()
            page.on("websocket", lambda ws: external.append("websocket"))
            page.set_default_timeout(10_000)

            def check(left, label):
                require(page.url == url and len(context.pages) == 1, f"{label}: unexpected navigation")
                values = page.evaluate("() => [window.pixel(40,50)[1], window.pixel(120,50)[1]]")
                require(all(type(v) in (int, float) and 0 <= v <= 255 for v in values),
                        f"{label}: invalid sample values")
                require([v > 240 for v in values] == [left, not left], f"{label}: pixel check failed")

            page.goto(url)
            page.wait_for_function("typeof window.pixel === 'function'")
            check(True, "initial")
            page.keyboard.press("ArrowRight")
            check(False, "move")
            page.keyboard.press("KeyR")
            check(True, "reset")
            page.keyboard.press("ArrowRight")
            check(False, "before reload")
            page.reload()
            page.wait_for_function("typeof window.pixel === 'function'")
            check(True, "reload")
            context.close()
            require(not errors, f"{len(errors)} browser errors")
            require(not external, f"{len(external)} unexpected requests")
            report = dict(browser=browser.version, file_bytes=path.stat().st_size,
                          external_requests=0, errors=0, checks="initial,input,reset,reload",
                          mode="offline Chromium with SwiftShader requested")
        finally:
            browser.close()
    print(json.dumps(report))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"FAIL singlefile_probe: {exc}") from exc
