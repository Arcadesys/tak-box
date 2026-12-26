// node shot.mjs PORT WIDTH HEIGHT OUT.png : screenshot the shared three.js scene page
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const [port, width, height, out] = process.argv.slice(2);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: +width, height: +height } });
await page.goto(`http://127.0.0.1:${port}/index.html`);
await page.waitForFunction('window.DONE === true', null, { timeout: 60000 });
await page.locator('canvas').screenshot({ path: out });
await browser.close();
