const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");

function fixture() {
  const nodes = {}, sent = [];
  const location = {};
  let cid, title, rev = 0;
  const element = () => ({value:"", reportValidity:()=>true, classList:{toggle(){}},appendChild(){},addEventListener(){}});
  const ctx = vm.createContext({
    URL,URLSearchParams,AbortSignal,location,
    window:{player:{getVideoInfo:()=>({cid})}},
    document:{
      createElement:element, getElementById:id=>nodes[id]??=element(),
      querySelector:s=>s.startsWith("h1")?{textContent:title}:null,
      scripts:[{textContent:"window.__playinfo__={};"}],
    },
    chrome:{
      tabs:{query:()=>[{id:1,url:location.href}],onUpdated:{addListener(){}}},
      storage:{local:{get(){},set(){}}},
      scripting:{executeScript:async ({func,args})=>[{result:await func(...args)}]},
    },
    fetch:async (url,opts)=>{
      const u = new URL(url);
      if (opts.method==="POST") {
        sent.push(JSON.parse(opts.body));
        return {ok:true,json:()=>({taskId:1})};
      }
      const bvid = u.searchParams.get("bvid");
      const base = bvid.endsWith("A")?10:20;
      const id = u.searchParams.get("cid");
      const track = (cid,n)=>({id:n,baseUrl:"https://media/"+cid+"_nb3-1-"+n+".m4s?r="+rev,
        backupUrl:["https://media/999-1.m4s"]});
      const data = id ? {dash:{video:[track(id,ctx.quality||80)],audio:[track(ctx.badAudio||id,30280)]}} :
        {bvid,aid:base,title:bvid,pages:[1,2].map(page=>({page,cid:base+page,part:"part"+page}))};
      if(id && ctx.race) cid++;
      return {ok:true,json:()=>({code:0,data})};
    }
  });
  vm.runInContext(fs.readFileSync("chrome_extension/popup.js","utf8"),ctx);
  function go(letter,p=1) {
    title="BV123456789"+letter;
    location.href="https://www.bilibili.com/video/"+title+"/?p="+p;
    cid=(letter==="A"?10:20)+p;
  }
  go("A");
  return {ctx,nodes,sent,go,read:()=>ctx.readCurrentPage(),submit:()=>{rev++;return ctx.downloadCurrentPage()}};
}
test("SPA navigation, playlist and history invalidate old previews",async()=>{
  const f=fixture();
  for(const [id,p,cid] of [["B",1,21],["B",2,22],["B",1,21],["A",1,11]]){
    await f.read();
    f.go(id,p);
    const n=f.sent.length;
    await f.submit();
    assert.equal(f.sent.length,n);
    await f.read();
    assert.ok(f.nodes.title.textContent.includes("part"+p));
    await f.submit();
    const body=f.sent.at(-1);
    assert.equal(body.metadata.cid,cid);
    for(const t of Object.values(body.selected)){
      assert.ok(t.baseUrl.includes("/"+cid+"_nb3-"));
      assert.equal(t.backupUrl.length,0);
    }
  }
});
test("mixed audio, mid-fetch autoplay and missing quality fail closed",async()=>{
  for(const change of [{badAudio:99},{race:true},{quality:32}]){
    const f=fixture();
    await f.read();
    Object.assign(f.ctx,change);
    await f.submit();
    assert.equal(f.sent.length,0);
  }
});
test("all modes submit only refreshed URLs",async()=>{
  for(const mode of ["video","audio","full"]){
    const f=fixture();
    await f.read();
    f.nodes.mode.value=mode;
    await f.submit();
    const {selected}=f.sent[0];
    assert.equal(!!selected.video,mode!=="audio");
    assert.equal(!!selected.audio,mode!=="video");
    for(const t of Object.values(selected)) assert.ok(t.baseUrl.endsWith("?r=1"));
  }
});
