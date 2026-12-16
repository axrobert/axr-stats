import { chromium } from "playwright";
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";

const browser = await chromium.launch({ headless: true });
await mkdir("motion-screenshots", { recursive: true });
try {
  for (const colorScheme of ["light", "dark"]) {
    for (const reducedMotion of ["no-preference", "reduce"]) {
      for (const width of [320, 480, 800, 1280]) {
        const page = await browser.newPage({ viewport: { width, height: 1000 }, colorScheme, reducedMotion });
        await page.goto("http://127.0.0.1:8766/preview.html");
        const images = page.locator("picture img");
        assert.equal(await images.count(), 6);
        await page.waitForFunction(() => Array.from(document.images).every(i => i.complete && i.naturalWidth > 0));
        for (const [index, name] of ["avatar", "composition", "identity", "atlas", "activity", "terrain"].entries()) {
          const image = images.nth(index);
          const variant = ["avatar", "composition"].includes(name) && width <= 480 ? name + "-compact" : name;
          const expected = variant + "-" + colorScheme + (reducedMotion === "reduce" ? "-static" : "") + ".svg";
          assert.ok((await image.evaluate(i => i.currentSrc)).endsWith(expected), expected);
          assert.equal(await image.evaluate(i => i.naturalWidth), variant.endsWith("-compact") ? 360 : 620);
        }
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
        const geometry = await images.first().evaluate(i => ({ image: i.getBoundingClientRect().width, main: document.querySelector("main").getBoundingClientRect().width }));
        assert.ok(Math.abs(geometry.image - geometry.main) < 2, JSON.stringify(geometry));
        await page.screenshot({ path: "motion-screenshots/" + colorScheme + "-" + reducedMotion + "-" + width + ".png", fullPage: true });
        await page.close();
      }
    }
  }
  // Check the actual SVG text bounds at its native logical resolution.
  for (const name of ["composition-dark-static.svg", "composition-compact-dark-static.svg", "avatar-dark-static.svg", "avatar-compact-dark-static.svg"]) {
    const page = await browser.newPage();
    await page.goto("http://127.0.0.1:8766/" + name);
    const bad = await page.evaluate(() => {
      const box = document.documentElement.viewBox.baseVal;
      return Array.from(document.querySelectorAll("text")).filter(t => {
        const b = t.getBBox();
        return b.x < -.5 || b.y < -.5 || b.x+b.width > box.width+.5 || b.y+b.height > box.height+.5;
      }).map(t => t.textContent);
    });
    assert.deepEqual(bad, [], name);
    await page.close();
  }
  // Particle transforms and final opacity must really change in Chromium.
  const avatarPage = await browser.newPage({ reducedMotion: "no-preference", viewport: {width:620,height:196} });
  await avatarPage.goto("http://127.0.0.1:8766/avatar-dark.svg");
  const state = await avatarPage.evaluate(async () => {
    const root = document.documentElement;
    root.pauseAnimations();
    const particle = document.querySelector("#portrait-motion circle");
    if (document.querySelectorAll("#portrait-final circle").length !== 1672) throw new Error("Expected 48x48 circular sample");
    if (document.querySelectorAll("#portrait-motion animateTransform").length > 36) throw new Error("Too many animation timelines");
    const end = document.querySelector("#portrait-final circle");
    const at = async (time) => {
      root.setCurrentTime(time);
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const m = particle.getCTM(), f = end.getCTM();
      return {distance: Math.hypot(m.e-f.e, m.f-f.f), finalOpacity: Number(getComputedStyle(end.parentElement).opacity)};
    };
    return [await at(.1), await at(3), await at(10.8), await at(12.1)];
  });
  assert.ok(state[0].distance > 1 && state[0].finalOpacity < .01, JSON.stringify(state));
  assert.ok(state[1].distance < .1 && state[1].finalOpacity > .99, JSON.stringify(state));
  assert.ok(state[2].distance > 1 && state[2].finalOpacity < .01, JSON.stringify(state));
  assert.ok(Math.abs(state[0].distance-state[3].distance)<.2 && state[3].finalOpacity < .01, JSON.stringify(state));
  await avatarPage.evaluate(() => document.documentElement.setCurrentTime(4));
  await avatarPage.screenshot({path:"motion-screenshots/avatar-assembled.png"});
  await avatarPage.evaluate(() => document.documentElement.setCurrentTime(.7));
  await avatarPage.screenshot({path:"motion-screenshots/avatar-forming.png"});
  await avatarPage.evaluate(() => document.documentElement.setCurrentTime(10.8));
  await avatarPage.screenshot({path:"motion-screenshots/avatar-dispersing.png"});
  await avatarPage.emulateMedia({ reducedMotion: "reduce" });
  await avatarPage.reload();
  const reduced = await avatarPage.evaluate(() => ({
    motion: getComputedStyle(document.querySelector("#portrait-motion")).display,
    final: Number(getComputedStyle(document.querySelector("#portrait-final")).opacity)
  }));
  assert.equal(reduced.motion, "none");
  assert.equal(reduced.final, 1);
  await avatarPage.goto("http://127.0.0.1:8766/avatar-dark-static.svg");
  assert.equal(await avatarPage.locator("animate, animateTransform").count(), 0);
  await avatarPage.close();
  // In an SVG document, finite SMIL animation must really change a data-driven
  // overlay; static files must not contain animation elements at all.
  const page = await browser.newPage({ reducedMotion: "no-preference" });
  await page.goto("http://127.0.0.1:8766/activity-dark.svg");
  const values = await page.evaluate(async () => {
    const root = document.documentElement;
    root.pauseAnimations();
    const overlay = document.querySelector(".motion");
    if (!overlay) throw new Error("Fixture must have observed activity");
    const start = Number(overlay.querySelector("animate").getAttribute("begin").replace("s",""));
    const at = async (time) => {
      root.setCurrentTime(time);
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return Number(getComputedStyle(overlay).opacity);
    };
    return [await at(0), await at(start + 0.4), await at(4)];
  });
  assert.ok(values[0] < .01 && values[1] > .5 && values[2] < .01, JSON.stringify(values));
  await page.goto("http://127.0.0.1:8766/terrain-dark.svg");
  const terrainValues = await page.evaluate(async () => {
    const root = document.documentElement;
    root.pauseAnimations();
    const overlay = document.querySelector(".motion");
    const start = Number(overlay.querySelector("animate").getAttribute("begin").replace("s", ""));
    const at = async (time) => {
      root.setCurrentTime(time);
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      return Number(getComputedStyle(overlay).opacity);
    };
    return [await at(0), await at(start + .3), await at(4)];
  });
  assert.ok(terrainValues[0] < .01 && terrainValues[1] > .5 && terrainValues[2] < .01, JSON.stringify(terrainValues));
  await page.goto("http://127.0.0.1:8766/terrain-dark-static.svg");
  assert.equal(await page.locator("animate").count(), 0);
  await page.goto("http://127.0.0.1:8766/activity-dark-static.svg");
  assert.equal(await page.locator("animate").count(), 0);
  await page.close();
} finally {
  await browser.close();
}
