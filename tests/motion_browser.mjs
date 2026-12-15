import { chromium } from "playwright";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";

const browser = await chromium.launch({ headless: true });
await mkdir("motion-screenshots", { recursive: true });
try {
  for (const colorScheme of ["light", "dark"]) {
    for (const reducedMotion of ["no-preference", "reduce"]) {
      for (const width of [360, 800]) {
        const page = await browser.newPage({ viewport: { width, height: 1000 }, colorScheme, reducedMotion });
        await page.goto("http://127.0.0.1:8766/preview.html");
        const images = page.locator("picture img");
        assert.equal(await images.count(), 2);
        await page.waitForFunction(() => Array.from(document.images).every(i => i.complete && i.naturalWidth === 620));
        for (const name of ["atlas", "activity"]) {
          const image = images.nth(name === "atlas" ? 0 : 1);
          const expected = name + "-" + colorScheme + (reducedMotion === "reduce" ? "-static" : "") + ".svg";
          assert.ok((await image.evaluate(i => i.currentSrc)).endsWith(expected));
        }
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        await page.screenshot({ path: "motion-screenshots/" + colorScheme + "-" + reducedMotion + "-" + width + ".png", fullPage: true });
        await page.close();
      }
    }
  }
  // In an SVG document, finite SMIL animation must really change a data-driven
  // overlay; static files must not contain animation elements at all.
  const page = await browser.newPage({ reducedMotion: "no-preference" });
  await page.goto("http://127.0.0.1:8766/activity-dark.svg");
  const values = await page.evaluate(() => {
    const root = document.documentElement;
    root.pauseAnimations();
    const overlay = document.querySelector(".motion");
    if (!overlay) throw new Error("Fixture must have observed activity");
    const start = Number(overlay.querySelector("animate").getAttribute("begin").replace("s",""));
    root.setCurrentTime(0);
    const before = overlay.opacity.animVal;
    root.setCurrentTime(start + 0.4);
    const during = overlay.opacity.animVal;
    root.setCurrentTime(4);
    return [before, during, overlay.opacity.animVal];
  });
  assert.ok(values[1] > values[0] && values[2] === 0, JSON.stringify(values));
  await page.goto("http://127.0.0.1:8766/activity-dark-static.svg");
  assert.equal(await page.locator("animate").count(), 0);
  await page.close();
} finally {
  await browser.close();
}
