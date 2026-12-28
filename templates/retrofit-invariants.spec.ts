/**
 * Nasty Framework — Retrofit Geometry Invariants Template
 *
 * Companion to `templates/ui-invariants.spec.ts`. Copy into your product's
 * Playwright test directory and fill in `ROUTES` and `SELECTORS` for your app.
 * Every assertion maps to `references/retrofit-existing-app.md`; run these
 * against the BUILT artifact, not the mockup, and keep them in CI so later CSS
 * edits cannot silently reintroduce offsets, no-op toggles or stacking bugs.
 */
import { test, expect, type Page } from "@playwright/test";

const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 900 },
  { name: "tablet", width: 700, height: 840 },
  { name: "phone", width: 390, height: 844 },
] as const;

// Replace with your app's real routes and selectors.
const ROUTES = {
  document: "/#/handouts/example-doc-p1",
  home: "/#/",
};

const SELECTORS = {
  shell: ".shell",
  topBar: ".topbar",
  menuButton: "#menu-button",
  nav: "#nav",
  navGroupHeader: "#nav .nav-group, #nav .navgroup",
  rail: ".rail",
  railFoldStrip: ".rail-fold",
  railCollapse: "#rail-collapse",
  foldPaneButton: ".rail-fold button",
  composerFrame: ".composer-frame",
  composerSend: ".composer-frame .send-button",
  drawer: ".bottom-drawer",
  backdrop: ".menu-backdrop",
  canvas: ".canvas",
  docSection: ".document-section",
  docImage: ".document-section img",
};

async function openMenu(page: Page) {
  await page.click(SELECTORS.menuButton);
  await page.waitForTimeout(250);
}

test.describe("retrofit geometry invariants", () => {
  for (const vp of VIEWPORTS) {
    test(`menu opens full navigation flush under the top bar (${vp.name})`, async ({ page }) => {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      await page.goto(ROUTES.home);
      await openMenu(page);
      // The slide-over carries grouped entries, not just top-level sections.
      expect(await page.locator(SELECTORS.navGroupHeader).count()).toBeGreaterThan(0);
      const geo = await page.evaluate((sel) => {
        const nav = document.querySelector(sel.nav);
        const bar = document.querySelector(sel.topBar);
        const n = nav.getBoundingClientRect();
        const b = bar.getBoundingClientRect();
        return { navTop: Math.round(n.top), barBottom: Math.round(b.bottom), open: nav.classList.contains("open") };
      }, SELECTORS);
      expect(geo.open).toBe(true);
      expect(geo.navTop).toBe(geo.barBottom); // flush: no legacy margin offset
    });
  }

  test("locked shell never scrolls; canvas scrolls inside itself", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(ROUTES.document);
    await page.waitForTimeout(400);
    const before = await page.evaluate((sel) => {
      const s = document.querySelector(sel.shell);
      return { sh: s.scrollHeight, ch: s.clientHeight, st: s.scrollTop };
    }, SELECTORS);
    expect(before.sh).toBeLessThanOrEqual(before.ch + 1);
    await page.evaluate((sel) => {
      document.querySelector(sel.canvas).scrollTo(0, 99999);
    }, SELECTORS);
    await page.waitForTimeout(200);
    const after = await page.evaluate((sel) => {
      const s = document.querySelector(sel.shell);
      const c = document.querySelector(sel.canvas);
      return { st: s.scrollTop, moved: c.scrollTop > 0 };
    }, SELECTORS);
    expect(after.st).toBe(0);
    expect(after.moved).toBe(true);
  });

  test("collapsed rail is a folded icon strip, not display:none", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(ROUTES.document);
    await page.waitForTimeout(400);
    await page.click(SELECTORS.railCollapse);
    await page.waitForTimeout(250);
    const folded = await page.evaluate((sel) => {
      const rail = document.querySelector(sel.rail);
      const strip = document.querySelector(sel.railFoldStrip);
      return {
        width: Math.round(rail.getBoundingClientRect().width),
        stripDisplay: getComputedStyle(strip).display,
      };
    }, SELECTORS);
    expect(folded.width).toBeLessThanOrEqual(56);
    expect(folded.stripDisplay).not.toBe("none");
    // A folded icon expands the rail and selects its pane.
    await page.click(`${SELECTORS.foldPaneButton}`);
    await page.waitForTimeout(250);
    const expanded = await page.evaluate(
      (sel) => Math.round(document.querySelector(sel.rail).getBoundingClientRect().width),
      SELECTORS,
    );
    expect(expanded).toBeGreaterThan(200);
  });

  test("send control lives inside the composer frame", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto(ROUTES.document);
    await page.waitForTimeout(400);
    const inside = await page.evaluate(
      (sel) => !!document.querySelector(`${sel.composerFrame} ${sel.composerSend}`),
      SELECTORS,
    );
    expect(inside).toBe(true);
  });

  test("stacking ladder: menu above drawer, backdrop above drawer", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(ROUTES.document);
    await page.waitForTimeout(400);
    await openMenu(page);
    const hits = await page.evaluate((sel) => {
      const pick = (x: number, y: number) => {
        const el = document.elementFromPoint(x, y);
        return el ? (el.id || el.className || el.tagName) : null;
      };
      const navBox = document.querySelector(sel.nav).getBoundingClientRect();
      return {
        overMenu: pick(Math.round(navBox.width / 2), Math.round(navBox.bottom - 80)),
        overBackdrop: pick(window.innerWidth - 30, Math.round(navBox.bottom - 80)),
      };
    }, SELECTORS);
    expect(hits.overBackdrop).toContain("backdrop");
    expect(String(hits.overMenu)).not.toContain("backdrop");
  });

  test("missing page asset shows a visible failure state, not a blank box", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.route("**/example-doc/pages/001.*", (route) => route.abort());
    await page.goto(ROUTES.document);
    await page.waitForTimeout(600);
    const failed = await page.evaluate((sel) => {
      const section = document.querySelector(sel.docSection);
      return section.classList.contains("img-failed") || !!section.querySelector(".asset-failure");
    }, SELECTORS);
    expect(failed).toBe(true);
  });
});