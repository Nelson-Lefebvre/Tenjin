import json,sys
from playwright.sync_api import sync_playwright
P={"github":"https://github.com/trycua/cua","wikipedia":"https://en.wikipedia.org/wiki/Microsoft_Windows","hn":"https://news.ycombinator.com","pydocs":"https://docs.python.org/3/library/json.html","osm":"https://www.openstreetmap.org/#map=13/48.85/2.35","bbc":"https://www.bbc.com/news","vscode":"https://vscode.dev","excalidraw":"https://excalidraw.com"}
JS="""()=>{const out=[];for(const e of document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=tab],[role=menuitem],[role=checkbox],[role=link],[role=treeitem],[role=option],[role=radio]')){const r=e.getBoundingClientRect();if(r.width<8||r.height<8||r.width>900||r.height>400)continue;const x=r.x+r.width/2,y=r.y+r.height/2;if(x<0||y<0||x>=innerWidth||y>=innerHeight)continue;const h=document.elementFromPoint(x,y);if(!h||!(e===h||e.contains(h)||h.contains(e)&&h.tagName!='BODY'&&h.tagName!='HTML'))continue;const s=getComputedStyle(e);if(s.visibility=='hidden'||+s.opacity==0)continue;out.push({box:[r.x,r.y,r.right,r.bottom],text:(e.innerText||'').trim().length>0})}return out}"""
if __name__=="__main__":
  with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome"); 
    for n,u in P.items():
        try:
            g=b.new_page(viewport={"width":1920,"height":1080},locale="en-US"); g.goto(u,wait_until="load",timeout=45000); g.wait_for_timeout(4000)
            g.screenshot(path=f"shots/{n}.png"); e=g.evaluate(JS); json.dump(e,open(f"shots/{n}.json","w")); print(n,len(e),"clickable",sum(not x["text"] for x in e),"icon-only"); g.close()
        except Exception as x: print(n,"ERR",str(x)[:150])
    b.close()
