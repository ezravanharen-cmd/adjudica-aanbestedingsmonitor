import json,re
from playwright.sync_api import sync_playwright
out=open("diag.txt","w")
def p(*a): print(*a,file=out,flush=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(locale="nl-BE").new_page()
    def resp(r):
        if "/api/sea/" in r.url:
            q=r.request
            p("REQ",q.method,r.url,r.status,"BODY",q.post_data,"HEADERS",{k:("<weg>" if k=="authorization" else v) for k,v in q.headers.items()})
            try: p("RESP",json.dumps(r.json(),ensure_ascii=False)[:6000])
            except Exception as e: p("RESP?",e)
    pg.on("response",resp)
    pg.goto("https://www.publicprocurement.be/",wait_until="networkidle",timeout=90000)
    p("URL",pg.url); p(pg.inner_text("body")[:3000])
    links=pg.eval_on_selector_all("a","e=>e.map(x=>[x.innerText.trim(),x.href])"); p("LINKS",links)
    terms=[h for t,h in links if re.search(r"(?i)voorwaard|terms|conditions|disclaimer",t+h)]
    try:
        pg.goto("https://www.publicprocurement.be/bda",wait_until="networkidle",timeout=90000); p("BDA",pg.url,pg.inner_text("body")[:2500])
    except Exception as e: p("BDA fout",e)
    for h in dict.fromkeys(terms):
        try:
            if h.lower().split("?")[0].endswith(".pdf"):
                r=pg.request.get(h); open("terms.pdf","wb").write(r.body()); import subprocess
                p("\nTERMS",h,r.status); p(subprocess.run(["pdftotext","-layout","terms.pdf","-"],capture_output=True,text=True).stdout[:30000])
            else:
                pg.goto(h,wait_until="networkidle",timeout=60000); p("\nTERMS",h,pg.url); p(pg.inner_text("body")[:30000])
        except Exception as e: p("TERMS fout",h,e)
