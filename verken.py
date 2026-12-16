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
seen={}; 
for u in list(dict.fromkeys(js)): seen[u]=get(u)[2]
alle=set()
for u,t in list(seen.items()):
    for x in re.findall(r'["\'](?:\./|assets/|/assets/)([\w\-.]+\.js)["\']',t): alle.add(B+"/assets/"+x)
p("chunks",len(alle),sorted(x.split("/")[-1] for x in alle))

for u in sorted(alle):
    if u not in seen: seen[u]=get(u)[2]
urls=set()
for u,t in seen.items():
    f=u.split("/")[-1]
    for m in re.finditer(r'termsOfUsageUrl|loadLocaleMessages|setLocaleMessage|/locales?/|api/lex/[\w/\-${}.]*|i18n/[\w/\-${}.]*',t):
        p(f,"..",red(t[max(0,m.start()-150):m.end()+260]).replace("\n"," "))
    for m in re.finditer(r'termsOfUsageUrl["\']?\s*:\s*["\'`]([^"\'`]+)',t): urls.add(m.group(1))
p("TERMSURLS",urls)
import html
for x in urls:
    s,c,t=get(urllib.parse.urljoin(B,x)); p("\nTERMS",x,s,c,len(t)); p(re.sub(r"\s+"," ",html.unescape(re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>"," ",t)))[:15000])
