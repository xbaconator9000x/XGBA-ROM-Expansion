import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {validateDialogue,reviseSource,referenceDialogueBlocks,exportDialogueText,renderSection} from "./xgba_tardis_dialogue.mjs";
const doc=JSON.parse(readFileSync(new URL("../docs/resident-travel-checkpoints/D-dialogue-2026-12-26.json",import.meta.url),"utf8"));
const raw=readFileSync(new URL("../docs/resident-travel-checkpoints/D-dialogue-2026-12-26.txt",import.meta.url),"utf8");
validateDialogue(doc);
assert.equal(exportDialogueText(doc),raw);
assert.equal(doc.sections.length,18);
assert.equal(doc.sections.reduce((a,s)=>a+s.lines.length,0),102);
assert.equal(doc.sections.flatMap(s=>s.lines).filter(l=>l.end==="l").length,13);
const d=doc.sections.find(s=>s.id==="Again");
assert.equal(d.lines[0].text,"Sup.");
assert.equal(d.lines[3].text,"of existance?");
assert.equal(renderSection(d).includes("\\l"),true);
for(const world of ["johto","kanto","hoenn"]){
 const stock=referenceDialogueBlocks(world),src="UntouchedLabel:\n\tend\n"+stock+"OtherLabel:\n\tend\n";
 const result=reviseSource(src,world,doc);
 assert(result.startsWith("UntouchedLabel:\n\tend\n"));
 assert(result.endsWith("OtherLabel:\n\tend\n"));
 assert.throws(()=>reviseSource(src.replace(/^([^\n]+:\n\t.string)/m,"DRIFT:\n\t.string"),world,doc),/anchor drift/);
}
const malformed=structuredClone(doc);malformed.sections[0].lines[0].end="l";assert.throws(()=>validateDialogue(malformed),/Scroll requires/);
const injected=structuredClone(doc);injected.sections[0].lines[0].text='bad$';assert.throws(()=>validateDialogue(injected),/Invalid text/);
console.log("PASS exact 18-section canonical export and guarded source text replacement");
