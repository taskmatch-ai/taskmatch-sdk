// Run from the repository root with Playwright and Chrome available.
// Exercise only the checked-out HTML, never a remote site or an account.
const assert = require("node:assert/strict")
const path = require("node:path")
const { pathToFileURL } = require("node:url")
const { chromium } = require("playwright")

async function smoke(browser, width, height, lang) {
  const page = await browser.newPage({ viewport: { width, height }, offline: true })
  page.setDefaultTimeout(5000)
  const errors = []
  page.on("pageerror", e => errors.push(e.message))
  page.on("request", r => {
    if (/^https?:/.test(r.url())) errors.push("Unexpected network request")
  })
  const file = pathToFileURL(path.resolve("docs/index.html"))
  file.searchParams.set("lang", lang)
  await page.goto(file.href)
  const state = async () => JSON.parse(await page.locator("#json").innerText())
  const layout = async () => {
    assert.equal(await page.locator("html").getAttribute("lang"), lang)
    const size = await page.evaluate(() => document.documentElement.scrollWidth)
    assert.ok(size <= width, "Horizontal overflow at " + width)
    const url = new URL(await page.locator("#register").getAttribute("href"))
    assert.equal(url.origin + url.pathname, "https://taskmatch.ai/register")
    assert.equal(url.searchParams.get("intent"), "executor")
    assert.equal(url.searchParams.get("utm_content"), "translation_lab_" + lang)
  }
  await layout()
  const cases = [[["order_id"], []], [[], ["amount"]], [["time"], ["heure"]]]
  for (const [missing, extra] of cases) {
    assert.deepEqual(await state(), { needs_review: true, missing, extra })
    await page.click("#fix")
    assert.deepEqual(await state(), { needs_review: false, missing: [], extra: [] })
    await layout()
    await page.click("#next")
  }
  assert.match(await page.locator("#progress").innerText(), /^3\/3/)
  await page.click("#reset")
  assert.equal((await state()).needs_review, true)
  const field = page.locator("#translation")
  await field.fill("Commande {order_id} pour {name}.")
  assert.equal((await state()).needs_review, false)
  await page.click("#language")
  lang = lang === "en" ? "fr" : "en"
  await layout()
  assert.equal(await field.inputValue(), "Commande {order_id} pour {name}.")
  for (const invalid of ["", "Bonjour {", "{{name}}", "{user.name}"]) {
    await field.fill(invalid)
    assert.equal((await state()).error, "invalid_input")
  }
  assert.deepEqual(errors, [])
  console.log(width + "x" + height + " passed. Three corrections, reset, reordered fields, language, attribution, invalid input, no remote requests.")
  await page.close()
}

async function main() {
  const browser = await chromium.launch({channel: "chrome"})
  try {
    await smoke(browser, 1440, 900, "en")
    await smoke(browser, 390, 844, "fr")
    await smoke(browser, 320, 640, "en")
  } finally {
    await browser.close()
  }
}
main().catch(error => {
  console.error(error)
  process.exitCode = 1
})
