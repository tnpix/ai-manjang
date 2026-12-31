#!/usr/bin/env python3
"""GenRank.com API로 'AI 만장일치' 정적 사이트를 만든다. 키는 환경변수 GENRANK_API_KEY."""
import html, json, os, sys, time, urllib.request, urllib.error

BASE = "https://www.genrank.com/api/v2"
LIMIT = int(os.environ.get("MAX_CATEGORIES", "20"))   # 지수 전체를 다시 배포하지 않도록 일부 업종만
AGREE = 0.2   # 5번 중 1번 이상이면 '자주 말한다'로 본다
SITE = os.environ.get("SITE_URL", "").rstrip("/")


def get(path):
    req = urllib.request.Request(BASE + path, headers={
        "Authorization": "Bearer " + os.environ["GENRANK_API_KEY"],
        "User-Agent": "ai-manjang/1.0"})
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(2.2)  # 분당 30회 한도
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(int(e.headers.get("Retry-After", "60")) + 1)
    raise RuntimeError("호출 한도: " + path)


def analyze(matrix):
    surfaces = [s for s in matrix["surfaces"] if s["role"] == "scored"]
    ids = {s["model_id"]: s["name"] for s in surfaces}
    agreed, solo = [], []
    for row in matrix["rows"]:
        rates = {c["model_id"]: c["mentions"] / c["trials"]
                 for c in row["cells"] if c["model_id"] in ids and c["trials"]}
        if len(rates) < 2:
            continue
        said = [m for m, v in rates.items() if v > 0]
        often = [m for m, v in rates.items() if v >= AGREE]
        item = {"name": row["name"], "avg": sum(rates.values()) / len(rates),
                "said": len(said), "who": [ids[m] for m in often], "n": len(rates)}
        if len(said) >= len(rates) - 1 and len(said) >= 2:
            agreed.append(item)
        elif len(often) == 1:
            solo.append(item)
    key = lambda x: (-x["said"], -x["avg"])
    return {"ai": list(ids.values()), "agreed": sorted(agreed, key=key)[:5], "solo": sorted(solo, key=key)[:5]}


CSS = """*{box-sizing:border-box}body{margin:0;background:#f5f5f7;color:#1d1d1f;font:18px/1.7 -apple-system,'Apple SD Gothic Neo',sans-serif}
main{max-width:640px;margin:0 auto;padding:40px 20px}h1{font-size:34px;line-height:1.3;margin:0 0 8px}h2{font-size:22px;margin:40px 0 12px}
a{color:#0066cc;text-decoration:none}.card{background:#fff;border-radius:18px;padding:18px 20px;margin:10px 0;display:block;color:inherit}
.card b{font-size:20px}.sub{color:#6e6e73;font-size:16px}button{font:inherit;border:0;border-radius:999px;background:#0066cc;color:#fff;padding:12px 24px;margin-top:24px}
footer{margin-top:48px;color:#6e6e73;font-size:15px}"""

SHARE = """<button onclick="(navigator.share?navigator.share({title:document.title,url:location.href}):navigator.clipboard.writeText(location.href).then(()=>this.textContent='주소를 복사했어요'))">친구에게 보내기</button>"""


def page(path, title, desc, body):
    canon = f'<link rel="canonical" href="{SITE}/{path}">' if SITE else ""
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(desc)}">
<meta property="og:title" content="{html.escape(title)}"><meta property="og:description" content="{html.escape(desc)}">{canon}
<style>{CSS}</style></head><body><main>{body}
<footer>출처: <a href="https://www.genrank.com/ko-kr">GenRank.com</a><br>
GenRank.com의 조사 결과를 이 사이트가 다시 묶어 보여 드려요. AI가 이름을 말했다는 뜻이고, 품질을 보증하지는 않아요.</footer></main></body></html>"""


def cards(items, solo=False):
    if not items:
        return '<p class="sub">이번 주에는 해당하는 곳이 없어요.</p>'
    out = []
    for x in items:
        if solo:
            who = f"{x['who'][0]}만 자주 말해요"
        elif x["said"] == x["n"]:
            who = f"AI {x['n']}곳이 모두 말해요"
        else:
            who = f"AI {x['n']}곳 중 {x['said']}곳이 말해요"
        out.append(f'<div class="card"><b>{html.escape(x["name"])}</b><div class="sub">{html.escape(who)} · 평균 {round(x["avg"]*100)}%</div></div>')
    return "".join(out)


def render(results, out="site"):
    os.makedirs(out + "/c", exist_ok=True)
    links, urls = [], [""]
    for r in results:
        name, path = r["name"], f"c/{r['key']}.html"
        top = r["agreed"][0]["name"] if r["agreed"] else None
        desc = f"{name}: AI들이 가장 입을 모은 곳은 {top}" if top else f"{name}: AI끼리 의견이 갈려요"
        body = (f'<p><a href="../">처음으로</a></p><h1>{html.escape(name)},<br>AI는 어디를 말할까?</h1>'
                f'<p class="sub">{html.escape(", ".join(r["ai"]))}에게 물어본 결과예요.</p>'
                f'<h2>거의 모두가 말한 곳</h2>{cards(r["agreed"])}<h2>한 곳만 말한 곳</h2>{cards(r["solo"], True)}{SHARE}')
        open(f"{out}/{path}", "w", encoding="utf-8").write(page(path, f"{name} AI 만장일치", desc, body))
        links.append(f'<a class="card" href="{path}"><b>{html.escape(name)}</b><div class="sub">{html.escape(desc.split(": ",1)[1])}</div></a>')
        urls.append(path)
    body = '<h1>AI 만장일치</h1><p>AI마다 말이 다를 때, 모두가 똑같이 꼽은 곳만 골라 드려요.</p>' + "".join(links) + SHARE
    open(f"{out}/index.html", "w", encoding="utf-8").write(page("", "AI 만장일치: AI가 모두 꼽은 곳", "AI들이 똑같이 꼽은 곳과 혼자만 꼽은 곳을 나눠 보여 드려요.", body))
    if SITE:
        xml = "".join(f"<url><loc>{SITE}/{u}</loc></url>" for u in urls)
        open(f"{out}/sitemap.xml", "w").write(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{xml}</urlset>')


def main():
    cats = get("/categories?language=ko")["categories"]
    wanted = [k for k in os.environ.get("CATEGORIES", "").split(",") if k]
    if wanted:
        cats = [c for c in cats if c["key"] in wanted]
    else:
        parents = {c.get("parent_key") for c in cats}
        leaves = [c for c in cats if c["key"] not in parents and c.get("questions")]
        print("전체 업종", len(cats), "말단 업종", len(leaves))
        cats = sorted(leaves, key=lambda c: (-(c.get("questions") or 0), -(c.get("brands") or 0)))[:LIMIT]
    results = []
    for c in cats:
        try:
            m = get(f"/categories/{c['key']}/matrix?language=ko")
            r = analyze(m)
            print(c["key"], "surfaces", len(r["ai"]), "rows", len(m["rows"]), "agreed", len(r["agreed"]), "solo", len(r["solo"]))
        except Exception as e:  # 한 업종이 실패해도 나머지는 만든다
            print("건너뜀", c["key"], e, file=sys.stderr)
            continue
        if r["agreed"] or r["solo"]:
            results.append({"key": c["key"], "name": c["name_ko"], **r})
    if not results:
        sys.exit("보여 줄 데이터가 없어 배포를 멈춥니다")
    render(results)
    print(len(results), "업종 생성")


if __name__ == "__main__":
    main()
