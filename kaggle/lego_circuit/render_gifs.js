// node render_gifs.js  -> gif/*.gif (needs playwright + ffmpeg). Steps each page's animation clock by hand.
const {chromium}=require('playwright'),{execFileSync}=require('child_process'),fs=require('fs'),os=require('os'),path=require('path');
const here=__dirname, FPS=8;
const jobs=[['foundation_route',12500,[900,420]],['frame_hole',10800,[900,520]],['panel4',14000,[900,600]],['carpet',15300,[900,720]],['mesh',14600,[900,620]]];
(async()=>{const b=await chromium.launch();
for(const [name,ms,[w,h]] of jobs){
  const p=await b.newPage({viewport:{width:w,height:h}});
  await p.addInitScript(()=>{window.requestAnimationFrame=cb=>{window.__cb=cb;return 1}});
  await p.goto('file://'+path.join(here,name+'.html'));
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'gif-')), n=Math.round(ms/1000*FPS);
  for(let i=0;i<n;i++){await p.evaluate(t=>window.__cb(t),i*1000/FPS);await p.screenshot({path:path.join(dir,String(i).padStart(4,'0')+'.png')})}
  const out=path.join(here,'gif',name+'.gif');
  execFileSync('ffmpeg',['-y','-loglevel','error','-framerate',String(FPS),'-i',path.join(dir,'%04d.png'),'-vf','scale=640:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse','-loop','0',out]);
  fs.rmSync(dir,{recursive:true});console.log(name,fs.statSync(out).size);await p.close()}
await b.close()})()
