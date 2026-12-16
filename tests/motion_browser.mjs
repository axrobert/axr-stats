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
        assert.equal(await images.count(), 7);
        await page.waitForFunction(() => Array.from(document.images).every(i => i.complete && i.naturalWidth > 0));
        for (const [index, name] of ["avatar", "composition", "topology", "identity", "atlas", "activity", "terrain"].entries()) {
          const image = images.nth(index);
          const variant = ["avatar", "composition", "topology"].includes(name) && width <= 480 ? name + "-compact" : name;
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
  for (const shape of ["circle","square","rounded"]) {
    const page = await browser.newPage({reducedMotion:"no-preference"});
    await page.goto("http://127.0.0.1:8766/avatar-"+shape+"-dark.svg");
    const state = await page.evaluate(async () => {
      const root=document.documentElement; root.pauseAnimations();
      const dots=document.querySelectorAll("#portrait-final circle");
      const track=document.querySelector(".particle-cohort");
      const at=async(t)=>{root.setCurrentTime(t);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const m=track.getCTM();return Math.hypot(m.e,m.f)};
      return {count:dots.length, times:[await at(.1),await at(4),await at(10.8),await at(12.1)]};
    });
    assert.ok(shape==="circle"?state.count===1672:shape==="square"?state.count===2304:state.count>1672&&state.count<2304);
    assert.ok(state.times[0]>1&&state.times[1]<.1&&state.times[2]>1&&Math.abs(state.times[0]-state.times[3])<.2,JSON.stringify(state));
    await page.screenshot({path:"motion-screenshots/avatar-"+shape+".png"});
    await page.emulateMedia({reducedMotion:"reduce"});
    await page.reload();
    assert.equal(await page.locator(".particle-cohort").first().evaluate(e=>getComputedStyle(e).transform),"none");
    await page.goto("http://127.0.0.1:8766/avatar-"+shape+"-dark-static.svg");
    assert.equal(await page.locator("animate,animateTransform").count(),0);
    await page.close();
  }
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
