#!/usr/bin/env node
import {readFileSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {resolve} from "node:path";
import {createHash} from "node:crypto";
import {reviseSource,validateDialogue} from "./xgba_tardis_dialogue.mjs";
const profiles={
 johto:["167aa6d537b109bb229c231ddce4616974c4da71","data/maps/NewBarkTown_hns/scripts.inc"],
 kanto:["ce6406d8c2eaf46d543c8a2606de0c3cb1951982","data/maps/PalletTown/scripts.inc"],
 hoenn:["79dd436920845ebc145577649de624f65298c209","data/maps/LittlerootTown/scripts.inc"]
};
const [root,world,filepath,flag,...extra]=process.argv.slice(2);
if(!root||!filepath||!Object.hasOwn(profiles,world)||extra.length||flag&&flag!=="--check")throw Error("Usage: node tools/xgba_tardis_apply_dialogue.mjs <source-root> <johto|kanto|hoenn> <dialogue.json> [--check]");
const [pin,relative]=profiles[world];
if(execFileSync("git",["-C",root,"rev-parse","HEAD"],{encoding:"utf8"}).trim()!==pin)throw Error("Wrong source revision. Use the reviewed installed source.");
const doc=validateDialogue(JSON.parse(readFileSync(filepath,"utf8")));
const path=resolve(root,relative),before=readFileSync(path,"utf8"),after=reviseSource(before,world,doc);
const digest=s=>createHash("sha256").update(s).digest("hex");
if(flag!=="--check"&&before!==after)writeFileSync(path,after);
console.log(JSON.stringify({world,relative,checkOnly:flag==="--check",changed:before!==after,before:digest(before),after:digest(after),scope:"source-only; compile and native-check new candidate"},null,2));
