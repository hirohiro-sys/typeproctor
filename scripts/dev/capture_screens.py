"""
개발용: 자동 입력(Playwright)으로 시험 시작 화면과 교수 대시보드를 캡처한다 (docs/screens/, 실험 로그 6e).
사람이 친 데이터가 아니며, 앱 동작 확인과 슬라이드용 화면을 만들 때만 사용했다.
전제: 앱이 http://localhost:8001 에서 실행 중이고 학번 2026001 이 등록되어 있을 것.
"""
import asyncio, random
from playwright.async_api import async_playwright
CODE = ".tie5Roanl"
async def type_code(page, rnd, base, hold):
    await page.click("#code")
    for ch in CODE:
        if ch == "R":
            await page.keyboard.down("Shift"); await page.keyboard.down("R"); await asyncio.sleep(rnd.uniform(*hold)); await page.keyboard.up("R"); await page.keyboard.up("Shift")
        else:
            await page.keyboard.down(ch); await asyncio.sleep(rnd.uniform(*hold)); await page.keyboard.up(ch)
        await asyncio.sleep(rnd.uniform(base*0.6, base*1.4)/1000)
    await page.keyboard.down("Enter"); await asyncio.sleep(hold[0]); await page.keyboard.up("Enter"); await asyncio.sleep(.25)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1100, "height": 760}, device_scale_factor=2)
        await pg.goto("http://localhost:8001/exam"); await pg.fill("#sid", "2026001")
        for name, base, hold in [("빠르고 짧게 누름", 50, (.03,.05)), ("느리고 길게 누름", 350, (.18,.28)), ("본인과 비슷", 120, (.05,.11))]:
            await type_code(pg, random.Random(3), base, hold); await asyncio.sleep(1)
            print(name, "|", await pg.inner_text("#result"), "|", await pg.inner_text("#detail"))
            if name == "느리고 길게 누름": await pg.screenshot(path="exam_review.png", full_page=True)
        await pg.goto("http://localhost:8001/teacher"); await asyncio.sleep(1.5)
        await pg.screenshot(path="teacher.png", full_page=True)
        await b.close()
asyncio.run(main())
