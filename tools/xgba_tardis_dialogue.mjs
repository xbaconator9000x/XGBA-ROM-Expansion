// Source-only, opt-in dialogue revision. Existing pinned ROM recovery remains unchanged.
const IDS=["Greeting","Box","Research","Farewell","Again","JohtoIntro","SharedIntro","Confirm","Unavailable","Ready","PastKanto","PastHoenn","FutureKanto","DimensionBorrius","DimensionTalrega","DimensionKanto","HomeJohto","Cancel"];
const controls={n:"\\n",l:"\\l",p:"\\p",end:"$"};
const labels={
  "XgbaProfessor_Text_Greeting": {
    "id": "Greeting",
    "old": "\t.string \"Hey!\\p\"\n\t.string \"You!\\p\"\n\t.string \"Yeah, you! With the face!\\p\"\n\t.string \"Boy, am I glad to see you.\\n\"\n\t.string \"Just landed a minute ago, actually.\\l\"\n\t.string \"\\p\"\n\t.string \"Timing's immaculate.\\n\"\n\t.string \"Completely intentional.\\p\"\n\t.string \"The Name's D. Short for professor.\\p\"\n\t.string \"Don't worry about it.\\p\"\n\t.string \"C'mere a minute.\\n\"\n\t.string \"Got somethin' to show ya.$\"\n"
  },
  "XgbaProfessor_Text_Box": {
    "id": "Box",
    "old": "\t.string \"Pretty neat, huh? It's a phonebox.\\n\"\n\t.string \"Terrible for making phone calls.\\p\"\n\t.string \"Outstanding for everything else.\\p\"\n\t.string \"I've been poking around the\\n\"\n\t.string \"multiverse, and this particular reality\\p\"\n\t.string \"has some seriously impressive stuff\\n\"\n\t.string \"going on. Creatures that can bend time,\\p\"\n\t.string \"space, reality itself. Absolutely\\n\"\n\t.string \"bonkers.\\p\"\n\t.string \"Problem is, there's a lot of reality to\\n\"\n\t.string \"go around, and only one of me. Well,\\p\"\n\t.string \"technically… Never mind.\\p\"\n\t.string \"So how'd you like to help me out?\\n\"\n\t.string \"Wouldn't you like the chance to see the\\p\"\n\t.string \"future, the past, or even the fu-past?\\p\"\n\t.string \"Don't ask me what that last one's\\n\"\n\t.string \"about. We're still workshopping it.$\"\n"
  },
  "XgbaProfessor_Text_Research": {
    "id": "Research",
    "old": "\t.string \"All you've gotta do is hop in the box,\\n\"\n\t.string \"pick somewhere, and go exploring.\\p\"\n\t.string \"Catch stuff, meet people, see what\\n\"\n\t.string \"makes their world tick. Science!\\p\"\n\t.string \"Now, here's where it gets a little weird.\\n\"\n\t.string \"When you arrive, everyone will think\\p\"\n\t.string \"you're someone who already belongs\\n\"\n\t.string \"there.\\p\"\n\t.string \"Some lady might call you her kid. She'll\\n\"\n\t.string \"have memories of raising you, and\\p\"\n\t.string \"everything. That's normal.\\p\"\n\t.string \"Well, not NORMAL normal. But normal for\\n\"\n\t.string \"what we're doing.\\p\"\n\t.string \"You're still you. They just won't know\\n\"\n\t.string \"the difference. So don't think too hard\\p\"\n\t.string \"about it. Be cool, my guy. Just try to\\n\"\n\t.string \"blend in.$\"\n"
  },
  "XgbaProfessor_Text_Farewell": {
    "id": "Farewell",
    "old": "\t.string \"Anyway, the box is yours to use\\n\"\n\t.string \"whenever you want. Don't press\\p\"\n\t.string \"anything marked 'do not press'. Or do.\\n\"\n\t.string \"What do I care? I'm not your mother.\\p\"\n\t.string \"Probably.$\"\n"
  },
  "XgbaProfessor_Text_Again": {
    "id": "Again",
    "old": "\t.string \"Hey, traveller! Seen anything that\\n\"\n\t.string \"makes you question the fundamental\\p\"\n\t.string \"nature of existence? No? Get back out\\n\"\n\t.string \"there!$\"\n"
  },
  "XgbaTardis_Text_Intro": {
    "id": "JohtoIntro",
    "old": "\t.string \"You found a strange phonebox!\\p\"\n\t.string \"It can travel through space, time,\\n\"\n\t.string \"and even other dimensions!\\p\"\n\t.string \"Where would you like to go?$\"\n"
  },
  "XgbaTardis_Text_Confirm": {
    "id": "Confirm",
    "old": "\t.string \"Travel to this world?$\"\n"
  },
  "XgbaTardis_Text_Unavailable": {
    "id": "Unavailable",
    "old": "\t.string \"This destination is not ready.\\n\"\n\t.string \"Your adventure is safe.$\"\n"
  },
  "XgbaTardis_Text_Ready": {
    "id": "Ready",
    "old": "\t.string \"The phonebox hums...$\"\n"
  },
  "XgbaTardis_Text_Cancel": {
    "id": "Cancel",
    "old": "\t.string \"Cancel$\"\n"
  },
  "XgbaTardisDirectIntro": {
    "id": "SharedIntro",
    "old": "\t.string \"The phonebox hums...\\p\"\n\t.string \"Where would you like to go?$\"\n"
  },
  "XgbaTardisDirectConfirmText": {
    "id": "Confirm",
    "old": "\t.string \"Travel to this world?$\"\n"
  },
  "XgbaTardisDirectReady": {
    "id": "Ready",
    "old": "\t.string \"The phonebox hums...$\"\n"
  },
  "XgbaTardisDirectUnavailableText": {
    "id": "Unavailable",
    "old": "\t.string \"This destination is not ready.\\n\"\n\t.string \"Your adventure is safe.$\"\n"
  },
  "XgbaTardis_Text_Route1": {
    "id": "PastKanto",
    "old": "\t.string \"Past: Kanto$\"\n"
  },
  "XgbaTardis_Text_Route2": {
    "id": "PastHoenn",
    "old": "\t.string \"Past: Hoenn$\"\n"
  },
  "XgbaTardis_Text_Route3": {
    "id": "FutureKanto",
    "old": "\t.string \"Future: Kanto$\"\n"
  },
  "XgbaTardis_Text_Route4": {
    "id": "DimensionBorrius",
    "old": "\t.string \"Dimension: Borrius$\"\n"
  },
  "XgbaTardis_Text_Route5": {
    "id": "DimensionTalrega",
    "old": "\t.string \"Dimension: Talrega$\"\n"
  },
  "XgbaTardis_Text_Route6": {
    "id": "DimensionKanto",
    "old": "\t.string \"Dimension: Kanto$\"\n"
  },
  "XgbaTardisDirectRoute1": {
    "id": "PastKanto",
    "old": "\t.string \"Past: Kanto$\"\n"
  },
  "XgbaTardisDirectRoute2": {
    "id": "PastHoenn",
    "old": "\t.string \"Past: Hoenn$\"\n"
  },
  "XgbaTardisDirectRoute3": {
    "id": "FutureKanto",
    "old": "\t.string \"Future: Kanto$\"\n"
  },
  "XgbaTardisDirectRoute4": {
    "id": "DimensionBorrius",
    "old": "\t.string \"Dimension: Borrius$\"\n"
  },
  "XgbaTardisDirectRoute5": {
    "id": "DimensionTalrega",
    "old": "\t.string \"Dimension: Talrega$\"\n"
  },
  "XgbaTardisDirectRoute6": {
    "id": "DimensionKanto",
    "old": "\t.string \"Dimension: Kanto$\"\n"
  },
  "XgbaTardisDirectRoute7": {
    "id": "HomeJohto",
    "old": "\t.string \"Home: Johto$\"\n"
  },
  "XgbaTardisDirectCancel": {
    "id": "Cancel",
    "old": "\t.string \"Cancel$\"\n"
  }
};
const groups={
  "johto": [
    "XgbaProfessor_Text_Greeting",
    "XgbaProfessor_Text_Box",
    "XgbaProfessor_Text_Research",
    "XgbaProfessor_Text_Farewell",
    "XgbaProfessor_Text_Again",
    "XgbaTardis_Text_Intro",
    "XgbaTardis_Text_Confirm",
    "XgbaTardis_Text_Unavailable",
    "XgbaTardis_Text_Ready",
    "XgbaTardis_Text_Cancel",
    "XgbaTardis_Text_Route1",
    "XgbaTardis_Text_Route2",
    "XgbaTardis_Text_Route3",
    "XgbaTardis_Text_Route4",
    "XgbaTardis_Text_Route5",
    "XgbaTardis_Text_Route6"
  ],
  "hoenn": [
    "XgbaTardisDirectIntro",
    "XgbaTardisDirectConfirmText",
    "XgbaTardisDirectReady",
    "XgbaTardisDirectUnavailableText",
    "XgbaTardisDirectRoute1",
    "XgbaTardisDirectRoute3",
    "XgbaTardisDirectRoute4",
    "XgbaTardisDirectRoute5",
    "XgbaTardisDirectRoute6",
    "XgbaTardisDirectRoute7",
    "XgbaTardisDirectCancel"
  ],
  "kanto": [
    "XgbaTardisDirectIntro",
    "XgbaTardisDirectConfirmText",
    "XgbaTardisDirectReady",
    "XgbaTardisDirectUnavailableText"
  ]
};
const routeText=["Past: Kanto","Past: Hoenn","Future: Kanto","Dimension: Borrius","Dimension: Talrega","Dimension: Kanto","Home: Johto"];
const routeIds=["PastKanto","PastHoenn","FutureKanto","DimensionBorrius","DimensionTalrega","DimensionKanto","HomeJohto"];
export function validateDialogue(doc){
 if(!doc||doc.format!=="xgba-d-dialogue-v1"||!Array.isArray(doc.sections)||JSON.stringify(doc.sections.map(s=>s.id))!==JSON.stringify(IDS))throw Error("Expected exactly the 18 ordered XGBA sections.");
 for(const s of doc.sections){
  if(!Array.isArray(s.lines)||!s.lines.length||s.lines.length>100)throw Error("Invalid section "+s.id);
  let row=0;
  for(let i=0;i<s.lines.length;i++){
   const l=s.lines[i];
   if(!l||typeof l.text!=="string"||l.text.length>64||!/^[A-Za-z !?.:'…,-]*$/.test(l.text)||!Object.hasOwn(controls,l.end)||(l.end==="end")!==(i===s.lines.length-1))throw Error("Invalid text/control in "+s.id);
   if(l.end==="n"){if(row!==0)throw Error("New line requires first row: "+s.id);row=1;}
   else if(l.end==="l"){if(row!==1)throw Error("Scroll requires second row: "+s.id);}
   else if(l.end==="p")row=0;
  }
 }
 return doc;
}
export function renderSection(s){return s.lines.map(l=>'\t.string "'+l.text+controls[l.end]+'"\n').join("");}
export function reviseSource(text,world,doc){
 validateDialogue(doc);if(!Object.hasOwn(groups,world))throw Error("Unsupported source world");
 const sections=new Map(doc.sections.map(s=>[s.id,s]));
 let result=text;
 for(const label of groups[world]){
  const entry=labels[label],anchor=label+":\n"+entry.old;
  const count=result.split(anchor).length-1;
  if(count!==1)throw Error("Reviewed text anchor drift: "+label);
  result=result.replace(anchor,label+":\n"+renderSection(sections.get(entry.id)));
 }
 // FR labels are C strings instead of .string and remain unchanged. Reject a new
 // route label if this source-only text pass cannot update its native menu table.
 if(world==="kanto")for(let i=0;i<7;i++)if(i!==0&&renderSection(sections.get(routeIds[i]))!=='\t.string "'+routeText[i]+'$"\n')throw Error("Kanto native menu labels need a separate reviewed edit");
 if(world==="kanto"&&renderSection(sections.get("Cancel"))!=='\t.string "Cancel$"\n')throw Error("Kanto cancel label needs a separate reviewed edit");
 return result;
}
export function referenceDialogueBlocks(world){
 if(!Object.hasOwn(groups,world))throw Error("Unsupported source world");
 return groups[world].map(l=>l+":\n"+labels[l].old).join("\n");
}
export function exportDialogueText(doc){
 validateDialogue(doc);
 const marks={n:"NEW LINE",l:"SCROLL",p:"NEW BOX",end:"END"};
 return doc.sections.map(s=>"@"+s.id+"\n"+s.lines.map(l=>l.text+" ⟦"+marks[l.end]+"⟧").join("\n")).join("\n\n")+"\n";
}
