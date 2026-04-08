import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto("http://localhost:8501")
        await page.wait_for_timeout(5000)

        # Take a screenshot to check Tooltip and Traffic Lights
        await page.screenshot(path="/home/jules/verification/refinements_check.png", full_page=True)

        # Look for the Non-earned Share help icon
        help_icon = await page.query_selector('div[data-testid="stMetric"] svg')
        if help_icon:
            print("Metric help icon found.")

        # Check if the table has status emojis
        content = await page.content()
        if '🔴 RED' in content or '🟡 AMBER' in content or '🟢 GREEN' in content:
            print("Status indicators found in table.")

        await browser.close()

asyncio.run(main())
