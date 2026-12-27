/**
 * Nasty Framework — Executable UI Layout Invariants Template
 *
 * Copy into your product's Playwright test directory and fill in `ROUTES` and
 * `SELECTORS` for your app. Every assertion maps directly to a spatial contract
 * in `references/workbench-ux.md` and `templates/wireframes/shell-3tier.html`.
 */
import { test, expect, type Page } from "@playwright/test";

const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 900 },
  { name: "foldable", width: 700, height: 840 },
  { name: "phone", width: 390, height: 844 },
] as const;

// Replace with your app's real routes and selectors.
const ROUTES = {
  entitySection: "/#/workspace/ws_cs_1042/overview",
  workspaceFiles: "/#/workspace/ws_cs_1042/workspace",
  board: "/#/board",
};

const SELECTORS = {
  topBarControls: ".topbar button, .topbar select, .entity-bar button, .entity-bar select",
  entityHeaderTitle: ".workspace-project-header h1",
  nestedDuplicateHeader: ".workspace-content .page-header .page-title",
  firstContentCard: ".workspace-content .card",
  railActionButtons: ".agent-panel-actions .icon-btn, .agent-rail-strip .agent-rail-btn",
  boardHeader: ".kb-page-header",
  boardScroller: ".kb-board-wrap",
  workspaceDuplicateRail: ".workbench-rail-strip, [data-testid='workbench-phone-terminal-gate']",
  composerFrame: ".composer-frame, [data-testid='ops-composer']",
  composerInput: ".composer-frame textarea, [data-testid='ops-composer-input']",
  contextChip: ".context-chip, [data-testid='ops-context-chip']",
  timelineRow: ".timeline-row, [data-testid='ops-timeline-row']",
};

async function assertNoSiblingCollisions(page: Page, selector: string) {
  const collisions = await page.evaluate((sel) => {
    const els = Array.from(document.querySelectorAll<HTMLElement>(sel)).filter((el) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== "hidden";
    });
    const hits: string[] = [];
    for (let i = 0; i < els.length; i++) {
      const a = els[i].getBoundingClientRect();
      for (let j = i + 1; j < els.length; j++) {
        const b = els[j].getBoundingClientRect();
        const overlapX = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const overlapY = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (overlapX > 2 && overlapY > 2) {
          hits.push(`${els[i].textContent?.trim() || i} <-> ${els[j].textContent?.trim() || j}`);
        }
      }
    }
    return hits;
  }, selector);
  expect(collisions, `Overlapping controls for ${selector}`).toEqual([]);
}

for (const vp of VIEWPORTS) {
  test.describe(`NASTY UI invariants @ ${vp.name} (${vp.width}x${vp.height})`, () => {
    test.use({ viewport: { width: vp.width, height: vp.height } });

    test("no colliding top-bar or entity-bar controls", async ({ page }) => {
      await page.goto(ROUTES.entitySection);
      await assertNoSiblingCollisions(page, SELECTORS.topBarControls);
    });

    test("single unified entity header aligned with content cards", async ({ page }) => {
      await page.goto(ROUTES.entitySection);
      const dupVisible = await page.locator(SELECTORS.nestedDuplicateHeader).evaluateAll((nodes) =>
        nodes.some((n) => {
          const r = n.getBoundingClientRect();
          return r.width > 0 && r.height > 0 && getComputedStyle(n).display !== "none";
        }),
      );
      expect(dupVisible, "Embedded child page must not render a duplicate title").toBe(false);

      const alignment = await page.evaluate(
        ({ hSel, cSel }) => {
          const h = document.querySelector(hSel)?.getBoundingClientRect();
          const c = document.querySelector(cSel)?.getBoundingClientRect();
          if (!h || !c) return null;
          return Math.abs(h.left - c.left);
        },
        { hSel: SELECTORS.entityHeaderTitle, cSel: SELECTORS.firstContentCard },
      );
      if (alignment !== null) {
        expect(alignment, "Header title and first card left edge must align within 2px").toBeLessThanOrEqual(2);
      }
    });

    test("rail and panel-header icon buttons share uniform square dimensions", async ({ page }) => {
      await page.goto(ROUTES.entitySection);
      const sizes = await page.locator(SELECTORS.railActionButtons).evaluateAll((nodes) =>
        nodes
          .map((n) => n.getBoundingClientRect())
          .filter((r) => r.width > 0 && r.height > 0)
          .map((r) => `${Math.round(r.width)}x${Math.round(r.height)}`),
      );
      const unique = new Set(sizes);
      expect(unique.size, `Expected uniform icon button sizes, got: ${[...unique].join(", ")}`).toBeLessThanOrEqual(1);
    });

    test("workspace route never duplicates the rail or drawer placeholder", async ({ page }) => {
      await page.goto(ROUTES.workspaceFiles);
      await expect(page.locator(SELECTORS.workspaceDuplicateRail)).toHaveCount(0);
    });
  });
}

test.describe("NASTY phone board invariants (390x844)", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("mobile filter bar stays <= 96px (max 2 rows) and board scrolls horizontally", async ({ page }) => {
    await page.goto(ROUTES.board);
    const headerHeight = await page.locator(SELECTORS.boardHeader).evaluate((el) => el.getBoundingClientRect().height);
    expect(headerHeight, "Mobile board header must stay within 2-row budget").toBeLessThanOrEqual(96);

    const scroll = await page.locator(SELECTORS.boardScroller).evaluate((el) => {
      const before = el.scrollLeft;
      el.scrollLeft = 300;
      return { clientWidth: el.clientWidth, scrollWidth: el.scrollWidth, before, after: el.scrollLeft };
    });
    if (scroll.scrollWidth > scroll.clientWidth) {
      expect(scroll.after, "Horizontal board container must actually scroll").toBeGreaterThan(scroll.before);
    }
  });
});

// Optional capabilities: explicit-context + episode-timeline. Fill SELECTORS
// only if your product adopts them; otherwise delete this block.
test.describe("NASTY explicit-context & episode-timeline invariants", () => {
  test("composer is one frame with a frameless textarea and ghost controls", async ({ page }: { page: Page }) => {
    await page.goto(ROUTES.entitySection);
    const frame = await page.locator(SELECTORS.composerFrame).evaluate((el: HTMLElement) => {
      const css = getComputedStyle(el);
      const input = el.querySelector("textarea");
      const inputCss = input ? getComputedStyle(input) : null;
      return { radius: parseFloat(css.borderTopLeftRadius), inputBorder: inputCss?.borderTopWidth ?? "0" };
    });
    expect(frame.radius, "Composer frame must be rounded (>=10px)").toBeGreaterThanOrEqual(10);
    expect(parseFloat(frame.inputBorder), "Textarea inside the frame must be frameless").toBe(0);
  });

  test("context chips are removable and removing one keeps the draft", async ({ page }: { page: Page }) => {
    await page.goto(ROUTES.entitySection);
    const chip = page.locator(SELECTORS.contextChip).first();
    if ((await chip.count()) === 0) return; // product has no chip attached yet
    await page.locator(SELECTORS.composerInput).fill("draft stays");
    const before = await page.locator(SELECTORS.contextChip).count();
    await chip.locator("button").first().click();
    expect(await page.locator(SELECTORS.contextChip).count()).toBe(before - 1);
    await expect(page.locator(SELECTORS.composerInput)).toHaveValue("draft stays");
  });

  test("timeline rows offer at most add-as-context and open", async ({ page }: { page: Page }) => {
    await page.goto(ROUTES.entitySection);
    const rows = page.locator(SELECTORS.timelineRow);
    const count = await rows.count();
    for (let i = 0; i < count; i += 1) {
      const buttons = await rows.nth(i).locator("button").count();
      expect(buttons, `Timeline row ${i} must offer <= 2 actions`).toBeLessThanOrEqual(2);
    }
  });
});
