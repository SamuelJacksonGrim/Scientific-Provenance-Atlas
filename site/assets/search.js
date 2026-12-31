"use strict";
const input=document.getElementById("search"), results=document.getElementById("results");
if(input&&results){
  fetch("catalog.json").then(r=>{if(!r.ok)throw Error("catalog unavailable");return r.json()}).then(data=>{
    const render=()=>{
      const terms=input.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
      const items=data.verified.filter(p=>{
        const hay=[p.title,...p.authors,p.year,...p.subjects,...p.mechanisms,p.contribution].join(" ").toLowerCase();
        return terms.every(t=>hay.includes(t));
      });
      results.replaceChildren();
      if(!items.length){const p=document.createElement("p");p.textContent="No matching verified papers.";results.append(p);}
      for(const item of items){
        const article=document.createElement("article"), a=document.createElement("a"), p=document.createElement("p"), s=document.createElement("p");
        a.href="papers/"+item.id+".html";a.textContent=item.title;
        p.textContent=item.authors.join(", ")+" · "+item.year;s.textContent=item.contribution;
        article.append(a,p,s);results.append(article);
      }
    };
    input.addEventListener("input",render);
  }).catch(()=>{input.disabled=true;input.placeholder="Search unavailable; browse subjects and mechanisms.";});
}
