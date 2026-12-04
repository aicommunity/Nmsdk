"use strict";
// Optional SVG rasterization only. The archived v6 reconstruction consumes
// its pinned final PNGs and never calls this helper implicitly.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
async function main(argv=process.argv.slice(2)){
  const args={};
  for(let i=0;i<argv.length;i+=2)args[argv[i]]=argv[i+1];
  const required=["--input","--output","--expected-sha256","--node-modules"];
  if(Object.keys(args).some(k=>!required.includes(k)))throw Error("Unknown rasterization argument");
  for(const key of required)if(!args[key])throw Error("Required argument "+key);
  const source=path.resolve(args["--input"]),output=path.resolve(args["--output"]);
  if(fs.existsSync(output))throw Error("Fresh external PNG output required");
  for(let p=path.dirname(output);;p=path.dirname(p)){
    if(fs.existsSync(path.join(p,".git")))throw Error("PNG output must remain outside Git");
    if(path.dirname(p)===p)break;
  }
  const raw=fs.readFileSync(source);
  if(crypto.createHash("sha256").update(raw).digest("hex")!==args["--expected-sha256"])
    throw Error("Archived modified SVG identity changed");
  const sharp=require(path.join(path.resolve(args["--node-modules"]),"sharp"));
  const png=await sharp(raw,{density:180}).png().toBuffer();
  fs.writeFileSync(output,png,{flag:"wx"});
  process.stdout.write(JSON.stringify({bytes:png.length,sha256:crypto.createHash("sha256").update(png).digest("hex"),new_measurements:false})+"\n");
}
module.exports={main};
if(require.main===module)main().catch(error=>{process.stderr.write(String(error)+"\n");process.exitCode=1;});
