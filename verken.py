import re,urllib.request,urllib.error,urllib.parse,time
B="https://www.publicprocurement.be"; out=open("diag.txt","w")
def get(u):
    time.sleep(0.5)
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Aanbestedingsmonitor/1.0 (Adjudica; 1x per dag)"}),timeout=40); return r.status,r.headers.get("content-type"),r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code,"",e.read().decode("utf-8","replace")
    except Exception as e: return 0,"",str(e)
red=lambda t:re.sub(r'(?i)((?:secret|password|token)["\']?\s*[:=]\s*["\'])[^"\']+',r'\1<weg>',t)
def p(*a): print(*a,file=out)
s,c,r=get(B+"/robots.txt"); p("ROBOTS",s,c,r[:1500])
s,c,h=get(B+"/"); p("INDEX",s,red(h)[:4000])
js=[urllib.parse.urljoin(B+"/",x) for x in re.findall(r'(?:src|href)="([^"]+\.js)"',h)]
seen=set()
while js and len(seen)<40:
    u=js.pop(0)
    if u in seen or not u.startswith(B): continue
    seen.add(u); s,c,t=get(u); p("\n##",u,s,len(t))
    if len(t)<3000: p(red(t))
    for m in re.finditer(r'search/publications|client_credentials|(?i:terms[-_ ]?of[-_ ]?use|terms[-_ ]?and[-_ ]?conditions|gebruiksvoorwaarden|conditions d.utilisation|robots?\b|scrap(?:e|ing)|automated)',t):
        p("  ..",red(t[max(0,m.start()-200):m.end()+300]).replace("\n"," "))
